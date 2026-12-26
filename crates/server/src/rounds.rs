//! Rounds: a team sets off from the home world, plays one round in a world of its own and
//! comes home. The ledger is the judge of what belongs to whom (docs/plan/INTERFACES.md
//! section 8).
//!
//! Everything here follows from what is saved: `pump` reads the home world, the rounds and
//! the ledger, and takes the next step of each trip. So after a crash, at any moment, it
//! goes on from where the disks are. Nothing is read out of a world before it is flushed.

use crate::files;
use crate::game::{is_visitor, Entry, Game};
use crate::guest::Guest;
use crate::place::Place;
use crate::server::{say, Client, Options, Server};
use ff_api::{Arrival, Piece, PlayerId, ServerCommand, Size, TeamId, TripId};
use ff_base::{StateHash, TICKS_PER_SECOND};
use ff_content::{Content, ItemId};
use ff_expeditions::{Rules, Settle};
use ff_ledger::{Asker, Ledger};
use ff_protocol::{End, LedgerAnswer, LedgerNo, LedgerRequest, Line, LineState, NamedGoods, ServerMessage};
use ff_save::{Head, LogReport, Recovery, Report, State, Store};
use ff_terrain::Map;
use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Arc;

/// Whoever isn't there by then, or whose group isn't whole, doesn't come in.
const TURN_AWAY_TICKS: u64 = 30 * TICKS_PER_SECOND;

/// The rounds of this server and what they need.
pub(crate) struct Rounds {
    folder: PathBuf,
    content: Arc<Content>,
    /// Destination packs by the hash carried by Ready and Welcome.
    maps: BTreeMap<StateHash, Arc<Map>>,
    rules: Option<Rules>,
    /// Connection grace for incomplete groups, always bounded by the saved round's join window.
    waiting_since: BTreeMap<(u64, TeamId), u64>,
    /// What the players of a team on its way have asked for. A server that dies before they arrive forgets it.
    wants: BTreeMap<(u64, TeamId), BTreeSet<u8>>,
    /// By the number of their world.
    pub places: BTreeMap<u64, Place>,
    /// Rounds that were given up.
    voided: BTreeSet<u64>,
    pub ledger: Option<Ledger>,
    build: [u8; 20],
}

fn name_of(id: u64) -> String {
    format!("{id:016x}")
}

pub(crate) fn named(content: &Content, goods: impl IntoIterator<Item = (ItemId, u64)>) -> NamedGoods {
    goods.into_iter().filter_map(|(i, n)| Some((content.item(i)?.id.clone(), n))).collect()
}

/// So many pieces alike may stand in one line of a list.
const MOST_ALIKE: u64 = 16;

/// Pieces of gear stand in the same lists as the goods, as `item@maker.left`, so that the ledger judges both at once.
pub(crate) fn add_pieces(goods: &mut NamedGoods, content: &Content, pieces: &[Piece]) {
    for p in pieces {
        if let Some(item) = content.item(p.item) {
            *goods.entry(format!("{}@{}.{}", item.id, p.maker.0, p.left)).or_default() += 1;
        }
    }
}

/// The goods and the pieces of a list. `None` when the content no longer has one of them.
pub(crate) fn numbered(content: &Content, list: &NamedGoods) -> Option<(BTreeMap<ItemId, u64>, Vec<Piece>)> {
    let (mut goods, mut pieces) = (BTreeMap::new(), vec![]);
    for (name, &n) in list {
        match name.split_once('@') {
            None => drop(goods.insert(content.find_item(name)?, n)),
            Some((id, about)) => {
                let (maker, left) = about.split_once('.')?;
                let maker = TeamId(maker.parse().ok()?);
                let piece = Piece { item: content.find_item(id)?, maker, left: left.parse().ok()? };
                pieces.extend(std::iter::repeat_n(piece, usize::try_from(n).ok().filter(|_| n <= MOST_ALIKE)?));
            }
        }
    }
    Some((goods, pieces))
}

