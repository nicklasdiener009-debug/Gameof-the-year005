//! One connection: what it may send, what it may see, and what it has been told already.

use crate::game::{Game, KEPT_ANSWERS};
use ff_animals::Gait;
use ff_api::{BuildKind, EntityId, Event, PlayerCommand, PlayerId, RouteStop, SiteChange, SiteId, Stack, TeamId};
use ff_base::{Pos, STEPS_PER_SECOND, STEPS_PER_TICK, TICKS_PER_SECOND};
use ff_content::ItemId;
use ff_players::Player;
use ff_protocol::{
    Answered, Body, CartSeen, CartTrip, Delivery, Mount, MountPlace, MoveInbox, Moving, Offer, OwnBody, Placed, Ride,
    RouteSeen, ServerMessage, Shape, TeamNews,
};
use std::collections::{BTreeMap, BTreeSet, VecDeque};

/// How far a team sees its own things, and those of others (starting values).
const OWN_SIGHT_MM: u64 = 300_000;
const SIGHT_MM: u64 = 80_000;
/// What is in sight goes out of it only this much farther away, so nothing flickers.
const MARGIN_MM: u64 = 20_000;
/// Looking around takes a while in a large world, so it is not done every tick. What is
/// newly built shows at once.
const LOOK_EVERY_TICKS: u64 = 10;
/// Commands a second, and how many may come at once.
const COMMANDS_PER_SECOND: u64 = 40;
const MOST_AT_ONCE: u64 = 40;
/// Kilometres of road are looked at for a route, so there may be 4 of them a second.
const ROUTE_COUNTS_AS: u64 = 10;
/// Nobody who keeps to `KEPT_ANSWERS` has more waiting.
const MOST_WAITING: usize = KEPT_ANSWERS;
/// Ticks between two parts of a snapshot, so that other messages get in between. About
/// 330 kB a second, and less on a line that is slower.
const PART_EVERY_TICKS: u64 = 2;
/// From so near one sees what is in the luggage of a stranger's horse that lies there. A
/// little more than hands reach.
const LOOK_INTO_MM: u64 = 10_000;
/// Where a horse stands is told again so often although nothing changed.
const PLACE_AGAIN_TICKS: u64 = TICKS_PER_SECOND;
/// Strangers learn this much of a cart's way, twice.
const GLIMPSE_TICKS: u64 = 3 * TICKS_PER_SECOND;
/// A site is sent anew at most this often.
const SITE_AGAIN_STEPS: u64 = 10 * STEPS_PER_SECOND;

/// A site this client computes along.
struct Mirrored {
    /// Parts of the snapshot that still have to go out.
    parts: VecDeque<ServerMessage>,
    since: u64,
}

/// What this client knows of a horse or hand cart.
struct Told {
    place: MountPlace,
    luggage: Option<Vec<(ItemId, u32)>>,
}

impl Mirrored {
    fn next_part(&mut self, tick: u64, room: bool) -> Option<ServerMessage> {
        (room && tick.is_multiple_of(PART_EVERY_TICKS)).then(|| self.parts.pop_front())?
    }
}

/// What happened in the last tick, for everybody.
#[derive(Default)]
pub struct News {
    /// Each with those who may know.
    pub events: Vec<(ff_api::Audience, Event)>,
    pub changes: Vec<(SiteId, u64, SiteChange)>,
    /// Sites with things of one team only.
    pub owners: BTreeMap<SiteId, TeamId>,
    /// States of sites somebody asked for in this tick.
    states: BTreeMap<SiteId, Vec<u8>>,
    /// How the teams of the guests are doing in this tick.
    teams: BTreeMap<TeamId, TeamNews>,
}

impl News {
    /// Everybody has been told. Who owns which site stays.
    pub fn forget(&mut self) {
        self.events.clear();
        self.changes.clear();
        self.states.clear();
        self.teams.clear();
    }

    fn team(&mut self, game: &Game, team: TeamId) -> &TeamNews {
        self.teams.entry(team).or_insert_with(|| team_news(game, team))
    }

    pub fn state(&mut self, game: &Game, site: SiteId) -> &[u8] {
        self.states.entry(site).or_insert_with(|| {
            let mut bytes = Vec::new();
            game.world.factory().write_site(site, &mut bytes);
            bytes
        })
    }
}

