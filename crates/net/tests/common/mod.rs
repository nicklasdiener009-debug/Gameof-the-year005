//! A bad connection on purpose, and small helpers. The profiles and their meaning are
//! those of the test plan's relay (docs/plan/TESTS.md, T5): what happens to a packet
//! depends only on the seed, the direction and the number of the packet.
#![allow(dead_code)] // each test program uses only a part

use ff_base::Rng;
use ff_net::{Connection, ConnectionId, Event, Identity, Limits, Listener, Reason};
use std::collections::BTreeMap;
use std::net::SocketAddr;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use tokio::net::UdpSocket;

/// All for one direction.
#[derive(Clone, Copy, Debug)]
pub struct Profile {
    pub name: &'static str,
    /// Delay is `delay_ms` plus or minus up to `jitter_ms`; that also reorders.
    pub delay_ms: f64,
    pub jitter_ms: f64,
    /// Part of all packets lost, and how many in a row on average.
    pub loss: f64,
    pub burst: f64,
    /// Part of all packets that arrive twice.
    pub repeat: f64,
    /// Speed of the line; 0 is unlimited. A queue longer than 200 ms drops packets.
    pub kbit_s: f64,
}

const fn profile(
    name: &'static str,
    delay_ms: f64,
    jitter_ms: f64,
    loss: f64,
    burst: f64,
    repeat: f64,
    kbit_s: f64,
) -> Profile {
    Profile { name, delay_ms, jitter_ms, loss, burst, repeat, kbit_s }
}

pub const PERFECT: Profile = profile("perfect", 0.0, 0.0, 0.0, 1.0, 0.0, 0.0);
pub const GOOD: Profile = profile("good", 15.0, 2.0, 0.0, 1.0, 0.0, 0.0);
pub const HOME: Profile = profile("home", 40.0, 10.0, 0.005, 1.0, 0.001, 50_000.0);
pub const MOBILE: Profile = profile("mobile", 90.0, 40.0, 0.03, 3.0, 0.005, 5_000.0);
pub const AWFUL: Profile = profile("awful", 200.0, 80.0, 0.08, 5.0, 0.02, 1_000.0);
const QUEUE_MS: f64 = 200.0;

/// Decides the fate of each packet in one direction. `ff_net::clockwork` uses it, too.
pub struct Line {
    profile: Profile,
    rng: Rng,
    losing: bool,
    /// When the line has sent everything before.
    free_at: Instant,
    pub packets: u64,
    pub lost: u64,
}

impl Line {
    pub fn new(profile: Profile, seed: u64, direction: &str, now: Instant) -> Self {
        Self { profile, rng: Rng::new(seed, direction), losing: false, free_at: now, packets: 0, lost: 0 }
    }

    fn part(&mut self) -> f64 {
        self.rng.below(1 << 30) as f64 / f64::from(1 << 30)
    }

    /// When the packet arrives: never, once or twice.
    pub fn send(&mut self, now: Instant, size: usize) -> Vec<Instant> {
        let p = self.profile;
        self.packets += 1;
        // Always the same number of dice, so one packet's fate never shifts the next one's.
        let (chance, again) = (self.part(), self.part());
        let wobbles = [self.part(), self.part()];
        if p.loss > 0.0 {
            let leave = 1.0 / p.burst;
            let enter = p.loss * leave / (1.0 - p.loss);
            self.losing = if self.losing { chance >= leave } else { chance < enter };
        }
        let mut start = now;
        if p.kbit_s > 0.0 && !self.losing {
            start = now.max(self.free_at);
            if (start - now).as_secs_f64() * 1000.0 > QUEUE_MS {
                self.lost += 1;
                return vec![];
            }
            start += Duration::from_secs_f64(size as f64 * 8.0 / (p.kbit_s * 1000.0));
            self.free_at = start;
        }
        if self.losing {
            self.lost += 1;
            return vec![];
        }
        let copies = if again < p.repeat { 2 } else { 1 };
        let arrival = |w: f64| start + Duration::from_secs_f64((p.delay_ms + (2.0 * w - 1.0) * p.jitter_ms) / 1000.0);
        wobbles[..copies].iter().map(|w| arrival(*w)).collect()
    }
}

/// What the test can switch while the relay runs.
#[derive(Default)]
pub struct Switches {
    /// Nothing gets through.
    pub cut: AtomicBool,
    /// Nothing gets through to the player.
    pub cut_down: AtomicBool,
    /// From now on the server sees the players at other addresses.
    pub new_address: AtomicBool,
    /// Sends random and damaged packets along, in both directions.
    pub noise: AtomicBool,
}

/// Stands between the players and the server. Players connect to `address`.
pub struct Relay {
    pub address: SocketAddr,
    pub switches: Arc<Switches>,
    counts: Arc<Mutex<(Line, Line)>>,
    _stop: tokio::sync::oneshot::Sender<()>,
}

impl Relay {
    pub fn start(server: SocketAddr, profile: Profile, seed: u64) -> Self {
        let runtime = tokio::runtime::Builder::new_current_thread().enable_all().build().unwrap();
        let outside = Arc::new(runtime.block_on(UdpSocket::bind("127.0.0.1:0")).unwrap());
        let address = outside.local_addr().unwrap();
        let (stop, stopped) = tokio::sync::oneshot::channel();
        let switches = Arc::new(Switches::default());
        let line = |direction| Line::new(profile, seed, direction, Instant::now());
        let lines = Arc::new(Mutex::new((line("up"), line("down"))));
        let work = forward(outside, server, switches.clone(), lines.clone(), seed);
        std::thread::spawn(move || {
            runtime.block_on(async {
                tokio::select! { _ = work => {}, _ = stopped => {} }
            })
        });
        Self { address, switches, counts: lines, _stop: stop }
    }

