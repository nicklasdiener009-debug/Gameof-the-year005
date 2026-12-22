//! What the engine reads: filled by a server connection or by the made-up land.

use crate::hands::Hands;
use crate::near::{around, Index};
use crate::walker::Walker;
use ff_api::{
    Box3, BuildKind, Deposit, EntityId, Event, PlayerCommand, PlayerId, PortRef, Refusal, SiteId, Stack, TeamId,
};
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_building::{Building, Built, Plan, Shape};
use ff_content::{Amounts, Content, ItemId, MachineKind, TransportId, Unlock, UnlockId};
use ff_hands::What;
use ff_protocol::{JoinCode, Moving, TeamNews};
use ff_terrain::Map;
use std::collections::BTreeSet;
use std::sync::Arc;

// The world has the last word on these; here they only let the ghost say it early. They
// must be those of `crates/world/src/commands.rs`.
const HAND_REACH_MM: u64 = 6000;
const BUILD_REACH_MM: u64 = 25_000;
const DEPOSIT_DEPTH_MM: u32 = 3000;
/// Nothing real is farther outside the map, higher or longer.
const MARGIN_MM: i64 = 100_000;
const HIGHEST_MM: i64 = 2_000_000;
const LONGEST_LINE_MM: u64 = 1_000_000;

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
    /// A door or gate has moved. New ones are open.
    Door {
        entity: EntityId,
        shut: bool,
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
    /// Nobody can say whether the wish with this number was carried out: the same player
    /// has played from another place meanwhile. It is not tried again.
    NotKnown {
        number: u32,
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
    pub team: TeamId,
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
    /// The same things to point at, and what the player holds.
    pub hands: Hands,
    /// Where to find machines and belts quickly.
    pub index: Index,
    pub slots: Vec<Option<Stack>>,
    /// What the team has unlocked. `None` on the made-up land: everything.
    pub unlocks: Option<BTreeSet<UnlockId>>,
    /// Coins, stage, deliveries and offers of the team.
    pub progress: TeamNews,
    /// Lets others into the team. Empty before the server has let us in, and without one.
    pub join_code: JoinCode,
    /// Counts the changes of `unlocks`, `progress` and `join_code`.
    pub learned: u64,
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
            hands: Hands::default(),
            index: Index::default(),
            slots: vec![],
            unlocks: Some(BTreeSet::new()),
            progress: TeamNews::default(),
            join_code: JoinCode::default(),
            learned: 0,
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
        let (team, site, shape) = (built.team, built.site, built.shape.clone());
        if !self.believable(&shape) {
            return;
        }
        self.hide(entity);
        if self.building.show(&self.content, entity, built) {
            self.index.add(&self.content, site, entity, &shape);
            let what = match shape.clone() {
                Shape::Block { kind, pos, turn } => What::Block { kind, pos, turn },
                Shape::Line { kind, from, to, points } => What::Line { kind, from, to, points },
            };
            self.hands.scene.add(&self.content, entity, what);
            self.notes.push(Note::Built { entity, team, shape });
        }
    }

    /// Farther out nothing can be, and sums would no longer fit their numbers.
    pub fn in_the_world(&self, p: Pos) -> bool {
        let edge = i64::from(self.land.land().corner_mm().unsigned_abs()) + MARGIN_MM;
        [p.x, p.y, p.z].iter().all(|v| i64::from(*v).abs() <= edge.max(HIGHEST_MM))
    }

    /// A hostile server could otherwise let us fill the memory with one endless belt.
    fn believable(&self, shape: &Shape) -> bool {
        let near = |p: &Pos| self.in_the_world(*p);
        match shape {
            Shape::Block { pos, .. } => near(pos),
            Shape::Line { points, .. } => {
                let long = around(points).is_some_and(|b| b.low.distance(b.high) > LONGEST_LINE_MM);
                points.iter().all(near) && !long
            }
        }
    }

    pub fn hide(&mut self, entity: EntityId) {
        if let Some(built) = self.building.get(entity) {
            self.index.remove(&self.content, entity, &built.shape);
            self.hands.scene.remove(entity);
            self.hands.grip.forget(entity);
        }
        if self.building.remove(&self.content, entity).is_some() {
            self.notes.push(Note::Gone { entity });
        }
    }

    pub fn set_door(&mut self, entity: EntityId, shut: bool) {
        if self.building.set_door(entity, shut) {
            self.notes.push(Note::Door { entity, shut });
        }
    }

    /// Everybody's body, as far as it is known here.
    fn bodies(&self) -> Vec<Box3> {
        let feet = |o: &Other| Pos::new(o.feet[0] as i32, o.feet[1] as i32, o.feet[2] as i32);
        let others = self.others.iter().map(feet);
        others.chain([self.walker.pos]).map(ff_players::body).collect()
    }

    pub fn count(&self, item: ItemId) -> u32 {
        self.slots.iter().flatten().filter(|s| s.item == item).map(|s| s.amount).sum()
    }

    pub fn unlocked(&mut self, list: &[UnlockId]) {
        self.unlocks = Some(list.iter().copied().collect());
        self.learned += 1;
    }

    pub fn team_news(&mut self, news: TeamNews) {
        self.progress = news;
        self.learned += 1;
    }

    pub fn join_code(&mut self, code: JoinCode) {
        self.join_code = code;
        self.learned += 1;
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
                let bodies = self.bodies();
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

    /// The price of a line of this way. For ghosts of lines that can't be built or aren't
    /// complete; the price that counts comes with the plan.
    pub fn line_price(&self, kind: TransportId, points: &[Pos]) -> Amounts {
        let Some(t) = self.content.transport(kind) else { return vec![] };
        let long: u64 = points.windows(2).map(|p| p[0].distance(p[1])).sum();
        let times = if t.cost_per_mm == 0 { 1 } else { long.div_ceil(t.cost_per_mm.into()) };
        let times = u32::try_from(times).unwrap_or(u32::MAX);
        t.build_cost.iter().map(|(item, n)| (*item, n.saturating_mul(times))).collect()
    }

    /// Like `can` for something to build, but with the price also when it is refused, if
    /// it is known.
    pub fn ask(&self, command: &PlayerCommand) -> (Result<(), Refusal>, Option<Amounts>) {
        match (self.plan(command), command) {
            (Ok(plan), _) => {
                let paid = plan.cost.iter().try_for_each(|(item, n)| self.hold(*item, *n));
                (paid, Some(plan.cost))
            }
            (Err(why), PlayerCommand::Place { kind, .. }) => {
                let cost = match *kind {
                    BuildKind::Machine { id } => self.content.machine(id).map(|m| m.build_cost.clone()),
                    BuildKind::Junction { id } => self.content.transport(id).map(|t| t.build_cost.clone()),
                    BuildKind::Structure { id } => self.content.structure(id).map(|s| s.build_cost.clone()),
                };
                (Err(why), cost)
            }
            (Err(why), _) => (Err(why), None),
        }
    }

    pub fn can(&self, command: &PlayerCommand) -> Result<Amounts, Refusal> {
        match command {
            PlayerCommand::Place { .. } | PlayerCommand::PlaceLine { .. } => {
                let (answer, cost) = self.ask(command);
                return answer.map(|()| cost.unwrap_or_default());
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
            PlayerCommand::SetDoor { entity, shut } => {
                self.touch(*entity, HAND_REACH_MM)?;
                self.building.may_set_door(*entity, *shut, &self.bodies())?;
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
            // Raids are not part of the world yet.
            PlayerCommand::SignUp { .. }
            | PlayerCommand::CancelSignUp {}
            | PlayerCommand::Damage { .. }
            | PlayerCommand::Steal { .. }
            | PlayerCommand::DropPart {}
            | PlayerCommand::PickUpPart {}
            | PlayerCommand::PlacePart { .. }
            | PlayerCommand::Cross { .. }
            | PlayerCommand::Exit {}
            | PlayerCommand::BeatTool { .. }
            | PlayerCommand::UseHomingStone {} => return Err(Refusal::NotPossibleHere {}),
        }
        Ok(vec![])
    }

    pub fn site_of(&self, entity: EntityId) -> Option<SiteId> {
        self.building.get(entity).map(|b| b.site)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// A server that lies must not make us fill the memory.
    #[test]
    fn endless_things_are_not_taken_in() {
        let content = Arc::new(crate::content().unwrap());
        let mut view = View::new(content.clone(), Arc::new(Map::test_map(&content)));
        let kind = content.find_transport("belt_1").unwrap();
        let port = PortRef { entity: EntityId(1), port: 0 };
        let far = Pos::new(i32::MAX, i32::MIN, i32::MAX);
        let mut line = |points: Vec<Pos>| {
            let shape = Shape::Line { kind, from: port, to: port, points };
            view.show(EntityId(9), Built { team: TeamId(0), site: SiteId(0), shape });
            view.building.get(EntityId(9)).is_some()
        };
        assert!(!line(vec![Pos::new(i32::MIN, 0, i32::MIN), far]));
        assert!(!line(vec![far, far]));
        assert!(!line(vec![Pos::new(-1_000_000, 0, 0), Pos::new(1_000_000, 0, 0)]));
        assert!(line(vec![Pos::new(0, 0, 0), Pos::new(9000, 0, 0)]));
    }

    /// The price beside an unfinished line is the one that the plan will ask for.
    #[test]
    fn lines_have_one_price() {
        let content = Arc::new(crate::content().unwrap());
        let mut view = View::new(content.clone(), Arc::new(Map::test_map(&content)));
        view.unlocks = None;
        let id = content.find_machine("chest").unwrap();
        for (n, z) in [(1, 0), (2, 20_000)] {
            let shape = Shape::Block { kind: BuildKind::Machine { id }, pos: Pos::new(-128_000, 5000, z), turn: 0 };
            view.show(EntityId(n), Built { team: TeamId(0), site: SiteId(0), shape });
        }
        view.walker = Walker::at(Pos::new(-128_000, 5000, 0));
        let port = |e, port| PortRef { entity: EntityId(e), port };
        for (kind, x) in [("belt_1", 0), ("belt_1", 3333), ("belt_2", 7777)] {
            let kind = content.find_transport(kind).unwrap();
            let via = [6000, 12_000].map(|z| Pos::new(-128_000 + x, 6000, z)).to_vec();
            let plan = view.plan(&PlayerCommand::PlaceLine { kind, from: port(1, 1), to: port(2, 0), via }).unwrap();
            let Shape::Line { points, .. } = &plan.built.shape else { panic!() };
            assert_eq!(view.line_price(kind, points), plan.cost);
        }
    }
}
