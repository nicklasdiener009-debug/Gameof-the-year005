//! The own body: moves at once, with the server's own code.

use ff_api::{Box3, Solids};
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_building::Building;
use ff_players::{walk, Input, Motion};
use ff_terrain::Map;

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

/// Everything solid, but not what the body is inside of. That never happens on the server: a
/// wall was put up or a door shut there before we came, and we don't know yet that we were
/// stopped. Without this the body would jump on top of it until the server's word is here.
struct Around<'a> {
    land: &'a Map,
    building: &'a Building,
    body: Box3,
}

impl Solids for Around<'_> {
    fn solids(&self, area: &Box3, each: &mut dyn FnMut(&Box3)) {
        (self.land, self.building).solids(area, &mut |b| {
            if !b.overlaps(&self.body) {
                each(b);
            }
        });
    }
}

/// The difference halves in this time.
const HALF_US: f64 = 150_000.0;
/// Farther off than this, for example after a fall that we didn't know of: no gliding.
const GLIDE_MM: f64 = 3000.0;

/// What to add to the right place so that nothing jumps. Nothing if it is too far.
pub fn offset(drawn: [f64; 3], right: [f64; 3]) -> [f64; 3] {
    let off: [f64; 3] = std::array::from_fn(|i| drawn[i] - right[i]);
    let near = off.iter().map(|o| o * o).sum::<f64>() < GLIDE_MM * GLIDE_MM;
    off.map(|o| if near { o } else { 0.0 })
}

pub fn fade(offset: &mut [f64; 3], microseconds: u64) {
    let part = (-(microseconds as f64) / HALF_US).exp2();
    offset.iter_mut().for_each(|o| *o *= part);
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
        fade(&mut self.offset, microseconds);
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
        self.offset = offset(old, self.feet());
    }

    /// Goes one step and gives the input that was used for it.
    pub fn step(&mut self, land: &Map, building: &Building) -> Input {
        let used = self.input;
        self.before = self.pos;
        // Trees and rocks belong to the land, exactly as in the world.
        let around = Around { land, building, body: ff_players::body(self.pos) };
        walk(&mut self.pos, &mut self.motion, &used, land, &around);
        self.input.jump = false;
        used
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::Arc;

    #[test]
    fn trees_stop_the_own_body() {
        let content = Arc::new(crate::content().unwrap());
        let map = Map::from_pack(&content, include_bytes!("../../terrain/tests/golden.ffmap")).unwrap();
        let mut trees = vec![];
        let all = Box3 { low: Pos::new(-100_000, -99_000, -100_000), high: Pos::new(100_000, 99_000, 100_000) };
        map.solids(&all, &mut |b| trees.push(*b));
        let building = Building::new();
        let mut stopped = 0;
        for tree in trees.iter().take(50) {
            // From 3 m south straight to its middle.
            let (x, z) = (tree.low.x.midpoint(tree.high.x), tree.low.z - 3000);
            let mut w = Walker::at(map.land().on_ground(x, z));
            w.hold(Input { forward: 127, ..Input::default() });
            for _ in 0..200 {
                w.step(&map, &building);
                map.solids(&ff_players::body(w.pos), &mut |b| panic!("{:?} is inside {b:?}", w.pos));
            }
            stopped += u32::from(w.pos.z == tree.low.z - 300);
        }
        assert!(stopped > 10, "{stopped}");
    }
}