/// What a home world does with a trip that has ended: the pieces first, then the goods.
pub(crate) fn coming_home(content: &Content, line: &Line, list: &NamedGoods) -> Option<Vec<ServerCommand>> {
    let (goods, pieces) = numbered(content, list)?;
    let (_, took) = numbered(content, &line.brought)?;
    let trip = line.trip;
    let mut commands = vec![];
    // also when none come back: then those it took are gone
    if !(took.is_empty() && pieces.is_empty()) {
        commands.push(ServerCommand::CarryPieces { trip, pieces });
    }
    commands.push(ServerCommand::TripEnded { trip, goods });
    Some(commands)
}

fn fail(what: &Path, why: impl std::fmt::Display) -> String {
    format!("{}: {why}", what.display())
}

impl Rounds {
    /// Opens the ledger and the rounds that are on disk. `home` has been recovered.
    pub fn open(folder: &Path, content: Arc<Content>, options: &Options, home: &Place) -> Result<Self, String> {
        let maps = options.round_maps.iter().map(|m| (StateHash::of(&m.to_pack()), m.clone())).collect();
        let mut new = Self {
            folder: folder.to_path_buf(),
            rules: if options.round_maps.is_empty() { None } else { Some(Rules::read(&content)?) },
            content,
            waiting_since: BTreeMap::new(),
            wants: BTreeMap::new(),
            maps,
            places: BTreeMap::new(),
            voided: Default::default(),
            ledger: None,
            build: options.build,
        };
        let away: Vec<(u64, TripId)> = home
            .game
            .world
            .trips()
            .map(|t| t.travellers().map(|(_, a)| (a.host, a.trip)).collect())
            .unwrap_or_default();
        let (ids, voided) = new.folders()?;
        new.voided = voided.iter().copied().collect();
        if new.maps.is_empty() {
            // With a lobby, those away with no round here are raiding another world.
            let in_rounds = |a: &(u64, TripId)| options.lobby.is_none() || ids.contains(&a.0);
            if away.iter().any(in_rounds) || !ids.is_empty() {
                return Err("players of this world are in a round: --round-map is missing".into());
            }
            return Ok(new);
        }
        for map in new.maps.values() {
            new.try_map(map)?;
        }
        new.open_ledger(home.world, !away.is_empty() || !ids.is_empty())?;
        for id in voided {
            new.void_in_ledger(id)?;
        }
        let go_back = options.accept_difference || options.recover_to.is_some();
        for id in ids {
            new.recover(id, options, away.iter().any(|a| a.0 == id), go_back)?;
        }
        for (host, trip) in away {
            let open =
                new.ledger.as_ref().and_then(|l| l.book().line(trip)).is_some_and(|l| l.state == LineState::Open {});
            if open && !new.places.contains_key(&host) {
                let path = new.path(host);
                if !go_back {
                    return Err(fail(&path, "a round with players in it is missing"));
                }
                new.void_in_ledger(host)?;
            }
        }
        Ok(new)
    }

    /// Is this the world of a round, and not another server's world?
    pub fn is_round(&self, id: u64) -> bool {
        self.places.contains_key(&id) || self.voided.contains(&id)
    }

    fn path(&self, id: u64) -> PathBuf {
        self.folder.join("rounds").join(name_of(id))
    }

    /// The rounds on disk, and those that were given up.
    fn folders(&self) -> Result<(Vec<u64>, Vec<u64>), String> {
        let all = self.folder.join("rounds");
        let (mut ids, mut voided) = (vec![], vec![]);
        let entries = match fs::read_dir(&all) {
            Ok(entries) => entries,
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok((ids, voided)),
            Err(e) => return Err(fail(&all, e)),
        };
        for entry in entries {
            let name = entry.map_err(|e| fail(&all, e))?.file_name();
            let Some(name) = name.to_str() else { continue };
            let (number, given_up) = match name.split_once('.') {
                Some((number, rest)) => (number, rest.starts_with("void")),
                None => (name, false),
            };
            let Ok(id) = u64::from_str_radix(number, 16) else { continue };
            if name.ends_with(".gone") {
                // It was over, and the server died while deleting it.
                let path = all.join(name);
                fs::remove_dir_all(&path).map_err(|e| fail(&path, e))?;
            } else if given_up {
                voided.push(id);
            } else if !name.contains('.') {
                ids.push(id);
            }
        }
        ids.sort_unstable();
        voided.sort_unstable();
        Ok((ids, voided))
    }

