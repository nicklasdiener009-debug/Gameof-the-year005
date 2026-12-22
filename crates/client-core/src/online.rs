//! A server connection: sends wishes, takes in news, and comes back by itself when the
//! line breaks.

use crate::mirror::Mirror;
use crate::times::Times;
use crate::view::{Note, Other, State, View};
use crate::walker::{fade, offset, Walker};
use ff_api::{EntityId, PlayerCommand, PlayerId, SiteId, TeamId};
use ff_base::{Pos, StateHash, STEPS_PER_SECOND, STEPS_PER_TICK};
use ff_building::{Built, Shape};
use ff_factory::Factory;
use ff_net::{Channel, Connection, Event, Fault, Fingerprint, Limits, Reason};
use ff_players::{Input, Motion};
use ff_protocol::{
    Answer, Answered, Body, ClientMessage, JoinCode, Move, Numbered, Opening, OwnBody, Placed, Reply, ServerMessage,
    Token, LAST_MOVES,
};
use std::collections::{BTreeMap, BTreeSet, VecDeque};
use std::hash::{BuildHasher, RandomState};
use std::net::SocketAddr;

/// The server keeps the answers to the last 128 commands. With fewer under way, none that
/// has to be asked for again can be missing.
const MOST_UNDER_WAY: u32 = 64;
/// Between two tries to connect.
const TRY_AGAIN_US: u64 = 1_000_000;
/// Each failed try doubles the wait, up to this.
const LONGEST_WAIT_US: u64 = 16_000_000;
/// The server's clock can't be so far from what it said before: 10 minutes.
const MOST_JUMP: u64 = 600 * STEPS_PER_SECOND;
/// The server sends a site again at most every 10 seconds.
const ASK_AGAIN_US: u64 = 11_000_000;
/// Moves that the server hasn't confirmed yet: 5 seconds. More are not worth keeping.
const MOST_MOVES: usize = 300;
/// Bodies remembered for each player, to draw in between.
const MOST_PLACES: usize = 40;

/// How to find a server and to know that it is the right one: `host:port#fingerprint`.
pub struct Address {
    socket: SocketAddr,
    fingerprint: Fingerprint,
}

impl std::str::FromStr for Address {
    type Err = String;

    fn from_str(text: &str) -> Result<Self, String> {
        let (host, fingerprint) = text.split_once('#').ok_or("the address has no fingerprint behind a #")?;
        let fingerprint = fingerprint.parse().map_err(|_| "the fingerprint in the address is not complete")?;
        // Names are looked up, which may take a moment, but only here.
        let mut all = std::net::ToSocketAddrs::to_socket_addrs(host).map_err(|e| format!("{host}: {e}"))?;
        Ok(Self { socket: all.next().ok_or(format!("{host} is unknown"))?, fingerprint })
    }
}

/// How far a new connection has got.
#[derive(PartialEq)]
enum Phase {
    /// Waiting for the server's `Reply`.
    Opening,
    /// Waiting for `Welcome`.
    Hello,
    Playing,
}

/// A wish that hasn't been answered.
struct Wish {
    /// What the engine knows it by.
    ticket: u32,
    /// What the server knows it by, once it was sent.
    number: Option<u32>,
    /// The last movement before it, on this connection.
    after: u32,
    command: PlayerCommand,
    /// Sent on this connection.
    sent: bool,
}

/// A step that was walked before the server said so.
struct Ahead {
    input: Move,
    pos: Pos,
    motion: Motion,
}

/// Somebody else: where they were, and how they are drawn.
#[derive(Default)]
struct Seen {
    places: VecDeque<(u64, Body)>,
    /// Drawn last at the last place that was known, because news were missing.
    stuck: bool,
    drawn: [f64; 3],
    offset: [f64; 3],
}

pub struct Online {
    address: Address,
    hello: ClientMessage,
    content: [u8; 32],
    map: StateHash,
    line: Option<Connection>,
    phase: Phase,
    /// Time since the start, and when to try the next connection.
    now_us: u64,
    /// On this connection. It is the last of what is there from the beginning.
    bag_came: bool,
    try_at_us: u64,
    wait_us: u64,
    next_ticket: u32,
    last_number: u32,
    wishes: VecDeque<Wish>,
    next_move: u32,
    /// What was held down in the last step.
    held: Input,
    ahead: VecDeque<Ahead>,
    times: Times,
    others: BTreeMap<PlayerId, Seen>,
    pub mirrors: BTreeMap<SiteId, Mirror>,
    asked: BTreeMap<SiteId, u64>,
    /// Sites that this connection has sent. Copies from before it are out of date.
    sent_sites: BTreeSet<SiteId>,
    /// After coming back: what we knew before and haven't heard of again.
    old: BTreeSet<EntityId>,
    /// How often a copy of a site was wrong. Each one is a bug.
    pub differences: u64,
}

