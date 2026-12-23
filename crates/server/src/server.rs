//! The server without a clock: every call of `step` computes one 60th of a second.
//!
//! In each step: take in messages, note each command in the log, carry it out, advance.
//! After each tick the log is flushed, and only then anything about that tick leaves.

use crate::files;
use crate::game::{token_hash, Entry, Game, No};
use crate::guesses::Guesses;
use crate::guest::{Guest, News};
use crate::hours;
use crate::talk::Talk;
use ff_api::{Axis, PlayerCommand, PlayerId, Refusal, ServerCommand, TeamId};
use ff_base::{Section, StateHash, Wire, STEPS_PER_SECOND, STEPS_PER_TICK};
use ff_content::Content;
use ff_net::{Channel, ConnectionId, Event, Fingerprint, Limits, Listener};
use ff_protocol::{
    Answer, ClientMessage, End, JoinCode, Opening, ServerMessage, Stride, TeamCount, Token, ANY_TEAM,
    LONGEST_WORLD_NAME, MOST_TEAMS_TOLD,
};
use ff_save::{Head, Recovery, State, Store};
use ff_terrain::Map;
use std::collections::BTreeMap;
use std::io::Write;
use std::net::SocketAddr;
use std::path::Path;
use std::sync::Arc;
use std::time::{Duration, Instant};

/// Whoever hasn't said who they are by then has to go: there are few places for strangers.
const HELLO_WITHIN_STEPS: u64 = 5 * STEPS_PER_SECOND;
/// When the network breaks down, it is opened again, after a failure once a second. After so
/// many failures or new breakdowns without a good minute in between, the server stops.
const MOST_BREAKDOWNS: u32 = 10;
const GOOD_AGAIN_STEPS: u64 = 60 * STEPS_PER_SECOND;
/// The next part of a snapshot waits while more bytes than this wait for a slow line.
const ROOM_FOR_PARTS: usize = 256 << 10;
/// A token that somebody could guess proves nothing.
const SHORTEST_TOKEN: usize = 16;
/// Clients that keep breaking the rules of the encoding are not worth more messages.
const BAD_MESSAGE: &str = "Your game sent something that this server can't read.";

/// Everything that can be chosen.
pub struct Options {
    pub listen: SocketAddr,
    /// Starts a new world with this seed in an empty folder.
    pub new: Option<u64>,
    /// The commit this program was built from, written into the logs.
    pub build: [u8; 20],
    /// For players, before they come in.
    pub name: String,
    pub save_every_steps: u64,
    pub hash_every_steps: u64,
    /// A log longer than this is ended early by a save. A log that gets too long can't be
    /// written any more, and even refused commands stand in it.
    pub longest_log: u64,
    /// Play on although the replay of the log came out differently.
    pub accept_difference: bool,
    /// Replay a log that another build or other content wrote.
    pub accept_other_build: bool,
    /// Go back to this step, or to the first damage. See `ff_save::Recovery::up_to`.
    pub recover_to: Option<u64>,
    /// Everybody may join every team with a free place, and there are as many teams as
    /// anybody asks for. For tests, bots and playing at home.
    pub open_teams: bool,
    /// Only the first player founds a team; everybody else needs its join code.
    pub one_team: bool,
    /// Only who has the token with this hash founds the first team. Until then all others wait.
    pub owner: Option<[u8; 32]>,
    /// The time since 1970. Tests bring their own.
    pub clock: fn() -> Duration,
    pub limits: Limits,
}

impl Default for Options {
    fn default() -> Self {
        Self {
            listen: SocketAddr::from(([127, 0, 0, 1], 0)),
            new: None,
            build: [0; 20],
            name: String::new(),
            save_every_steps: 300 * STEPS_PER_SECOND,
            hash_every_steps: STEPS_PER_SECOND,
            longest_log: ff_save::MAX_LOG / 4,
            accept_difference: false,
            accept_other_build: false,
            recover_to: None,
            open_teams: false,
            one_team: false,
            owner: None,
            clock: hours::clock,
            limits: Limits::server(),
        }
    }
}

/// How far a connection has got.
enum Client {
    New {
        since: u64,
    },
    /// It has the right version and may say who it is.
    Known {
        since: u64,
        /// It knows what world this is.
        asked: bool,
    },
    Playing(Box<Guest>),
}

