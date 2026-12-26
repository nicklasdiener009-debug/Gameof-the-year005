//! Plates that fall off, wear, and what pieces get used to. Package B of docs/plan/GEAR.md.

use super::World;
use crate::commands::Who;
use ff_api::{KeepAct, Refusal};

impl World {
    pub(super) fn keep_act(&mut self, _who: Who, act: &KeepAct) -> Result<(), Refusal> {
        match act {
            KeepAct::Plate { .. } | KeepAct::Mend { .. } => Err(Refusal::NotPossibleHere {}),
        }
    }
}