    /// A map on which no round can open is refused at the start, not when a team sets off.
    fn try_map(&self, map: &Arc<Map>) -> Result<(), String> {
        let mut game = Game::new(self.content.clone(), map.clone(), 0)?;
        let command = ServerCommand::OpenRound { size: Size::Solo {} };
        game.carry_out(&Entry::Server { command }).map_err(|w| format!("--round-map: no round can open on it: {w:?}"))
    }

    fn open_ledger(&mut self, home: u64, has_trips: bool) -> Result<(), String> {
        let copies = ["a", "b"].map(|c| self.folder.join("ledger").join(c));
        let disks = copies.each_ref().map(PathBuf::as_path);
        if copies.iter().all(|c| !c.join("ledger.log").exists()) {
            // An empty one would forget who is away with what.
            if has_trips {
                return Err(fail(&self.folder.join("ledger"), "the ledger is missing, and there are trips"));
            }
            for copy in &copies {
                files::make_private(copy)?;
            }
            Ledger::create(disks, home).map_err(|e| format!("the ledger: {e}"))?;
        }
        let (ledger, repaired) = Ledger::open(disks).map_err(|e| format!("the ledger: {e}"))?;
        if repaired != Default::default() {
            say(&format!("the ledger was mended: {repaired:?}"));
        }
        self.ledger = Some(ledger);
        Ok(())
    }

    fn recover(&mut self, id: u64, options: &Options, has_trips: bool, go_back: bool) -> Result<(), String> {
        let path = self.path(id);
        let make = |_: Head, sections: Vec<ff_base::Section>| {
            let map = match crate::game::destination(&sections)? {
                Some(hash) => self.maps.get(&hash),
                // Before destination selection, only the Abbey shipped. A single
                // custom pack still works with the original command line.
                None if self.maps.len() == 1 => self.maps.values().next(),
                None => self.maps.values().find(|m| m.site(ff_api::SiteId(0)).is_some_and(|s| s.id == "sunken_abbey")),
            }
            .ok_or("missing --round-map for saved round")?;
            Game::from_sections(self.content.clone(), map.clone(), sections)
        };
        // As for the home world: a round that comes out differently after an update goes on,
        // as long as nobody has left it yet.
        let how = Recovery {
            accept_other_build: options.accept_other_build,
            accept_difference: options.accept_difference,
            ..Recovery::new(self.build, self.content.hash)
        };
        let why = match ff_save::recover(&path, &how, make) {
            // Its first save was never finished, so nobody has set off to it.
            Err(ff_save::Error::NoSave) if !has_trips => return fs::remove_dir_all(&path).map_err(|e| fail(&path, e)),
            Err(e) => e.to_string(),
            Ok(old) if old.world() != id => "it is the folder of another world".into(),
            // Its goods are home already, but this replay may still have them here.
            Ok(old) if self.ended_elsewhere(id, old.report()) => {
                "it comes out differently, and trips to it have ended".into()
            }
            Ok(old) => match old.start() {
                Ok((game, store)) => {
                    let mut place = Place::new(id, game, store);
                    let epoch = place.store.epoch();
                    place
                        .carry_out(&Entry::Server { command: ServerCommand::Started { epoch } })?
                        .map_err(|w| fail(&path, format!("{w:?}")))?;
                    place.flush()?;
                    self.places.insert(id, place);
                    return Ok(());
                }
                Err(e) => e.to_string(),
            },
        };
        if !go_back {
            return Err(fail(&path, why));
        }
        say(&format!("given up: {}: {why}", path.display()));
        let mut aside = path.with_extension("void");
        let mut n = 1;
        while aside.exists() {
            n += 1;
            aside = path.with_extension(format!("void{n}"));
        }
        // The folder first: after a crash it is still known to be given up.
        fs::rename(&path, &aside).map_err(|e| fail(&path, e))?;
        self.void_in_ledger(id)
    }