pub struct Server {
    game: Game,
    store: Store,
    listener: Listener,
    clients: BTreeMap<ConnectionId, Client>,
    guesses: Guesses,
    /// How much each player may still say. It outlives their connection.
    talk: BTreeMap<PlayerId, Talk>,
    news: News,
    opening: Opening,
    map: StateHash,
    fingerprint: Fingerprint,
    world: u64,
    options: Options,
    /// How often the network broke down lately, and the step of the last time.
    breakdowns: (u32, u64),
    /// Bytes handed to the network so far, for measurements.
    pub bytes_out: u64,
    /// The time the last flush took. Nothing in the game depends on it.
    pub last_flush: Duration,
}

/// For the person who runs the server. Never a token, never a message as a whole.
pub(crate) fn say(text: &str) {
    // Whoever reads along may be gone. The world goes on.
    let _ = writeln!(std::io::stderr(), "{text}");
}

impl Server {
    /// Opens the world in `folder`: recovers it from save and log, or makes a new one.
    pub fn open(folder: &Path, content: Arc<Content>, map: Arc<Map>, options: Options) -> Result<Self, String> {
        let make = |_: Head, sections| Game::from_sections(content.clone(), map.clone(), sections);
        let how = Recovery {
            accept_other_build: options.accept_other_build,
            accept_difference: options.accept_difference,
            up_to: options.recover_to,
            ..Recovery::new(options.build, content.hash)
        };
        let (game, store, world) = match (ff_save::recover(folder, &how, make), options.new) {
            (Err(ff_save::Error::NoSave), Some(seed)) => {
                let game = Game::new(content.clone(), map.clone(), seed)?;
                let (world, sections) = (files::new_world_id(seed), game.sections());
                let head = Head::new(game.step(), world, content.hash, &sections);
                files::make_private(folder)?;
                let store = Store::create(folder, options.build, &head, &sections).map_err(|e| e.to_string())?;
                (game, store, world)
            }
            (Err(ff_save::Error::NoSave), None) => return Err("there is no world in this folder yet".into()),
            (Err(e), _) => return Err(e.to_string()),
            (Ok(_), Some(_)) => return Err("there is a world in this folder already".into()),
            (Ok(old), None) => {
                let report = old.report();
                say(&format!("recovered: save {} and {} logs", report.save, report.logs.len()));
                report.refused.iter().for_each(|(file, why)| say(&format!("not used: {file}: {why}")));
                report.dropped.iter().for_each(|what| say(&format!("dropped: {what}")));
                if options.recover_to.is_some() {
                    say(&format!("the world goes on from step {}", old.state().step()));
                }
                let world = old.world();
                let (game, store) = old.start().map_err(|e| e.to_string())?;
                (game, store, world)
            }
        };
        let identity = files::identity(folder)?;
        let listener = Listener::open(options.listen, &identity, options.limits.clone())
            .map_err(|e| format!("can't listen on {}: {e}", options.listen))?;
        let mut server = Self {
            game,
            store,
            listener,
            clients: BTreeMap::new(),
            guesses: Guesses::default(),
            talk: BTreeMap::new(),
            news: News::default(),
            opening: Opening::ours(content.hash),
            map: StateHash::of(&map.to_pack()),
            fingerprint: identity.fingerprint(),
            world,
            options,
            breakdowns: (0, 0),
            bytes_out: 0,
            last_flush: Duration::ZERO,
        };
        let epoch = server.store.epoch();
        server
            .carry_out(&Entry::Server { command: ServerCommand::Started { epoch } })?
            .map_err(|w| format!("{w:?}"))?;
        server.flush()?;
        Ok(server)
    }

    pub fn address(&self) -> SocketAddr {
        self.listener.address()
    }

    /// What a client needs to find this server and to know that it is the right one.
    pub fn invitation(&self) -> String {
        format!("{}#{}", self.address(), self.fingerprint)
    }

    pub fn game(&self) -> &Game {
        &self.game
    }

    pub fn players(&self) -> usize {
        self.clients.values().filter(|c| matches!(c, Client::Playing(_))).count()
    }

    /// Notes an entry, then carries it out. The outer error means that nothing is safe any
    /// more: the server has to stop.
    fn carry_out(&mut self, entry: &Entry) -> Result<Result<(), Refusal>, String> {
        let player = match entry {
            Entry::Act { player, .. } | Entry::Move { player, .. } => player.0,
            _ => 0,
        };
        self.store.command(self.game.step(), player, &entry.to_bytes()).map_err(|e| e.to_string())?;
        Ok(self.game.carry_out(entry))
    }

