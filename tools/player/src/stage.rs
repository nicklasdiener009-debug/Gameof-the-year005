//! The real server and real clients in one program with one clock: the server's own step, the
//! game's own client core, encrypted connections between them, the log and the saves on disk.
//! Time runs as fast as `--faster` says. Understands the words of ff-alone, so whoever can
//! play there can play here.
//!
//!     ff-stage --folder EMPTY [--content DIR] [--faster 60] [--line home|mobile|awful]
//!              [--drop MINUTES] [--kill MINUTES] [--seed N]
//!
//! `--line` puts a bad connection between them. Its delays are shorter by the same factor as
//! the time, so they are as long for the players as in a real game.
//! `--drop`: each player's program dies on average so often, and comes back within a minute.
//! `--kill`: the server is gone on average so often, without a goodbye and without a last
//! save, and starts again from its files. The world has to be the same afterwards.
//!
//! Differences to ff-alone: "send" waits for the answer and until the player sees the result,
//! and says how many steps that took. {"check": true} also gives what happened so far.

use ff_api::{Axis, EntityId, PlayerCommand, PlayerId, SiteChange, SiteId, TeamId};
use ff_base::{Reader, Rng, StateHash, STEPS_PER_TICK, TICKS_PER_SECOND};
use ff_client_core::{Client, Note, State};
use ff_combat::POWER;
use ff_content::Content;
use ff_factory::Factory;
use ff_net::relay::{Profile, Relay, AWFUL, HOME, MOBILE};
use ff_net::Limits;
use ff_player::legs::Legs;
use ff_player::words::{self, whole as number};
use ff_protocol::Answer;
use ff_server::{Options, Server};
use ff_terrain::Map;
use serde_json::{json, Value};
use std::io::{BufRead, Write};
use std::net::SocketAddr;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Arc;
use std::time::{Duration, Instant};

const STEP_US: u64 = 16_667;
const STEP: Duration = Duration::from_micros(STEP_US);
const MINUTE: u64 = 3600;
/// Nobody waits longer than this for an answer or for coming back.
const PATIENCE: u64 = 10 * MINUTE;

/// A client gives up a copy that is a minute behind. Less a second, which it may be behind anyway.
const TOO_OLD: u64 = 59 * TICKS_PER_SECOND;

/// The number of the hour that raids are signed up for, and the time it is, in milliseconds. The world
/// counts hours by a clock of its own, which a test sets; without `--raids` it stands still.
const HOUR: u32 = 500_000;
static NOW: AtomicU64 = AtomicU64::new(0);

fn clock() -> Duration {
    Duration::from_millis(NOW.load(Ordering::Relaxed))
}

struct Seat {
    name: String,
    team: u16,
    /// The hand on the sword: how it is held, and for how many more steps.
    fight: Option<(PlayerCommand, u32)>,
    client: Option<Client>,
    legs: Legs,
    news: Vec<Value>,
    /// Answers that nobody has asked for yet.
    answers: Vec<(u32, Option<String>)>,
    crash_at: u64,
    back_at: u64,
    lives: u32,
}

struct Stage {
    content: Arc<Content>,
    map: Arc<Map>,
    folder: PathBuf,
    server: Option<Server>,
    listen: SocketAddr,
    /// Ends when it is dropped.
    #[allow(dead_code)]
    relay: Option<Relay>,
    invitation: String,
    seats: Vec<Seat>,
    pace: Duration,
    faster: u32,
    next: Instant,
    rng: Rng,
    drop_every: u64,
    kill_every: u64,
    kill_at: u64,
    drops: u32,
    kills: u32,
    /// After so many of them everything could be compared with what was there before.
    compared: u32,
    steps_lost: u64,
    /// Copies of the factory that differed, and those that were only too old to go on with:
    /// after more than a minute without a line the client asks for a new one.
    wrong: u64,
    late: u64,
    /// The server takes its hours from `NOW`, which runs with the steps.
    raids: bool,
}

/// The usual limits count real seconds, and here many game seconds go into one.
fn limits(faster: u32) -> Limits {
    let usual = Limits::server();
    Limits {
        messages_per_second: usual.messages_per_second * faster,
        bytes_per_second: usual.bytes_per_second * faster,
        ..usual
    }
}

/// Some time around `every`, never at once.
fn some(rng: &mut Rng, every: u64) -> u64 {
    every / 4 + rng.below(every * 3 / 2)
}

