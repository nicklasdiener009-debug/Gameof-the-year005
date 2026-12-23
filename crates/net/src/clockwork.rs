//! Lines that run on the game's clock, for tests only.
//!
//! The real relay (`relay`) runs in real time, so on a busy machine the game and the line
//! drift apart, and no two runs are the same. Here nothing moves until the test calls
//! `pass`, and the same seed always gives the same run. Everything stays in this thread.
//!
//! A `Connection` opened to the address of a `Relay` from here reaches the `Listener` it
//! stands before, and neither side notices a difference. The queues, limits and reasons are
//! those of `link`, and the fate of each packet is decided by the same dice as in the real
//! relay. What lies between is a small copy of what QUIC does: a handshake, packets of at
//! most 1,200 bytes, receipts, resending after the same delays, one stream that waits for
//! its gaps, a window, signs of life. It is not encrypted. How fast to send is not measured
//! but known. `tests` compares it with the real one.

use crate::client::{FIRST_WAIT, LONGEST_WAIT};
use crate::limits::Allowance;
use crate::link::{self, code, in_the_end, told, Handle, Lines, Queued, OVERHEAD};
use crate::listener::{Door, Knock, News, Seat};
use crate::relay::{Line, Profile, Switches};
use crate::{Channel, Event, Fault, Fingerprint, Limits, Reason, LARGEST_LOSSY};
use ff_base::Rng;
use std::cell::{Cell, RefCell};
use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::net::{IpAddr, Ipv4Addr, SocketAddr};
use std::rc::Rc;
use std::sync::atomic::Ordering::Relaxed;
use std::sync::{mpsc, Arc};
use std::time::{Duration, Instant};
use tokio::sync::{mpsc::error::TryRecvError, oneshot, OwnedSemaphorePermit, Semaphore};

/// Bytes of the largest packet, and what is in it besides messages: numbers and the seal.
const PACKET: usize = 1200;
const HEAD: usize = 27;
/// For each piece of the stream and each lossy message.
const PIECE_HEAD: usize = 8;
const LOSSY_HEAD: usize = 3;
const RECEIPT: usize = 8;
/// A receipt waits this long for something to travel with, or for the next packet.
const RECEIPT_WAITS: Duration = Duration::from_millis(25);
/// The time to an answer before one was measured, and the finest step of the timers.
const FIRST_GUESS: Duration = crate::limits::FIRST_GUESS;
const FINEST: Duration = Duration::from_millis(1);
/// Bytes that wait for a receipt at most, and lossy ones that wait to be sent.
const SEND_WINDOW: u64 = 2 << 20;
const LOSSY_ROOM: usize = 32 << 10;
/// Until the first loss, or so many bytes, this side sends too fast: it doesn't know the
/// line yet. Then it sends at this part of the line's speed.
const UNKNOWN: u64 = 240_000;
const PACE: f64 = 0.9;
/// So much may leave at once.
const AT_ONCE: f64 = 12_000.0;
/// Numbers of packets that are remembered, so that repeated ones are not taken twice.
const REMEMBERED: usize = 2048;

thread_local! {
    static NET: RefCell<Net> = RefCell::new(Net::new());
}

struct Net {
    now: Instant,
    doors: BTreeMap<SocketAddr, (u64, Door, Fingerprint)>,
    roads: BTreeMap<SocketAddr, Rc<Road>>,
    pairs: BTreeMap<u64, Pair>,
    /// Packets on their way, by the time when they arrive.
    air: BTreeMap<(Instant, u64), Flying>,
    /// Gives numbers to doors, roads, pairs and packets.
    next: u64,
}

struct Flying {
    pair: u64,
    to_server: bool,
    packet: Packet,
}

/// One bad line between a player and the server.
struct Road {
    server: SocketAddr,
    profile: Profile,
    switches: Arc<Switches>,
    lines: RefCell<[Line; 2]>,
    rng: RefCell<Rng>,
    gone: Cell<bool>,
}

/// Like `relay::Relay`, but time only passes in `pass`. Use one for each player.
pub struct Relay {
    pub address: SocketAddr,
    /// `new_address` and `noise` do nothing here.
    pub switches: Arc<Switches>,
    road: Rc<Road>,
}

impl Relay {
    pub fn start(server: SocketAddr, profile: Profile, seed: u64) -> Self {
        NET.with_borrow_mut(|net| {
            let number = net.number();
            // Addresses that nobody in the world has.
            let host = Ipv4Addr::new(192, 0, 2, 1 + (number >> 16) as u8);
            let address = SocketAddr::from((host, number as u16));
            let switches = Arc::new(Switches::default());
            let line = |direction| Line::new(profile, seed, direction, net.now);
            let road = Rc::new(Road {
                server,
                profile,
                switches: switches.clone(),
                lines: RefCell::new([line("up"), line("down")]),
                rng: RefCell::new(Rng::new(seed, "again")),
                gone: Cell::new(false),
            });
            net.roads.insert(address, road.clone());
            Self { address, switches, road }
        })
    }