    fn flush(&mut self) -> Result<(), String> {
        let start = Instant::now();
        self.store.flush(self.game.step()).map_err(|e| e.to_string())?;
        self.last_flush = start.elapsed();
        Ok(())
    }

    /// Computes one step. After an error the server must stop: the next start recovers
    /// everything that anybody was told.
    pub fn step(&mut self) -> Result<(), String> {
        for (id, event) in self.listener.poll() {
            match event {
                Event::Connected => {
                    self.clients.insert(id, Client::New { since: self.game.step() });
                }
                Event::Disconnected { reason } => {
                    if let Some(name) = self.leave(id)? {
                        say(&format!("{name} left: {reason}"));
                    }
                }
                Event::Message { channel, bytes } => self.message(id, channel, &bytes)?,
            }
        }
        if !self.listener.is_open() {
            self.listen_again()?;
        }
        self.send_away_silent_ones();
        if self.game.step().is_multiple_of(STEPS_PER_SECOND) {
            self.tell_the_hour()?;
        }
        let playing: Vec<ConnectionId> = self.clients.keys().copied().collect();
        for id in playing {
            self.act(id)?;
        }
        self.game.world.advance();
        self.news.changes.extend(self.game.world.take_changes());
        let events = self.game.world.take_events_with_audience();
        self.news.doings.heard(&events, self.game.step());
        self.news.events.extend(events);
        if self.game.step().is_multiple_of(STEPS_PER_TICK) {
            self.after_tick()?;
        }
        Ok(())
    }

    /// The network broke down, and everybody is gone. The world goes on; players come back by
    /// themselves.
    fn listen_again(&mut self) -> Result<(), String> {
        let (count, last) = self.breakdowns;
        let now = self.game.step();
        if count > 0 && now < last + STEPS_PER_SECOND {
            return Ok(());
        }
        let count = if now > last + GOOD_AGAIN_STEPS { 1 } else { count + 1 };
        self.breakdowns = (count, now);
        let error = match self.listener.reopen() {
            Ok(()) => "the network broke down and was opened again".into(),
            Err(e) => format!("the network broke down, and {} can't be opened again: {e}", self.address()),
        };
        if count > MOST_BREAKDOWNS {
            return Err(format!("{error}. This happened {count} times, so the server stops"));
        }
        say(&error);
        Ok(())
    }

    fn tell_the_hour(&mut self) -> Result<(), String> {
        let world = &self.game.world;
        if let Some(command) = hours::due((self.options.clock)(), world.tick(), world.raids().next_hour(), |hour| {
            world.raids().is_over(hour)
        }) {
            let _ = self.carry_out(&Entry::Server { command })?;
        }
        // No lobby yet, so nobody else can find an opponent.
        let world = &self.game.world;
        if let Some(hour) = world.raids().needs_match(world.tick()) {
            let _ = self.carry_out(&Entry::Server { command: ServerCommand::MatchHere { hour } })?;
        }
        Ok(())
    }

    /// The next movement and the next commands of one player.
    fn act(&mut self, id: ConnectionId) -> Result<(), String> {
        let Some(Client::Playing(guest)) = self.clients.get_mut(&id) else { return Ok(()) };
        guest.refill();
        let (player, step) = (guest.player, self.game.step());
        // The body goes there at the end of the step, so a movement taken out now comes
        // after the commands.
        let walked = guest.moves.done();
        let armed = self.game.world.fights().is_armed(player);
        if let Some(next) = guest.moves.next_step() {
            // who holds a sword says nothing about looking up
            if let Stride::Walk(m) = next {
                self.news.doings.looks_up(player, m.look_up);
            }
            let command = next.command(armed);
            // An input holds until the next one, so only a new one has to be noted. That of a
            // fight is always new: it says what the player has seen.
            if self.game.world.players().get(player).is_some_and(|p| !same_input(&p.input, &command)) {
                let entry = Entry::Move { player, command: command.clone() };
                if self.carry_out(&entry)?.is_ok() {
                    self.news.doings.did(player, &command, step);
                }
            }
        }
        self.obey(id, step, walked)
    }

