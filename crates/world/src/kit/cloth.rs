//! The cloth of a team: a pattern in two dyes, on armour, machines and goods. Package D of docs/plan/GEAR.md.

use super::World;
use crate::commands::Who;
use ff_api::{Cloth, ClothAct, EntityId, Refusal, TeamId, MOST_PATTERNS};
use ff_base::wire_struct;
use std::collections::{BTreeMap, BTreeSet};

wire_struct! {
    #[derive(Default)]
    pub struct Cloths {
        pub of: BTreeMap<TeamId, Cloth>,
        /// Machines, chests, carts and houses that have it on.
        pub dressed: BTreeSet<EntityId>,
    }
}

impl World {
    pub fn cloths(&self) -> &Cloths {
        &self.cloths
    }

    pub(super) fn cloth_act(&mut self, _who: Who, act: &ClothAct) -> Result<(), Refusal> {
        match act {
            ClothAct::Choose { .. } | ClothAct::Dress { .. } => Err(Refusal::NotPossibleHere {}),
        }
    }

    pub(super) fn cloth_step(&mut self) {}

    /// A save holds only what this world can have.
    pub(crate) fn cloths_fit(&self) -> bool {
        self.cloths != Cloths::default() && self.cloths.of.values().all(|c| c.pattern < MOST_PATTERNS)
    }
}
