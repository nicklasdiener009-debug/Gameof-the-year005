//! Flasks and bombs of the team's own recipes, the vats that mix them, and the clouds they leave. Package D of
//! docs/plan/GEAR.md.

use super::World;
use crate::commands::Who;
use ff_api::{BrewAct, EntityId, Mix, PlayerId, Refusal, TeamId};
use ff_base::{wire_struct, Pos};
use std::collections::BTreeMap;

wire_struct! {
    pub struct Recipe { pub name: String, pub mix: Mix }
}

wire_struct! {
    #[derive(Default)]
    pub struct Vat {
        /// The page of the team's book that it mixes.
        pub page: Option<u8>,
        /// What it holds, and how many flasks of it.
        pub mix: Mix,
        pub made: u16,
    }
}

wire_struct! {
    /// A flask that flies or lies in wait, or the cloud it has left.
    pub struct Cloud {
        pub by: PlayerId,
        pub team: TeamId,
        pub mix: Mix,
        pub at: Pos,
        /// In millimetres a second. Only while it flies.
        pub speed: Pos,
        /// 0 flies, 1 lies in wait, 2 has burst.
        pub state: u8,
        pub until: u64,
    }
}

wire_struct! {
    #[derive(Default)]
    pub struct Brews {
        pub books: BTreeMap<TeamId, BTreeMap<u8, Recipe>>,
        pub vats: BTreeMap<EntityId, Vat>,
        pub clouds: Vec<Cloud>,
    }
}

impl World {
    pub fn brews(&self) -> &Brews {
        &self.brews
    }

    pub(super) fn brew_act(&mut self, _who: Who, act: &BrewAct) -> Result<(), Refusal> {
        match act {
            BrewAct::Write { .. }
            | BrewAct::Set { .. }
            | BrewAct::Fill { .. }
            | BrewAct::Throw { .. }
            | BrewAct::Lay { .. } => Err(Refusal::NotPossibleHere {}),
        }
    }

    pub(super) fn brew_step(&mut self) {}

    /// Whether somebody there stands in smoke.
    pub(super) fn in_smoke(&self, _pos: Pos) -> bool {
        false
    }

    /// A save holds only what this world can have.
    pub(crate) fn brews_fit(&self) -> bool {
        self.brews != Brews::default() && self.brews.clouds.iter().all(|c| c.state <= 2)
    }
}
