//! Walking, jumping and falling, in whole numbers.
//!
//! Two things hold after every step: no body shares space with a solid, and none is
//! below the land. Every place a body moves to is checked for both before it goes there.

use crate::{body, Input};
use ff_api::{Box3, Ground, Solids};
use ff_base::{cos, isqrt, sin, wire_struct, Pos, STEPS_PER_SECOND, UNIT};

/// Parts of a millimetre. Without them slow or slanted walks would lose their way.
const PARTS: i64 = 65536;
/// The most an input axis can ask for.
const FULL: i64 = 127;

/// Starting values, as parts of a millimetre in one step.
const WALK: i64 = per_step(4000);
const SPRINT: i64 = per_step(7000);
/// 6 m/s up against 15 m/s2 down: 1.2 m high, 0.8 s long.
const JUMP: i64 = per_step(6000);
const GRAVITY: i64 = per_step(15_000) / STEPS_PER_SECOND as i64;
const FASTEST_FALL: i64 = per_step(50_000);

/// Height of a stair that needs no jump.
const STAIR_MM: i32 = 500;
/// More than anyone moves sideways in one step.
const REACH_MM: i32 = 120;
const HALF_BODY_MM: i32 = 300;
const TALL_MM: i32 = 1800;
/// The slope is measured this far to each side.
const SLOPE_MM: i32 = 100;

const fn per_step(mm_per_second: i64) -> i64 {
    mm_per_second * PARTS / STEPS_PER_SECOND as i64
}

wire_struct! {
    /// What a body remembers between steps besides its place.
    #[derive(Copy, Default)]
    pub struct Motion {
        /// Parts of a millimetre beyond `pos`.
        pub x: u16,
        pub y: u16,
        pub z: u16,
        /// Speed upwards, in parts of a millimetre in one step.
        pub up: i32,
    }
}

impl Motion {
    pub fn possible(&self) -> bool {
        (-FASTEST_FALL..=JUMP).contains(&i64::from(self.up))
    }
}

/// The solids near a body.
struct Near<'a> {
    ground: &'a dyn Ground,
    solids: Vec<Box3>,
}

impl Near<'_> {
    fn gather(&mut self, solids: &dyn Solids, pos: Pos, fall: i32) {
        let side = HALF_BODY_MM + REACH_MM;
        let low = Pos::new(-side, -fall.max(STAIR_MM) - 2, -side);
        // Up two stairs, one for each axis, with some land and a jump on top.
        let high = Pos::new(side, TALL_MM + 4 * STAIR_MM, side);
        self.solids.clear();
        solids.solids(&Box3 { low: pos.plus(low), high: pos.plus(high) }, &mut |b| self.solids.push(*b));
    }

    /// The highest top of all solids in the way of a body at `pos`.
    fn blocked(&self, pos: Pos) -> Option<i32> {
        let body = body(pos);
        self.solids.iter().filter(|b| b.overlaps(&body)).map(|b| b.high.y).max()
    }

    fn above_or_below(&self, pos: Pos) -> impl Iterator<Item = &Box3> {
        let mut column = body(pos);
        (column.low.y, column.high.y) = (i32::MIN, i32::MAX);
        self.solids.iter().filter(move |b| b.overlaps(&column))
    }

    /// What carries a body at `pos`: the land or the highest top under its feet.
    fn floor(&self, pos: Pos) -> i32 {
        let tops = self.above_or_below(pos).map(|b| b.high.y).filter(|y| *y <= pos.y);
        tops.fold(self.ground.height(pos.x, pos.z), i32::max)
    }

    /// Steeper than 45 degrees, with a little room for rounded heights.
    fn steep(&self, pos: Pos) -> bool {
        let h = |x, z| {
            let p = pos.plus(Pos::new(x, 0, z));
            i64::from(self.ground.height(p.x, p.z))
        };
        let (s, across) = (SLOPE_MM, i64::from(2 * SLOPE_MM));
        let (x, z) = (h(s, 0) - h(-s, 0), h(0, s) - h(0, -s));
        i128::from(x).pow(2) + i128::from(z).pow(2) > i128::from(across + across / 40).pow(2)
    }

    /// Where a body ends up that wants to go from `from` to `to` at the same height:
    /// there, or higher on the land or on a stair. `None` when it can't go there.
    fn settle(&self, from: Pos, to: Pos, standing: bool) -> Option<Pos> {
        if !self.ground.inside(to.x, to.z) {
            return None;
        }
        let land = self.ground.height(to.x, to.z);
        if land > to.y && (land.saturating_sub(to.y) > STAIR_MM || self.steep(to)) {
            return None;
        }
        let there = Pos { y: to.y.max(land), ..to };
        let Some(top) = self.blocked(there) else { return Some(there) };
        let stair = Pos { y: top, ..to };
        let good = standing
            && top.saturating_sub(from.y) <= STAIR_MM
            && self.blocked(stair).is_none()
            && self.blocked(Pos { y: top, ..from }).is_none();
        good.then_some(stair)
    }

    /// Moves along one axis, up to what is in the way. Says whether it got all the way.
    fn go(&self, from: Pos, way: Pos, standing: bool) -> (Pos, bool) {
        if way == Pos::default() {
            return (from, true);
        }
        let to = from.plus(way);
        if let Some(there) = self.settle(from, to, standing) {
            return (there, true);
        }
        let (now, then) = (body(from), body(to));
        let mut room = way.x.abs() + way.z.abs();
        for b in self.solids.iter().filter(|b| b.overlaps(&then)) {
            let gap = match (way.x.signum(), way.z.signum()) {
                (1, _) => b.low.x.saturating_sub(now.high.x),
                (-1, _) => now.low.x.saturating_sub(b.high.x),
                (_, 1) => b.low.z.saturating_sub(now.high.z),
                _ => now.low.z.saturating_sub(b.high.z),
            };
            room = room.min(gap.max(0));
        }
        let to = from.plus(Pos::new(way.x.signum() * room, 0, way.z.signum() * room));
        (self.settle(from, to, standing).unwrap_or(from), false)
    }
}