    /// Carries out the commands of a player that don't have to wait any more.
    fn obey(&mut self, id: ConnectionId, step: u64, walked: u32) -> Result<(), String> {
        loop {
            let Some(Client::Playing(guest)) = self.clients.get_mut(&id) else { return Ok(()) };
            let Some((number, command)) = guest.next_command(step, walked) else { return Ok(()) };
            let (player, name) = (guest.player, guest.name.clone());
            let _ = self.carry_out(&Entry::Act { player, number, command: command.clone() })?;
            let answer = self.game.person(&name).and_then(|p| p.answer(number)).cloned();
            if answer.as_ref().is_some_and(|a| a.answer == Answer::Done {}) {
                self.news.doings.did(player, &command, step);
            }
            if let (Some(answer), Some(Client::Playing(guest))) = (answer, self.clients.get_mut(&id)) {
                guest.answered(answer);
            }
        }
    }

    fn after_tick(&mut self) -> Result<(), String> {
        let step = self.game.step();
        let due = |every: u64| step.is_multiple_of(every.next_multiple_of(STEPS_PER_TICK));
        // Once a second is enough, also when a save fails again and again.
        let long =
            due(STEPS_PER_SECOND) && self.store.log_bytes() > self.options.longest_log && !self.store.is_saving();
        let (hash_due, save_due) = (due(self.options.hash_every_steps), due(self.options.save_every_steps) || long);
        // Writing the whole state is dear, so all that need it in this tick share it.
        let state = (hash_due || save_due).then(|| {
            let sections = self.game.sections();
            self.news.learn(&sections);
            (Head::new(step, self.world, self.opening.content, &sections), sections)
        });
        if let Some((head, _)) = state.as_ref().filter(|_| hash_due) {
            self.store.hash(step, head.hash).map_err(|e| e.to_string())?;
        }
        if self.players() > 0 || step.is_multiple_of(STEPS_PER_SECOND) {
            self.flush()?;
        }
        if let Some((head, sections)) = state.filter(|_| save_due) {
            self.save(head, sections)?;
        }
        while let Some(result) = self.store.poll_save() {
            match result {
                Ok(s) => {
                    say(&format!("save {} written: step {}, {} bytes", s.number, s.step, s.bytes));
                    s.cleaning.iter().for_each(|e| say(&format!("old files are still there: {e}")));
                }
                Err(e) => say(&format!("WARNING: a save failed, only the log goes on. Is the disk full? {e}")),
            }
        }
        // The rule of the house: nothing leaves before it is safe.
        if self.players() > 0 && !self.store.may_leave(step - 1) {
            return Err("the log is behind the world".into());
        }
        self.news.doings.tick(&self.game.world);
        let mut out = Vec::new();
        for (id, client) in &mut self.clients {
            if let Client::Playing(guest) = client {
                out.push((*id, guest.tell(&self.game, &mut self.news, self.listener.waiting(*id) < ROOM_FOR_PARTS)));
            }
        }
        for (id, messages) in out {
            messages.iter().for_each(|m| self.send(id, m));
        }
        self.news.forget();
        Ok(())
    }

    fn save(&mut self, head: Head, sections: Vec<Section>) -> Result<(), String> {
        match self.store.begin_save(head, sections) {
            Ok(()) => Ok(()),
            Err(e @ ff_save::Error::SaveRunning) => {
                say(&format!("no save now: {e}"));
                Ok(())
            }
            Err(e) => Err(e.to_string()),
        }
    }

    fn send(&mut self, id: ConnectionId, message: &ServerMessage) {
        match message.encode() {
            Ok((channel, bytes)) => {
                self.bytes_out += bytes.len() as u64;
                // If the connection is over, `Disconnected` says so.
                let _ = self.listener.send(id, channel, bytes);
            }
            Err(e) => say(&format!("a mistake in this program: {e}")),
        }
    }

    /// Ends a connection and says why.
    fn part(&mut self, id: ConnectionId, reason: &str, again: bool, end: End) {
        self.send(id, &ServerMessage::Bye { reason: reason.into(), again, end });
        self.listener.disconnect(id);
        self.clients.remove(&id);
    }

