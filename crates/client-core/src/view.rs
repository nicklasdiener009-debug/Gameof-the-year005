//! What the engine reads: filled by a server connection or by the made-up land.

use crate::walker::Walker;
use ff_animals::carts::{self, Built};
use ff_api::{
    Box3, BuildKind, Deposit, EntityId, Event, PlayerCommand, PlayerId, PortRef, Refusal, RouteStop, SiteId, Stack,
    TeamId,
};
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_building::{Building, Plan, Shape};
use ff_content::{Amounts, Content, ItemId, MachineKind, TransportId, Unlock, UnlockId};
use ff_protocol::{CartTrip, Moving};
use ff_terrain::Map;
use std::collections::{BTreeMap, BTreeSet};
use std::sync::Arc;

// The world has the last word on these; here they only let the ghost say it early. They
// must be those of `crates/world/src/commands.rs`.
const HAND_REACH_MM: u64 = 6000;
const BUILD_REACH_MM: u64 = 25_000;
const DEPOSIT_DEPTH_MM: u32 = 3000;

/// How the connection is.
#[derive(Clone, PartialEq, Eq, Debug)]
pub enum State {
    Connecting,
    /// Everything that is there from the beginning has arrived: body, bag, what is near.
    Playing,
    /// Over, and why, for a person to read.
    Ended(String),
}

/// What happened. The engine reads them once, in order.
#[derive(Clone, PartialEq, Eq, Debug)]
pub enum Note {
    /// Something built came into sight, or was just built.
    Built {
        entity: EntityId,
        team: TeamId,
        shape: Shape,
    },
    /// It is out of sight or gone.
    Gone {
        entity: EntityId,
    },
    /// The wish with this number was carried out.
    Done {
        number: u32,
    },
    /// It was not, and nothing has changed.
    Refused {
        number: u32,
        why: Refusal,
    },
    Event(Event),
}

/// The own body.
#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Me {
    /// `None` until the server has let us in.
    pub player: Option<PlayerId>,
    /// Where to draw the feet right now, in millimetres: x east, y up, z north.
    pub feet: [f64; 3],
    /// Where they are in the simulation, at the end of the last step.
    pub pos: Pos,
    /// Millimetres per second.
    pub speed: Pos,
    pub on_ground: bool,
    /// 1/65536 of a turn, clockwise from north.
    pub turn: u16,
    /// What the player rides or pushes. It is where the player is.
    pub riding: Option<EntityId>,
}

/// A horse or a hand cart.
#[derive(Clone, PartialEq, Debug)]
pub struct Vehicle {
    pub entity: EntityId,
    pub kind: TransportId,
    pub team: TeamId,
    /// Where to draw its feet or wheels right now, in millimetres.
    pub feet: [f64; 3],
    /// In the simulation, as far as we know.
    pub pos: Pos,
    /// 1/65536 of a turn, clockwise from north.
    pub heading: u16,
    /// Millimetres per second, below 0 when it goes back.
    pub speed: i32,
    pub rider: Option<PlayerId>,
    /// The rider dropped out: a teammate may take it over.
    pub rider_away: bool,
    pub health_pct: u8,
    /// It lies there. Everybody may open it, nobody can ride it.
    pub down: bool,
    /// `None` when it isn't ours to look into.
    pub luggage: Option<Vec<Stack>>,
}

/// A horse cart on a route, with its driver and horse.
#[derive(Clone, PartialEq, Debug)]
pub struct Cart {
    pub entity: EntityId,
    pub kind: TransportId,
    pub team: TeamId,
    /// Where to draw its wheels right now, in millimetres.
    pub feet: [f64; 3],
    pub heading: u16,
    /// Millimetres per second.
    pub speed: f64,
    /// It stands longer than it has to.
    pub waits: bool,
    /// For the own team: route, stop and load.
    pub trip: Option<CartTrip>,
}

/// Somebody else's body.
#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Other {
    pub player: PlayerId,
    pub feet: [f64; 3],
    pub turn: u16,
    pub moving: Moving,
}