    /// Has a replay that may not be what was played (another build, other content, another
    /// state) to do with trips that the ledger has already ended?
    fn ended_elsewhere(&self, host: u64, report: &Report) -> bool {
        let other =
            |l: &LogReport| l.head.as_ref().is_some_and(|h| (h.build, h.content) != (self.build, self.content.hash));
        let changed = report.differs.is_some() || report.logs.iter().any(other);
        let ended = |l: &Line| l.host == host && l.state != (LineState::Open {});
        changed && self.ledger.as_ref().is_some_and(|l| l.book().lines().any(ended))
    }

    fn void_in_ledger(&mut self, id: u64) -> Result<(), String> {
        let Some(ledger) = &mut self.ledger else { return Ok(()) };
        ledger.handle(Asker::Operator {}, &LedgerRequest::Void { host: id }).map_err(|e| format!("the ledger: {e}"))?;
        Ok(())
    }

    /// A new round, on disk before anybody sets off to it.
    fn create(&mut self, size: Size, hash: StateHash) -> Result<u64, String> {
        let Some(map) = self.maps.get(&hash) else { return Err("there is no map for rounds".into()) };
        let id = files::new_world_id(files::random());
        let path = self.path(id);
        files::make_private(&path)?;
        let mut game = Game::new(self.content.clone(), map.clone(), files::random())?;
        game.carry_out(&Entry::Server { command: ServerCommand::OpenRound { size } })
            .map_err(|w| format!("no round: {w:?}"))?;
        let sections = game.sections();
        let head = Head::new(game.step(), id, self.content.hash, &sections);
        let store = Store::create(&path, self.build, &head, &sections).map_err(|e| fail(&path, e))?;
        let mut place = Place::new(id, game, store);
        let epoch = place.store.epoch();
        place
            .carry_out(&Entry::Server { command: ServerCommand::Started { epoch } })?
            .map_err(|w| fail(&path, format!("{w:?}")))?;
        place.flush()?;
        self.places.insert(id, place);
        Ok(id)
    }
}

impl Server {
    /// Home trips reserve places immediately, even before the clients reconnect or the ledger answers.
    fn open_rounds(&self, team: TeamId, members: usize) -> BTreeMap<StateHash, u64> {
        let mut open = BTreeMap::new();
        let Some(rules) = &self.rounds.rules else { return open };
        let home = &self.home.game.world;
        for (&id, place) in &self.rounds.places {
            let world = &place.game.world;
            let Some(round) = world.round() else { continue };
            if place.game.members(team) != 0 {
                continue;
            }
            let mut pending = 0;
            let mut pending_teams = BTreeSet::new();
            for (player, away) in home.trips().into_iter().flat_map(|t| t.travellers()) {
                if away.host == id && !round.knows(away.trip) {
                    pending += 1;
                    if let Some(p) = home.players().get(player) {
                        pending_teams.insert(p.team);
                    }
                }
            }
            if pending_teams.contains(&team) || !round.fits(rules, world.tick(), members, pending) {
                continue;
            }
            // Each group needs its own entrance, including those still on the way.
            let entrances = world.map().places().iter().filter(|p| p.kind == "entrance").count();
            if round.groups() as usize + pending_teams.len() >= entrances {
                continue;
            }
            // Old saves have no hash section, but recovery uses the same configured pack.
            if let Some(hash) = place.game.destination.or_else(|| {
                self.rounds.maps.iter().find_map(|(&hash, map)| Arc::ptr_eq(map, world.map()).then_some(hash))
            }) {
                open.entry(hash).or_insert(id);
            }
        }
        open
    }

