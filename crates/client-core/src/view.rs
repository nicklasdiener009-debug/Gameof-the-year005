//! What the engine reads: filled by a server connection or by the made-up land.

use crate::walker::Walker;
use ff_api::{Box3, BuildKind, EntityId, Event, PlayerCommand, PlayerId, PortRef, Refusal, SiteId, Stack, TeamId};
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_building::{Building, Built, Plan, Shape};
use ff_content::{Amounts, Content, MachineKind};
use ff_protocol::Moving;
use ff_terrain::Map;
use std::sync::Arc;

/// How far hands reach, from the eyes to the nearest part of something (starting value).
pub const REACH_MM: u64 = 14_000;
const EYES_MM: i32 = 1600;

/// How the connection is.
#[derive(Clone, PartialEq, Eq, Debug)]
pub enum State {
    Connecting,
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
            notes: vec![],
        }
    }

    pub fn me(&self) -> Me {
        let w = &self.walker;
        let part = f64::from(w.part()) / 1000.0;
        let between = |a: i32, b: i32| f64::from(a) + (f64::from(b) - f64::from(a)) * part;
        let speed = |a: i32, b: i32| (b - a) * STEPS_PER_SECOND as i32;
        Me {
            player: self.player,
            feet: [between(w.before.x, w.pos.x), between(w.before.y, w.pos.y), between(w.before.z, w.pos.z)],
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

    pub fn count(&self, item: ff_content::ItemId) -> u32 {
        self.slots.iter().flatten().filter(|s| s.item == item).map(|s| s.amount).sum()
    }

    fn eyes(&self) -> Pos {
        self.walker.pos.plus(Pos::new(0, EYES_MM, 0))
    }

    /// Something of the own team, close enough to touch.
    pub fn touch(&self, entity: EntityId) -> Result<&Built, Refusal> {
        let built = self.building.get(entity).ok_or(Refusal::NoSuchThing {})?;
        if built.team != self.team {
            return Err(Refusal::NotYours {});
        }
        match self.building.distance(&self.content, entity, self.eyes()) {
            Some(far) if far <= REACH_MM => Ok(built),
            _ => Err(Refusal::TooFar {}),
        }
    }

    /// Checks something to build and says what it takes.
    pub fn plan(&self, command: &PlayerCommand) -> Result<Plan, Refusal> {
        let (content, land) = (&*self.content, &*self.land);
        match command {
            PlayerCommand::Place { kind, pos, turn } => {
                if !self.eyes().within(*pos, REACH_MM) {
                    return Err(Refusal::TooFar {});
                }
                let feet = |o: &crate::Other| Pos::new(o.feet[0] as i32, o.feet[1] as i32, o.feet[2] as i32);
                let mut bodies: Vec<Box3> = self.others.iter().map(|o| ff_players::body(feet(o))).collect();
                bodies.push(ff_players::body(self.walker.pos));
                let site = land.site_at(pos.x, pos.z);
                let plan = self.building.plan_block(content, land, &bodies, self.team, site, kind, *pos, *turn)?;
                self.deposit(kind, *pos)?;
                Ok(plan)
            }
            PlayerCommand::PlaceLine { kind, from, to, via } => {
                self.touch(from.entity)?;
                self.touch(to.entity)?;
                let plan = self.building.plan_line(content, land, self.team, *kind, *from, *to, via)?;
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
    pub fn deposit(&self, kind: &BuildKind, pos: Pos) -> Result<Option<ff_api::Deposit>, Refusal> {
        let BuildKind::Machine { id } = kind else { return Ok(None) };
        let machine = self.content.machine(*id).ok_or(Refusal::NoSuchThing {})?;
        if machine.kind != MachineKind::Extractor {
            return Ok(None);
        }
        let near = self.land.deposits().map(|(_, d)| d).filter(|d| machine.extracts.contains(&d.resource));
        let near = near.min_by_key(|d| d.pos.distance2(pos)).filter(|d| d.pos.within(pos, 5000));
        let place = near.ok_or(Refusal::NotPossibleHere {})?;
        let item = self.content.resource(place.resource).ok_or(Refusal::NoSuchThing {})?.item;
        Ok(Some(ff_api::Deposit { item, purity_pct: place.purity_pct }))
    }

    pub fn can(&self, command: &PlayerCommand) -> Result<Amounts, Refusal> {
        match command {
            PlayerCommand::Place { .. } | PlayerCommand::PlaceLine { .. } => {
                let cost = self.plan(command)?.cost;
                if cost.iter().any(|(item, n)| self.count(*item) < *n) {
                    return Err(Refusal::NotEnoughItems {});
                }
                return Ok(cost);
            }
            PlayerCommand::Put { entity, item, amount } => {
                self.touch(*entity)?;
                if self.count(*item) < *amount {
                    return Err(Refusal::NotEnoughItems {});
                }
            }
            PlayerCommand::Remove { entity }
            | PlayerCommand::SetRecipe { entity, .. }
            | PlayerCommand::SetSwitch { entity, .. }
            | PlayerCommand::Take { entity, .. } => {
                self.touch(*entity)?;
            }
            PlayerCommand::Mine { deposit } => {
                let place = self.land.deposit(*deposit).ok_or(Refusal::NoSuchThing {})?;
                if !place.pos.within(self.eyes(), REACH_MM) {
                    return Err(Refusal::TooFar {});
                }
            }
            _ => {}
        }
        Ok(vec![])
    }

    pub fn site_of(&self, entity: EntityId) -> Option<SiteId> {
        self.building.get(entity).map(|b| b.site)
    }
}
