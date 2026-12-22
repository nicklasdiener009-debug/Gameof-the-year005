//! What stands in the way: walls, posts and lintels stop bodies and blades.
use crate::fighter::Fighter;
use crate::maths::*;
use crate::numbers::Rules;

/// An upright box in the places of a fight, in 1/100 mm. Its sides lie along x and z, as everything built does.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
pub struct Wall {
    pub low: V3,
    pub high: V3,
}

/// Feet step over what is lower, as in walking, and a head passes under what begins higher.
pub(crate) const STEP: i64 = 500 * MM;
const HEAD: i64 = 1800 * MM;
/// No blade reaches higher.
const TOP: i64 = 3200 * MM;
/// The skin of a wall, so that standing or striking along it is not yet touching it.
const SKIN: i64 = 40 * MM;
/// Parts of a line.
const ONE: i64 = 1 << 20;

impl Wall {
    /// Where the line from `a` to `b` first enters the wall. Its outer skin doesn't count.
    pub fn enters(&self, a: V3, b: V3) -> Option<V3> {
        self.meets(a, b, SKIN)
    }
    /// Does the line go through any part of the wall?
    pub(crate) fn crosses(&self, a: V3, b: V3) -> bool {
        self.meets(a, b, 0).is_some()
    }
    fn meets(&self, a: V3, b: V3, skin: i64) -> Option<V3> {
        let (mut first, mut last) = (0, ONE);
        for (a, b, low, high) in [
            // the height first: most of what doesn't matter lies above or below
            (a.y, b.y, self.low.y, self.high.y),
            (a.x, b.x, self.low.x, self.high.x),
            (a.z, b.z, self.low.z, self.high.z),
        ] {
            let skin = skin.min((high - low) / 4);
            let (low, high) = (low + skin, high - skin);
            let d = b - a;
            if d == 0 {
                if a <= low || a >= high {
                    return None;
                }
                continue;
            }
            let (s, t) = ((low - a) * ONE / d, (high - a) * ONE / d);
            first = first.max(s.min(t));
            last = last.min(s.max(t));
            if first >= last {
                return None;
            }
        }
        Some(a.lerp(b, first, ONE))
    }
    /// Moves a body out of the wall, the shortest way.
    fn push(&self, r: &Rules, f: &mut Fighter) {
        let half = r.wall.body * MM;
        let inside = |p: i64, low: i64, high: i64| p > low - half && p < high + half;
        if self.high.y <= f.floor + STEP
            || self.low.y >= f.floor + HEAD
            || self.low.x > self.high.x
            || self.low.z > self.high.z
            || !inside(f.x, self.low.x, self.high.x)
            || !inside(f.z, self.low.z, self.high.z)
        {
            return;
        }
        let (x, z) = (f.x.clamp(self.low.x, self.high.x), f.z.clamp(self.low.z, self.high.z));
        let (dx, dz) = (f.x - x, f.z - z);
        if (dx, dz) != (0, 0) {
            // beside it or at a corner
            let d = hyp(dx, dz);
            if d < half {
                f.x = x + dx * half / d.max(1);
                f.z = z + dz * half / d.max(1);
            }
            return;
        }
        // the middle of the body is in the wall
        let ways = [f.x - self.low.x, self.high.x - f.x, f.z - self.low.z, self.high.z - f.z];
        let least = ways.into_iter().min();
        if least == Some(ways[0]) {
            f.x = self.low.x - half
        } else if least == Some(ways[1]) {
            f.x = self.high.x + half
        } else if least == Some(ways[2]) {
            f.z = self.low.z - half
        } else {
            f.z = self.high.z + half
        }
    }
}

/// The walls that somebody at this place can touch.
pub(crate) fn around(walls: &[Wall], f: &Fighter, room: i64) -> Vec<Wall> {
    let near = |p: i64, low: i64, high: i64| p > low - room && p < high + room;
    walls
        .iter()
        .filter(|w| {
            w.low.y < f.floor + TOP
                && w.high.y > f.floor
                && near(f.x, w.low.x, w.high.x)
                && near(f.z, w.low.z, w.high.z)
        })
        .copied()
        .collect()
}
/// Keeps a body out of the walls. Twice, because leaving one may lead into the next in a corner.
pub(crate) fn keep_out(r: &Rules, walls: &[Wall], f: &mut Fighter) {
    for _ in 0..2 {
        walls.iter().for_each(|w| w.push(r, f));
    }
}
pub(crate) fn chest(r: &Rules, f: &Fighter) -> V3 {
    v(f.x, f.floor + r.arms.shoulder_height * MM, f.z)
}
/// Where the arms or the blade of a fighter meet a wall. The last `end` mm of the blade don't count.
pub(crate) fn caught(r: &Rules, walls: &[Wall], f: &Fighter, end: i64) -> Option<V3> {
    if walls.is_empty() {
        return None;
    }
    let pose = f.pose(r);
    let from = chest(r, f);
    let tip = pose.hand.lerp(pose.tip, (r.weapon.length - end).max(0), r.weapon.length);
    walls.iter().find_map(|w| w.enters(from, pose.hand).or_else(|| w.enters(pose.hand, tip)))
}
/// Is there a wall between the two?
pub(crate) fn between(r: &Rules, walls: &[Wall], a: &Fighter, b: &Fighter) -> bool {
    let (a, b) = (chest(r, a), chest(r, b));
    walls.iter().any(|w| w.enters(a, b).is_some())
}
