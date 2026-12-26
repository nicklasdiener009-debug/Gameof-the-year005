//! The pack hound: a machine on four legs that carries, warns and fetches. It never bites. Not to be mixed up with the
//! hounds of a kennel (`hounds.rs`). Package E of docs/plan/GEAR.md.

use super::World;
use crate::commands::Who;
use ff_api::{HoundAct, Order, PlayerId, Refusal, Stack};
use ff_base::{wire_struct, Pos};
use std::collections::BTreeMap;

wire_struct! {
    pub struct PackHound {
        /// The tag of the piece that it is.
        pub piece: u16,
        pub pos: Pos,
        pub turn: u16,
        pub order: Order,
        /// What it carries.
        pub pack: Vec<Stack>,
        /// The step at which its spring has run down.
        pub runs_until: u64,
    }
}

pub(crate) type PackHounds = BTreeMap<PlayerId, PackHound>;

impl World {
    /// Those that stand in the world, by their owners.
    pub fn pack_hounds(&self) -> &BTreeMap<PlayerId, PackHound> {
        &self.pack_hounds
    }

    pub(super) fn hound_act(&mut self, _who: Who, act: &HoundAct) -> Result<(), Refusal> {
        match act {
            HoundAct::Wake { .. } | HoundAct::Tell { .. } | HoundAct::Pack { .. } => Err(Refusal::NotPossibleHere {}),
        }
    }

    pub(super) fn hound_step(&mut self) {}

    /// A save holds only what this world can have.
    pub(crate) fn pack_hounds_fit(&self) -> bool {
        !self.pack_hounds.is_empty()
            && self.pack_hounds.iter().all(|(id, h)| self.fights.tagged(*id, h.piece).is_some())
    }
}