    /// At home: a team whose members who are online all want to, sets off together.
    pub(crate) fn set_off(&mut self) -> Result<(), String> {
        let mut teams: BTreeMap<TeamId, Vec<(PlayerId, Option<StateHash>, u8)>> = BTreeMap::new();
        for client in self.clients.values() {
            if let Client::Playing(g) = client {
                if g.at.is_none() {
                    teams.entry(g.team).or_default().push((g.player, g.ready, g.wants));
                }
            }
        }
        for (team, members) in teams {
            let open = self.open_rounds(team, members.len());
            let ready: Vec<PlayerId> = members.iter().filter(|m| m.1.is_some()).map(|m| m.0).collect();
            let destination = members.iter().find_map(|m| m.1);
            let why = destination.and_then(|hash| {
                if self.rounds.maps.is_empty() {
                    Some(ff_api::Refusal::NotPossibleHere {})
                } else if self.rounds.rules.as_ref().is_some_and(|r| members.len() > r.most_players) {
                    Some(ff_api::Refusal::NoRoom {})
                } else if !self.rounds.maps.contains_key(&hash) || members.iter().filter_map(|m| m.1).any(|h| h != hash)
                {
                    Some(ff_api::Refusal::Invalid {})
                } else {
                    members.iter().find_map(|m| self.home.game.world.may_depart(m.0).err())
                }
            });
            let size = match members.len() {
                1 => Some(Size::Solo {}),
                2 => Some(Size::Duo {}),
                3 | 4 => Some(Size::Squad {}),
                _ => None,
            };
            if let Some((size, hash)) = size.zip(destination).filter(|_| ready.len() == members.len() && why.is_none())
            {
                let host = match open.get(&hash) {
                    Some(&id) => id,
                    None => self.rounds.create(size, hash)?,
                };
                let home = self.home.world;
                // A client may say anything.
                let kinds = self.rounds.content.expedition_loot().map_or(0, |l| l.kinds().len());
                let wants = members.iter().map(|m| m.2).filter(|w| (1..=kinds).contains(&usize::from(*w)));
                // Mates of theirs may still be on the way there.
                self.rounds.wants.entry((host, team)).or_default().extend(wants);
                for (player, ..) in members {
                    let command = ServerCommand::Depart { player, home, host };
                    if let Err(why) = self.home.carry_out(&Entry::Server { command })? {
                        say(&format!("could not set off: {why:?}"));
                    }
                }
                continue;
            }
            let told = !ready.is_empty() || !open.is_empty();
            let party = ServerMessage::Party { ready, why, open: open.into_keys().collect() };
            for client in self.clients.values_mut() {
                if let Client::Playing(g) = client {
                    if g.at.is_none() && g.team == team && (told || g.party.is_some()) {
                        g.party = Some(party.clone());
                    }
                }
            }
        }
        Ok(())
    }

    /// Takes the next step of every trip. Called after the clients' messages of this
    /// tick were made, so they hear of what happens here only with the next ones.
    pub(crate) fn pump(&mut self) -> Result<(), String> {
        if self.rounds.ledger.is_none() {
            return Ok(());
        }
        let opens = self.home.game.world.trips().is_some_and(|t| t.to_open().next().is_some());
        let settles =
            self.rounds.places.values().any(|p| p.game.world.round().is_some_and(|r| r.to_settle().next().is_some()));
        if opens || settles {
            self.home.flush()?;
            for place in self.rounds.places.values_mut() {
                place.flush()?;
            }
        }
        if opens {
            self.open_trips()?;
        }
        self.follow_lines()?;
        self.settle_trips()?;
        self.admit()?;
        self.delete_done()
    }

    fn ask(&mut self, asker: u64, request: &LedgerRequest) -> Result<LedgerAnswer, String> {
        let ledger = self.rounds.ledger.as_mut().ok_or("there is no ledger")?;
        ledger.handle(Asker::World { id: asker }, request).map_err(|e| format!("the ledger: {e}"))
    }