/// Splits a sum of parts into whole millimetres and the rest.
fn whole(rest: u16, parts: i64) -> (i32, u16) {
    let sum = i64::from(rest) + parts;
    (sum.div_euclid(PARTS) as i32, sum.rem_euclid(PARTS) as u16)
}

/// The way of one step to the east and to the north. All directions are equally fast,
/// and no input is faster than a full one.
fn wish(input: &Input) -> (i64, i64) {
    let (right, forward) = (i64::from(input.right), i64::from(input.forward));
    let (sin, cos) = (i64::from(sin(input.turn)), i64::from(cos(input.turn)));
    let (x, z) = (forward * sin + right * cos, forward * cos - right * sin);
    let long = (isqrt((x * x + z * z) as u128) as i64).max(FULL * i64::from(UNIT));
    let speed = if input.sprint { SPRINT } else { WALK };
    (speed * x / long, speed * z / long)
}

/// One step of one body. Clients use it, too, to show their own steps without waiting.
pub fn step(pos: &mut Pos, motion: &mut Motion, input: &Input, ground: &dyn Ground, solids: &dyn Solids) {
    let mut near = Near { ground, solids: Vec::new() };
    let mut p = *pos;
    // The land or a solid may have come to where the body is: up it goes.
    p.y = p.y.max(ground.height(p.x, p.z));
    let fall = whole(0, i64::from(-motion.up.min(0)) + GRAVITY).0 + 1;
    near.gather(solids, p, fall);
    while let Some(top) = near.blocked(p) {
        p.y = top;
        near.gather(solids, p, fall);
    }
    if p.y != pos.y {
        (motion.y, motion.up) = (0, 0);
    }

    let mut standing = motion.up <= 0 && motion.y == 0 && p.y == near.floor(p);
    if standing {
        motion.up = 0;
        let on_land = p.y == ground.height(p.x, p.z);
        if input.jump && !(on_land && near.steep(p)) {
            motion.up = JUMP as i32;
            standing = false;
        }
    }

    let (east, north) = wish(input);
    let (dx, rest) = whole(motion.x, east);
    let (to, free) = near.go(p, Pos::new(dx, 0, 0), standing);
    (p, motion.x) = (to, if free { rest } else { 0 });
    let (dz, rest) = whole(motion.z, north);
    let (to, free) = near.go(p, Pos::new(0, 0, dz), standing);
    (p, motion.z) = (to, if free { rest } else { 0 });

    let floor = near.floor(p);
    if standing && p.y.saturating_sub(floor) <= STAIR_MM {
        p.y = floor;
    } else {
        let up = i64::from(motion.up);
        let (dy, rest) = whole(motion.y, up - GRAVITY / 2);
        (motion.y, motion.up) = (rest, (up - GRAVITY).max(-FASTEST_FALL) as i32);
        let head = p.y.saturating_add(TALL_MM);
        let ceiling = near.above_or_below(p).map(|b| b.low.y).filter(|y| *y >= head).min();
        let highest = ceiling.map_or(i32::MAX, |y| y - TALL_MM);
        let to = p.y.saturating_add(dy);
        p.y = to.clamp(floor, highest.max(floor));
        if to <= floor || to > highest {
            (motion.y, motion.up) = (0, 0);
        }
    }
    *pos = p;
}