/// A site as it is with nobody there. Who is online changes with a restart, as it should.
fn empty_site(server: &Server, site: SiteId) -> Vec<u8> {
    let (world, mut bytes) = (&server.game().world, Vec::new());
    world.factory().write_site(site, &mut bytes);
    let mut copy = Factory::new(world.content(), world.map().sites());
    if copy.read_site(world.content(), site, &mut Reader::new(&bytes)).is_ok() {
        for team in 0..4 {
            // Refused for a team that isn't there.
            let _ = copy.change(world.content(), site, &SiteChange::Online { team: TeamId(team), online: false });
        }
        bytes.clear();
        copy.write_site(site, &mut bytes);
    }
    bytes
}

/// Every machine, belt and item of all sites, and what everybody carries, or `None` for that while
/// something is made by hand: a restart sends people out of the game, and what they had in
/// work comes back to them.
fn facts(server: &Server) -> (StateHash, Option<String>) {
    let world = &server.game().world;
    let bytes: Vec<u8> = (0..world.map().sites()).flat_map(|s| empty_site(server, SiteId(s))).collect();
    let idle = world.players().items_in_work().is_empty();
    let bags = || world.players().all().map(|(_, p)| format!("{} {:?}", p.name, p.bag.slots())).collect();
    (StateHash::of(&bytes), idle.then(bags))
}

impl Stage {
    fn open(words: &[String]) -> Result<Self, String> {
        let after = |key: &str| words.iter().position(|w| w == key).and_then(|i| words.get(i + 1));
        let count = |key: &str, usual: u64| {
            after(key).map_or(Ok(usual), |w| w.parse().map_err(|_| format!("{key} is a number")))
        };
        let mut content = match after("--content") {
            Some(folder) => Content::load(Path::new(folder))?,
            None => ff_client_core::content()?,
        };
        for (key, value) in words.iter().zip(words.iter().skip(1)).filter(|(k, _)| *k == "--balance") {
            let (id, n) = value.split_once('=').ok_or(format!("{key} is id=number"))?;
            content.balance.insert(id.into(), n.parse().map_err(|_| format!("{value} has no number"))?);
        }
        let content = Arc::new(content);
        let raids = words.iter().any(|w| w == "--raids");
        NOW.store(u64::from(HOUR - 1) * 3_600_000, Ordering::Relaxed);
        let map = Arc::new(Map::test_map(&content));
        let folder = PathBuf::from(after("--folder").ok_or("--folder is missing")?);
        let faster = count("--faster", 60)?.clamp(1, 1000) as u32;
        let mut options = Options { new: Some(7), limits: limits(faster), ..Options::default() };
        if raids {
            options.clock = clock;
        }
        let server = Server::open(&folder, content.clone(), map.clone(), options)?;
        let line: Option<Profile> = match after("--line").map(String::as_str) {
            None => None,
            Some("home") => Some(HOME),
            Some("mobile") => Some(MOBILE),
            Some("awful") => Some(AWFUL),
            Some(other) => return Err(format!("{other} is no line")),
        };
        let (seed, by) = (count("--seed", 1)?, f64::from(faster));
        let relay = line.map(|p| {
            let quick = Profile { delay_ms: p.delay_ms / by, jitter_ms: p.jitter_ms / by, kbit_s: p.kbit_s * by, ..p };
            Relay::start(server.address(), quick, seed)
        });
        let mut invitation = server.invitation();
        if let Some(relay) = &relay {
            let proof = invitation.split_once('#').ok_or("no fingerprint")?.1;
            invitation = format!("{}#{proof}", relay.address);
        }
        let mut rng = Rng::new(seed, "stage");
        let kill_every = count("--kill", 0)? * MINUTE;
        Ok(Self {
            listen: server.address(),
            kill_at: if kill_every == 0 { u64::MAX } else { some(&mut rng, kill_every) },
            server: Some(server),
            seats: vec![],
            pace: STEP / faster,
            faster,
            next: Instant::now(),
            drop_every: count("--drop", 0)? * MINUTE,
            drops: 0,
            kills: 0,
            compared: 0,
            steps_lost: 0,
            wrong: 0,
            late: 0,
            raids,
            content,
            map,
            folder,
            relay,
            invitation,
            rng,
            kill_every,
        })
    }

    fn server(&self) -> &Server {
        self.server.as_ref().expect("there is always a server")
    }