    pub(crate) fn at_home(&mut self, command: ServerCommand) -> Result<(), String> {
        if let Err(why) = self.home.carry_out(&Entry::Server { command: command.clone() })? {
            say(&format!("refused at home: {command:?}: {why:?}"));
        }
        Ok(())
    }

    fn open_trips(&mut self) -> Result<(), String> {
        let world = &self.home.game.world;
        let content = world.content().clone();
        let abroad = |host| self.options.lobby.is_some() && !self.rounds.is_round(host);
        let opens: Vec<_> = world
            .trips()
            .into_iter()
            .flat_map(|t| t.to_open())
            .filter(|(_, a)| !abroad(a.host))
            .filter_map(|(player, a)| {
                Some((world.players().get(player)?.name.clone(), a.clone(), world.taken_pieces(a.trip).to_vec()))
            })
            .collect();
        let home = self.home.world;
        for (player, away, pieces) in opens {
            let mut goods = named(&content, away.goods.iter().map(|(i, n)| (*i, *n)));
            add_pieces(&mut goods, &content, &pieces);
            let request =
                LedgerRequest::Open { trip: away.trip, player, host: away.host, content: content.hash, goods };
            match self.ask(home, &request)? {
                LedgerAnswer::Now { .. } => {}
                // It was never opened and never will be.
                LedgerAnswer::No { why: LedgerNo::HostGone {} } => {
                    self.at_home(ServerCommand::TripEnded { trip: away.trip, goods: away.goods })?;
                }
                other => say(&format!("trip {:?} is not opened: {other:?}", away.trip)),
            }
        }
        Ok(())
    }

    /// What the ledger says of those who are away, taken home.
    fn follow_lines(&mut self) -> Result<(), String> {
        let Some(ledger) = &self.rounds.ledger else { return Ok(()) };
        let content = self.home.game.world.content();
        let mut commands = vec![];
        for (_, away) in self.home.game.world.trips().into_iter().flat_map(|t| t.travellers()) {
            let trip = away.trip;
            let Some(line) = ledger.book().line(trip) else { continue };
            let goods = match &line.state {
                LineState::Open {} => {
                    if away.stage == (ff_trips::Stage::Departing {}) {
                        commands.push(ServerCommand::TripOpened { trip });
                    }
                    continue;
                }
                LineState::Closed { home } => home,
                LineState::Cancelled {} => &line.brought,
                LineState::Void {} => &line.owns,
            };
            match coming_home(content, line, goods) {
                Some(more) => commands.extend(more),
                None => say(&format!("trip {trip:?} brings goods that this content does not know")),
            }
        }
        commands.into_iter().try_for_each(|c| self.at_home(c))
    }

    fn settle_trips(&mut self) -> Result<(), String> {
        let content = self.home.game.world.content().clone();
        let settles: Vec<(u64, TripId, Settle)> = self
            .rounds
            .places
            .iter()
            .filter_map(|(id, p)| Some((*id, p.game.world.round()?)))
            .flat_map(|(id, r)| r.to_settle().map(move |(t, s)| (id, t, s.clone())))
            .collect();
        for (host, trip, settle) in settles {
            let request = match settle {
                Settle::Close { home } => {
                    let mut goods = named(&content, home.into_iter().map(|(i, n)| (i, u64::from(n))));
                    if let Some(place) = self.rounds.places.get(&host) {
                        add_pieces(&mut goods, &content, place.game.world.carried_pieces(trip));
                    }
                    LedgerRequest::Close { trip, home: goods }
                }
                Settle::Cancel {} => LedgerRequest::Cancel { trip },
            };
            let done = match self.ask(host, &request)? {
                LedgerAnswer::Now { line } => line.state != (LineState::Open {}),
                // It ended in another way, and the line says how.
                LedgerAnswer::No { why: LedgerNo::Different {} } => true,
                // Never opened. Done once home no longer waits for it.
                LedgerAnswer::No { why: LedgerNo::Unknown {} } => {
                    !self.home.game.world.trips().is_some_and(|t| t.travellers().any(|(_, a)| a.trip == trip))
                }
                other => {
                    say(&format!("trip {trip:?} is not settled: {other:?}"));
                    false
                }
            };
            if done {
                let Some(place) = self.rounds.places.get_mut(&host) else { continue };
                let command = ServerCommand::Settled { trip };
                if let Err(why) = place.carry_out(&Entry::Server { command })? {
                    say(&format!("not settled: {why:?}"));
                }
            }
        }
        Ok(())
    }

