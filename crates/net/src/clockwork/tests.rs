//! The lines on the game's clock: they keep every promise of the real ones, they are the
//! same each time, and they are at least as bad.

use super::pass;
use crate::clockwork;
use ff_base::Rng;
use ff_net::relay::*;
use ff_net::{Channel::*, Connection, ConnectionId, Event, Fault, Fingerprint, Identity, Limits, Listener, Reason};
use std::sync::atomic::Ordering::Relaxed;
use std::time::{Duration, Instant};

const STEP: u64 = 16_667;
const SECOND: u64 = 60;

fn message(number: u32, size: usize) -> Vec<u8> {
    let mut bytes = number.to_le_bytes().to_vec();
    bytes.resize(4 + size, number as u8);
    bytes
}

fn number(bytes: &[u8]) -> u32 {
    let number = u32::from_le_bytes([bytes[0], bytes[1], bytes[2], bytes[3]]);
    assert!(bytes[4..].iter().all(|b| *b == number as u8), "damaged");
    number
}

/// Lets steps pass until there is something. Gives also how many it took.
#[track_caller]
fn wait<T>(seconds: u64, mut step: impl FnMut() -> Option<T>) -> (T, u64) {
    for n in 0..=seconds * SECOND {
        if let Some(done) = step() {
            return (done, n);
        }
        pass(STEP);
    }
    panic!("nothing happened for {seconds} s");
}

struct Both {
    server: Listener,
    identity: Identity,
    relay: clockwork::Relay,
}

impl Both {
    fn new(profile: Profile, seed: u64, limits: Limits) -> Self {
        let (server, identity) = serve(limits);
        let relay = clockwork::Relay::start(server.address(), profile, seed);
        Self { server, identity, relay }
    }

    fn open(&self, limits: Limits) -> Connection {
        Connection::open(self.relay.address, self.identity.fingerprint(), limits).unwrap()
    }

