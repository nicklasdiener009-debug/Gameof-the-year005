//! What the engine reads: filled by a server connection or by the made-up land.

use crate::walker::Walker;
use ff_api::{
    Box3, BuildKind, Deposit, EntityId, Event, PlayerCommand, PlayerId, PortRef, Refusal, SiteId, Stack, TeamId,
};
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_building::{Building, Built, Plan, Shape};
use ff_content::{Amounts, Content, ItemId, MachineKind, Unlock, UnlockId};
use ff_protocol::Moving;
use ff_terrain::Map;
use std::collections::BTreeSet;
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
            on_ground: w.motion.up == 0 && w.motion.y == 0,
            turn: w.input.turn,
        }
    }

    pub fn show(&mut self, entity: EntityId, built: Built) {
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
    fn touch(&self, entity: EntityId, reach_mm: u64) -> Result<&Built, Refusal> {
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
            BuildKind::Structure { id } => c.structure(id).map(|s| s.size),
        };
        size.ok_or(Refusal::NoSuchThing {})
    }

    /// Checks something to build and says what it takes.
    pub fn plan(&self, command: &PlayerCommand) -> Result<Plan, Refusal> {
        let (content, land) = (&*self.content, &*self.land);
        match command {
            PlayerCommand::Place { kind, pos, turn } => {
                let space = Box3::standing(*pos, self.size(kind)?, turn.get());
                if space.distance(self.walker.pos) > BUILD_REACH_MM {
                    return Err(Refusal::TooFar {});
                }
                self.may(|u| match kind {
                    BuildKind::Machine { id } => u.machines.contains(id),
                    BuildKind::Junction { id } => u.transports.contains(id),
                    BuildKind::Structure { id } => u.structures.contains(id),
                })?;
                let feet = |o: &Other| Pos::new(o.feet[0] as i32, o.feet[1] as i32, o.feet[2] as i32);
                let mut bodies: Vec<Box3> = self.others.iter().map(|o| ff_players::body(feet(o))).collect();
                bodies.push(ff_players::body(self.walker.pos));
                let site = land.site_at(pos.x, pos.z);
                let plan = self.building.plan_block(content, land, &bodies, self.team, site, kind, *pos, turn.get())?;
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
        match command {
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
            PlayerCommand::Move { .. } | PlayerCommand::StopCrafting {} => {}
        }
        Ok(vec![])
    }

    pub fn site_of(&self, entity: EntityId) -> Option<SiteId> {
        self.building.get(entity).map(|b| b.site)
    }
}