    /// Packets handed in, and lost, both directions together.
    pub fn counts(&self) -> (u64, u64) {
        let lines = self.road.lines.borrow();
        (lines[0].packets + lines[1].packets, lines[0].lost + lines[1].lost)
    }
}

impl Drop for Relay {
    fn drop(&mut self) {
        self.road.gone.set(true);
        let _ = NET.try_with(|net| net.borrow_mut().roads.remove(&self.address));
    }
}

/// Lets time pass on all lines of this thread. What was sent before leaves now.
pub fn pass(microseconds: u64) {
    NET.with_borrow_mut(|net| net.pass(Duration::from_micros(microseconds)));
}

/// Takes a door off the wall when its `Listener` is gone.
pub(crate) struct Sign(SocketAddr, u64);

impl Drop for Sign {
    fn drop(&mut self) {
        let _ = NET.try_with(|net| {
            let mut net = net.borrow_mut();
            if net.doors.get(&self.0).is_some_and(|d| d.0 == self.1) {
                net.doors.remove(&self.0);
            }
        });
    }
}

pub(crate) fn hang_out(address: SocketAddr, door: Door, fingerprint: Fingerprint) -> Sign {
    NET.with_borrow_mut(|net| {
        let number = net.number();
        net.doors.insert(address, (number, door, fingerprint));
        Sign(address, number)
    })
}

/// A new connection, if this address is that of a `Relay` from here.
pub(crate) fn dial(to: SocketAddr, expected: Fingerprint, limits: &Limits) -> Option<(Handle, mpsc::Receiver<Queued>)> {
    NET.with_borrow_mut(|net| {
        let road = net.roads.get(&to)?.clone();
        let (handle, ends) = link::handle(limits);
        let (send, events) = mpsc::channel();
        let (cut, lines) = ends.split();
        let tell = Box::new(move |queued| drop(send.send(queued)));
        let client = Side::new(Arc::new(limits.clone()), tell, cut, lines, road.profile, net.now);
        let call = Call {
            expected,
            since_all: net.now,
            attempt: 0,
            since: net.now,
            at: net.now,
            tries: 0,
            pausing: true,
            wait: FIRST_WAIT,
            parts: [false; 2],
        };
        let number = net.number();
        net.pairs.insert(number, Pair { road, client, call: Some(call), host: Host::Nobody });
        Some((handle, events))
    })
}

impl Net {
    fn new() -> Self {
        Self {
            now: Instant::now(),
            doors: BTreeMap::new(),
            roads: BTreeMap::new(),
            pairs: BTreeMap::new(),
            air: BTreeMap::new(),
            next: 1,
        }
    }

    fn number(&mut self) -> u64 {
        self.next += 1;
        self.next
    }

    fn pass(&mut self, time: Duration) {
        let end = self.now + time;
        let all: Vec<u64> = self.pairs.keys().copied().collect();
        all.into_iter().for_each(|n| self.work(n));
        loop {
            let packet = self.air.first_key_value().map(|((at, _), _)| *at);
            let timer = self.pairs.iter().filter_map(|(n, p)| Some((p.next()?, *n))).min();
            let packet_first = packet.is_some_and(|at| timer.is_none_or(|(timer, _)| at <= timer));
            let Some(at) = (if packet_first { packet } else { timer.map(|t| t.0) }).filter(|at| *at <= end) else {
                break;
            };
            self.now = self.now.max(at);
            if packet_first {
                let Some((_, flying)) = self.air.pop_first() else { break };
                self.arrive(flying);
            } else if let Some((_, number)) = timer {
                self.work(number);
            }
        }
        self.now = end;
        self.pairs.retain(|_, p| !p.done(end));
    }

    fn work(&mut self, number: u64) {
        let Some(pair) = self.pairs.get_mut(&number) else { return };
        let (mut up, mut down) = (vec![], vec![]);
        pair.work(self.now, &mut up, &mut down);
        self.send(number, up, down);
    }

    fn arrive(&mut self, Flying { pair: number, to_server, packet }: Flying) {
        let Some(pair) = self.pairs.get_mut(&number) else { return };
        let (mut up, mut down) = (vec![], vec![]);
        if to_server {
            let door = self.doors.get(&pair.road.server).map(|(_, door, fingerprint)| (door, *fingerprint));
            pair.at_server(packet, door, self.now, &mut down);
        } else {
            pair.at_client(packet, self.now, &mut up);
        }
        pair.work(self.now, &mut up, &mut down);
        self.send(number, up, down);
    }

    fn send(&mut self, number: u64, up: Vec<Packet>, down: Vec<Packet>) {
        let Some(road) = self.pairs.get(&number).map(|p| p.road.clone()) else { return };
        let all = up.into_iter().map(|p| (true, p)).chain(down.into_iter().map(|p| (false, p)));
        for (to_server, packet) in all {
            let cut = &road.switches;
            if road.gone.get() || cut.cut.load(Relaxed) || !to_server && cut.cut_down.load(Relaxed) {
                continue;
            }
            for at in road.lines.borrow_mut()[usize::from(!to_server)].send(self.now, packet.size()) {
                let key = (at, self.number());
                self.air.insert(key, Flying { pair: number, to_server, packet: packet.clone() });
            }
        }
    }
}