    /// The connection is over: the body stays and stands still. Commands that waited for a
    /// movement wait in vain now. Whoever put something away and quit has still done it.
    fn leave(&mut self, id: ConnectionId) -> Result<Option<String>, String> {
        self.obey(id, self.game.step(), u32::MAX)?;
        let Some(Client::Playing(guest)) = self.clients.remove(&id) else { return Ok(None) };
        let _ = self.carry_out(&Entry::Server { command: ServerCommand::Leave { player: guest.player } })?;
        self.news.doings.left(guest.player);
        Ok(Some(guest.name))
    }

    /// Ends the connection of somebody who broke the rules.
    fn throw_out(&mut self, id: ConnectionId, reason: &str) -> Result<(), String> {
        if let Some(name) = self.leave(id)? {
            say(&format!("{name} was sent away: {reason}"));
        }
        self.part(id, reason, false, End::SentAway {});
        Ok(())
    }

    fn send_away_silent_ones(&mut self) {
        let now = self.game.step();
        let late = |c: &Client| match c {
            Client::New { since } | Client::Known { since, .. } => now > since + HELLO_WITHIN_STEPS,
            Client::Playing(_) => false,
        };
        let gone: Vec<ConnectionId> = self.clients.iter().filter(|(_, c)| late(c)).map(|(id, _)| *id).collect();
        for id in gone {
            self.listener.disconnect(id);
            self.clients.remove(&id);
        }
    }

    fn message(&mut self, id: ConnectionId, channel: Channel, bytes: &[u8]) -> Result<(), String> {
        let since = match self.clients.get(&id) {
            None => return Ok(()),
            Some(Client::New { since }) => {
                let since = *since;
                self.open_up(id, channel, bytes, since);
                return Ok(());
            }
            Some(Client::Known { since, asked }) => Some((*since, *asked)),
            Some(Client::Playing(_)) => None,
        };
        let Ok(message) = ClientMessage::decode(channel, bytes) else { return self.throw_out(id, BAD_MESSAGE) };
        if let Some((since, asked)) = since {
            return match message {
                ClientMessage::Ask {} if !asked => {
                    self.clients.insert(id, Client::Known { since, asked: true });
                    let world = self.about();
                    self.send(id, &world);
                    Ok(())
                }
                ClientMessage::Hello { name, team, token, run, code } => self.hello(id, name, team, &token, run, &code),
                // The lossy ones may overtake the first message.
                ClientMessage::Moves { .. } | ClientMessage::Swings { .. } | ClientMessage::Ping { .. } => Ok(()),
                _ => self.throw_out(id, BAD_MESSAGE),
            };
        }
        let Some(Client::Playing(guest)) = self.clients.get_mut(&id) else { return Ok(()) };
        match message {
            ClientMessage::Hello { .. } | ClientMessage::Ask {} => return self.throw_out(id, BAD_MESSAGE),
            ClientMessage::Commands { list } => {
                if let Err(why) = guest.receive(&self.game, list) {
                    return self.throw_out(id, why);
                }
            }
            ClientMessage::Moves { list } => guest.moves.receive(&list),
            ClientMessage::Swings { list } => guest.moves.receive(&list),
            ClientMessage::RequestSite { site } => {
                if guest.ask_again(site, self.game.step()) {
                    // The same changes must give the same site, so this is a bug to look into.
                    say(&format!("site {} differs for {}", site.0, guest.name));
                }
            }
            ClientMessage::Ping { id: ping } => {
                let step = self.game.step();
                self.send(id, &ServerMessage::Pong { id: ping, step });
            }
            ClientMessage::Bye {} => {
                self.leave(id)?;
                self.listener.disconnect(id);
            }
            ClientMessage::Say { text } => {
                let said =
                    self.talk.entry(guest.player).or_default().said(&self.game, guest.player, &guest.name, &text);
                let team = guest.team;
                if let Some(said) = said {
                    self.tell_team(team, &said);
                }
            }
            ClientMessage::Point { pos } => {
                let pointed =
                    self.talk.entry(guest.player).or_default().pointed(&self.game, guest.player, &guest.name, pos);
                let team = guest.team;
                if let Some(pointed) = pointed {
                    self.tell_team(team, &pointed);
                }
            }
        }
        Ok(())
    }

    /// To everybody of the team who is in, and to nobody else.
    fn tell_team(&mut self, team: TeamId, message: &ServerMessage) {
        let theirs =
            |(id, c): (&ConnectionId, &Client)| matches!(c, Client::Playing(g) if g.team == team).then_some(*id);
        let all: Vec<ConnectionId> = self.clients.iter().filter_map(theirs).collect();
        for id in all {
            self.send(id, message);
        }
    }