impl Online {
    pub fn new(
        view: &View,
        address: Address,
        name: &str,
        team: TeamId,
        token: &str,
        code: &str,
    ) -> Result<Self, String> {
        // The standard library starts each hasher with random keys of its own.
        let run = RandomState::new().hash_one(());
        let hello = ClientMessage::Hello {
            name: name.into(),
            team,
            token: Token(token.into()),
            run,
            code: JoinCode::typed(code),
        };
        hello.encode().map_err(|_| "the name or the token is too long")?;
        Ok(Self {
            address,
            hello,
            content: view.content.hash,
            map: StateHash::of(&view.land.to_pack()),
            line: None,
            phase: Phase::Opening,
            now_us: 0,
            bag_came: false,
            try_at_us: 0,
            wait_us: TRY_AGAIN_US,
            next_ticket: 1,
            last_number: 0,
            wishes: VecDeque::new(),
            next_move: 1,
            held: Input::default(),
            ahead: VecDeque::new(),
            times: Times::default(),
            others: BTreeMap::new(),
            mirrors: BTreeMap::new(),
            asked: BTreeMap::new(),
            sent_sites: BTreeSet::new(),
            old: BTreeSet::new(),
            differences: 0,
        })
    }

    /// `now`: what the player holds down.
    pub fn send(&mut self, now: &Input, command: PlayerCommand) -> u32 {
        let ticket = self.next_ticket;
        self.next_ticket += 1;
        // Whoever stops and gathers at once must have stopped for the server, too.
        let after = if *now == self.held { self.next_move - 1 } else { self.next_move };
        self.wishes.push_back(Wish { ticket, number: None, after, command, sent: false });
        ticket
    }

    pub fn moment(&self) -> (u64, f32) {
        let ticks = self.times.shown_steps() / STEPS_PER_TICK as f64;
        (ticks as u64, ticks.fract() as f32)
    }

    /// The site of something that is mirrored, and the part of the way to its next tick.
    pub fn factory(&self, site: SiteId) -> Option<(&Factory, f32)> {
        let (factory, tick) = self.mirrors.get(&site)?.shown()?;
        Some((factory, (self.times.shown_steps() / STEPS_PER_TICK as f64 - tick as f64).clamp(0.0, 1.0) as f32))
    }

    pub fn update(&mut self, view: &mut View, microseconds: u64) {
        if matches!(view.state, State::Ended(_)) {
            return;
        }
        self.now_us += microseconds;
        self.times.pass(microseconds);
        self.connect(view);
        for event in self.line.as_mut().map(Connection::poll).unwrap_or_default() {
            match event {
                Event::Connected => {}
                Event::Message { channel, bytes } => self.message(view, channel, &bytes),
                Event::Disconnected { reason } => self.broken(view, reason),
            }
            if matches!(view.state, State::Ended(_)) {
                self.line = None;
                return;
            }
        }
        // Only now it is known where we stand and what we have.
        if self.line.is_some() && self.phase == Phase::Playing && self.bag_came && self.times.started() {
            view.state = State::Playing;
        }
        self.walk(view, microseconds);
        if self.phase == Phase::Playing && self.line.is_some() {
            self.send_wishes();
        }
        self.show(view, microseconds);
    }

    fn connect(&mut self, view: &mut View) {
        if self.line.is_some() || self.now_us < self.try_at_us {
            return;
        }
        view.state = State::Connecting;
        self.phase = Phase::Opening;
        match Connection::open(self.address.socket, self.address.fingerprint, Limits::client()) {
            Ok(mut line) => {
                let _ = line.send(Channel::Reliable, Opening::ours(self.content).encode());
                self.line = Some(line);
            }
            Err(e) => view.state = State::Ended(format!("no connection is possible: {e}")),
        }
    }

    /// Most breaks heal by themselves.
    fn broken(&mut self, view: &mut View, reason: Reason) {
        self.line = None;
        self.try_at_us = self.now_us + self.wait_us;
        self.wait_us = (self.wait_us * 2).min(LONGEST_WAIT_US);
        view.state = match reason {
            // Slow for a moment, for example while the computer was asleep.
            Reason::OurFault(Fault::NotReading) => State::Connecting,
            Reason::WrongServer | Reason::OurFault(_) => State::Ended(reason.to_string()),
            _ => State::Connecting,
        };
    }