#[derive(Clone)]
enum Packet {
    /// The client begins. `may`: so many bytes of the stream may come.
    Hello {
        attempt: u32,
        may: u64,
    },
    /// The server's answer takes two packets.
    Welcome {
        attempt: u32,
        part: usize,
        may: u64,
        fingerprint: Fingerprint,
    },
    Refused {
        attempt: u32,
    },
    Data(Data),
    Close {
        code: u8,
    },
}

#[derive(Clone)]
struct Data {
    number: u64,
    /// All before this one have a receipt or were given up.
    oldest: u64,
    receipt: Option<Receipt>,
    may: u64,
    pieces: Vec<Piece>,
    lossy: Vec<Vec<u8>>,
    /// Wants a receipt.
    asks: bool,
}

#[derive(Clone)]
struct Receipt {
    all: Rc<Vec<u64>>,
    /// How long the newest one has waited for this.
    delay: Duration,
}

/// Of the stream.
#[derive(Clone)]
struct Piece {
    at: u64,
    bytes: Vec<u8>,
    last: bool,
}

impl Packet {
    fn size(&self) -> usize {
        match self {
            Packet::Hello { .. } | Packet::Welcome { part: 0, .. } => PACKET,
            Packet::Welcome { .. } => 400,
            Packet::Refused { .. } | Packet::Close { .. } => 60,
            Packet::Data(d) => {
                let pieces: usize = d.pieces.iter().map(|p| PIECE_HEAD + p.bytes.len()).sum();
                let lossy: usize = d.lossy.iter().map(|l| LOSSY_HEAD + l.len()).sum();
                HEAD + pieces + lossy + if d.receipt.is_some() { RECEIPT } else { 0 }
            }
        }
    }
}

/// One player's connection: both ends of it.
struct Pair {
    road: Rc<Road>,
    client: Side,
    /// Until the client is connected.
    call: Option<Call>,
    host: Host,
}

/// A client that isn't through yet.
struct Call {
    expected: Fingerprint,
    since_all: Instant,
    attempt: u32,
    /// Of this attempt.
    since: Instant,
    /// When to say hello again.
    at: Instant,
    tries: u32,
    /// The server had no room.
    pausing: bool,
    wait: Duration,
    parts: [bool; 2],
}

/// The server's end.
enum Host {
    Nobody,
    /// The client has not shown yet that it hears us.
    Greeting(Box<Greeting>),
    Stands {
        attempt: u32,
        side: Box<Side>,
        seat: Option<Seat>,
    },
}

struct Greeting {
    attempt: u32,
    since: Instant,
    at: Instant,
    tries: u32,
    may: u64,
    seat: Seat,
    room: OwnedSemaphorePermit,
    door: Door,
    fingerprint: Fingerprint,
}

impl Greeting {
    fn say(&self, down: &mut Vec<Packet>) {
        let may = window(&self.door.limits);
        let new = |part| Packet::Welcome { attempt: self.attempt, part, may, fingerprint: self.fingerprint };
        down.extend([0, 1].map(new));
    }
}

/// How long to wait for the first answer before asking again.
fn patience(tries: u32) -> Duration {
    FIRST_GUESS * 3 * (1 << tries.min(10))
}

impl Pair {
    fn done(&self, now: Instant) -> bool {
        let over = |s: &Side| s.over.as_ref().is_some_and(|o| o.until <= now);
        over(&self.client)
            && match &self.host {
                Host::Nobody => true,
                Host::Greeting(_) => false,
                Host::Stands { side, .. } => over(side),
            }
    }

    /// When something is due without news.
    fn next(&self) -> Option<Instant> {
        let client = match &self.call {
            Some(call) if self.client.over.is_none() => {
                let silent =
                    (!call.pausing).then(|| call.since + self.client.limits.silence.min(self.client.limits.answer));
                [Some(call.at), silent, self.client.leaving].into_iter().flatten().min()
            }
            _ => self.client.next(),
        };
        let host = match &self.host {
            Host::Nobody => None,
            Host::Greeting(g) => Some(g.at.min(g.since + g.door.limits.first_message)),
            Host::Stands { side, .. } => side.next(),
        };
        [client, host].into_iter().flatten().min()
    }

    fn work(&mut self, now: Instant, up: &mut Vec<Packet>, down: &mut Vec<Packet>) {
        if let Some(call) = self.call.as_mut().filter(|_| self.client.over.is_none()) {
            if let Some(reason) = self.client.asked_to_end(now) {
                self.client.end(reason, now, up);
            } else if !call.pausing && now >= call.since + self.client.limits.silence.min(self.client.limits.answer) {
                self.client.end(Reason::Silent, now, up);
            } else if now >= call.at {
                if call.pausing {
                    (call.pausing, call.since, call.tries, call.parts) = (false, now, 0, [false; 2]);
                    call.attempt += 1;
                }
                // Asking again, QUIC sends two packets, so that one lost one costs less.
                let hello = Packet::Hello { attempt: call.attempt, may: window(&self.client.limits) };
                up.extend(std::iter::repeat_n(hello, 1 + usize::from(call.tries > 0)));
                call.at = now + patience(call.tries);
                call.tries += 1;
            }
        } else {
            self.client.work(now, up);
        }
        match &mut self.host {
            Host::Nobody => {}
            Host::Greeting(g) if now >= g.since + g.door.limits.first_message => self.host = Host::Nobody,
            Host::Greeting(g) if now >= g.at => {
                g.say(down);
                g.at = now + patience(g.tries);
                g.tries += 1;
            }
            Host::Greeting(_) => {}
            Host::Stands { side, seat, .. } => {
                side.work(now, down);
                if side.over.is_some() {
                    *seat = None;
                }
            }
        }
    }