    /// What anybody may know who has found this server.
    fn about(&self) -> ServerMessage {
        let (teams, places) = self.game.teams();
        let few = |n: usize| n.try_into().unwrap_or(u8::MAX);
        let online = |team| self.clients.values().filter(|c| matches!(c, Client::Playing(g) if g.team == team)).count();
        let count =
            |team| TeamCount { members: few(self.game.members(team)), online: few(online(team)), places: few(places) };
        let mut name = self.options.name.clone();
        name.truncate(name.floor_char_boundary(LONGEST_WORLD_NAME));
        ServerMessage::World { name, teams: teams.take(MOST_TEAMS_TOLD).map(count).collect() }
    }

    /// The first message: compares versions and content.
    fn open_up(&mut self, id: ConnectionId, channel: Channel, bytes: &[u8], since: u64) {
        let opening = Opening::decode(bytes).ok().filter(|_| channel == Channel::Reliable);
        let reply = opening.map(|theirs| self.opening.answer(&theirs));
        let go_on = reply.as_ref().is_some_and(|r| r.refusal.is_none());
        if let Some(reply) = reply {
            let _ = self.listener.send(id, Channel::Reliable, reply.encode());
        } else if channel == Channel::Lossy {
            return; // it overtook the opening
        }
        if go_on {
            self.clients.insert(id, Client::Known { since, asked: false });
        } else {
            self.listener.disconnect(id);
            self.clients.remove(&id);
        }
    }

    fn hello(
        &mut self,
        id: ConnectionId,
        name: String,
        team: TeamId,
        token: &Token,
        run: u64,
        code: &JoinCode,
    ) -> Result<(), String> {
        let hash = token_hash(token);
        if token.0.len() < SHORTEST_TOKEN {
            self.part(id, No::NotYou.text(), false, End::NotYou {});
            return Ok(());
        }
        if self.options.owner.is_some_and(|owner| owner != hash) && self.game.teams().0.next().is_none() {
            self.part(id, "The owner of this world has not begun yet.", true, End::Other {});
            return Ok(());
        }
        // Whoever has guessed wrong waits, whether the next one would be right or not. A
        // player who is known needs no code.
        let (from, step) = (self.listener.from(id), self.game.step());
        let guesses = !self.options.open_teams && !code.is_empty() && self.game.person(&name).is_none();
        if let Some(seconds) = from.filter(|_| guesses).and_then(|from| self.guesses.wait(from, step)) {
            self.part(id, &format!("Too many wrong join codes. Try again in {seconds} seconds."), false, End::Other {});
            return Ok(());
        }
        let known = self.game.person(&name).is_some();
        let team = match team {
            // Whoever is known stays in their team.
            _ if known || self.options.open_teams && team != ANY_TEAM => Ok(team),
            ANY_TEAM if self.options.open_teams => Ok(TeamId(0)),
            ANY_TEAM => self.game.find_team(code, self.options.one_team),
            _ if self.options.one_team && team.0 != 0 => Err(No::UnknownTeam),
            _ => Ok(team),
        };
        let asked = (!self.options.open_teams).then_some(code);
        let may = team.and_then(|team| self.game.may_join(&name, team, &hash, asked).map(|()| team));
        let team = may.as_ref().copied().unwrap_or(ANY_TEAM);
        if let Err(no) = may {
            if let (No::WrongCode, Some(from)) = (no, from) {
                self.guesses.wrong(from, step);
            }
            self.part(id, no.text(), false, no.end());
            return Ok(());
        }
        let same = |c: &Client| matches!(c, Client::Playing(g) if g.name == name);
        let older = self.clients.iter().find(|(_, c)| same(c)).map(|(id, _)| *id);
        if !self.listener.admit(id, older) {
            self.part(id, "This server is full.", true, End::WorldFull {});
            return Ok(());
        }
        if let Some(older) = older {
            self.leave(older)?;
            self.part(older, "You are now playing from another place.", false, End::Elsewhere {});
        }
        let new = self.game.code(team).is_none().then(|| JoinCode::from_random(files::random()));
        let join = Entry::Join { name: name.clone(), team, token: hash, run, code: new };
        if self.carry_out(&join)?.is_err() {
            self.part(id, "You can't join now.", false, End::Other {});
            return Ok(());
        }
        let Some(person) = self.game.person(&name) else { return Ok(()) };
        let (player, done, same_run) = (person.player, person.done, person.done_by == person.run);
        let team = self.game.world.players().get(player).map_or(team, |p| p.team);
        let code = self.game.code(team).cloned().unwrap_or_default();
        let welcome =
            ServerMessage::Welcome { player, team, step: self.game.step(), done, same_run, map: self.map, code };
        say(&format!("{name} joined team {}", team.0));
        let guest = Guest::new(&self.game, name, player, team, welcome);
        self.clients.insert(id, Client::Playing(Box::new(guest)));
        Ok(())
    }

