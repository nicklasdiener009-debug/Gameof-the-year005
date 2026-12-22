//! One world: all parts together, driven only by commands. See docs/plan/INTERFACES.md.
//!
//! `lib.rs` holds the world and its clock, `commands.rs` what commands do, `mounts.rs`
//! those for horses and hand carts, `carts.rs` those for carts on routes, `state.rs` how a world is written and read, and the
//! proof that no item appears or vanishes.

mod carts;
mod commands;
mod mounts;
mod state;

pub use state::Balance;

use ff_animals::{Animals, Carts};
use ff_api::{Audience, Event, PlayerId, SiteChange, SiteId, Stack};
use ff_base::STEPS_PER_TICK;
use ff_building::Building;
use ff_content::{Content, ItemId, RecipeId};
use ff_factory::Factory;
use ff_players::{Done, Players};
use ff_progress::Progress;
use ff_terrain::Map;
use std::collections::BTreeMap;
use std::sync::Arc;

/// What a loaded world can't be: damaged, or made with something that no longer exists.
pub type LoadError = String;

#[derive(Clone)]
pub struct World {
    content: Arc<Content>,
    map: Arc<Map>,
    seed: u64,
    epoch: u32,
    step: u64,
    /// The next id for something built.
    next_entity: u32,
    progress: Progress,
    players: Players,
    building: Building,
    factory: Factory,
    animals: Animals,
    carts: Carts,
    balance: BTreeMap<ItemId, Balance>,
    /// Waiting to be taken by the server. Not part of the state.
    events: Vec<(Audience, Event)>,
    changes: Vec<(SiteId, u64, SiteChange)>,
}

impl World {
    /// Refused only for content in which a number is missing.
    pub fn new(content: Arc<Content>, map: Arc<Map>, seed: u64) -> Result<Self, LoadError> {
        let animals = Animals::new(ff_animals::Rules::new(&content)?);
        let carts = Carts::new(&content)?;
        let factory = Factory::new(&content, map.sites());
        Ok(Self {
            content,
            map,
            seed,
            epoch: 0,
            step: 0,
            next_entity: 1,
            progress: Progress::new(),
            players: Players::new(),
            building: Building::new(),
            factory,
            animals,
            carts,
            balance: BTreeMap::new(),
            events: vec![],
            changes: vec![],
        })
    }

    /// One step of a 60th of a second.
    pub fn advance(&mut self) {
        let carried = self.ride();
        // `Done` names only the products, so what each player is making is noted before.
        let ids = self.players.all().map(|(id, _)| id);
        let mut making: BTreeMap<PlayerId, RecipeId> =
            ids.filter_map(|id| self.players.crafting(id).next().map(|(recipe, _)| (id, recipe))).collect();
        for done in self.players.step(&self.content, &carried, &*self.map, &self.building) {
            match done {
                Done::Mined { player, item, amount } => {
                    self.count(|b| &mut b.gathered, &[(item, amount)]);
                    self.tell(player, Event::GotItems { item, amount });
                }
                Done::Crafted { player, item, amount } => {
                    // Removed, so that a recipe with two products counts its inputs once.
                    let content = Arc::clone(&self.content);
                    if let Some(recipe) = making.remove(&player).and_then(|r| content.recipe(r)) {
                        self.count(|b| &mut b.used, &recipe.inputs);
                    }
                    self.count(|b| &mut b.crafted, &[(item, amount)]);
                    self.tell(player, Event::Crafted { item, amount });
                }
            }
        }
        if (self.step + 1).is_multiple_of(STEPS_PER_TICK) {
            self.drive();
        }
        self.step += 1;
        if self.step.is_multiple_of(STEPS_PER_TICK) {
            self.factory.tick(&self.content);
        }
    }

    pub fn step(&self) -> u64 {
        self.step
    }
    /// Ticks the factories have computed.
    pub fn tick(&self) -> u64 {
        self.step / STEPS_PER_TICK
    }
    pub fn epoch(&self) -> u32 {
        self.epoch
    }

    /// Events since the last call, in order.
    pub fn take_events(&mut self) -> Vec<Event> {
        self.take_events_with_audience().into_iter().map(|(_, event)| event).collect()
    }
    /// The same events, each with those who may learn about it.
    pub fn take_events_with_audience(&mut self) -> Vec<(Audience, Event)> {
        std::mem::take(&mut self.events)
    }
    /// Factory changes since the last call, each with the last tick that ran before it.
    /// A copy of a site that applies them at the same ticks stays equal to the site.
    pub fn take_changes(&mut self) -> Vec<(SiteId, u64, SiteChange)> {
        std::mem::take(&mut self.changes)
    }

    /// The parts, to look at only.
    pub fn factory(&self) -> &Factory {
        &self.factory
    }
    pub fn building(&self) -> &Building {
        &self.building
    }
    pub fn players(&self) -> &Players {
        &self.players
    }
    pub fn animals(&self) -> &Animals {
        &self.animals
    }
    pub fn carts(&self) -> &Carts {
        &self.carts
    }
    pub fn progress(&self) -> &Progress {
        &self.progress
    }
    pub fn content(&self) -> &Arc<Content> {
        &self.content
    }
    pub fn map(&self) -> &Arc<Map> {
        &self.map
    }

    fn tell(&mut self, player: PlayerId, event: Event) {
        self.events.push((Audience::Player { player }, event));
    }

    fn count(&mut self, which: fn(&mut Balance) -> &mut u64, items: &[(ItemId, u32)]) {
        for (item, amount) in items {
            let sum = which(self.balance.entry(*item).or_default());
            *sum = sum.saturating_add(u64::from(*amount));
        }
    }
}

fn stacks(amounts: &[(ItemId, u32)]) -> impl Iterator<Item = Stack> + '_ {
    amounts.iter().map(|&(item, amount)| Stack { item, amount })
}