    fn at_client(&mut self, packet: Packet, now: Instant, up: &mut Vec<Packet>) {
        let Some(call) = self.call.as_mut().filter(|_| self.client.over.is_none()) else {
            return self.client.hear(packet, now, up);
        };
        match packet {
            Packet::Welcome { attempt, part, may, fingerprint } if attempt == call.attempt && !call.pausing => {
                if fingerprint != call.expected {
                    return self.client.end(Reason::WrongServer, now, up);
                }
                call.parts[part] = true;
                if call.parts == [true; 2] {
                    let took = (call.tries == 1).then(|| now - call.since);
                    self.call = None;
                    self.client.stand(may, took, now);
                }
            }
            Packet::Refused { attempt } if attempt == call.attempt && !call.pausing => {
                let part = self.road.rng.borrow_mut().below(1000) as f64 / 1000.0;
                let pause = call.wait / 2 + call.wait.mul_f64(part);
                if now - call.since_all + pause > self.client.limits.try_again {
                    return self.client.end(Reason::Refused, now, up);
                }
                (call.pausing, call.at) = (true, now + pause);
                call.wait = (call.wait * 2).min(LONGEST_WAIT);
            }
            _ => {}
        }
    }

    fn at_server(&mut self, packet: Packet, door: Option<(&Door, Fingerprint)>, now: Instant, down: &mut Vec<Packet>) {
        if let Packet::Hello { attempt, may } = packet {
            let known = match &self.host {
                Host::Nobody => 0,
                Host::Greeting(g) => g.attempt,
                Host::Stands { attempt, .. } => *attempt,
            };
            // Who asks again while being greeted is answered again.
            if let Host::Greeting(g) = &self.host {
                if g.attempt == attempt {
                    return g.say(down);
                }
            }
            let Some((door, fingerprint)) = door.filter(|_| attempt > known) else { return };
            // Here nobody forges an address.
            match door.place(IpAddr::V4(Ipv4Addr::LOCALHOST), true) {
                Knock::Enter(seat, room) => {
                    let door = door.clone();
                    let (since, at) = (now, now);
                    let new = Greeting { attempt, since, at, tries: 0, may, seat, room, door, fingerprint };
                    self.host = Host::Greeting(Box::new(new));
                }
                _ => down.push(Packet::Refused { attempt }),
            }
            return;
        }
        if matches!(self.host, Host::Greeting(_)) {
            let Host::Greeting(g) = std::mem::replace(&mut self.host, Host::Nobody) else { return };
            if !matches!(packet, Packet::Data(_)) {
                return;
            }
            let id = g.door.next_id();
            let (handle, ends) = link::handle(&g.door.limits);
            let events = g.door.events.clone();
            let _ = events.send(News::New(id, g.seat.0, handle, g.room));
            let tell = Box::new(move |queued| drop(events.send(News::Other(id, queued))));
            let (cut, lines) = ends.split();
            let mut side = Side::new(g.door.limits.clone(), tell, cut, lines, self.road.profile, now);
            side.stand(g.may, (g.tries == 1).then(|| now - g.since), now);
            side.first = Some(now + g.door.limits.first_message);
            self.host = Host::Stands { attempt: g.attempt, side: Box::new(side), seat: Some(g.seat) };
        }
        if let Host::Stands { side, seat, .. } = &mut self.host {
            side.hear(packet, now, down);
            if side.over.is_some() {
                *seat = None;
            }
        }
    }
}

/// What may be under way to this side.
fn window(limits: &Limits) -> u64 {
    limits.queue_in.clamp(64 << 10, 2 << 20) as u64
}

struct Sent {
    at: Instant,
    pieces: Vec<Piece>,
    told: bool,
}

struct Over {
    /// Said again to whoever goes on talking.
    code: Option<u8>,
    until: Instant,
}

/// One end of a connection, with what both `link::run` and QUIC do for it.
struct Side {
    limits: Arc<Limits>,
    tell: Box<dyn Fn(Queued)>,
    cut: oneshot::Receiver<Fault>,
    lines: Option<Lines>,
    /// The simulation has dropped its end. Until then the rest may still go out.
    leaving: Option<Instant>,
    /// The first reliable message has to be here by then.
    first: Option<Instant>,
    over: Option<Over>,
    /// The other side has ended it.
    closed: Option<u8>,

    room: Arc<Semaphore>,
    size: usize,
    allowance: Allowance,