pub struct View {
    pub content: Arc<Content>,
    pub land: Arc<Map>,
    pub state: State,
    pub player: Option<PlayerId>,
    pub team: TeamId,
    pub walker: Walker,
    pub others: Vec<Other>,
    /// All in sight, the own one included.
    pub vehicles: Vec<Vehicle>,
    pub carts: Vec<Cart>,
    /// Of the own team.
    pub routes: BTreeMap<EntityId, Vec<RouteStop>>,
    pub building: Building,
    pub slots: Vec<Option<Stack>>,
    /// What the team has unlocked. `None` on the made-up land: everything.
    pub unlocks: Option<BTreeSet<UnlockId>>,
    pub notes: Vec<Note>,
}

impl View {
    pub fn new(content: Arc<Content>, land: Arc<Map>) -> Self {
        Self {
            content,
            land,
            state: State::Connecting,
            player: None,
            team: TeamId(0),
            walker: Walker::default(),
            others: vec![],
            carts: vec![],
            routes: BTreeMap::new(),
            vehicles: vec![],
            building: Building::new(),
            slots: vec![],
            unlocks: Some(BTreeSet::new()),
            notes: vec![],
        }
    }

    pub fn me(&self) -> Me {
        let w = &self.walker;
        let speed = |a: i32, b: i32| (b - a) * STEPS_PER_SECOND as i32;
        Me {
            player: self.player,
            feet: w.feet(),
            pos: w.pos,
            speed: Pos::new(speed(w.before.x, w.pos.x), speed(w.before.y, w.pos.y), speed(w.before.z, w.pos.z)),
            on_ground: match &w.riding {
                Some(r) => r.gait.up == 0 && r.gait.y == 0,
                None => w.motion.up == 0 && w.motion.y == 0,
            },
            turn: w.input.turn,
            riding: w.riding.map(|r| r.entity),
        }
    }

    pub fn show(&mut self, entity: EntityId, built: ff_building::Built) {
        let (team, shape) = (built.team, built.shape.clone());
        if self.building.show(&self.content, entity, built) {
            self.notes.push(Note::Built { entity, team, shape });
        }
    }

    pub fn hide(&mut self, entity: EntityId) {
        if self.building.remove(&self.content, entity).is_some() {
            self.notes.push(Note::Gone { entity });
        }
    }

    pub fn count(&self, item: ItemId) -> u32 {
        self.slots.iter().flatten().filter(|s| s.item == item).map(|s| s.amount).sum()
    }

    pub fn unlocked(&mut self, list: &[UnlockId]) {
        self.unlocks = Some(list.iter().copied().collect());
    }

    /// Does something that the team has unlocked give this?
    fn may(&self, gives: impl Fn(&Unlock) -> bool) -> Result<(), Refusal> {
        let Some(have) = &self.unlocks else { return Ok(()) };
        let found = have.iter().filter_map(|u| self.content.unlock(*u)).any(gives);
        found.then_some(()).ok_or(Refusal::NotUnlocked {})
    }

    /// Something of the own team, close enough to touch.
    fn touch(&self, entity: EntityId, reach_mm: u64) -> Result<&ff_building::Built, Refusal> {
        let built = self.building.get(entity).ok_or(Refusal::NoSuchThing {})?;
        if built.team != self.team {
            return Err(Refusal::NotYours {});
        }
        match self.building.distance(&self.content, entity, self.walker.pos) {
            Some(far) if far <= reach_mm => Ok(built),
            _ => Err(Refusal::TooFar {}),
        }
    }

    fn size(&self, kind: &BuildKind) -> Result<Pos, Refusal> {
        let c = &self.content;
        let size = match *kind {
            BuildKind::Machine { id } => c.machine(id).map(|m| m.size),
            BuildKind::Junction { id } => c.transport(id).map(|t| t.size),
            BuildKind::Vehicle { .. } => return Err(Refusal::NotPossibleHere {}),
            BuildKind::Structure { id } => c.structure(id).map(|s| s.size),
        };
        size.ok_or(Refusal::NoSuchThing {})
    }