    /// A group comes into its round when all of it is waiting at the door.
    fn admit(&mut self) -> Result<(), String> {
        let Some(rules) = &self.rounds.rules else { return Ok(()) };
        let world = &self.home.game.world;
        let mut groups = BTreeMap::new();
        for (player, away) in world.trips().into_iter().flat_map(|t| t.travellers()) {
            let Some(place) = self.rounds.places.get(&away.host) else { continue };
            let Some(round) = place.game.world.round() else { continue };
            let Some(p) = world.players().get(player) else { continue };
            if !round.knows(away.trip) {
                let now = place.game.world.tick();
                let since = self.rounds.waiting_since.entry((away.host, p.team)).or_insert(now);
                let expired = !round.open(rules, now) || now.saturating_sub(*since) >= TURN_AWAY_TICKS;
                groups
                    .entry((away.host, p.team))
                    .or_insert_with(|| (expired, vec![]))
                    .1
                    .push((p.name.clone(), away.trip));
            }
        }
        self.rounds.waiting_since.retain(|key, _| groups.contains_key(key));
        self.rounds.wants.retain(|key, _| groups.contains_key(key));
        for ((id, team), (expired, group)) in groups {
            if expired {
                for (_, trip) in &group {
                    self.turn_away(id, *trip)?;
                }
                continue;
            }
            let at_door = |name: &str| {
                self.clients.iter().find_map(|(c, client)| match client {
                    Client::Waiting(w) if w.name == name && !w.is_visitor() => Some((*c, w.clone())),
                    _ => None,
                })
            };
            let line = |trip| self.rounds.ledger.as_ref().and_then(|l| l.book().line(trip));
            let ready: Option<Vec<_>> = group
                .iter()
                .map(|(name, trip)| {
                    let line = line(*trip).filter(|l| l.state == LineState::Open {})?;
                    let (goods, pieces) = numbered(&self.rounds.content, &line.brought)?;
                    let goods: Option<BTreeMap<ItemId, u32>> =
                        goods.into_iter().map(|(i, n)| Some((i, u32::try_from(n).ok()?))).collect();
                    Some((at_door(name)?, *trip, goods?, pieces))
                })
                .collect();
            let Some(ready) = ready else { continue };
            let mut arrivals = vec![];
            for ((client, waiting), trip, goods, _) in &ready {
                if let Some(player) = self.join_round(id, waiting, team)? {
                    arrivals.push((*client, waiting.clone(), Arrival { trip: *trip, player, goods: goods.clone() }));
                }
            }
            let whole = arrivals.len() == ready.len();
            let ahead = self.home.game.world.ahead(team);
            let group = arrivals.iter().map(|a| a.2.clone()).collect();
            let Some(place) = self.rounds.places.get_mut(&id) else { continue };
            if let Some(command) = ahead {
                place.carry_out(&Entry::Server { command })?.map_err(|why| format!("a team's stage: {why:?}"))?;
            }
            if let Some(kinds) = self.rounds.wants.get(&(id, team)).filter(|k| !k.is_empty()) {
                let command = ServerCommand::TeamWants { team, kinds: kinds.iter().copied().collect() };
                place.carry_out(&Entry::Server { command })?.map_err(|why| format!("a team's wishes: {why:?}"))?;
            }
            for (_, trip, _, pieces) in ready.iter().filter(|r| !r.3.is_empty()) {
                let command = ServerCommand::CarryPieces { trip: *trip, pieces: pieces.clone() };
                place.carry_out(&Entry::Server { command })?.map_err(|why| format!("pieces: {why:?}"))?;
            }
            let admitted =
                whole && place.carry_out(&Entry::Server { command: ServerCommand::Admit { group } })?.is_ok();
            if !admitted {
                for (_, trip, ..) in &ready {
                    self.turn_away(id, *trip)?;
                }
                continue;
            }
            for (client, waiting, _) in arrivals {
                self.welcome(client, Some(id), &waiting, team);
            }
        }
        Ok(())
    }