    fn step_now(&self) -> u64 {
        self.server().game().world.step()
    }

    /// Friends in the team read out the code that lets a new player in.
    fn connect(&self, name: &str, team: u16) -> Result<Client, String> {
        let token = format!("the token of {name}, long enough");
        // Who comes back may pass anything, so nobody has to be there then.
        let code = self
            .seats
            .iter()
            .filter(|s| s.team == team)
            .find_map(|s| s.client.as_ref()?.join_code())
            .unwrap_or_default();
        let (content, map) = (self.content.clone(), self.map.clone());
        Client::connect_with_code(content, map, &self.invitation, name, TeamId(team), &token, code)
    }

    /// The power fails: nobody says goodbye, and nothing more is saved.
    fn kill(&mut self) -> Result<(), String> {
        let (step, before) = (self.step_now(), facts(self.server()));
        drop(self.server.take());
        // The socket closes a moment after its server.
        let patience = Instant::now() + Duration::from_secs(5);
        while std::net::UdpSocket::bind(self.listen).is_err() {
            if Instant::now() > patience {
                return Err(format!("{} is still taken", self.listen));
            }
            std::thread::sleep(Duration::from_millis(1));
        }
        let mut options = Options { listen: self.listen, limits: limits(self.faster), ..Options::default() };
        if self.raids {
            options.clock = clock;
        }
        let server = Server::open(&self.folder, self.content.clone(), self.map.clone(), options)?;
        let again = server.game().world.step();
        self.steps_lost += step.checked_sub(again).ok_or("the world came back from the future")?;
        if again == step {
            let after = facts(&server);
            if after.0 != before.0 || (before.1.is_some() && after.1 != before.1) {
                return Err(format!("the world is another one after the server came back at step {step}"));
            }
            self.compared += 1;
        }
        if !server.game().world.imbalance().is_empty() {
            return Err("items are missing after the server came back".into());
        }
        self.server = Some(server);
        self.kills += 1;
        Ok(())
    }

    /// One step for everybody.
    fn frame(&mut self) -> Result<(), String> {
        let now = self.step_now();
        // A log that is whole ends with a tick.
        if now >= self.kill_at && now.is_multiple_of(STEPS_PER_TICK) {
            self.kill()?;
            self.kill_at = now + some(&mut self.rng, self.kill_every);
        }
        NOW.fetch_add(STEP_US / 1000, Ordering::Relaxed);
        self.server.as_mut().ok_or("no server")?.step()?;
        let mut waiting = false;
        for i in 0..self.seats.len() {
            if self.seats[i].client.is_none() && now >= self.seats[i].back_at {
                let client = self.connect(&self.seats[i].name, self.seats[i].team)?;
                self.seats[i].client = Some(client);
            }
            if now >= self.seats[i].crash_at {
                let away = 300 + self.rng.below(MINUTE);
                let next = some(&mut self.rng, self.drop_every);
                let seat = &mut self.seats[i];
                seat.client = None;
                (seat.back_at, seat.crash_at, seat.lives) = (now + away, now + away + next, seat.lives + 1);
                self.drops += 1;
            }
            let content = self.content.clone();
            let seat = &mut self.seats[i];
            let Some(client) = &mut seat.client else { continue };
            if *client.state() == State::Playing {
                let me = client.me();
                let keys = seat.legs.step(me.pos, me.turn, me.on_ground, STEP);
                match &mut seat.fight {
                    Some((PlayerCommand::Fight { seen, .. }, left)) if *left > 0 => {
                        *seen = now + 1;
                        *left -= 1;
                        if let Some((command, _)) = &seat.fight {
                            client.send(command.clone());
                        }
                    }
                    _ => {
                        client.send(keys);
                    }
                }
            } else {
                waiting = true;
            }
            let copies = client.mirrors().iter().filter_map(|m| m.shown_tick).min();
            let before = client.differences();
            client.update(STEP_US);
            let more = client.differences() - before;
            if copies.is_some_and(|oldest| oldest + TOO_OLD < now / STEPS_PER_TICK) {
                self.late += more;
            } else {
                self.wrong += more;
            }
            for note in client.notes() {
                match note {
                    Note::Done { number } => seat.answers.push((number, None)),
                    Note::Refused { number, why } => {
                        let why = format!("{why:?}");
                        seat.answers.push((number, why.split([' ', '{']).next().map(Into::into)));
                    }
                    Note::NotKnown { number } => seat.answers.push((number, Some("NotKnown".into()))),
                    Note::Event(e) => seat.news.push(words::event(&content, &e)),
                    Note::Built { .. } | Note::Gone { .. } | Note::Door { .. } => {}
                }
            }
            if let State::Ended(why) = client.state() {
                return Err(format!("{} was sent away: {why}", seat.name));
            }
        }
        // A new connection takes real time, so the game shouldn't race on meanwhile.
        let pace = if waiting { self.pace.max(STEP / 20) } else { self.pace };
        self.next = (self.next + pace).max(Instant::now() - Duration::from_millis(5));
        std::thread::sleep(self.next.saturating_duration_since(Instant::now()));
        Ok(())
    }