    // What goes out.
    next_number: u64,
    /// Without a receipt yet.
    flying: BTreeMap<u64, Sent>,
    receipt_for: Option<u64>,
    last_asked: Instant,
    lost_at: Option<Instant>,
    probes: u32,
    timeouts: u32,
    /// Smoothed time to an answer, how much it varies, the shortest and the last one.
    answers: Option<[Duration; 4]>,
    lossy: VecDeque<Vec<u8>>,
    writing: Option<(Vec<u8>, usize)>,
    moved: Instant,
    written: u64,
    received: u64,
    unsent: VecDeque<u8>,
    sent: u64,
    again: VecDeque<Piece>,
    finished: bool,
    finish_sent: bool,
    may: u64,
    ping: bool,
    /// Bytes a second, if the line has a limit.
    speed: Option<f64>,
    started: u64,
    tokens: f64,
    filled: Instant,
    blocked_until: Option<Instant>,

    // What comes in.
    seen: BTreeSet<u64>,
    oldest: u64,
    newest: Option<(u64, Instant)>,
    unanswered: u32,
    answer_at: Option<Instant>,
    answer_now: bool,
    pieces: BTreeMap<u64, Vec<u8>>,
    end_at: Option<u64>,
    ready: VecDeque<u8>,
    /// Taken out of the stream, and what the other side was told to be allowed.
    read: u64,
    told_may: u64,
    tell_may: bool,
    length: Option<usize>,
    body: Option<(Vec<u8>, usize, OwnedSemaphorePermit)>,
    heard: Instant,
    may_wait_again: bool,
    alive_at: Instant,
}

impl Side {
    fn new(
        limits: Arc<Limits>,
        tell: Box<dyn Fn(Queued)>,
        cut: oneshot::Receiver<Fault>,
        lines: Lines,
        profile: Profile,
        now: Instant,
    ) -> Self {
        let size = link::inbox_size(&limits);
        Self {
            tell,
            cut,
            lines: Some(lines),
            leaving: None,
            first: None,
            over: None,
            closed: None,
            room: Arc::new(Semaphore::new(size)),
            size,
            allowance: Allowance::new(&limits, now),
            next_number: 0,
            flying: BTreeMap::new(),
            receipt_for: None,
            last_asked: now,
            lost_at: None,
            probes: 0,
            timeouts: 0,
            answers: None,
            lossy: VecDeque::new(),
            writing: None,
            moved: now,
            written: 0,
            received: 0,
            unsent: VecDeque::new(),
            sent: 0,
            again: VecDeque::new(),
            finished: false,
            finish_sent: false,
            may: 0,
            ping: false,
            speed: (profile.kbit_s > 0.0).then_some(profile.kbit_s * 125.0),
            started: 0,
            tokens: AT_ONCE,
            filled: now,
            blocked_until: None,
            seen: BTreeSet::new(),
            oldest: 0,
            newest: None,
            unanswered: 0,
            answer_at: None,
            answer_now: false,
            pieces: BTreeMap::new(),
            end_at: None,
            ready: VecDeque::new(),
            read: 0,
            told_may: window(&limits),
            tell_may: false,
            length: None,
            body: None,
            heard: now,
            may_wait_again: true,
            alive_at: now + limits.silence / 20,
            limits,
        }
    }

    /// The handshake is done.
    fn stand(&mut self, may: u64, took: Option<Duration>, now: Instant) {
        self.may = may;
        if let Some(took) = took {
            self.measure(took, Duration::ZERO);
        }
        self.allowance = Allowance::new(&self.limits, now);
        (self.heard, self.moved, self.filled, self.alive_at) = (now, now, now, now + self.limits.silence / 20);
        // So that the other side knows it at once.
        self.ping = true;
        (self.tell)((Event::Connected, None));
    }

    /// The simulation wants the connection to end.
    fn asked_to_end(&mut self, now: Instant) -> Option<Reason> {
        if self.leaving.is_none() {
            match self.cut.try_recv() {
                Ok(fault) => return Some(Reason::TheirFault(fault)),
                Err(oneshot::error::TryRecvError::Closed) => self.leaving = Some(now + self.limits.goodbye),
                Err(oneshot::error::TryRecvError::Empty) => {}
            }
        }
        self.leaving.filter(|at| now >= *at).map(|_| Reason::ByUs)
    }

    fn end(&mut self, reason: Reason, now: Instant, out: &mut Vec<Packet>) {
        // Whoever hears nothing has nobody to say it to, and a goodbye is not answered.
        // Who only got no first message is still there, and is told.
        let unheard = reason == Reason::Silent && now >= self.silent_at();
        let code = (!unheard && self.closed.is_none()).then(|| code(reason));
        out.extend(code.map(|code| Packet::Close { code }));
        self.over = Some(Over { code, until: now + self.timeout() * 3 });
        self.lines = None;
        (self.tell)((Event::Disconnected { reason: in_the_end(reason, self.leaving.is_some()) }, None));
    }