pub struct Guest {
    pub player: PlayerId,
    pub team: TeamId,
    pub name: String,
    pub moves: MoveInbox,
    waiting: VecDeque<(u32, PlayerCommand)>,
    /// The number of the last command that came in.
    last: u32,
    /// Counts in parts of a command, `STEPS_PER_SECOND` for each.
    allowance: u64,
    answers: Vec<Answered>,
    welcome: Option<ServerMessage>,
    seen: BTreeSet<EntityId>,
    mounts: BTreeMap<EntityId, Told>,
    carts: BTreeMap<EntityId, CartSeen>,
    routes: BTreeMap<EntityId, Vec<RouteStop>>,
    sites: BTreeMap<SiteId, Mirrored>,
    bag: Option<Vec<Option<Stack>>>,
    unlocks: usize,
    told: Option<TeamNews>,
}

fn team_news(game: &Game, team: TeamId) -> TeamNews {
    let (world, content) = (&game.world, game.world.content());
    let Some(t) = world.progress().team(team) else { return TeamNews::default() };
    let delivery = t.delivery(content).into_iter().map(|(item, all, missing)| Delivery { item, all, missing });
    let offers = world.progress().offers(content, team, world.tick()).unwrap_or_default();
    TeamNews {
        stage: t.stage(),
        finished: t.finished(),
        coins: t.coins(),
        delivery: delivery.collect(),
        begun: t.begun(content),
        offers: offers.iter().map(|o| Offer { item: o.item, price: o.price, left: o.left }).collect(),
    }
}

fn has_factory_part(shape: &ff_building::Shape) -> bool {
    !matches!(shape, ff_building::Shape::Block { kind: BuildKind::Structure { .. }, .. })
}

fn sight(own: bool) -> u64 {
    if own {
        OWN_SIGHT_MM
    } else {
        SIGHT_MM
    }
}

impl Guest {
    pub fn new(game: &Game, name: String, player: PlayerId, team: TeamId, welcome: ServerMessage) -> Self {
        Self {
            player,
            team,
            last: game.person(&name).map_or(0, |p| p.done),
            name,
            moves: MoveInbox::default(),
            waiting: VecDeque::new(),
            allowance: 0,
            answers: vec![],
            welcome: Some(welcome),
            seen: BTreeSet::new(),
            mounts: BTreeMap::new(),
            carts: BTreeMap::new(),
            routes: BTreeMap::new(),
            sites: BTreeMap::new(),
            bag: None,
            unlocks: 0,
            told: None,
        }
    }