    /// Checks something to build and says what it takes.
    pub fn plan(&self, command: &PlayerCommand) -> Result<Plan, Refusal> {
        let (content, land) = (&*self.content, &*self.land);
        match command {
            PlayerCommand::Place { kind, pos, turn } => {
                let space = Box3::standing(*pos, self.size(kind)?, *turn);
                if space.distance(self.walker.pos) > BUILD_REACH_MM {
                    return Err(Refusal::TooFar {});
                }
                self.may(|u| match kind {
                    BuildKind::Machine { id } => u.machines.contains(id),
                    BuildKind::Junction { id } | BuildKind::Vehicle { id } => u.transports.contains(id),
                    BuildKind::Structure { id } => u.structures.contains(id),
                })?;
                let feet = |o: &Other| Pos::new(o.feet[0] as i32, o.feet[1] as i32, o.feet[2] as i32);
                let mut bodies: Vec<Box3> = self.others.iter().map(|o| ff_players::body(feet(o))).collect();
                bodies.push(ff_players::body(self.walker.pos));
                let ours = |v: &&Vehicle| v.team == self.team || v.rider.is_some();
                bodies.extend(self.vehicles.iter().filter(ours).map(|v| ff_animals::body(v.pos)));
                let site = land.site_at(pos.x, pos.z);
                let plan = self.building.plan_block(content, land, &bodies, self.team, site, kind, *pos, *turn)?;
                self.deposit(kind, &space)?;
                Ok(plan)
            }
            PlayerCommand::PlaceLine { kind, from, to, via } => {
                self.may(|u| u.transports.contains(kind))?;
                let plan = self.building.plan_line(content, land, self.team, *kind, *from, *to, via)?;
                let near = |end: &PortRef| {
                    let port = self.building.port(content, *end);
                    port.is_some_and(|p| p.pos.within(self.walker.pos, BUILD_REACH_MM))
                };
                if !near(from) && !near(to) {
                    return Err(Refusal::TooFar {});
                }
                if self.taken(*from) || self.taken(*to) {
                    return Err(Refusal::PortTaken {});
                }
                Ok(plan)
            }
            _ => Err(Refusal::Invalid {}),
        }
    }

    /// The own one is already where the player is.
    pub fn add_vehicle(&mut self, mut v: Vehicle) {
        match &self.walker.riding {
            Some(r) if r.entity == v.entity => {
                (v.feet, v.pos, v.rider) = (self.walker.feet(), self.walker.pos, self.player);
                (v.heading, v.speed, v.rider_away) = (r.gait.heading, r.gait.mm_per_s(), false);
            }
            // Got off a moment ago.
            _ if v.rider == self.player => v.rider = None,
            _ => {}
        }
        self.vehicles.push(v);
    }

    pub fn vehicle(&self, entity: EntityId) -> Option<&Vehicle> {
        self.vehicles.iter().find(|v| v.entity == entity)
    }

    /// Whether a horse or hand cart can be put here, and what it costs.
    fn new_vehicle(&self, kind: TransportId, pos: Pos) -> Result<Amounts, Refusal> {
        let known = self.content.transport(kind).ok_or(Refusal::NoSuchThing {})?;
        if ff_animals::body(pos).distance(self.walker.pos) > BUILD_REACH_MM {
            return Err(Refusal::TooFar {});
        }
        self.may(|u| u.transports.contains(&kind))?;
        if !ff_animals::is_mount(&self.content, kind) {
            return Err(Refusal::NotPossibleHere {});
        }
        let space = ff_animals::body(pos);
        let free = self.vehicles.iter().all(|v| !ff_animals::body(v.pos).overlaps(&space));
        if !free
            || !ff_animals::fits(pos, &*self.land, &self.building)
            || !ff_animals::free_way(self.walker.pos, pos, &self.building)
        {
            return Err(Refusal::Blocked {});
        }
        Ok(known.build_cost.clone())
    }