    fn seat(&self, player: &Value) -> Result<usize, String> {
        let n = number(player)? as usize;
        if n < self.seats.len() {
            Ok(n)
        } else {
            Err("no such player".into())
        }
    }

    /// The client of a player, when it is in the game.
    fn here(&self, i: usize) -> Option<&Client> {
        self.seats[i].client.as_ref().filter(|c| *c.state() == State::Playing && !c.slots().is_empty())
    }

    fn until(&mut self, what: &str, mut so: impl FnMut(&mut Self) -> bool) -> Result<(), String> {
        let end = self.step_now() + PATIENCE;
        while !so(self) {
            if self.step_now() > end {
                return Err(format!("no {what} after ten minutes"));
            }
            self.frame()?;
        }
        Ok(())
    }

    /// Does the player see what is so on the server?
    fn sees(&self, i: usize, tick: u64) -> bool {
        let (Some(client), Some(id)) = (self.here(i), self.player(i)) else { return false };
        let world = &self.server().game().world;
        let Some(real) = world.players().get(id) else { return false };
        let same_bag = client.slots() == real.bag.slots();
        same_bag && client.mirrors().iter().all(|m| m.shown_tick.is_some_and(|t| t >= tick))
    }

    /// How many wishes of this player the server has answered, and the last answer. A new
    /// program of the same player goes on counting.
    fn told(&self, i: usize) -> (u32, Option<Answer>) {
        let person = self.server().game().person(&self.seats[i].name);
        person.map_or((0, None), |p| (p.done, p.answers.last().map(|a| a.answer.clone())))
    }

    fn player(&self, i: usize) -> Option<PlayerId> {
        self.server().game().person(&self.seats[i].name).map(|p| p.player)
    }

    /// Sends a wish and gives why it was refused. When the program dies in between, the player
    /// looks after coming back whether it was done, and wishes again if not.
    fn send(&mut self, i: usize, command: &PlayerCommand) -> Result<Option<String>, String> {
        loop {
            self.until("coming back", |s| s.here(i).is_some())?;
            let before = self.told(i).0;
            let (ticket, life) = {
                let seat = &mut self.seats[i];
                (seat.client.as_mut().ok_or("nobody is here")?.send(command.clone()), seat.lives)
            };
            let mut answer = None;
            self.until("answer", |s| {
                let seat = &mut s.seats[i];
                if let Some(k) = seat.answers.iter().position(|a| a.0 == ticket) {
                    answer = Some(seat.answers.remove(k).1);
                }
                answer.is_some() || seat.lives != life
            })?;
            if answer.is_none() {
                self.until("coming back", |s| s.here(i).is_some())?;
                // There is never more than one wish of a player under way.
                let (count, last) = self.told(i);
                answer = last.filter(|_| count > before).map(|a| match a {
                    Answer::Done {} => None,
                    Answer::Forgotten {} => Some("NotKnown".into()),
                    Answer::Refused { why } => format!("{why:?}").split([' ', '{']).next().map(Into::into),
                });
            }
            if let Some(answer) = answer {
                let tick = self.server().game().world.tick();
                self.until("sight of what was done", |s| s.sees(i, tick))?;
                return Ok(answer);
            }
        }
    }