    fn put(&mut self, message: &ClientMessage) {
        if let (Some(line), Ok((channel, bytes))) = (&mut self.line, message.encode()) {
            // When the connection is over, `Disconnected` will say so.
            let _ = line.send(channel, bytes);
        }
    }

    fn message(&mut self, view: &mut View, channel: Channel, bytes: &[u8]) {
        if self.phase == Phase::Opening {
            match Reply::decode(bytes) {
                Ok(Reply { refusal: None, .. }) if channel == Channel::Reliable => {
                    self.phase = Phase::Hello;
                    let hello = self.hello.clone();
                    self.put(&hello);
                }
                Ok(Reply { refusal: Some(why), .. }) => view.state = State::Ended(why),
                _ => view.state = State::Ended("this server does not speak our language".into()),
            }
            return;
        }
        match ServerMessage::decode(channel, bytes) {
            Ok(message) => self.news(view, message),
            Err(e) => view.state = State::Ended(format!("the server sent something that can't be read: {e}")),
        }
    }

    fn news(&mut self, view: &mut View, message: ServerMessage) {
        match message {
            ServerMessage::Welcome { player, team, step, done, same_run, map, code } => {
                if done > u32::MAX / 2 {
                    return self.impossible(view);
                }
                if map != self.map {
                    view.state = State::Ended("this server has another map than your game".into());
                    return;
                }
                (view.player, view.team) = (Some(player), team);
                view.join_code(code);
                self.come_in(view, step, done, same_run);
            }
            ServerMessage::Answers { list } => list.into_iter().for_each(|a| self.answer(view, a)),
            ServerMessage::Events { list } => view.notes.extend(list.into_iter().map(Note::Event)),
            ServerMessage::Unlocks { list } => view.unlocked(&list),
            ServerMessage::Team { news } => view.team_news(news),
            ServerMessage::Bag { slots } => {
                view.slots = slots;
                self.bag_came = true;
                // The first bag comes after everything in sight: the rest is gone.
                std::mem::take(&mut self.old).into_iter().for_each(|e| view.hide(e));
                self.mirrors.retain(|site, _| self.sent_sites.contains(site));
                self.wait_us = TRY_AGAIN_US;
            }
            ServerMessage::Buildings { placed, removed } => {
                removed.into_iter().for_each(|e| view.hide(e));
                placed.into_iter().for_each(|p| self.placed(view, p));
            }
            ServerMessage::Doors { list } => list.into_iter().for_each(|(e, shut)| view.set_door(e, shut)),
            ServerMessage::Bodies { step, your_move, you, list } => {
                if self.phase != Phase::Playing {
                    return;
                }
                let motion = Motion { x: you.rest.0, y: you.rest.1, z: you.rest.2, up: you.up };
                if step.abs_diff(self.times.last()) > MOST_JUMP {
                    // Perhaps we slept for long. `Welcome` sets the clock anew.
                    return self.broken(view, Reason::Lost);
                }
                let places = list.iter().map(|b| b.pos).chain([you.pos]);
                if !motion.possible() || !places.into_iter().all(|p| view.in_the_world(p)) {
                    self.impossible(view);
                } else {
                    self.bodies(view, step, your_move, &you, list);
                }
            }
            ServerMessage::SiteSnapshot { site, tick, part, parts, bytes } => {
                if site.0 >= view.land.sites() {
                    return self.impossible(view);
                }
                self.sent_sites.insert(site);
                let mirror = self.mirrors.entry(site).or_insert_with(|| Mirror::new(site));
                let good = mirror.part(&view.content, tick, part, parts, bytes);
                self.check(site, good);
            }
            ServerMessage::SiteChanges { site, list } => {
                let good = self.mirrors.get_mut(&site).map_or(Ok(()), |m| m.changes(list));
                self.check(site, good);
            }
            ServerMessage::SiteHash { site, tick, hash } => {
                if tick.saturating_mul(STEPS_PER_TICK).saturating_sub(self.times.last()) > MOST_JUMP {
                    return self.impossible(view);
                }
                let mirror = self.mirrors.get_mut(&site);
                let good = mirror.map_or(Ok(()), |m| m.hash(&view.content, tick, hash));
                self.check(site, good);
            }
            ServerMessage::SiteLeft { site } => {
                self.mirrors.remove(&site);
            }
            ServerMessage::Pong { .. } => {}
            ServerMessage::Bye { reason, again: false } => view.state = State::Ended(reason),
            ServerMessage::Bye { again: true, .. } => {}
        }
    }