    /// The same for something to do with one that is there. `None` if it is no such thing.
    fn use_vehicle(&self, command: &PlayerCommand) -> Option<Result<(), Refusal>> {
        let (entity, reach) = match *command {
            PlayerCommand::Mount { entity } => (entity, ff_animals::HOLD_REACH_MM),
            PlayerCommand::Remove { entity } => (entity, BUILD_REACH_MM),
            PlayerCommand::Take { entity, .. } | PlayerCommand::Put { entity, .. } => (entity, HAND_REACH_MM),
            _ => return None,
        };
        let mount = matches!(command, PlayerCommand::Mount { .. });
        let Some(v) = self.vehicle(entity) else {
            return mount.then_some(Err(Refusal::NoSuchThing {}));
        };
        let hands = matches!(command, PlayerCommand::Take { .. } | PlayerCommand::Put { .. });
        let me = self.walker.pos;
        let far = if mount { v.pos.distance(me) } else { ff_animals::body(v.pos).distance(me) };
        Some(if v.team != self.team && !(hands && v.down) {
            Err(Refusal::NotYours {})
        } else if far > reach || mount && v.pos.y.abs_diff(me.y) > ff_animals::HOLD_HEIGHT_MM {
            Err(Refusal::TooFar {})
        } else if !hands && (v.down || v.rider.is_some() && !(mount && v.rider_away))
            || mount && self.walker.riding.is_some()
            || matches!(command, PlayerCommand::Remove { .. }) && v.health_pct < 100
        {
            Err(Refusal::Busy {})
        } else {
            match *command {
                PlayerCommand::Put { item, amount, .. } => self.hold(item, amount),
                PlayerCommand::Take { item, amount, .. } => {
                    let inside = v.luggage.iter().flatten().find(|s| s.item == item).map_or(0, |s| s.amount);
                    (inside >= amount).then_some(()).ok_or(Refusal::NotEnoughItems {})
                }
                _ => Ok(()),
            }
        })
    }

    /// The load of a cart, if it is ours and near enough.
    fn reach_cart(&self, cart: &Cart, reach: u64) -> Result<Vec<Stack>, Refusal> {
        let trip = cart.trip.as_ref().ok_or(Refusal::NotYours {})?;
        let [x, y, z] = cart.feet.map(|v| v as i32);
        let feet = Pos::new(x, y, z);
        // In a yard, the yard counts. News of leaving comes before it is seen.
        let yard = self.routes.get(&trip.route).and_then(|r| r.get(usize::from(trip.stop)));
        let far = match yard.filter(|s| cart.speed == 0.0 && Built::distance(self, s.yard, feet) == 0) {
            Some(stop) => Built::distance(self, stop.yard, self.walker.pos),
            None => feet.distance(self.walker.pos),
        };
        if far > reach {
            return Err(Refusal::TooFar {});
        }
        Ok(trip.luggage.iter().map(|&(item, amount)| Stack { item, amount }).collect())
    }

    /// Whether all of this fits into the bag. Costs nothing.
    fn room(&self, items: &[Stack]) -> Result<Amounts, Refusal> {
        ff_players::Bag::with_slots(self.slots.clone()).add(&self.content, items).map(|_| vec![])
    }

    /// A limit from the balance.
    fn most(&self, id: &str) -> usize {
        self.content.balance.get(id).map_or(0, |n| *n as usize)
    }