    fn work(&mut self, now: Instant, out: &mut Vec<Packet>) {
        if self.over.is_some() {
            return;
        }
        match self.due(now) {
            Some(reason) => self.end(reason, now, out),
            None => self.flush(now, out),
        }
    }

    /// Everything that doesn't wait for a packet, up to sending.
    fn due(&mut self, now: Instant) -> Option<Reason> {
        if let Some(reason) = self.asked_to_end(now) {
            return Some(reason);
        }
        if let Some(reason) = self.read_messages(now) {
            return Some(reason);
        }
        // What came before the end is read first, as soon as there is room for it.
        if let Some(code) = self.closed {
            return (self.length.is_none()).then(|| told(code.into()));
        }
        if now >= self.silent_at() || self.first.is_some_and(|at| now >= at) {
            return Some(Reason::Silent);
        }
        if let Some(reason) = self.write_messages(now) {
            return Some(reason);
        }
        if self.lost_at.is_some_and(|at| now >= at) {
            self.look_for_lost(now);
        }
        if self.probe_at().is_some_and(|at| now >= at) {
            (self.probes, self.timeouts) = (self.probes + 2, self.timeouts + 1);
        }
        if self.answer_at.is_some_and(|at| now >= at) {
            self.answer_now = true;
        }
        if now >= self.alive_at {
            (self.ping, self.alive_at) = (true, now + self.limits.silence / 20);
        }
        None
    }

    fn next(&self) -> Option<Instant> {
        if self.over.is_some() {
            return None;
        }
        if self.closed.is_some() {
            return self.leaving;
        }
        let stuck = self.writing.as_ref().map(|_| self.moved + self.limits.stuck);
        let all = [
            self.leaving,
            self.first,
            Some(self.silent_at()),
            stuck,
            self.lost_at,
            self.probe_at(),
            self.answer_at,
            Some(self.alive_at),
            self.blocked_until,
        ];
        all.into_iter().flatten().min()
    }

    fn silent_at(&self) -> Instant {
        self.heard + self.limits.silence.max(self.timeout() * 3)
    }

    /// Without a receipt for so long, something must have got lost.
    fn timeout(&self) -> Duration {
        let [smooth, varies, ..] = self.answers.unwrap_or([FIRST_GUESS, FIRST_GUESS / 2, FIRST_GUESS, FIRST_GUESS]);
        smooth + (varies * 4).max(FINEST) + RECEIPT_WAITS
    }

    fn probe_at(&self) -> Option<Instant> {
        let waits = !self.flying.is_empty() && self.lost_at.is_none();
        waits.then(|| self.last_asked + self.timeout() * (1 << self.timeouts.min(16)))
    }

    fn measure(&mut self, last: Duration, delay: Duration) {
        self.answers = Some(match self.answers {
            None => [last, last / 2, last, last],
            Some([smooth, varies, least, _]) => {
                let least = least.min(last);
                let honest = if least + delay <= last { last - delay } else { last };
                let off = smooth.max(honest) - smooth.min(honest);
                [(smooth * 7 + honest) / 8, (varies * 3 + off) / 4, least, last]
            }
        });
    }

    /// Messages of the simulation go into the stream, as far as there is room.
    fn write_messages(&mut self, now: Instant) -> Option<Reason> {
        let lines = self.lines.as_mut()?;
        while let Ok(bytes) = lines.lossy.try_recv() {
            self.lossy.push_back(bytes);
            while self.lossy.iter().map(Vec::len).sum::<usize>() > LOSSY_ROOM {
                self.lossy.pop_front();
            }
        }
        while !self.finished {
            if self.writing.is_none() {
                match lines.reliable.try_recv() {
                    Ok(bytes) => {
                        let mut all = (bytes.len() as u32).to_le_bytes().to_vec();
                        all.extend(bytes);
                        (self.writing, self.moved) = (Some((all, 0)), now);
                    }
                    Err(TryRecvError::Empty) => break,
                    // The end of the stream is the goodbye.
                    Err(TryRecvError::Disconnected) => self.finished = true,
                }
                continue;
            }
            let Some((bytes, done)) = &mut self.writing else { break };
            let room = (SEND_WINDOW.saturating_sub(self.written - self.received)).min(self.may - self.written);
            let part = (bytes.len() - *done).min(room as usize);
            if part == 0 {
                break;
            }
            self.unsent.extend(&bytes[*done..*done + part]);
            (self.written, self.moved, *done) = (self.written + part as u64, now, *done + part);
            if *done == bytes.len() {
                lines.waiting.fetch_sub(bytes.len() - 4 + OVERHEAD, Relaxed);
                self.writing = None;
            }
        }
        let stuck = self.writing.is_some() && now >= self.moved + self.limits.stuck;
        stuck.then_some(Reason::TheirFault(Fault::NotReading))
    }