    /// Stops in good order: everybody leaves, a last save is written, and the log is closed.
    pub fn stop(mut self) -> Result<(), String> {
        let all: Vec<ConnectionId> = self.clients.keys().copied().collect();
        for id in all {
            if matches!(self.clients.get(&id), Some(Client::New { .. })) {
                // It waits for a `Reply` and would take any other message for a fault. When the
                // line just ends, it tries again.
                continue;
            }
            self.leave(id)?;
            self.part(id, "The server stops.", true, End::Closed {});
        }
        while !self.game.step().is_multiple_of(STEPS_PER_TICK) {
            self.game.world.advance();
        }
        self.listener.close();
        let sections = self.game.sections();
        let step = self.game.step();
        let head = Head::new(step, self.world, self.opening.content, &sections);
        let hash = head.hash;
        while self.store.wait_save().is_some() {}
        self.store.begin_save(head, sections).map_err(|e| e.to_string())?;
        self.store.finish(step, hash).map_err(|e| format!("the log or the last save could not be finished: {e}"))
    }
}

fn same_input(now: &ff_players::Input, new: &PlayerCommand) -> bool {
    let ff_players::Input { right, forward, turn, jump, sprint } = *now;
    *new == PlayerCommand::Move { right: Axis::new(right), forward: Axis::new(forward), turn, jump, sprint }
}

#[cfg(test)]
mod tests {
    use super::*;
    use ff_client_core::{Client as Player, State as Shown};
    use std::net::UdpSocket;

    struct Folder(std::path::PathBuf);