    fn impossible(&mut self, view: &mut View) {
        view.state = State::Ended("the server sent something impossible".into());
    }

    /// Everything that was not answered is sent again. What the server had carried out
    /// before the line broke keeps its number and is only answered again. But when another
    /// program of this player gave commands meanwhile, the numbers are that one's.
    fn come_in(&mut self, view: &mut View, step: u64, done: u32, same_run: bool) {
        self.phase = Phase::Playing;
        self.bag_came = false;
        // The other one has not used our numbers if the first is still free.
        if !same_run && self.wishes.front().is_some_and(|w| w.number.is_some_and(|n| n <= done)) {
            // Those with a number are always the first ones.
            while let Some(w) = self.wishes.pop_front_if(|w| w.number.is_some()) {
                view.notes.push(Note::NotKnown { number: w.ticket });
            }
        }
        // Later ones were not carried out. Usually they get the same numbers once more.
        self.wishes.iter_mut().filter(|w| w.number > Some(done)).for_each(|w| w.number = None);
        self.last_number = done;
        // Movements are counted from 1 again, and those of before are over.
        self.wishes.iter_mut().for_each(|w| (w.sent, w.after) = (false, 0));
        self.next_move = 1;
        self.held = Input::default();
        self.ahead.clear();
        self.times.start(step);
        self.others.clear();
        self.asked.clear();
        self.sent_sites.clear();
        self.old = view.building.all().map(|(e, _)| e).collect();
    }

    fn answer(&mut self, view: &mut View, a: Answered) {
        let Some(at) = self.wishes.iter().position(|w| w.number == Some(a.number)) else { return };
        let Some(Wish { ticket: number, .. }) = self.wishes.remove(at) else { return };
        view.notes.push(match a.answer {
            Answer::Done {} => Note::Done { number },
            Answer::Refused { why } => Note::Refused { number, why },
            Answer::Forgotten {} => Note::NotKnown { number },
        });
    }

    fn placed(&mut self, view: &mut View, p: Placed) {
        let shape = match p.shape {
            ff_protocol::Shape::Block { kind, pos, turn } => Shape::Block { kind, pos, turn },
            ff_protocol::Shape::Line { kind, from, to, points } => Shape::Line { kind, from, to, points },
        };
        self.old.remove(&p.entity);
        // Nothing built ever changes. But a server that went back to an older save gives
        // the same ids once more.
        let built = Built { team: p.team, site: p.site, shape };
        if view.building.get(p.entity) != Some(&built) {
            view.show(p.entity, built);
        } else {
            // It may have been shut when we last saw it. If it still is, that comes next.
            view.set_door(p.entity, false);
        }
    }

    /// A copy that differs is a bug in the game. It is repaired by a new snapshot.
    fn check(&mut self, site: SiteId, good: Result<(), crate::mirror::Differs>) {
        if good.is_ok() || self.asked.get(&site).is_some_and(|at| self.now_us < at + ASK_AGAIN_US) {
            return;
        }
        self.differences += 1;
        self.asked.insert(site, self.now_us);
        self.put(&ClientMessage::RequestSite { site });
    }

    fn bodies(&mut self, view: &mut View, step: u64, your_move: u32, you: &OwnBody, list: Vec<Body>) {
        if self.times.heard(step) {
            self.correct(view, your_move, you);
        }
        for body in list {
            let places = &mut self.others.entry(body.player).or_default().places;
            if places.back().is_none_or(|(at, _)| *at < step) {
                places.push_back((step, body));
                if places.len() > MOST_PLACES {
                    places.pop_front();
                }
            }
        }
    }

    /// The server's word on where we are. Usually that is where we thought we were then.
    fn correct(&mut self, view: &mut View, your_move: u32, you: &OwnBody) {
        let motion = Motion { x: you.rest.0, y: you.rest.1, z: you.rest.2, up: you.up };
        let mut then = None;
        while let Some(a) = self.ahead.pop_front_if(|a| a.input.number <= your_move) {
            then = Some((a.input.number, a.pos, a.motion));
        }
        if then == Some((your_move, you.pos, motion)) {
            return;
        }
        // Walk again from there what the server hasn't seen yet.
        let mut again = Walker::at(you.pos);
        again.motion = motion;
        for a in &mut self.ahead {
            let Move { right, forward, turn, jump, sprint, .. } = a.input;
            again.input = ff_players::Input { right, forward, turn, jump, sprint };
            again.step(&view.land, &view.building);
            (a.pos, a.motion) = (again.pos, again.motion);
        }
        view.walker.correct(&again);
    }

