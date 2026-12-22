//! Between the places of the world and those of a fight.
//!
//! The world counts whole millimetres from the middle of the map, x to the east and z to the north. A fight counts
//! 1/100 mm from its own middle, and x to the LEFT of somebody who looks along z. So x turns round on the way.
use crate::fight::{Event, Fight};
use crate::fighter::{Fighter, Input, HZ};
use crate::maths::{turn, v, MM, TURN, V3};
use crate::numbers::Rules;
use crate::walls::{Wall, STEP};
use ff_api::{Box3, Ground, Solids};
use ff_base::Pos;
use std::collections::BTreeSet;

/// A whole turn of the world.
const WHOLE: i64 = 65_536;
/// How far from its middle a fight can reach, in mm. A fighter's own numbers end at 200 m.
const REACH: i64 = 190_000;

/// Further out nothing of a fight can be: longer walls are cut there.
const CUT: i64 = (REACH + 60_000) * MM;
/// Half the width of what the feet of somebody need to stand on.
const FOOT_MM: i32 = 250;
/// Feet go up and down stairs by at most so much in a step, so that no blade jumps.
const STAIRS: i64 = 60 * MM;
/// The same as for walking, a second and a second.
const GRAVITY: i64 = 15_000 * MM;
const FASTEST_FALL: i64 = 50_000 * MM;

/// Is this land that rises too steeply to walk on, more than 45 degrees, for somebody who comes from below?
fn climbs(ground: &dyn Ground, at: Pos) -> bool {
    let rise = ground.height(at.x, at.z).saturating_sub(at.y);
    let h = |x: i32, z: i32| {
        let p = at.plus(Pos::new(x, 0, z));
        i64::from(ground.height(p.x, p.z))
    };
    let (x, z) = (h(100, 0) - h(-100, 0), h(0, 100) - h(0, -100));
    rise > 0 && (i64::from(rise) * MM > STEP || i128::from(x).pow(2) + i128::from(z).pow(2) > 205i128.pow(2))
}

/// Where in the world a fight takes place.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Field {
    pub middle: Pos,
}