    fn turn_away(&mut self, round: u64, trip: TripId) -> Result<(), String> {
        let Some(place) = self.rounds.places.get_mut(&round) else { return Ok(()) };
        if let Err(why) = place.carry_out(&Entry::Server { command: ServerCommand::TurnAway { trip } })? {
            say(&format!("not turned away: {why:?}"));
        }
        Ok(())
    }

    /// A round that nobody is in, comes to or waits for is shut in the ledger and deleted.
    fn delete_done(&mut self) -> Result<(), String> {
        let trips = self.home.game.world.trips();
        let done: Vec<u64> = self
            .rounds
            .places
            .iter()
            .filter(|(id, p)| {
                p.game
                    .world
                    .round()
                    .is_none_or(|r| r.inside_players().next().is_none() && r.to_settle().next().is_none())
                    && !trips.is_some_and(|t| t.travellers().any(|(_, a)| a.host == **id))
            })
            .map(|(id, _)| *id)
            .collect();
        for id in done {
            if self.ask(id, &LedgerRequest::Shut {})? != (LedgerAnswer::Shut { open: 0 }) {
                continue;
            }
            let there = |c: &Client| matches!(c, Client::Playing(g) if g.at == Some(id));
            let guests: Vec<_> = self.clients.iter().filter(|(_, c)| there(c)).map(|(c, _)| *c).collect();
            guests.into_iter().for_each(|c| self.part(c, "The round is over.", true, End::Crossing {}));
            if let Some(mut place) = self.rounds.places.remove(&id) {
                while place.store.wait_save().is_some() {}
            }
            let path = self.rounds.path(id);
            // In one step out of the way: half a folder would stop the next start.
            let gone = path.with_extension("gone");
            if let Err(e) = fs::rename(&path, &gone).and_then(|()| fs::remove_dir_all(&gone)) {
                say(&format!("a round that is over is still there: {}: {e}", path.display()));
            }
        }
        Ok(())
    }

    /// The players of this server who are inside a round.
    pub fn rounds(&self) -> impl Iterator<Item = (u64, &Game)> {
        self.rounds.places.iter().map(|(id, p)| (*id, &p.game))
    }

    /// The ledger of the trips, on a server with rounds.
    pub fn ledger(&self) -> Option<&Ledger> {
        self.rounds.ledger.as_ref()
    }

    /// Guests who are no longer in the world they play in have crossed over: home into a
    /// round, or out of a round. They have been told everything of this tick.
    pub(crate) fn cross_over(&mut self, at: Option<u64>) {
        let Some(place) = at.map_or(Some(&mut self.home), |id| self.rounds.places.get_mut(&id)) else { return };
        // Visitors from another world are told once the ledger has taken their trip back.
        let gone = |g: &Guest| {
            g.at == at && !is_visitor(&g.name) && place.game.world.players().get(g.player).is_none_or(|p| !p.here)
        };
        let gone: Vec<_> = self
            .clients
            .iter()
            .filter_map(|(id, c)| match c {
                Client::Playing(g) if gone(g) => Some((*id, g.player)),
                _ => None,
            })
            .collect();
        for (_, player) in &gone {
            place.news.doings.left(*player);
        }
        for (id, _) in gone {
            self.part(id, "You cross over.", true, End::Crossing {});
        }
    }
}