    /// Sends what may leave now.
    fn flush(&mut self, now: Instant, out: &mut Vec<Packet>) {
        self.blocked_until = None;
        loop {
            let finish = self.finished && !self.finish_sent;
            let data = !self.lossy.is_empty() || !self.again.is_empty() || !self.unsent.is_empty() || finish;
            let more = data || self.ping || self.tell_may;
            if self.probes == 0 {
                if !more {
                    break;
                }
                if let Some(at) = self.too_fast(now) {
                    self.blocked_until = Some(at);
                    break;
                }
            } else {
                if !data {
                    // What has waited the longest goes out once more, or at least a sign.
                    let oldest = self.flying.values_mut().find(|s| !s.pieces.is_empty());
                    self.again.extend(oldest.map(|s| std::mem::take(&mut s.pieces)).unwrap_or_default());
                }
                self.probes -= 1;
            }
            let packet = self.pack(now, true);
            self.tokens -= packet.size() as f64;
            self.started += packet.size() as u64;
            out.push(packet);
        }
        if self.answer_now {
            out.push(self.pack(now, false));
        }
    }

    fn too_fast(&mut self, now: Instant) -> Option<Instant> {
        let known = self.speed? * PACE;
        let smooth = self.answers.map_or(FIRST_GUESS, |a| a[0]).max(FINEST);
        let speed = if self.started < UNKNOWN { UNKNOWN as f64 * 1.25 / smooth.as_secs_f64() } else { known };
        self.tokens = (self.tokens + (now - self.filled).as_secs_f64() * speed).min(AT_ONCE);
        self.filled = now;
        let missing = PACKET as f64 - self.tokens;
        (missing > 0.0).then(|| now + Duration::from_secs_f64(missing / speed) + Duration::from_micros(1))
    }

    /// The next packet, with as much as fits. Without `asks` only a receipt.
    fn pack(&mut self, now: Instant, asks: bool) -> Packet {
        let number = self.next_number;
        self.next_number += 1;
        let mut room = PACKET - HEAD - RECEIPT;
        let (mut pieces, mut lossy) = (Vec::new(), Vec::new());
        while let Some(bytes) = self.lossy.pop_front_if(|l| asks && l.len() + LOSSY_HEAD <= room) {
            room -= bytes.len() + LOSSY_HEAD;
            lossy.push(bytes);
        }
        while asks && room > PIECE_HEAD {
            let fits = room - PIECE_HEAD;
            let mut piece = if let Some(piece) = self.again.pop_front() {
                piece
            } else if !self.unsent.is_empty() || self.finished && !self.finish_sent {
                let bytes: Vec<u8> = self.unsent.drain(..fits.min(self.unsent.len())).collect();
                let at = self.sent;
                self.sent += bytes.len() as u64;
                self.finish_sent = self.finished && self.unsent.is_empty();
                Piece { at, bytes, last: self.finish_sent }
            } else {
                break;
            };
            if piece.bytes.len() > fits {
                let rest = piece.bytes.split_off(fits);
                self.again.push_front(Piece { at: piece.at + fits as u64, bytes: rest, last: piece.last });
                piece.last = false;
            }
            room -= piece.bytes.len() + PIECE_HEAD;
            pieces.push(piece);
        }
        if asks {
            let told = std::mem::take(&mut self.tell_may);
            self.flying.insert(number, Sent { at: now, pieces: pieces.clone(), told });
            self.last_asked = now;
            self.ping = false;
            if std::mem::take(&mut self.may_wait_again) {
                self.heard = now;
            }
        }
        // Every packet carries a receipt for all that came.
        let receipt = self.newest.map(|(_, at)| Receipt {
            all: Rc::new(self.seen.range(self.oldest..).copied().collect()),
            delay: now - at,
        });
        (self.unanswered, self.answer_at, self.answer_now) = (0, None, false);
        self.told_may = self.read + window(&self.limits);
        let oldest = self.flying.first_key_value().map_or(number, |(n, _)| *n);
        Packet::Data(Data { number, oldest, receipt, may: self.told_may, pieces, lossy, asks })
    }

    fn hear(&mut self, packet: Packet, now: Instant, out: &mut Vec<Packet>) {
        if let Some(over) = &self.over {
            if let (Packet::Data(_), Some(code)) = (packet, over.code.filter(|_| now < over.until)) {
                out.push(Packet::Close { code });
            }
            return;
        }
        match packet {
            Packet::Data(data) if self.closed.is_none() => {
                if let Some(reason) = self.take_in(data, now) {
                    self.end(reason, now, out);
                }
            }
            Packet::Close { code } => self.closed = self.closed.or(Some(code)),
            // The server hasn't heard anything yet and says its part again.
            Packet::Welcome { .. } => self.ping = true,
            _ => {}
        }
    }