    /// Takes in commands. An error breaks the rules and ends the connection.
    pub fn receive(&mut self, game: &Game, list: Vec<(u32, PlayerCommand)>) -> Result<(), &'static str> {
        for (number, command) in list {
            if number <= self.last {
                // Carried out before: the old answer. Still waiting: the answer will come.
                self.answers.extend(game.person(&self.name).and_then(|p| p.answer(number)).cloned());
                continue;
            }
            if Some(number) != self.last.checked_add(1) {
                return Err("The numbers of your game's commands don't follow each other.");
            }
            if self.waiting.len() >= MOST_WAITING {
                return Err("Your game sent too many commands.");
            }
            self.last = number;
            self.waiting.push_back((number, command));
        }
        // More answers than anybody can have asked for with sense.
        if self.answers.len() > 4 * KEPT_ANSWERS {
            return Err("Your game sent too many commands.");
        }
        Ok(())
    }

    /// The next command that may be carried out in this step.
    pub fn next_command(&mut self) -> Option<(u32, PlayerCommand)> {
        let counts = match self.waiting.front()? {
            (_, PlayerCommand::SetRoute { .. }) => ROUTE_COUNTS_AS,
            _ => 1,
        };
        self.allowance = self.allowance.checked_sub(counts * STEPS_PER_SECOND)?;
        self.waiting.pop_front()
    }

    /// Once a step.
    pub fn refill(&mut self) {
        self.allowance = (self.allowance + COMMANDS_PER_SECOND).min(MOST_AT_ONCE * STEPS_PER_SECOND);
    }

    pub fn answered(&mut self, answer: Answered) {
        self.answers.push(answer);
    }

    /// "My copy differs." True when the site will be sent again.
    pub fn ask_again(&mut self, site: SiteId, step: u64) -> bool {
        let old = self.sites.get(&site).is_some_and(|m| m.parts.is_empty() && step >= m.since + SITE_AGAIN_STEPS);
        if old {
            self.sites.remove(&site);
        }
        old
    }

    fn sees(&self, me: &Player, team: TeamId, pos: Pos, more: u64) -> bool {
        me.pos.within(pos, sight(team == self.team) + more)
    }

    /// Everything new for this client after a tick, in the order in which it must arrive.
    /// `room`: the line has taken most of what was sent before.
    pub fn tell(&mut self, game: &Game, news: &mut News, room: bool) -> Vec<ServerMessage> {
        let world = &game.world;
        let Some(me) = world.players().get(self.player) else { return vec![] };
        let tick = world.step() / STEPS_PER_TICK;
        let first = self.welcome.is_some();
        let mut out: Vec<ServerMessage> = self.welcome.take().into_iter().collect();
        if let Some(team) = world.progress().team(self.team).filter(|t| t.unlocked().len() != self.unlocks) {
            self.unlocks = team.unlocked().len();
            out.push(ServerMessage::Unlocks { list: team.unlocked().iter().copied().collect() });
        }
        let news_of_team = news.team(game, self.team);
        if self.told.as_ref() != Some(news_of_team) {
            self.told = Some(news_of_team.clone());
            out.push(ServerMessage::Team { news: news_of_team.clone() });
        }
        out.extend(ServerMessage::answers(std::mem::take(&mut self.answers)));
        let events = news.events.iter().filter(|(to, event)| self.may_know(game, me, to, event));
        out.extend(ServerMessage::events(events.map(|(_, e)| e.clone()).collect()));
        out.extend(self.look(
            game,
            me,
            news,
            first || (tick + u64::from(self.player.0)).is_multiple_of(LOOK_EVERY_TICKS),
        ));
        self.mirror(game, me, news, tick, room, &mut out);
        if self.bag.as_deref() != Some(me.bag.slots()) {
            self.bag = Some(me.bag.slots().to_vec());
            out.push(ServerMessage::Bag { slots: me.bag.slots().to_vec() });
        }
        self.look_at_mounts(game, me, tick, &mut out);
        self.look_at_carts(game, me, tick, &mut out);
        out.extend(self.bodies(game, me));
        out
    }

    fn may_know(&self, game: &Game, me: &Player, to: &ff_api::Audience, event: &Event) -> bool {
        use ff_api::Audience::*;
        match to {
            Player { player } => *player == self.player,
            Team { team } => *team == self.team,
            World {} => true,
            Place { pos } => {
                let by = match event {
                    Event::HorseDown { entity, .. } | Event::HorseUp { entity } => {
                        let team = game.world.animals().get(*entity).map(|m| m.team);
                        return self.sees(me, team.unwrap_or(TeamId(u16::MAX)), *pos, 0);
                    }
                    Event::Placed { by, .. } | Event::Removed { by, .. } => game.world.players().get(*by),
                    _ => None,
                };
                self.sees(me, by.map_or(TeamId(u16::MAX), |p| p.team), *pos, 0)
            }
        }
    }

    /// What came into sight and what went out of it.
    fn look(&mut self, game: &Game, me: &Player, news: &News, all: bool) -> impl Iterator<Item = ServerMessage> {
        let building = game.world.building();
        let distance = |e| building.distance(game.world.content(), e, me.pos).unwrap_or(u64::MAX);
        let (mut placed, mut removed) = (Vec::new(), Vec::new());
        let mut check = |entity: EntityId, built: Option<&ff_building::Built>| match built {
            None => {
                if self.seen.remove(&entity) {
                    removed.push(entity);
                }
            }
            Some(b) => {
                // A team knows all its cart yards, because routes go far.
                let far = if is_yard(game, b, self.team) { u64::MAX - MARGIN_MM } else { sight(b.team == self.team) };
                if self.seen.contains(&entity) {
                    if distance(entity) > far + MARGIN_MM {
                        self.seen.remove(&entity);
                        removed.push(entity);
                    }
                } else if distance(entity) <= far {
                    self.seen.insert(entity);
                    placed.push(shown(entity, b));
                }
            }
        };
        for (_, event) in &news.events {
            if let Event::Placed { entity, .. } | Event::Removed { entity, .. } = event {
                check(*entity, building.get(*entity));
            }
        }
        if all {
            building.all().for_each(|(entity, built)| check(entity, Some(built)));
        }
        ServerMessage::buildings(placed, removed)
    }

    /// Sites where this client sees something of its own team, and nobody else has built.
    fn mirror(
        &mut self,
        game: &Game,
        me: &Player,
        news: &mut News,
        tick: u64,
        room: bool,
        out: &mut Vec<ServerMessage>,
    ) {
        let building = game.world.building();
        // A yard far away is known, but nobody looks into it.
        let near = |e, b| {
            let far = building.distance(game.world.content(), e, me.pos).unwrap_or(u64::MAX);
            !is_yard(game, b, self.team) || far <= OWN_SIGHT_MM + MARGIN_MM
        };
        let own = |e: &EntityId| {
            building.get(*e).filter(|b| b.team == self.team && has_factory_part(&b.shape) && near(*e, b))
        };
        let mut wanted: BTreeSet<SiteId> = self.seen.iter().filter_map(own).map(|b| b.site).collect();
        wanted.retain(|s| news.owners.get(s) == Some(&self.team));
        for site in self.sites.keys().filter(|s| !wanted.contains(s)) {
            out.push(ServerMessage::SiteLeft { site: *site });
        }
        self.sites.retain(|s, _| wanted.contains(s));

        for (site, m) in &mut self.sites {
            let list = news.changes.iter().filter(|c| c.0 == *site).map(|(_, tick, c)| (*tick, c.clone())).collect();
            out.extend(ServerMessage::site_changes(*site, list));
            out.extend(m.next_part(tick, room));
        }
        for site in wanted {
            self.sites.entry(site).or_insert_with(|| {
                let parts = ServerMessage::site_snapshot(site, tick, news.state(game, site)).unwrap_or_default();
                let mut parts = VecDeque::from(parts);
                out.extend(parts.pop_front());
                Mirrored { parts, since: game.world.step() }
            });
            if tick.is_multiple_of(TICKS_PER_SECOND) {
                let hash = ff_base::StateHash::of(news.state(game, site));
                out.push(ServerMessage::SiteHash { site, tick, hash });
            }
        }
    }

    /// Horses and hand carts: new ones, their luggage, where they are, and which are gone.
    fn look_at_mounts(&mut self, game: &Game, me: &Player, tick: u64, out: &mut Vec<ServerMessage>) {
        let world = &game.world;
        let (mut new, mut places) = (Vec::new(), Vec::new());
        let mut before = std::mem::take(&mut self.mounts);
        for (entity, m) in world.animals().all() {
            let old = before.remove(&entity);
            if !self.sees(me, m.team, m.pos, if old.is_some() { MARGIN_MM } else { 0 }) {
                before.extend(old.map(|o| (entity, o)));
                continue;
            }
            let near = m.team == self.team || ff_animals::body(m.pos).distance(me.pos) <= LOOK_INTO_MM;
            let open = near && world.animals().may_open(entity, self.team).is_ok();
            let place = MountPlace {
                entity,
                pos: m.pos,
                heading: m.gait.heading,
                speed: m.gait.mm_per_s().clamp(i16::MIN.into(), i16::MAX.into()) as i16,
                rider: m.rider,
                rider_away: m.rider.and_then(|p| world.players().get(p)).is_some_and(|p| !p.here),
                health_pct: world.animals().health_pct(world.content(), entity),
                down: m.down > 0,
            };
            let told = Told { place, luggage: open.then(|| m.luggage.items().collect()) };
            let again = (tick + u64::from(entity.0)).is_multiple_of(PLACE_AGAIN_TICKS);
            let state = |t: &Told| (t.place.rider, t.place.rider_away, t.place.down);
            if old.as_ref().is_none_or(|o| o.luggage != told.luggage || state(o) != state(&told)) {
                new.push(Mount { kind: m.kind, team: m.team, place, luggage: told.luggage.clone() });
            } else if again || old.is_some_and(|o| o.place != place) {
                places.push(place);
            }
            self.mounts.insert(entity, told);
        }
        out.extend(ServerMessage::mounts(world.step(), new, before.into_keys().collect()));
        out.extend(ServerMessage::rides(world.step(), places));
    }

    /// Horse carts on routes. A cart on the road is told once, with the whole trip; others
    /// than its team get only the next few seconds of it, as long as they see it.
    fn look_at_carts(&mut self, game: &Game, me: &Player, tick: u64, out: &mut Vec<ServerMessage>) {
        let carts = game.world.carts();
        let mut before = std::mem::take(&mut self.routes);
        let mut new = Vec::new();
        for (entity, route) in carts.routes().filter(|(_, r)| r.team == self.team) {
            let old = before.remove(&entity).filter(|old| *old == route.stops);
            if old.is_none() {
                new.push(RouteSeen { entity, stops: route.stops.clone() });
            }
            self.routes.insert(entity, old.unwrap_or_else(|| route.stops.clone()));
        }
        out.extend(ServerMessage::routes(new, before.into_keys().collect()));

        let mut before = std::mem::take(&mut self.carts);
        let mut new = Vec::new();
        for (entity, cart) in carts.all() {
            let Some(team) = carts.route(cart.route).map(|r| r.team) else { continue };
            let own = team == self.team;
            let old = before.remove(&entity);
            let more = if old.is_some() { MARGIN_MM } else { 0 };
            if !own && !self.sees(me, team, carts.place(cart, tick, &**game.world.map()), more) {
                before.extend(old.map(|o| (entity, o)));
                continue;
            }
            // Players see a moment ago, so a glimpse begins before now.
            let begin = (tick - tick % GLIMPSE_TICKS).saturating_sub(GLIMPSE_TICKS);
            let seen = CartSeen {
                entity,
                kind: cart.kind,
                team,
                way: if own { carts.way(cart, 0, u64::MAX) } else { carts.way(cart, begin, begin + 3 * GLIMPSE_TICKS) },
                waits: own && carts.waits(cart),
                trip: own.then(|| CartTrip {
                    route: cart.route,
                    stop: cart.stop,
                    luggage: cart.luggage.items().collect(),
                }),
            };
            if old.as_ref() != Some(&seen) {
                new.push(seen.clone());
            }
            self.carts.insert(entity, seen);
        }
        out.extend(ServerMessage::carts(new, before.into_keys().collect()));
    }

    fn bodies(&self, game: &Game, me: &Player) -> impl Iterator<Item = ServerMessage> {
        let players = game.world.players();
        let near = players.all().filter(|(id, p)| *id != self.player && self.sees(me, p.team, p.pos, 0));
        let body = |(player, p): (PlayerId, &Player)| {
            let mut moving = if p.input.right == 0 && p.input.forward == 0 {
                Moving::STANDS
            } else if p.input.sprint {
                Moving::SPRINTS
            } else {
                Moving::WALKS
            };
            if players.motion(player).is_some_and(|m| m.up != 0 || m.y != 0) {
                moving = moving.and(Moving::IN_AIR);
            }
            Body { player, pos: p.pos, turn: p.input.turn, moving }
        };
        let m = players.motion(self.player).unwrap_or_default();
        let you = OwnBody { pos: me.pos, rest: (m.x, m.y, m.z), up: m.up, ride: ride(game, self.player) };
        ServerMessage::bodies(game.world.step(), self.moves.done(), you, near.map(body).collect())
    }
}