    /// The same for horse carts and their routes. `None` if it is about something else.
    fn use_carts(&self, command: &PlayerCommand) -> Option<Result<Amounts, Refusal>> {
        let near = |stops: &[RouteStop]| {
            let near = stops.iter().any(|s| Built::distance(self, s.yard, self.walker.pos) <= BUILD_REACH_MM);
            near.then_some(()).ok_or(Refusal::TooFar {})
        };
        let count = |route| self.carts.iter().filter(|c| c.trip.as_ref().is_some_and(|t| t.route == route)).count();
        let free = |route: &EntityId| {
            self.routes.get(route).ok_or(Refusal::NoSuchThing {})?;
            (count(*route) == 0).then_some(vec![]).ok_or(Refusal::Busy {})
        };
        Some(match command {
            PlayerCommand::SetRoute { route, stops } => (|| {
                if route.is_none() && self.routes.len() >= self.most("cart_routes_each_team") {
                    return Err(Refusal::NoRoom {});
                }
                if stops.iter().any(|s| s.only.is_some_and(|i| self.content.item(i).is_none())) {
                    return Err(Refusal::NoSuchThing {});
                }
                route.iter().try_for_each(|r| free(r).map(|_| ()))?;
                stops.iter().try_for_each(|s| self.yard(s.yard).map(|_| ()))?;
                near(stops)?;
                carts::plan(stops, self, &*self.land, &self.building).map(|_| vec![])
            })(),
            PlayerCommand::AssignCart { route, kind } => (|| {
                let known = self.content.transport(*kind).ok_or(Refusal::NoSuchThing {})?;
                if !carts::is_cart(&self.content, *kind) {
                    return Err(Refusal::NotPossibleHere {});
                }
                near(self.routes.get(route).ok_or(Refusal::NoSuchThing {})?)?;
                if count(*route) >= self.most("carts_each_route") {
                    return Err(Refusal::NoRoom {});
                }
                self.may(|u| u.transports.contains(kind))?;
                known.build_cost.iter().try_for_each(|(item, n)| self.hold(*item, *n))?;
                Ok(known.build_cost.clone())
            })(),
            PlayerCommand::Take { entity, item, amount } => {
                let cart = self.carts.iter().find(|c| c.entity == *entity)?;
                self.reach_cart(cart, HAND_REACH_MM).and_then(|load| {
                    let inside = load.iter().find(|s| s.item == *item).map_or(0, |s| s.amount);
                    if inside < *amount {
                        return Err(Refusal::NotEnoughItems {});
                    }
                    self.room(&[Stack { item: *item, amount: *amount }])
                })
            }
            PlayerCommand::Remove { entity } if self.routes.contains_key(entity) => free(entity),
            PlayerCommand::Remove { entity } => {
                if self.routes.values().flatten().any(|s| s.yard == *entity) {
                    return Some(Err(Refusal::Busy {}));
                }
                let cart = self.carts.iter().find(|c| c.entity == *entity)?;
                self.reach_cart(cart, BUILD_REACH_MM).and_then(|mut back| {
                    let cost = self.content.transport(cart.kind).into_iter().flat_map(|t| &t.build_cost);
                    back.extend(cost.map(|&(item, amount)| Stack { item, amount }));
                    self.room(&back)
                })
            }
            _ => return None,
        })
    }

    /// Does a line hang on this port already?
    fn taken(&self, port: PortRef) -> bool {
        self.building.removal(port.entity).iter().any(|e| match self.building.get(*e).map(|b| &b.shape) {
            Some(Shape::Line { from, to, .. }) => *from == port || *to == port,
            _ => false,
        })
    }

    /// What an extractor would dig out here. `None` for everything else.
    pub fn deposit(&self, kind: &BuildKind, space: &Box3) -> Result<Option<Deposit>, Refusal> {
        let BuildKind::Machine { id } = kind else { return Ok(None) };
        let machine = self.content.machine(*id).ok_or(Refusal::NoSuchThing {})?;
        if machine.kind != MachineKind::Extractor {
            return Ok(None);
        }
        let (low, high) = (space.low, space.high);
        let under = |p: Pos| {
            (low.x..high.x).contains(&p.x) && (low.z..high.z).contains(&p.z) && p.y.abs_diff(low.y) <= DEPOSIT_DEPTH_MM
        };
        let middle = Pos::new(low.x + (high.x - low.x) / 2, 0, low.z + (high.z - low.z) / 2);
        let fitting = self.land.deposits().filter(|(_, d)| under(d.pos) && machine.extracts.contains(&d.resource));
        let near = fitting.min_by_key(|(id, d)| (Pos { y: 0, ..d.pos }.distance2(middle), *id));
        let (_, ore) = near.ok_or(Refusal::NotPossibleHere {})?;
        let item = self.content.resource(ore.resource).ok_or(Refusal::NoSuchThing {})?.item;
        Ok(Some(Deposit { item, purity_pct: ore.purity_pct }))
    }