    impl Drop for Folder {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.0);
        }
    }

    fn server(name: &str) -> (Server, Arc<Content>, Arc<Map>, Folder) {
        let folder = Folder(std::env::temp_dir().join(format!("ff-server-{name}-{}", std::process::id())));
        let content = Arc::new(ff_client_core::content().unwrap());
        let map = Arc::new(Map::test_map(&content));
        let options = Options { new: Some(1), ..Options::default() };
        let server = Server::open(&folder.0, content.clone(), map.clone(), options).unwrap();
        (server, content, map, folder)
    }

    fn wait_for_the_end(server: &Server) {
        while server.listener.is_open() {
            std::thread::sleep(Duration::from_millis(1));
        }
    }

    #[test]
    fn a_broken_network_is_opened_again() {
        let (mut server, content, map, _folder) = server("breakdown");
        let (address, token) = (server.invitation(), "a secret that is long enough");
        let mut ada = Player::connect(content, map, &address, "Ada", ff_api::TeamId(0), token).unwrap();
        let mut play = |server: &mut Server, until: &dyn Fn(&Server, &Player) -> bool| {
            // The client only notices after 10 s without a sign of life.
            for _ in 0..60 * 25 {
                if until(server, &ada) {
                    return;
                }
                server.step().unwrap();
                ada.update(16_667);
                std::thread::sleep(Duration::from_millis(16));
            }
            panic!("{:?}", ada.state());
        };
        play(&mut server, &|_, ada| *ada.state() == Shown::Playing);
        server.listener.break_down();
        wait_for_the_end(&server);
        server.step().unwrap();
        assert_eq!((server.players(), server.invitation()), (0, address.clone()));
        assert!(server.listener.is_open());
        play(&mut server, &|server, ada| server.players() == 1 && *ada.state() == Shown::Playing);
        server.stop().unwrap();
    }

    #[test]
    fn who_comes_while_the_server_stops_tries_again() {
        let (mut server, content, map, _folder) = server("late");
        let (address, token) = (server.invitation(), "a secret that is long enough");
        let mut ada = Player::connect(content, map, &address, "Ada", ff_api::TeamId(0), token).unwrap();
        let started = Instant::now();
        while server.clients.is_empty() {
            assert!(started.elapsed() < Duration::from_secs(20));
            ada.update(16_667);
            // What `step` does first. Her opening is not read any more.
            for (id, event) in server.listener.poll() {
                if matches!(event, Event::Connected) {
                    server.clients.insert(id, Client::New { since: 0 });
                }
            }
            std::thread::sleep(Duration::from_millis(1));
        }
        server.stop().unwrap();
        for _ in 0..200 {
            ada.update(16_667);
            assert!(!matches!(ada.state(), Shown::Ended(_)), "{:?}", ada.state());
            std::thread::sleep(Duration::from_millis(5));
        }
    }

    /// Others see it, and nothing is written about it.
    #[test]
    fn looking_up_is_not_in_the_log() {
        let (mut server, content, map, _folder) = server("look-up");
        // A clock that runs as fast as the world: a real one would be told again in between.
        static STEPS: std::sync::atomic::AtomicU64 = std::sync::atomic::AtomicU64::new(0);
        use std::sync::atomic::Ordering::Relaxed;
        server.options.clock = || Duration::from_micros(STEPS.load(Relaxed) * 1_000_000 / STEPS_PER_SECOND);
        let (address, token) = (server.invitation(), "a secret that is long enough");
        let mut ada = Player::connect(content, map, &address, "Ada", ff_api::TeamId(0), token).unwrap();
        let mut play = |server: &mut Server, look_up: f32| {
            ada.look_up(look_up);
            STEPS.fetch_add(1, Relaxed);
            server.step().unwrap();
            ada.update(16_667);
            std::thread::sleep(Duration::from_millis(4));
            *ada.state() == Shown::Playing
        };
        while !play(&mut server, 0.0) || !server.game.step().is_multiple_of(60) {}
        (0..60).for_each(|_| _ = play(&mut server, 0.0));
        let written = |server: &mut Server, looks: &mut dyn FnMut(&mut Server, u32)| {
            let before = server.store.log_bytes();
            (0..120).for_each(|n| looks(server, n));
            server.store.log_bytes() - before
        };
        let still = written(&mut server, &mut |s, _| _ = play(s, 0.0));
        let mut seen = std::collections::BTreeSet::new();
        let looks = written(&mut server, &mut |s, n| {
            play(s, (n % 30) as f32 * 6.0 - 90.0);
            seen.insert(s.news.doings.look_up(ff_api::PlayerId(1)));
        });
        assert!(seen.len() > 20, "{seen:?}");
        assert_eq!(looks, still);
        server.stop().unwrap();
    }

    #[test]
    fn a_long_log_is_ended_by_a_save() {
        let (mut server, content, map, folder) = server("long-log");
        assert!(server.options.save_every_steps > 6000, "no other save comes in between");
        let long = 1000;
        server.options.longest_log = long;
        let (mut shorter, mut before) = (0, server.store.log_bytes());
        for _ in 0..6000 {
            server.step().unwrap();
            if server.store.log_bytes() < before {
                shorter += 1;
                assert!(before > long);
            }
            before = server.store.log_bytes();
            assert!(before < 2 * long, "{before}");
            if server.store.is_saving() {
                std::thread::sleep(Duration::from_millis(1));
            }
        }
        assert!(shorter >= 2, "{shorter}");
        // As after a power cut. The replay compares every hash on its way.
        let step = server.game.step();
        drop(server);
        let again = Server::open(&folder.0, content, map, Options::default()).unwrap();
        assert!(again.game.step() >= step - STEPS_PER_TICK && again.game.step() <= step);
    }

    #[test]
    fn a_server_that_nobody_can_reach_stops_and_says_why() {
        let (mut server, .., _folder) = server("unreachable");
        server.listener.break_down();
        wait_for_the_end(&server);
        let thief = loop {
            if let Ok(socket) = UdpSocket::bind(server.address()) {
                break socket;
            }
        };
        let mut good = 0;
        let why = loop {
            match server.step() {
                Ok(()) => good += 1,
                Err(why) => break why,
            }
        };
        assert_eq!(good / STEPS_PER_SECOND, u64::from(MOST_BREAKDOWNS));
        assert!(why.contains(&server.address().to_string()) && why.contains("stops"), "{why}");
        drop(thief);
    }
}