fn ride(game: &Game, player: PlayerId) -> Option<Ride> {
    let animals = game.world.animals();
    let entity = animals.held_by(player)?;
    let mount = animals.get(entity)?;
    let Gait { heading, speed, x, y, z, up } = mount.gait;
    Some(Ride { entity, kind: mount.kind, heading, speed, rest: (x, y, z), up })
}

fn is_yard(game: &Game, built: &ff_building::Built, team: TeamId) -> bool {
    let yard = game.world.content().find_machine(ff_animals::carts::YARD);
    matches!(built.shape, ff_building::Shape::Block { kind: BuildKind::Machine { id }, .. }
        if built.team == team && Some(id) == yard)
}

fn shown(entity: EntityId, built: &ff_building::Built) -> Placed {
    let shape = match built.shape.clone() {
        ff_building::Shape::Block { kind, pos, turn } => Shape::Block { kind, pos, turn },
        ff_building::Shape::Line { kind, from, to, points } => Shape::Line { kind, from, to, points },
    };
    Placed { entity, team: built.team, site: built.site, shape }
}

/// The sites on which only one team has machines, belts or shafts, with that team. The
/// state of a site shows what is in every chest, so nobody else may ever get it.
pub fn owners(game: &Game) -> BTreeMap<SiteId, TeamId> {
    let mut all: BTreeMap<SiteId, Option<TeamId>> = BTreeMap::new();
    for (_, b) in game.world.building().all().filter(|(_, b)| has_factory_part(&b.shape)) {
        let owner = all.entry(b.site).or_insert(Some(b.team));
        if *owner != Some(b.team) {
            *owner = None;
        }
    }
    all.into_iter().filter_map(|(site, team)| Some((site, team?))).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parts_wait_for_a_slow_line() {
        let parts = ServerMessage::site_snapshot(SiteId(1), 1, &[7; 100_000]).unwrap();
        let mut m = Mirrored { parts: parts.clone().into(), since: 0 };
        assert!((0..100).all(|tick| m.next_part(tick, false).is_none()));
        let sent: Vec<_> = (0..100).filter_map(|tick| Some((tick, m.next_part(tick, true)?))).collect();
        assert!(sent.iter().map(|(_, part)| part).eq(&parts));
        assert!(sent.windows(2).all(|two| two[1].0 - two[0].0 == PART_EVERY_TICKS));
    }
}