    /// Is all of this so, as far as the player sees?
    fn so(&self, until: &Value) -> Result<bool, String> {
        let enough = |stacks: Value, name: &Value, amount: &Value| -> Result<bool, String> {
            let name = name.as_str().ok_or("an item has a name")?;
            Ok(stacks[name].as_u64().unwrap_or(0) >= u64::from(number(amount)?))
        };
        if let Some(n) = until.get("arrived") {
            let i = self.seat(n)?;
            if self.here(i).is_none() || !self.seats[i].legs.arrived() {
                return Ok(false);
            }
        }
        if let Some(b) = until.get("bag") {
            let Some(client) = self.here(self.seat(&b[0])?) else { return Ok(false) };
            return enough(words::stacks(&self.content, client.slots().iter().flatten()), &b[1], &b[2]);
        }
        Ok(true)
    }

    fn answer(&mut self, line: &str) -> Result<Value, String> {
        let ask: Value = serde_json::from_str(line).map_err(|e| e.to_string())?;
        let from = self.step_now();
        if let Some(name) = ask["join"].as_str() {
            let crash_at = if self.drop_every == 0 { u64::MAX } else { from + some(&mut self.rng, self.drop_every) };
            let team = if ask["team"].is_null() { 0 } else { number(&ask["team"])? as u16 };
            let client = Some(self.connect(name, team)?);
            let (legs, news, answers) = (Legs::default(), vec![], vec![]);
            let fight = None;
            self.seats.push(Seat {
                name: name.into(),
                team,
                fight,
                client,
                legs,
                news,
                answers,
                crash_at,
                back_at: 0,
                lives: 0,
            });
            let i = self.seats.len() - 1;
            self.until("welcome", |s| s.here(i).is_some())?;
            return Ok(json!({ "player": i }));
        }
        if !ask["wait"].is_null() {
            let single = [ask["until"].clone()];
            let any = ask["any"].as_array().map_or(&single[..], |a| &a[..]);
            for left in (0..=number(&ask["wait"])?).rev() {
                let mut hit = vec![];
                for (i, until) in any.iter().enumerate() {
                    if !until.is_null() && self.so(until)? {
                        hit.push(i);
                    }
                }
                if left == 0 || !hit.is_empty() {
                    return Ok(json!({ "waited": self.step_now() - from, "so": !hit.is_empty(), "hit": hit }));
                }
                self.frame()?;
            }
        }
        if let Some(seconds) = ask.get("hour_in") {
            NOW.store(u64::from(HOUR) * 3_600_000 - u64::from(number(seconds)?) * 1000, Ordering::Relaxed);
            return Ok(json!({ "hour": HOUR }));
        }
        if ask["restart"] == true {
            // A log that is whole ends with a tick.
            while !self.step_now().is_multiple_of(STEPS_PER_TICK) {
                self.frame()?;
            }
            self.kill()?;
            return Ok(json!({}));
        }
        if ask["raid"] == true {
            let world = &self.server().game().world;
            let raids = world.raids();
            let raided: Vec<u16> = (0..2).filter(|t| raids.is_raided(TeamId(*t))).collect();
            return Ok(json!({"raided": raided, "visitors": raids.visitors().count()}));
        }
        if let Some(entity) = ask.get("broken") {
            let broken = self.server().game().world.raids().is_broken(EntityId(number(entity)?));
            return Ok(json!({ "broken": broken }));
        }
        if let Some(n) = ask.get("drop") {
            let i = self.seat(n)?;
            let away = u64::from(number(&ask["steps"])?);
            let seat = &mut self.seats[i];
            (seat.client, seat.back_at, seat.lives) = (None, from + away, seat.lives + 1);
            self.drops += 1;
            return Ok(json!({}));
        }
        if let Some(hand) = ask.get("fight") {
            let i = self.seat(&ask["player"])?;
            let n = |k: &str| hand[k].as_i64().unwrap_or(0);
            let command = PlayerCommand::Fight {
                seen: from + 1,
                yaw: n("yaw") as i32,
                pitch: n("pitch") as i32,
                turn: n("turn") as u16,
                reach: 0,
                buttons: if hand["strike"] == true { POWER } else { 0 },
                right: Axis::new(0),
                forward: Axis::new(0),
            };
            self.seats[i].fight = Some((command, number(&hand["steps"])?));
            return Ok(json!({}));
        }
        if let Some(n) = ask.get("life") {
            let id = self.player(self.seat(n)?).ok_or("no such player")?;
            let hurt = self.server().game().world.fights().hurt(id);
            return Ok(json!({ "life": hurt.map_or(100_000, |h| h.life) }));
        }
        if let Some(places) = ask["ground"].as_array() {
            return words::ground(&self.map, places);
        }
        if ask["check"] == true {
            let world = &self.server().game().world;
            let name = |i| self.content.item(i).map(|i| &i.id);
            let wrong: Vec<Value> = world.imbalance().iter().map(|(i, n)| json!([name(*i), n.to_string()])).collect();
            return Ok(
                json!({"wrong items": wrong, "wrong copies": self.wrong, "copies too old": self.late, "drops": self.drops,
                             "kills": self.kills, "compared": self.compared, "steps lost": self.steps_lost}),
            );
        }
        let i = self.seat(&ask["player"])?;
        if let Some(what) = ask["send"].as_str() {
            let command = words::command(&self.content, what, &ask)?;
            let refused = self.send(i, &command)?;
            // Where it stands by the server and by its own copy: a refusal may come from a difference.
            let world = self.server().game().world.players();
            let real = self.player(i).and_then(|p| world.get(p)).map(|p| words::place(p.pos));
            let own = self.here(i).map(|c| words::place(c.me().pos));
            return Ok(json!({ "refused": refused, "waited": self.step_now() - from, "stands": [real, own] }));
        }
        if let Some(to) = ask["walk"].as_array() {
            let at = |i: usize| to.get(i).and_then(Value::as_f64).ok_or("walk needs [x, z]");
            self.seats[i].legs = Legs::to(at(0)?, at(1)?, ask["near"].as_f64().unwrap_or(2000.0));
            return Ok(json!({}));
        }
        self.until("coming back", |s| s.here(i).is_some())?;
        let client = self.here(i).ok_or("nobody is here")?;
        let c = &self.content;
        if let Some(unlock) = ask.get("wants") {
            let news = client.progress();
            let list: Vec<(ff_content::ItemId, u32)> = match unlock.as_str() {
                Some(name) => {
                    let id = c.find_unlock(name).ok_or(format!("{name} is unknown"))?;
                    let begun = news.begun.iter().find(|b| b.0 == id).map(|b| b.1.clone());
                    begun.unwrap_or_else(|| c.unlock(id).map_or(vec![], |u| u.cost.clone()))
                }
                None => news.delivery.iter().filter(|d| d.missing > 0).map(|d| (d.item, d.missing)).collect(),
            };
            let name = |i| c.item(i).map_or("?", |i| &i.id).to_owned();
            return Ok(Value::Object(list.iter().map(|&(i, n)| (name(i), json!(n))).collect()));
        }
        if ask["look"] == true {
            let things = client
                .building()
                .all()
                .map(|(e, b)| (e.0.to_string(), words::thing(c, &b.shape, 0, client.machine(e))));
            let mut seen = json!({
                "step": from,
                "pos": words::place(client.me().pos),
                "arrived": self.seats[i].legs.arrived(),
                "bag": words::stacks(c, client.slots().iter().flatten()),
                "things": things.collect::<serde_json::Map<_, _>>(),
                "deposits": words::deposits(c, &self.map),
                "unlocked": client.unlocks().iter().filter_map(|u| c.unlock(*u)).map(|u| &u.id).collect::<Vec<_>>(),
                "finished": client.progress().finished,
                "waited": self.step_now() - from,
            });
            seen["notes"] = Value::Array(std::mem::take(&mut self.seats[i].news));
            return Ok(seen);
        }
        Err("nothing I know".into())
    }

    /// Everybody leaves, the server stops in good order, and its files give the same world.
    fn finish(mut self) -> Result<(), String> {
        self.seats.clear();
        let server = self.server.take().ok_or("no server")?;
        server.stop()?;
        let first = Server::open(&self.folder, self.content.clone(), self.map.clone(), Options::default())?;
        if !first.game().world.imbalance().is_empty() {
            return Err("the last save doesn't add up".into());
        }
        Ok(())
    }
}

fn main() {
    let words: Vec<String> = std::env::args().skip(1).collect();
    let mut stage = Stage::open(&words).unwrap_or_else(|e| {
        eprintln!("{e}");
        std::process::exit(2);
    });
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines().map_while(Result::ok) {
        let back = stage.answer(&line).unwrap_or_else(|e| json!({ "wrong": e }));
        if writeln!(out, "{back}").and_then(|()| out.flush()).is_err() {
            return;
        }
    }
    if let Err(e) = stage.finish() {
        eprintln!("{e}");
        std::process::exit(1);
    }
}
