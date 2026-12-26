//! Springs that are wound by hand: gauntlet, greaves, crossbow, and hearts with a spring. Package C of docs/plan/GEAR.md.

use super::World;
use crate::commands::Who;
use crate::Piece;
use ff_api::{Refusal, WindAct};
use ff_base::wire_struct;

wire_struct! {
    /// Somebody winds a spring.
    #[derive(Copy)]
    pub struct Winding {
        pub piece: u16,
        /// The step at which the next turn is done.
        pub next: u64,
    }
}

impl World {
    pub(super) fn wind_act(&mut self, _who: Who, act: &WindAct) -> Result<(), Refusal> {
        match act {
            WindAct::Begin { .. } | WindAct::Stop {} | WindAct::Loose { .. } => Err(Refusal::NotPossibleHere {}),
        }
    }

    /// Whether there is a spring in this piece that can be wound. Until package C says which, those that are wound.
    pub(super) fn has_spring(&self, piece: &Piece) -> bool {
        piece.works.charge > 0
    }

    pub(super) fn wind_step(&mut self) {}
}
