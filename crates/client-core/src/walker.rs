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
    /// What is drawn is this far from what is right, in millimetres. It fades away, so a
    /// correction is never seen as a jerk.
    offset: [f64; 3],
}

/// The difference halves in this time.
const HALF_US: f64 = 60_000.0;
/// Farther off than this, for example after a fall that we didn't know of: no gliding.
const GLIDE_MM: f64 = 3000.0;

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
        let fade = (-(microseconds as f64) / HALF_US).exp2();
        self.offset.iter_mut().for_each(|o| *o *= fade);
        due
    }

    /// Way to the next step, 0 to 999.
    pub fn part(&self) -> u32 {
        (self.late * 1000 / STEP) as u32
    }

    /// Where to draw the feet.
    pub fn feet(&self) -> [f64; 3] {
        let part = self.late as f64 / STEP as f64;
        let between = |a: i32, b: i32| f64::from(a) + (f64::from(b) - f64::from(a)) * part;
        let (a, b, o) = (self.before, self.pos, self.offset);
        [between(a.x, b.x) + o[0], between(a.y, b.y) + o[1], between(a.z, b.z) + o[2]]
    }

    /// The body is really there, and what is drawn glides over to it.
    pub fn correct(&mut self, right: &Self) {
        let old = self.feet();
        (self.pos, self.before, self.motion) = (right.pos, right.before, right.motion);
        self.offset = [0.0; 3];
        let new = self.feet();
        let off = [old[0] - new[0], old[1] - new[1], old[2] - new[2]];
        if off.iter().map(|o| o * o).sum::<f64>() < GLIDE_MM * GLIDE_MM {
            self.offset = off;
        }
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