    fn hold(&self, item: ItemId, amount: u32) -> Result<(), Refusal> {
        (self.count(item) >= amount).then_some(()).ok_or(Refusal::NotEnoughItems {})
    }

    pub fn can(&self, command: &PlayerCommand) -> Result<Amounts, Refusal> {
        if let Some(answer) = self.use_carts(command) {
            return answer;
        }
        if let Some(answer) = self.use_vehicle(command) {
            return answer.map(|()| vec![]);
        }
        match command {
            PlayerCommand::Place { kind: BuildKind::Vehicle { id }, pos, .. } => {
                let cost = self.new_vehicle(*id, *pos)?;
                cost.iter().try_for_each(|(item, n)| self.hold(*item, *n))?;
                return Ok(cost);
            }
            PlayerCommand::Dismount {} => {
                return self.walker.riding.map(|_| vec![]).ok_or(Refusal::NotPossibleHere {});
            }
            // Answered above.
            PlayerCommand::Mount { .. } | PlayerCommand::SetRoute { .. } | PlayerCommand::AssignCart { .. } => {
                return Err(Refusal::NoSuchThing {});
            }
            PlayerCommand::Place { .. } | PlayerCommand::PlaceLine { .. } => {
                let cost = self.plan(command)?.cost;
                cost.iter().try_for_each(|(item, n)| self.hold(*item, *n))?;
                return Ok(cost);
            }
            PlayerCommand::Remove { entity } => {
                self.touch(*entity, BUILD_REACH_MM)?;
            }
            PlayerCommand::SetRecipe { entity, recipe } => {
                self.touch(*entity, HAND_REACH_MM)?;
                if let Some(recipe) = recipe {
                    self.may(|u| u.recipes.contains(recipe))?;
                }
            }
            PlayerCommand::SetSwitch { entity, .. } | PlayerCommand::Take { entity, .. } => {
                self.touch(*entity, HAND_REACH_MM)?;
            }
            PlayerCommand::Buy { market, .. } => {
                self.touch(*market, HAND_REACH_MM)?;
            }
            PlayerCommand::Put { entity, item, amount } | PlayerCommand::Sell { market: entity, item, amount } => {
                self.touch(*entity, HAND_REACH_MM)?;
                self.hold(*item, *amount)?;
            }
            PlayerCommand::GiveForUnlock { item, amount, .. } | PlayerCommand::GiveForStage { item, amount } => {
                self.hold(*item, *amount)?;
            }
            PlayerCommand::Mine { deposit } => {
                let ore = self.land.deposit(*deposit).ok_or(Refusal::NoSuchThing {})?;
                if !self.walker.pos.within(ore.pos, HAND_REACH_MM) {
                    return Err(Refusal::TooFar {});
                }
            }
            PlayerCommand::CraftByHand { recipe, .. } => self.may(|u| u.recipes.contains(recipe))?,
            PlayerCommand::Move { .. } => {}
        }
        Ok(vec![])
    }

    pub fn site_of(&self, entity: EntityId) -> Option<SiteId> {
        self.building.get(entity).map(|b| b.site)
    }
}

impl Built for View {
    fn yard(&self, entity: EntityId) -> Result<Pos, Refusal> {
        let built = self.building.get(entity).ok_or(Refusal::NoSuchThing {})?;
        if built.team != self.team {
            return Err(Refusal::NotYours {});
        }
        let yard = self.content.find_machine(carts::YARD);
        match built.shape {
            Shape::Block { kind: BuildKind::Machine { id }, pos, .. } if Some(id) == yard => Ok(pos),
            _ => Err(Refusal::NotPossibleHere {}),
        }
    }
    fn distance(&self, entity: EntityId, from: Pos) -> u64 {
        self.building.distance(&self.content, entity, from).unwrap_or(u64::MAX)
    }
}