impl Field {
    /// The rules for a fight in the open: without the small ring of the tests.
    pub fn rules(mut rules: Rules) -> Rules {
        rules.mv.arena_radius = REACH;
        rules
    }
    /// Is this place near enough to take part?
    pub fn holds(&self, at: Pos) -> bool {
        let (x, z) = self.away(at);
        let up = i64::from(at.y) - i64::from(self.middle.y);
        up.abs() <= REACH && x.abs() <= REACH && z.abs() <= REACH && x * x + z * z <= REACH * REACH
    }
    fn away(&self, at: Pos) -> (i64, i64) {
        (i64::from(at.x) - i64::from(self.middle.x), i64::from(at.z) - i64::from(self.middle.z))
    }
    /// Puts a fighter where a player of the world stands and looks. Too far from the middle, nothing changes and the
    /// answer is false.
    #[must_use]
    pub fn put(&self, fighter: &mut Fighter, at: Pos, looks: u16) -> bool {
        if !self.holds(at) {
            return false;
        }
        let (x, z) = self.away(at);
        (fighter.floor, fighter.fall) = ((i64::from(at.y) - i64::from(self.middle.y)) * MM, 0);
        fighter.x = -x * MM;
        fighter.z = z * MM;
        fighter.body = Self::angle(looks);
        true
    }
    /// Where the feet of a fighter are in the world, and where the body looks.
    pub fn stands(&self, fighter: &Fighter) -> (Pos, u16) {
        (self.place(v(fighter.x, fighter.floor, fighter.z)), Self::looks(fighter.body))
    }
    /// One step of a fight in the world: walls stop, and feet follow stairs, floors and the land.
    pub fn step(
        &self,
        fight: &mut Fight,
        rules: &Rules,
        ground: &dyn Ground,
        solids: &dyn Solids,
        input: &[Input],
    ) -> Vec<Event> {
        let before = fight.fighters.clone();
        let walls = self.walls(solids, &before);
        let events = fight.step(rules, &walls, input);
        for (f, was) in fight.fighters.iter_mut().zip(&before) {
            self.feet(f, was, ground, solids)
        }
        events
    }
    /// Puts the feet on what carries them, as in walking: up stairs, down again, and falling from an edge.
    pub fn feet(&self, f: &mut Fighter, was: &Fighter, ground: &dyn Ground, solids: &dyn Solids) {
        let mut at = self.stands(f).0;
        if !ground.inside(at.x, at.z) || climbs(ground, at) {
            (f.x, f.z) = (was.x, was.z);
            at = self.stands(f).0;
        }
        let mut top = ground.height(at.x, at.z);
        let highest = at.y.saturating_add((STEP / MM) as i32);
        // deep enough for the fastest fall in one step
        let low = Pos::new(-FOOT_MM, -1000, -FOOT_MM);
        let area = Box3 { low: at.plus(low), high: Pos::new(FOOT_MM, 0, FOOT_MM).plus(Pos { y: highest, ..at }) };
        solids.solids(&area, &mut |solid| {
            if solid.high.y <= highest {
                top = top.max(solid.high.y)
            }
        });
        let top = ((i64::from(top) - i64::from(self.middle.y)) * MM).clamp(-REACH * MM, REACH * MM);
        if top >= f.floor {
            f.floor = top.min(f.floor + STAIRS);
            f.fall = 0;
        } else if f.fall == 0 && f.floor - top <= STEP {
            f.floor = top.max(f.floor - STAIRS);
        } else {
            f.fall = (f.fall + GRAVITY / HZ).min(FASTEST_FALL);
            f.floor -= f.fall / HZ;
            if f.floor <= top {
                (f.floor, f.fall) = (top, 0)
            }
        }
    }
    /// A place of the fight, such as where a blow landed, in the world.
    pub fn place(&self, p: V3) -> Pos {
        // to the nearest millimetre
        let mm = |n: i64| ((n + MM / 2).div_euclid(MM)).clamp(i64::from(i32::MIN), i64::from(i32::MAX)) as i32;
        self.middle.plus(Pos::new(mm(-p.x), mm(p.y), mm(p.z)))
    }
    /// Everything solid that these fighters can touch in the next step, each once and always in the same order.
    pub fn walls(&self, solids: &dyn Solids, fighters: &[Fighter]) -> Vec<Wall> {
        let room = Pos::new(3000, 4000, 3000);
        let mut found = BTreeSet::new();
        for f in fighters {
            let at = self.stands(f).0;
            let area = Box3 { low: at.plus(Pos::new(-room.x, -1000, -room.z)), high: at.plus(room) };
            solids.solids(&area, &mut |solid| {
                found.extend(self.wall(solid));
            });
        }
        found.into_iter().collect()
    }
    /// Only the part near the fight, and nothing for a box without any room in it.
    fn wall(&self, solid: &Box3) -> Option<Wall> {
        let (low, high) = (self.away(solid.low), self.away(solid.high));
        let up = |y: i32| (i64::from(y) - i64::from(self.middle.y)) * MM;
        let cut = |p: V3| {
            let near = |p: i64| p.clamp(-CUT, CUT);
            v(near(p.x), near(p.y), near(p.z))
        };
        let low_corner = cut(v(-high.0 * MM, up(solid.low.y), low.1 * MM));
        let high_corner = cut(v(-low.0 * MM, up(solid.high.y), high.1 * MM));
        let room = high_corner - low_corner;
        (room.x > 0 && room.y > 0 && room.z > 0).then_some(Wall { low: low_corner, high: high_corner })
    }
    /// The angle of a fight for a turn of the world.
    pub fn angle(looks: u16) -> i64 {
        turn(-(i64::from(looks) * TURN + WHOLE / 2).div_euclid(WHOLE), 0)
    }
    /// The turn of the world for an angle of a fight.
    pub fn looks(angle: i64) -> u16 {
        ((-angle * WHOLE + TURN / 2).div_euclid(TURN)).rem_euclid(WHOLE) as u16
    }
}
