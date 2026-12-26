//! The tool arm on the back, with a hook, a claw or a drill. Package C of docs/plan/GEAR.md.

use super::World;
use crate::commands::Who;
use ff_api::{ArmAct, EntityId, Refusal};
use ff_base::{wire_struct, Pos};
use ff_content::ItemId;

wire_struct! {
    #[derive(Default)]
    pub struct Arm {
        pub head: Option<ItemId>,
        /// Where the hook holds.
        pub hook: Option<Pos>,
        pub holds: Option<EntityId>,
        /// What it drills into, and since which step.
        pub drills: Option<(EntityId, u64)>,
    }
}

impl World {
    pub(super) fn arm_act(&mut self, _who: Who, act: &ArmAct) -> Result<(), Refusal> {
        match act {
            ArmAct::Head { .. }
            | ArmAct::Hook { .. }
            | ArmAct::Claw { .. }
            | ArmAct::Drill { .. }
            | ArmAct::LetGo {} => Err(Refusal::NotPossibleHere {}),
        }
    }

    pub(super) fn arm_step(&mut self) {}
}
