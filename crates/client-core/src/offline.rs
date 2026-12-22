//! The made-up land: one player, no server. Building, walking and machines are the real
//! ones; what is easier than in the game is said in `lib.rs`.

use crate::view::{Note, State, View};
use crate::walker::Walker;
use ff_api::{Box3, BuildKind, EntityId, PlayerCommand, PlayerId, Refusal, SiteChange, SiteId, Stack, TeamId};
use ff_base::STEPS_PER_TICK;
use ff_building::Shape;
use ff_content::{Content, Form, TransportKind};
use ff_factory::Factory;
use std::collections::VecDeque;

/// A bag that never gets empty: this much of everything solid.
const PLENTY: u32 = 5000;

pub struct Offline {
    factory: Factory,
    step: u64,
    next_entity: u32,
    next_number: u32,
    waiting: VecDeque<(u32, PlayerCommand)>,
    part: f32,
}

fn plenty(content: &Content) -> Vec<Option<Stack>> {
    let solid = (0u16..).zip(&content.items).filter(|(_, i)| i.form == Form::Solid);
    solid.map(|(i, _)| Some(Stack { item: ff_content::ItemId(i), amount: PLENTY })).collect()
}

/// Ticks along a belt, with an item every 60 cm when it is full, as in the world.
fn travel(length_mm: u32, gap: u32) -> u32 {
    length_mm.saturating_mul(gap).div_ceil(600).max(gap)
}

impl Offline {
    pub fn new(view: &mut View) -> Self {
        view.state = State::Playing;
        view.player = Some(PlayerId(1));
        view.walker = Walker::at(view.land.start(TeamId(0)));
        view.slots = plenty(&view.content);
        view.unlocks = None;
        let first = (0u16..).zip(&view.content.stages).min_by_key(|(_, s)| s.order);
        view.progress.stage = ff_content::StageId(first.map_or(0, |(i, _)| i));
        let factory = Factory::new(&view.content, view.land.sites());
        Self { factory, step: 0, next_entity: 1, next_number: 1, waiting: VecDeque::new(), part: 0.0 }
    }

    pub fn send(&mut self, command: PlayerCommand) -> u32 {
        let number = self.next_number;
        self.next_number += 1;
        self.waiting.push_back((number, command));
        number
    }

    pub fn factory(&self) -> (&Factory, f32) {
        (&self.factory, self.part)
    }

    /// For measurements.
    #[cfg(test)]
    pub fn replace(&mut self, factory: Factory) {
        self.factory = factory;
    }

    pub fn moment(&self) -> (u64, f32) {
        (self.step / STEPS_PER_TICK, self.part)
    }

    pub fn update(&mut self, view: &mut View, microseconds: u64) {
        for _ in 0..view.walker.steps(microseconds) {
            while let Some((number, command)) = self.waiting.pop_front() {
                let done = self.run(view, command);
                view.notes.push(done.map_or_else(|why| Note::Refused { number, why }, |()| Note::Done { number }));
            }
            let View { walker, land, building, .. } = view;
            walker.step(land, building);
            self.step += 1;
            if self.step.is_multiple_of(STEPS_PER_TICK) {
                self.factory.tick(&view.content);
            }
        }
        let steps = (self.step % STEPS_PER_TICK) as f32 + view.walker.part() as f32 / 1000.0;
        self.part = steps / STEPS_PER_TICK as f32;
    }

    fn run(&mut self, view: &mut View, command: PlayerCommand) -> Result<(), Refusal> {
        view.can(&command)?;
        let one = |v: &View, e| Ok((v.site_of(e).ok_or(Refusal::NoSuchThing {})?, e));
        let (site, change) = match command {
            PlayerCommand::Place { .. } | PlayerCommand::PlaceLine { .. } => return self.build(view, &command),
            PlayerCommand::Remove { entity } => return self.remove(view, entity),
            PlayerCommand::SetRecipe { entity, recipe } => {
                let (site, entity) = one(view, entity)?;
                (site, SiteChange::SetRecipe { entity, recipe })
            }
            PlayerCommand::SetSwitch { entity, on } => {
                let (site, entity) = one(view, entity)?;
                (site, SiteChange::SetSwitch { entity, on })
            }
            PlayerCommand::SetDoor { entity, shut } => {
                view.set_door(entity, shut);
                return Ok(());
            }
            PlayerCommand::Take { entity, item, amount } => {
                let (site, entity) = one(view, entity)?;
                (site, SiteChange::Take { entity, item, amount })
            }
            PlayerCommand::Put { entity, item, amount } => {
                let (site, entity) = one(view, entity)?;
                (site, SiteChange::Put { entity, item, amount })
            }
            // The bag already holds everything, and nothing is locked.
            PlayerCommand::Mine { .. }
            | PlayerCommand::CraftByHand { .. }
            | PlayerCommand::StopCrafting {}
            | PlayerCommand::GiveForUnlock { .. }
            | PlayerCommand::GiveForStage { .. }
            | PlayerCommand::Sell { .. }
            | PlayerCommand::Buy { .. } => return Ok(()),
            // Nobody raids on the made-up land.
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
            PlayerCommand::Move { .. } => return Err(Refusal::Invalid {}),
        };
        self.factory.change(&view.content, site, &change).map(|_| ())
    }

    fn build(&mut self, view: &mut View, command: &PlayerCommand) -> Result<(), Refusal> {
        let plan = view.plan(command)?;
        let entity = EntityId(self.next_entity);
        let content = &view.content;
        let change = match &plan.built.shape {
            Shape::Block { kind: BuildKind::Machine { id }, pos, turn } => {
                let size = content.machine(*id).ok_or(Refusal::NoSuchThing {})?.size;
                let deposit = view.deposit(&BuildKind::Machine { id: *id }, &Box3::standing(*pos, size, *turn))?;
                Some(SiteChange::AddMachine { entity, kind: *id, deposit })
            }
            Shape::Block { kind: BuildKind::Junction { id }, .. } => {
                Some(SiteChange::AddJunction { entity, kind: *id })
            }
            Shape::Block { kind: BuildKind::Structure { .. }, .. } => None,
            Shape::Line { kind, from, to, .. } => {
                let t = content.transport(*kind).ok_or(Refusal::NoSuchThing {})?;
                Some(if t.kind == TransportKind::Shaft {
                    SiteChange::AddShaft { entity, kind: *kind, a: *from, b: *to }
                } else {
                    let gap = t.gap_ticks.max(1);
                    let travel = travel(plan.length_mm, gap);
                    SiteChange::AddBelt { entity, kind: *kind, from: *from, to: *to, travel, gap }
                })
            }
        };
        if let Some(change) = change {
            self.factory.change(content, plan.built.site, &change)?;
        }
        self.next_entity += 1;
        view.show(entity, plan.built);
        Ok(())
    }

    /// The lines that hang on it go first.
    fn remove(&mut self, view: &mut View, entity: EntityId) -> Result<(), Refusal> {
        for gone in view.building.removal(entity).into_iter().rev() {
            let site = view.site_of(gone).unwrap_or(SiteId(0));
            // Walls and floors are no part of the factory.
            let _ = self.factory.change(&view.content, site, &SiteChange::Remove { entity: gone });
            view.hide(gone);
        }
        Ok(())
    }
}
