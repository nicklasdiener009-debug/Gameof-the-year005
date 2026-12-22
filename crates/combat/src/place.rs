//! Between the places of the world and those of a fight.
//!
//! The world counts whole millimetres from the middle of the map, x to the east and z to the north. A fight counts
//! 1/100 mm from its own middle, and x to the LEFT of somebody who looks along z. So x turns round on the way.
use crate::fighter::Fighter;
use crate::maths::{turn, MM, TURN, V3};
use crate::numbers::Rules;
use ff_base::Pos;

/// A whole turn of the world.
const WHOLE: i64 = 65_536;
/// How far from its middle a fight can reach, in mm. A fighter's own numbers end at 200 m.
const REACH: i64 = 190_000;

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
        x.abs() <= REACH && z.abs() <= REACH && x * x + z * z <= REACH * REACH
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
        fighter.x = -x * MM;
        fighter.z = z * MM;
        fighter.body = Self::angle(looks);
        true
    }
    /// Where a fighter stands in the world, at the height of the middle, and where the body looks.
    pub fn stands(&self, fighter: &Fighter) -> (Pos, u16) {
        (self.place(crate::maths::v(fighter.x, 0, fighter.z)), Self::looks(fighter.body))
    }
    /// A place of the fight, such as where a blow landed, in the world.
    pub fn place(&self, p: V3) -> Pos {
        // to the nearest millimetre
        let mm = |n: i64| ((n + MM / 2).div_euclid(MM)).clamp(i64::from(i32::MIN), i64::from(i32::MAX)) as i32;
        self.middle.plus(Pos::new(mm(-p.x), mm(p.y), mm(p.z)))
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