    /// Packets handed in, and lost, both directions together.
    pub fn counts(&self) -> (u64, u64) {
        let lines = self.counts.lock().unwrap();
        (lines.0.packets + lines.1.packets, lines.0.lost + lines.1.lost)
    }
}

/// A packet and what travels with it when there is noise.
fn with_noise(packet: &[u8], noise: bool, rng: &Mutex<Rng>) -> Vec<Vec<u8>> {
    let mut all = vec![packet.to_vec()];
    if noise {
        let mut rng = rng.lock().unwrap();
        let mut damaged = packet.to_vec();
        let at = rng.below(damaged.len() as u64) as usize;
        damaged[at] ^= 1 << rng.below(8);
        all.insert(0, damaged);
        all.insert(0, (0..1 + rng.below(1400)).map(|_| rng.next_u64() as u8).collect());
        all.push(packet[..rng.below(packet.len() as u64) as usize].to_vec());
    }
    all
}

async fn forward(
    outside: Arc<UdpSocket>,
    server: SocketAddr,
    switches: Arc<Switches>,
    lines: Arc<Mutex<(Line, Line)>>,
    seed: u64,
) {
    let rng = Arc::new(Mutex::new(Rng::new(seed, "noise")));
    let mut players: BTreeMap<SocketAddr, Arc<UdpSocket>> = BTreeMap::new();
    let mut buffer = vec![0; 65536];
    loop {
        // Windows reports here that an earlier packet found nobody.
        let Ok((size, player)) = outside.recv_from(&mut buffer).await else { continue };
        if switches.cut.load(Ordering::Relaxed) {
            continue;
        }
        if switches.new_address.swap(false, Ordering::Relaxed) {
            players.clear();
        }
        let known = players.get(&player).cloned();
        let inside = if let Some(inside) = known {
            inside
        } else {
            let inside = Arc::new(UdpSocket::bind("127.0.0.1:0").await.unwrap());
            inside.connect(server).await.unwrap();
            players.insert(player, inside.clone());
            let (outside, switches, lines, rng) = (outside.clone(), switches.clone(), lines.clone(), rng.clone());
            let own = inside.clone();
            tokio::spawn(async move {
                let mut buffer = vec![0; 65536];
                loop {
                    let Ok(size) = own.recv(&mut buffer).await else { continue };
                    if switches.cut.load(Ordering::Relaxed) || switches.cut_down.load(Ordering::Relaxed) {
                        continue;
                    }
                    let times = lines.lock().unwrap().1.send(Instant::now(), size);
                    for packet in with_noise(&buffer[..size], switches.noise.load(Ordering::Relaxed), &rng) {
                        for at in times.clone() {
                            let (outside, packet) = (outside.clone(), packet.clone());
                            later(at, async move { drop(outside.send_to(&packet, player).await) });
                        }
                    }
                }
            });
            inside
        };
        let times = lines.lock().unwrap().0.send(Instant::now(), size);
        for packet in with_noise(&buffer[..size], switches.noise.load(Ordering::Relaxed), &rng) {
            for at in times.clone() {
                let (inside, packet) = (inside.clone(), packet.clone());
                later(at, async move { drop(inside.send(&packet).await) });
            }
        }
    }
}

fn later(at: Instant, work: impl std::future::Future<Output = ()> + Send + 'static) {
    tokio::spawn(async move {
        tokio::time::sleep_until(at.into()).await;
        work.await;
    });
}

/// Calls `step` until it gives something. Fails the test after `seconds`.
#[track_caller]
pub fn until<T>(seconds: u64, mut step: impl FnMut() -> Option<T>) -> T {
    let start = Instant::now();
    loop {
        if let Some(done) = step() {
            return done;
        }
        assert!(start.elapsed() < Duration::from_secs(seconds), "nothing happened for {seconds} s");
        std::thread::sleep(Duration::from_millis(1));
    }
}

/// Limits for many clients on one computer.
pub fn roomy() -> Limits {
    Limits { per_address: 1000, connections: 1000, newcomers: 1000, ..Limits::server() }
}

pub fn serve(limits: Limits) -> (Listener, Identity) {
    let identity = Identity::new().unwrap();
    (Listener::open("127.0.0.1:0".parse().unwrap(), &identity, limits).unwrap(), identity)
}

/// A connection where both sides have said that it stands.
#[track_caller]
pub fn join(server: &mut Listener, at: SocketAddr, identity: &Identity, limits: Limits) -> (Connection, ConnectionId) {
    let mut client = Connection::open(at, identity.fingerprint(), limits).unwrap();
    let (mut id, mut up) = (None, false);
    until(15, || {
        for (from, event) in server.poll() {
            assert_eq!(event, Event::Connected);
            id = Some(from);
        }
        for event in client.poll() {
            assert_eq!(event, Event::Connected);
            up = true;
        }
        id.filter(|_| up)
    });
    (client, id.unwrap())
}

pub fn end_of(events: &[Event]) -> Option<Reason> {
    events.iter().find_map(|e| match e {
        Event::Disconnected { reason } => Some(*reason),
        _ => None,
    })
}

/// The reason why this client's connection ends.
#[track_caller]
pub fn client_end(client: &mut Connection, seconds: u64) -> Reason {
    until(seconds, || end_of(&client.poll()))
}