    fn walk(&mut self, view: &mut View, microseconds: u64) {
        let steps = view.walker.steps(microseconds);
        if self.phase != Phase::Playing || self.line.is_none() || !self.times.started() {
            // Nobody walks on without the server.
            view.walker.before = view.walker.pos;
            return;
        }
        for _ in 0..steps {
            let View { walker, land, building, .. } = view;
            let used = walker.step(land, building);
            self.held = used;
            let input = Move {
                number: self.next_move,
                right: used.right,
                forward: used.forward,
                turn: used.turn,
                jump: used.jump,
                sprint: used.sprint,
            };
            self.next_move += 1;
            self.ahead.push_back(Ahead { input, pos: walker.pos, motion: walker.motion });
            if self.ahead.len() > MOST_MOVES {
                self.ahead.pop_front();
            }
        }
        if steps > 0 {
            let first = self.ahead.len().saturating_sub(LAST_MOVES);
            let list = self.ahead.iter().skip(first).map(|a| a.input).collect();
            self.put(&ClientMessage::Moves { list });
        }
    }

    fn send_wishes(&mut self) {
        let oldest = self.wishes.front().and_then(|w| w.number).unwrap_or(self.last_number + 1);
        let mut list = Vec::new();
        for wish in self.wishes.iter_mut().filter(|w| !w.sent) {
            let number = match wish.number {
                Some(number) => number,
                None if self.last_number + 1 >= oldest + MOST_UNDER_WAY => break,
                None => {
                    self.last_number += 1;
                    self.last_number
                }
            };
            (wish.number, wish.sent) = (Some(number), true);
            list.push(Numbered { number, after: wish.after, command: wish.command.clone() });
        }
        for message in ClientMessage::commands(list) {
            self.put(&message);
        }
    }

    /// Brings everything to the moment that is drawn.
    fn show(&mut self, view: &mut View, microseconds: u64) {
        let now = self.times.shown_steps();
        let mut wrong = Vec::new();
        for (site, mirror) in &mut self.mirrors {
            if mirror.show(&view.content, now as u64 / STEPS_PER_TICK).is_err() {
                wrong.push(*site);
            }
        }
        wrong.into_iter().for_each(|site| self.check(site, Err(crate::mirror::Differs)));

        // Whoever hasn't been heard of for a while is out of sight.
        let last = self.times.last();
        self.others.retain(|_, o| o.places.back().is_some_and(|(at, _)| at.saturating_add(60) > last));
        view.others.clear();
        for seen in self.others.values_mut() {
            while seen.places.len() > 2 && seen.places[1].0 as f64 <= now {
                seen.places.pop_front();
            }
            let Some(mut other) = between(&seen.places, now) else { continue };
            fade(&mut seen.offset, microseconds);
            if seen.stuck {
                seen.offset = offset(seen.drawn, other.feet);
            }
            seen.stuck = seen.places.back().is_some_and(|(at, _)| *at as f64 <= now);
            other.feet.iter_mut().zip(seen.offset).for_each(|(f, o)| *f += o);
            seen.drawn = other.feet;
            view.others.push(other);
        }
    }
}

/// A body at a moment between two known places.
fn between(places: &VecDeque<(u64, Body)>, now: f64) -> Option<Other> {
    let (from, a) = places.front()?;
    let (to, b) = places.get(1).unwrap_or(&places[0]);
    let part = if to > from { ((now - *from as f64) / (to - from) as f64).clamp(0.0, 1.0) } else { 0.0 };
    let mix = |a: i32, b: i32| f64::from(a) + (f64::from(b) - f64::from(a)) * part;
    // The short way round.
    let turned = f64::from(b.turn.wrapping_sub(a.turn) as i16) * part;
    Some(Other {
        player: a.player,
        team: b.team,
        feet: [mix(a.pos.x, b.pos.x), mix(a.pos.y, b.pos.y), mix(a.pos.z, b.pos.z)],
        turn: a.turn.wrapping_add(turned as i16 as u16),
        moving: if part < 0.5 { a.moving } else { b.moving },
    })
}
