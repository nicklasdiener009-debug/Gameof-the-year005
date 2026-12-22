use crate::{Bad, Reader, Wire};

/// A place in the world in millimetres. x is east, y is up, z is north.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Debug, Default)]
pub struct Pos {
    pub x: i32,
    pub y: i32,
    pub z: i32,
}

impl Pos {
    pub const fn new(x: i32, y: i32, z: i32) -> Self {
        Self { x, y, z }
    }

    /// Adds two places; stops at the edge of the number range instead of wrapping.
    pub fn plus(self, o: Self) -> Self {
        Self::new(self.x.saturating_add(o.x), self.y.saturating_add(o.y), self.z.saturating_add(o.z))
    }

    /// Square of the distance, exact for any two places.
    pub fn distance2(self, o: Self) -> u128 {
        let d = |a: i32, b: i32| (i64::from(a) - i64::from(b)).unsigned_abs() as u128;
        d(self.x, o.x).pow(2) + d(self.y, o.y).pow(2) + d(self.z, o.z).pow(2)
    }

    /// Distance in whole millimetres, rounded down.
    pub fn distance(self, o: Self) -> u64 {
        isqrt(self.distance2(o))
    }

    pub fn within(self, o: Self, mm: u64) -> bool {
        self.distance2(o) <= u128::from(mm).pow(2)
    }

    /// Turned by quarter turns around the y axis: one turn sends north to east.
    /// The smallest number has no opposite and becomes the largest.
    pub fn quarter_turns(self, turns: u8) -> Self {
        let (west, south) = (self.x.saturating_neg(), self.z.saturating_neg());
        match turns % 4 {
            0 => self,
            1 => Self::new(self.z, self.y, west),
            2 => Self::new(west, self.y, south),
            _ => Self::new(south, self.y, self.x),
        }
    }
}

impl Wire for Pos {
    fn put(&self, out: &mut Vec<u8>) {
        self.x.put(out);
        self.y.put(out);
        self.z.put(out);
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        Ok(Self::new(i32::get(r)?, i32::get(r)?, i32::get(r)?))
    }
}

/// Square root, rounded down. The largest distance in the world fits a u64.
pub fn isqrt(n: u128) -> u64 {
    n.isqrt() as u64
}

/// Angles are a u16: 65536 parts of a full turn. 0 looks north, a quarter turn looks east.
pub const TURN: u32 = 65536;
/// What `sin` and `cos` call one.
pub const UNIT: i32 = 16384;

/// Sine of an angle, scaled by `UNIT`, off by at most 1. Computed with whole numbers only.
pub fn sin(angle: u16) -> i32 {
    // Bring the angle into the first quarter.
    let quarter = 16384u32;
    let a = u32::from(angle);
    let (part, sign) = if a < 2 * quarter { (a, 1) } else { (a - 2 * quarter, -1) };
    let part = if part > quarter { 2 * quarter - part } else { part };
    // x is the angle in radians times 2^30. The series runs in 64 bit steps.
    const HALF_PI: i64 = 1_686_629_713; // pi/2 * 2^30
    let x = i64::from(part) * HALF_PI / i64::from(quarter);
    let x2 = (x * x) >> 30;
    let mut term = x;
    let mut sum = x;
    for k in 1..=5i64 {
        term = -(((term * x2) >> 30) / ((2 * k) * (2 * k + 1)));
        sum += term;
    }
    sign * (((sum * i64::from(UNIT)) + (1 << 29)) >> 30) as i32
}

pub fn cos(angle: u16) -> i32 {
    sin(angle.wrapping_add(16384))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn known_angles() {
        assert_eq!((sin(0), sin(16384), sin(32768), sin(49152)), (0, UNIT, 0, -UNIT));
        assert_eq!((cos(0), cos(16384), cos(32768)), (UNIT, 0, -UNIT));
        assert_eq!(sin(8192), 11585); // half the root of 2
        assert_eq!(sin(5461), 8192); // 30 degrees
    }

    /// Every step of every player depends on these numbers.
    #[test]
    fn every_sine_stays_the_same() {
        let all: Vec<u8> = (0..=u16::MAX).flat_map(|a| sin(a).to_le_bytes()).collect();
        assert_eq!(crate::StateHash::of(&all).to_string(), "134ea26019d46d069171e25047186fcc");
    }

    #[test]
    fn circle_stays_a_circle() {
        for a in 0..=u16::MAX {
            let len = i64::from(sin(a)).pow(2) + i64::from(cos(a)).pow(2);
            assert!((len - i64::from(UNIT).pow(2)).abs() < 40_000, "angle {a}: {len}");
        }
    }

    #[test]
    fn far_corners_do_not_overflow() {
        let (a, b) = (Pos::new(i32::MIN, i32::MIN, i32::MIN), Pos::new(i32::MAX, i32::MAX, i32::MAX));
        assert_eq!(a.distance(b), 7_439_101_571);
        assert!(!a.within(b, 7_439_101_571) && a.within(b, 7_439_101_572));
        assert!(a.within(b, u64::MAX));
        assert_eq!((a.plus(a), b.plus(b)), (a, b));
        for turns in 1..4 {
            let turned = a.quarter_turns(turns);
            assert_eq!(turned.y, i32::MIN);
            assert!([turned.x, turned.z].iter().all(|n| [i32::MIN, i32::MAX].contains(n)), "{turned:?}");
        }
        assert_eq!(a.quarter_turns(2), Pos::new(i32::MAX, i32::MIN, i32::MAX));
    }

    #[test]
    fn four_quarters_make_a_turn() {
        let p = Pos::new(3, 5, 7);
        assert_eq!(p.quarter_turns(1), Pos::new(7, 5, -3));
        assert_eq!(p.quarter_turns(1).quarter_turns(3), p);
        assert_eq!(p.quarter_turns(2), p.quarter_turns(1).quarter_turns(1));
    }
}