    fn take_in(&mut self, data: Data, now: Instant) -> Option<Reason> {
        let too_old = self.seen.len() == REMEMBERED && self.seen.first().is_some_and(|n| data.number < *n);
        if too_old || !self.seen.insert(data.number) {
            return None;
        }
        if self.seen.len() > REMEMBERED {
            self.seen.pop_first();
        }
        (self.heard, self.may_wait_again, self.alive_at) = (now, true, now + self.limits.silence / 20);
        self.oldest = self.oldest.max(data.oldest);
        self.may = self.may.max(data.may);
        let before = self.newest.map(|n| n.0);
        if before.is_none_or(|n| n < data.number) {
            self.newest = Some((data.number, now));
        }
        if data.asks {
            self.unanswered += 1;
            // Out of order: say so at once.
            let gap = before.is_some_and(|n| data.number != n + 1);
            self.answer_now |= gap || self.unanswered > 1;
            self.answer_at = self.answer_at.or(Some(now + RECEIPT_WAITS));
        }
        if let Some(receipt) = data.receipt {
            self.confirmed(&receipt, now);
        }
        for bytes in data.lossy {
            if bytes.len() > LARGEST_LOSSY {
                return Some(Reason::TheirFault(Fault::BrokeRules));
            }
            if !self.allowance.take(bytes.len() + OVERHEAD, now) {
                return Some(Reason::TheirFault(Fault::TooFast));
            }
            if let Ok(room) = self.room.clone().try_acquire_many_owned(self.permits(bytes.len())) {
                (self.tell)((Event::Message { channel: Channel::Lossy, bytes }, Some(room)));
            }
        }
        for piece in data.pieces {
            if piece.last {
                self.end_at = Some(piece.at + piece.bytes.len() as u64);
            }
            let same = self.pieces.entry(piece.at).or_default();
            if same.len() < piece.bytes.len() {
                *same = piece.bytes;
            }
        }
        // Everything up to the first gap can be read.
        loop {
            let at = self.read + self.ready.len() as u64;
            let Some((from, bytes)) = self.pieces.pop_first() else { break };
            if from > at {
                self.pieces.insert(from, bytes);
                break;
            }
            self.ready.extend(bytes.iter().skip((at - from) as usize));
        }
        None
    }

    fn permits(&self, bytes: usize) -> u32 {
        (bytes + OVERHEAD).min(self.size) as u32
    }

    fn confirmed(&mut self, receipt: &Receipt, now: Instant) {
        let Some(newest) = receipt.all.last().copied() else { return };
        let mut any = false;
        for number in receipt.all.iter() {
            let Some(sent) = self.flying.remove(number) else { continue };
            any = true;
            self.received += sent.pieces.iter().map(|p| p.bytes.len() as u64).sum::<u64>();
            if *number == newest {
                self.measure(now - sent.at, receipt.delay);
            }
        }
        self.receipt_for = self.receipt_for.max(Some(newest));
        if any {
            self.timeouts = 0;
            self.look_for_lost(now);
        }
    }

    /// Whatever was sent long before something that has arrived is lost.
    fn look_for_lost(&mut self, now: Instant) {
        self.lost_at = None;
        let Some(newest) = self.receipt_for else { return };
        let answer = self.answers.map_or(FIRST_GUESS, |[smooth, _, _, last]| smooth.max(last));
        let late = (answer * 3 / 2).max(FINEST);
        let old: Vec<(u64, Instant)> = self.flying.range(..newest).map(|(n, s)| (*n, s.at + late)).collect();
        for (number, at) in old {
            if at > now {
                self.lost_at = Some(self.lost_at.map_or(at, |l| l.min(at)));
                continue;
            }
            let Some(lost) = self.flying.remove(&number) else { continue };
            // The first loss shows how fast the line is.
            self.started = UNKNOWN;
            self.again.extend(lost.pieces);
            self.tell_may |= lost.told;
        }
    }

    fn read_messages(&mut self, now: Instant) -> Option<Reason> {
        let broken = Some(Reason::TheirFault(Fault::BrokeRules));
        loop {
            let ended = self.end_at == Some(self.read + self.ready.len() as u64);
            if let Some((mut bytes, length, room)) = self.body.take() {
                let part = self.ready.len().min(length - bytes.len());
                bytes.extend(self.ready.drain(..part));
                self.read += part as u64;
                if bytes.len() < length {
                    self.body = Some((bytes, length, room));
                    if ended {
                        return broken;
                    }
                    break;
                }
                self.first = None;
                (self.tell)((Event::Message { channel: Channel::Reliable, bytes }, Some(room)));
                continue;
            }
            if self.length.is_none() {
                if self.ready.len() < 4 {
                    match (ended, self.ready.len()) {
                        (true, 0) => return Some(Reason::ByThem),
                        (true, _) => return broken,
                        _ => break,
                    }
                }
                let head: Vec<u8> = self.ready.drain(..4).collect();
                self.read += 4;
                let length = u32::from_le_bytes([head[0], head[1], head[2], head[3]]) as usize;
                if length > self.limits.largest_in {
                    return broken;
                }
                if !self.allowance.take(length + OVERHEAD, now) {
                    return Some(Reason::TheirFault(Fault::TooFast));
                }
                self.length = Some(length);
            }
            // When nobody polls, this waits, and soon the other side has to wait too.
            let Some(length) = self.length else { break };
            let Ok(room) = self.room.clone().try_acquire_many_owned(self.permits(length)) else { break };
            self.length = None;
            self.body = Some((Vec::new(), length, room));
        }
        // More room is told when it is worth a packet.
        let window = window(&self.limits);
        self.tell_may |= self.read + window >= self.told_may + window / 8;
        None
    }
}

#[cfg(test)]
mod tests;
