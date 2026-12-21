//! The own body: moves at once, with the server's own code.

use ff_api::{Ground, Solids};
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_players::{walk, Input, Motion};

/// One step in the unit in which time is counted: microseconds times steps per second.
const STEP: u64 = 1_000_000;
/// After a long pause it does not try to catch up on everything.
const MOST_STEPS: u64 = 15;

#[derive(Default)]
pub struct Walker {
    pub pos: Pos,
    /// One step earlier, to draw in between.
    pub before: Pos,
    pub motion: Motion,
    pub input: Input,
    late: u64,
}

impl Walker {
    pub fn at(pos: Pos) -> Self {
        Self { pos, before: pos, ..Self::default() }
    }

    /// What the player holds down now. A short tap on jump doesn't get lost between steps.
    pub fn hold(&mut self, input: Input) {
        self.input = Input { jump: input.jump || self.input.jump, ..input };
    }

    /// Lets time pass, and says how many steps are due.
    pub fn steps(&mut self, microseconds: u64) -> u64 {
        self.late = (self.late + microseconds.min(STEP) * STEPS_PER_SECOND).min(STEP * MOST_STEPS);
        let due = self.late / STEP;
        self.late %= STEP;
        due
    }

    /// Way to the next step, 0 to 999.
    pub fn part(&self) -> u32 {
        (self.late * 1000 / STEP) as u32
    }

    /// Goes one step and gives the input that was used for it.
    pub fn step(&mut self, ground: &dyn Ground, solids: &dyn Solids) -> Input {
        let used = self.input;
        self.before = self.pos;
        walk(&mut self.pos, &mut self.motion, &used, ground, solids);
        self.input.jump = false;
        used
    }
}