    #[track_caller]
    fn join(&mut self, limits: Limits) -> (Connection, ConnectionId) {
        let mut client = self.open(limits);
        let (mut id, mut up) = (None, false);
        wait(30, || {
            for (from, event) in self.server.poll() {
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

    /// The other side of this connection, and how it ended here.
    fn end_here(&mut self, id: ConnectionId, seconds: u64) -> Reason {
        let mine = |all: Vec<(ConnectionId, Event)>| {
            end_of(&all.into_iter().filter(|(i, _)| *i == id).map(|(_, e)| e).collect::<Vec<_>>())
        };
        wait(seconds, || mine(self.server.poll())).0
    }
}

fn end_there(client: &mut Connection, seconds: u64) -> Reason {
    wait(seconds, || end_of(&client.poll())).0
}

#[test]
fn reliable_means_once_and_in_order_and_every_run_is_the_same() {
    let run = |profile, seed| {
        let mut both = Both::new(profile, seed, Limits::server());
        let (mut client, id) = both.join(Limits::client());
        let mut rng = Rng::new(3, "sizes");
        let (count, mut sent) = (600, 0);
        let (mut up, mut down, mut lossy, mut story) = (vec![], vec![], vec![], vec![]);
        let steps = wait(60, || {
            if sent < count {
                client.send(Reliable, message(sent, rng.below(400) as usize)).unwrap();
                client.send(Lossy, message(sent, 50)).unwrap();
                both.server.send(id, Reliable, message(sent, rng.below(3000) as usize)).unwrap();
                sent += 1;
            }
            for (_, event) in both.server.poll() {
                match event {
                    Event::Message { channel: Reliable, bytes } => up.push(number(&bytes)),
                    Event::Message { bytes, .. } => lossy.push(number(&bytes)),
                    other => panic!("{other:?}"),
                }
            }
            for event in client.poll() {
                let Event::Message { bytes, .. } = event else { panic!("{event:?}") };
                down.push(number(&bytes));
            }
            story.push((up.len(), down.len(), lossy.len()));
            (up.len() == count as usize && down.len() == count as usize).then_some(())
        });
        assert!(up.iter().copied().eq(0..count) && down.iter().copied().eq(0..count));
        let ordered = lossy.is_sorted();
        lossy.sort_unstable();
        lossy.dedup();
        assert!(lossy.len() == story.last().unwrap().2, "a lossy one came twice");
        (steps.1, story, lossy, ordered, both.relay.counts())
    };
    for profile in [PERFECT, GOOD, HOME, MOBILE, AWFUL] {
        for seed in 1..=5 {
            let one = run(profile, seed);
            assert!(one == run(profile, seed), "{} differs", profile.name);
            if profile.name == "awful" {
                let (.., lossy, ordered, (packets, lost)) = one;
                assert!(lost * 100 > packets * 4, "{lost} of {packets}");
                assert!(!ordered && lossy.len() < 580, "{} lossy ones came", lossy.len());
            }
        }
    }
}

/// What was sent before the goodbye still arrives, on a line that loses the goodbye, too.
#[test]
fn the_last_words_arrive() {
    for seed in 1..=30 {
        let mut both = Both::new(if seed % 2 == 0 { HOME } else { MOBILE }, seed, Limits::server());
        for server_ends in [true, false] {
            let (mut client, id) = both.join(Limits::client());
            for n in 0..50 {
                if server_ends {
                    both.server.send(id, Reliable, message(n, 1000)).unwrap();
                } else {
                    client.send(Reliable, message(n, 1000)).unwrap();
                }
            }
            if server_ends {
                both.server.disconnect(id);
            } else {
                client.disconnect();
            }
            let (mut here, mut there): (Vec<Event>, Vec<Event>) = Default::default();
            wait(12, || {
                here.extend(both.server.poll().into_iter().map(|(_, e)| e));
                there.extend(client.poll());
                (end_of(&here).is_some() && end_of(&there).is_some()).then_some(())
            });
            let (ender, other) = if server_ends { (here, there) } else { (there, here) };
            assert_eq!(ender, [Event::Disconnected { reason: Reason::ByUs }], "seed {seed}");
            let all: Vec<Event> =
                (0..50).map(|n| Event::Message { channel: Reliable, bytes: message(n, 1000) }).collect();
            assert!(other[..50] == all);
            assert_eq!(other[50..], [Event::Disconnected { reason: Reason::ByThem }]);
        }
    }
}

#[test]
fn a_cut_is_noticed_and_the_client_comes_back() {
    let mut both = Both::new(GOOD, 1, Limits::server());
    let (mut client, first) = both.join(Limits::client());
    client.send(Reliable, vec![1]).unwrap();
    wait(1, || both.server.poll().pop());
    // Signs of life alone keep it up.
    pass(60_000_000);
    assert_eq!((client.poll(), both.server.poll()), (vec![], vec![]));

    // A short cut only delays.
    both.relay.switches.cut.store(true, Relaxed);
    client.send(Reliable, vec![2]).unwrap();
    pass(5_000_000);
    both.relay.switches.cut.store(false, Relaxed);
    let news = wait(8, || both.server.poll().pop()).0;
    assert_eq!(news, (first, Event::Message { channel: Reliable, bytes: vec![2] }));

    both.relay.switches.cut.store(true, Relaxed);
    let (reason, steps) = wait(12, || end_of(&client.poll()));
    assert!(reason == Reason::Silent && steps > 9 * SECOND, "{reason:?} after {steps} steps");
    assert_eq!(both.end_here(first, 2), Reason::Silent);
    let mut hopeless = both.open(Limits::client());
    assert_eq!(end_there(&mut hopeless, 11), Reason::Silent);

    // Only the way down is dead: the server hears, the client doesn't.
    both.relay.switches.cut.store(false, Relaxed);
    let (mut client, second) = both.join(Limits::client());
    client.send(Reliable, vec![7]).unwrap();
    wait(1, || both.server.poll().pop());
    both.relay.switches.cut_down.store(true, Relaxed);
    client.send(Reliable, vec![8]).unwrap();
    let news = wait(1, || both.server.poll().pop()).0;
    assert_eq!(news, (second, Event::Message { channel: Reliable, bytes: vec![8] }));
    assert_eq!(end_there(&mut client, 11), Reason::Silent);
}

/// The limits are those of the real line: the same reasons on both sides.
#[test]
fn limits_hold() {
    // A flood, on both channels.
    for channel in [Reliable, Lossy] {
        let mut both = Both::new(PERFECT, 1, Limits::server());
        let (mut flood, id) = both.join(Limits::client());
        let (mut taken, mut end) = (0, None);
        wait(20, || {
            (0..20).for_each(|_| _ = flood.send(channel, vec![0; 100]));
            for (_, event) in both.server.poll() {
                match event {
                    Event::Disconnected { reason } => end = Some(reason),
                    _ => taken += 1,
                }
            }
            end
        });
        assert_eq!(end, Some(Reason::TheirFault(Fault::TooFast)), "{id:?}");
        assert!((2000..2600).contains(&taken), "{taken} taken");
        assert_eq!(end_there(&mut flood, 5), Reason::OurFault(Fault::TooFast));
    }

    // One that takes nothing: the queue is full, or doesn't move.
    let lazy = Limits { queue_in: 64 << 10, ..Limits::client() };
    let mut both = Both::new(PERFECT, 1, Limits { queue_out: 1 << 20, ..Limits::server() });
    let (mut client, id) = both.join(lazy.clone());
    client.send(Reliable, vec![1]).unwrap();
    let sent = wait(5, || (0..5).find_map(|_| both.server.send(id, Reliable, vec![0; 30_000]).err())).1 * 150_000;
    assert!((1 << 20..4 << 20).contains(&sent), "{sent}");
    assert_eq!(both.end_here(id, 1), Reason::TheirFault(Fault::NotReading));
    assert_eq!(end_there(&mut client, 1), Reason::OurFault(Fault::NotReading));
    let (mut client, id) = both.join(lazy);
    client.send(Reliable, vec![1]).unwrap();
    (0..30).for_each(|_| both.server.send(id, Reliable, vec![0; 30_000]).unwrap());
    wait(1, || both.server.poll().pop());
    // While it takes a little now and then, all is well.
    for _ in 0..4 {
        pass(6_000_000);
        assert_eq!((both.server.poll(), end_of(&client.poll())), (vec![], None));
    }
    let (reason, steps) = wait(12, || end_of(&both.server.poll().into_iter().map(|e| e.1).collect::<Vec<_>>()));
    assert!(reason == Reason::TheirFault(Fault::NotReading) && steps > 9 * SECOND, "{reason:?} {steps}");

    // Too large, silent, the wrong server, no room.
    let mut both = Both::new(GOOD, 1, Limits { largest_in: 1000, newcomers: 1, ..Limits::server() });
    let (mut client, id) = both.join(Limits::client());
    let impatient = Limits { try_again: Duration::ZERO, ..Limits::client() };
    assert_eq!(end_there(&mut both.open(impatient), 1), Reason::Refused);
    let mut patient = both.open(Limits::client());
    client.send(Reliable, vec![6; 1000]).unwrap();
    client.send(Reliable, vec![7; 1001]).unwrap();
    assert_eq!(end_there(&mut client, 5), Reason::OurFault(Fault::BrokeRules));
    assert_eq!(both.end_here(id, 5), Reason::TheirFault(Fault::BrokeRules));
    wait(10, || patient.poll().contains(&Event::Connected).then_some(()));
    let (reason, steps) = wait(6, || end_of(&patient.poll()));
    assert!(reason == Reason::ByThem && steps > 4 * SECOND, "said nothing: {reason:?} after {steps}");
    // The place of the one who said nothing is free again when the game has seen the end.
    wait(1, || both.server.poll().pop());
    let mut wrong = Connection::open(both.relay.address, Fingerprint([1; 32]), Limits::client()).unwrap();
    assert_eq!(end_there(&mut wrong, 1), Reason::WrongServer);
}

/// Sixteen megabytes, and a window that is much smaller.
#[test]
fn a_large_message_passes() {
    let most = 16 << 20;
    let mut both = Both::new(HOME, 1, Limits { largest_out: most, ..Limits::server() });
    let (mut client, id) = both.join(Limits { largest_in: most, ..Limits::client() });
    client.send(Reliable, vec![1]).unwrap();
    let mut rng = Rng::new(4, "large");
    let large: Vec<u8> = (0..most / 8).flat_map(|_| rng.next_u64().to_le_bytes()).collect();
    both.server.send(id, Reliable, large.clone()).unwrap();
    let got = wait(60, || client.poll().pop()).0;
    assert!(got == Event::Message { channel: Reliable, bytes: large });
}

/// Nothing of this may be in a program that somebody plays with. Cargo leaves the parts of
/// `ff-net` behind the feature `relay` out unless a crate asks for them, and only tests may.
#[test]
fn only_tests_ask_for_it() {
    let crates = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
    let mut asked = 0;
    for folder in std::fs::read_dir(crates).unwrap() {
        let Ok(text) = std::fs::read_to_string(folder.unwrap().path().join("Cargo.toml")) else { continue };
        let mut part = "";
        for line in text.lines() {
            if line.starts_with('[') {
                part = line;
            } else if line.contains("\"relay\"") {
                assert_eq!(part, "[dev-dependencies]", "{line}");
                asked += 1;
            }
            assert!(part != "[features]" || !line.starts_with("default") || !line.contains("relay"), "{line}");
        }
    }
    assert!(asked > 0);
}

/// What a line did to the messages of a game.
#[derive(Default)]
struct Measured {
    /// Until both sides had said that it stands, in ms.
    joined: Vec<f64>,
    /// Ages when they arrived, in ms.
    lossy: Vec<f64>,
    reliable: Vec<f64>,
    /// Between two arrivals of lossy ones, in ms.
    gaps: Vec<f64>,
    sent: usize,
    /// How long 200 kB took, a small site.
    large: Vec<f64>,
    packets: (u64, u64),
}

impl Measured {
    fn row(&mut self, name: &str) -> String {
        let mut part = |which: fn(&mut Self) -> &mut Vec<f64>, of: usize| {
            let all = which(self);
            all.sort_by(f64::total_cmp);
            all[(all.len() - 1) * of / 100]
        };
        let mut text = format!("| {name} |");
        text += &format!(" {:.0} |", part(|m| &mut m.joined, 50));
        text += &format!(" {:.0}, {:.0} |", part(|m| &mut m.lossy, 50), part(|m| &mut m.lossy, 99));
        text += &format!(" {:.0} |", part(|m| &mut m.gaps, 99));
        text += &format!(" {:.0}, {:.0} |", part(|m| &mut m.reliable, 50), part(|m| &mut m.reliable, 99));
        text += &format!(" {:.0} |", part(|m| &mut m.large, 50));
        let lost = 100.0 - self.lossy.len() as f64 * 100.0 / self.sent as f64;
        text + &format!(" {lost:.1} % | {:.1} % |", self.packets.1 as f64 * 100.0 / self.packets.0 as f64)
    }
}

/// What the server and one player say to each other, for so many steps: every step the player's moves,
/// every tick a picture of what is near and something that must arrive.
fn chat(
    server: &mut Listener,
    client: &mut Connection,
    id: ConnectionId,
    steps: usize,
    now: &mut dyn FnMut() -> f64,
    m: &mut Measured,
) {
    let (mut moves, mut bodies, mut news) = (vec![], vec![], vec![]);
    let mut last = [None; 2];
    let first = client.send(Reliable, message(0, 10));
    first.unwrap();
    for step in 0..steps + 5 * 60 {
        let mut heard = |which: usize, sent: &[f64], bytes: &[u8], at: f64| {
            m.lossy.push(at - sent[number(bytes) as usize]);
            m.gaps.extend(last[which].replace(at).map(|before: f64| at - before));
        };
        let at = now();
        for (_, event) in server.poll() {
            if let Event::Message { channel: Lossy, bytes } = event {
                heard(0, &moves, &bytes, at);
            }
        }
        for event in client.poll() {
            match event {
                Event::Message { channel: Lossy, bytes } => heard(1, &bodies, &bytes, at),
                Event::Message { bytes, .. } => m.reliable.push(at - news[number(&bytes) as usize]),
                other => panic!("{other:?}"),
            }
        }
        if step < steps {
            client.send(Lossy, message(moves.len() as u32, 60)).unwrap();
            moves.push(at);
            if step % 3 == 0 {
                server.send(id, Lossy, message(bodies.len() as u32, 300)).unwrap();
                server.send(id, Reliable, message(news.len() as u32, 100)).unwrap();
                bodies.push(at);
                news.push(at);
            }
        }
    }
    m.sent += moves.len() + bodies.len();
    let start = now();
    (0..7).for_each(|n| server.send(id, Reliable, message(n, 30_000)).unwrap());
    let mut left = 7;
    while left > 0 {
        now();
        assert!(end_of(&server.poll().into_iter().map(|e| e.1).collect::<Vec<_>>()).is_none());
        left -= client.poll().len();
    }
    m.large.push(now() - start);
}

fn on_the_clock(profile: Profile, seeds: std::ops::Range<u64>, steps: usize) -> Measured {
    let mut m = Measured::default();
    for seed in seeds {
        let mut both = Both::new(profile, seed, Limits::server());
        let mut ms = 0.0;
        let mut client = both.open(Limits::client());
        let (mut id, mut up, mut took) = (None, false, 0);
        while took < 30 * SECOND && !(up && id.is_some()) {
            id = id.or(both.server.poll().pop().map(|e| e.0));
            up |= client.poll().contains(&Event::Connected);
            pass(STEP);
            took += 1;
        }
        // Once in some hundred times an awful line loses all of it. Say so and go on.
        let (Some(id), true) = (id, up) else {
            println!("{}, seed {seed}: never joined", profile.name);
            continue;
        };
        m.joined.push((took - 1) as f64 * STEP as f64 / 1000.0);
        let mut now = || {
            pass(STEP);
            ms += STEP as f64 / 1000.0;
            ms
        };
        chat(&mut both.server, &mut client, id, steps, &mut now, &mut m);
        let (packets, lost) = both.relay.counts();
        m.packets = (m.packets.0 + packets, m.packets.1 + lost);
    }
    m
}

fn in_real_time(profile: Profile, seeds: std::ops::Range<u64>, steps: usize) -> Measured {
    let one = move |seed| {
        let mut m = Measured::default();
        let (mut server, identity) = serve(Limits::server());
        let relay = Relay::start(server.address(), profile, seed);
        let start = Instant::now();
        let mut next = start;
        let mut now = move || {
            next += Duration::from_micros(STEP);
            std::thread::sleep(next.saturating_duration_since(Instant::now()));
            start.elapsed().as_secs_f64() * 1000.0
        };
        let mut client = Connection::open(relay.address, identity.fingerprint(), Limits::client()).unwrap();
        let (mut id, mut up) = (None, false);
        while id.is_none() || !up {
            now();
            id = id.or(server.poll().pop().map(|e| e.0));
            up |= client.poll().contains(&Event::Connected);
        }
        m.joined.push(now());
        chat(&mut server, &mut client, id.unwrap(), steps, &mut now, &mut m);
        m.packets = relay.counts();
        m
    };
    std::thread::scope(|s| {
        let all: Vec<_> = seeds.map(|seed| s.spawn(move || one(seed))).collect();
        all.into_iter().fold(Measured::default(), |mut a, b| {
            let b = b.join().unwrap();
            a.joined.extend(b.joined);
            a.lossy.extend(b.lossy);
            a.reliable.extend(b.reliable);
            a.gaps.extend(b.gaps);
            a.large.extend(b.large);
            a.sent += b.sent;
            a.packets = (a.packets.0 + b.packets.0, a.packets.1 + b.packets.1);
            a
        })
    })
}

/// Compares both on the traffic of a game. Takes minutes, on a machine that does nothing else:
///
///     cargo test --release -p ff-net --lib as_bad -- --ignored --nocapture
#[test]
#[ignore = "takes minutes"]
fn as_bad_as_the_real_one() {
    println!("| line | joined, ms | lossy: age, 99 % | longest gap, 99 % | reliable: age, 99 % | 210 kB | lossy that never came | packets lost |");
    println!("|---|---|---|---|---|---|---|---|");
    for profile in [GOOD, HOME, MOBILE, AWFUL] {
        println!("{}", in_real_time(profile, 1..13, 3600).row(&format!("{}, real", profile.name)));
        println!("{}", on_the_clock(profile, 1..13, 3600).row(&format!("{}, clockwork", profile.name)));
        println!("{}", on_the_clock(profile, 1..201, 3600).row(&format!("{}, clockwork, 200 seeds", profile.name)));
    }
}
