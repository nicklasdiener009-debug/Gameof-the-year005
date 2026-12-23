//! Whole-number geometry of belts, lifts and shafts.

use ff_api::Box3;
use ff_base::{isqrt, Pos};

const HALF_WIDTH_MM: u64 = 500;
const HALF_HEIGHT_MM: i32 = 200;
/// Boxes that stand for a line are at most this long, so slanted ones stay close to it.
const PIECE_MM: u64 = 500;
const PIECES_IN_STRETCH: usize = 16;

pub fn length(points: &[Pos]) -> u64 {
    points.windows(2).map(|p| p[0].distance(p[1])).sum()
}

/// How far a segment goes sideways and up or down.
pub fn run_and_rise(a: Pos, b: Pos) -> (u64, u64) {
    (a.distance(Pos::new(b.x, a.y, b.z)), u64::from(a.y.abs_diff(b.y)))
}

/// `a` moved `part` of `whole` of the way to `b`.
fn between(a: Pos, b: Pos, part: i128, whole: i128) -> Pos {
    let one = |a: i32, b: i32| (i128::from(a) + (i128::from(b) - i128::from(a)) * part / whole) as i32;
    Pos::new(one(a.x, b.x), one(a.y, b.y), one(a.z, b.z))
}

/// Cuts a segment into short pieces. Gives the end of each piece and the box around it.
pub fn pieces(a: Pos, b: Pos) -> impl Iterator<Item = (Pos, Box3)> {
    let (run, _) = run_and_rise(a, b);
    // The width lies across the direction; an upright line is square.
    let half = |across: i32| match run {
        0 => HALF_WIDTH_MM,
        _ => (HALF_WIDTH_MM * u64::from(across.unsigned_abs())).div_ceil(run),
    };
    let around = Pos::new(half(b.z - a.z) as i32, HALF_HEIGHT_MM, half(b.x - a.x) as i32);
    let n = (a.distance(b) / PIECE_MM + 1) as i128;
    (0..n).map(move |i| {
        let (p, q) = (between(a, b, i, n), between(a, b, i + 1, n));
        let low = Pos::new(p.x.min(q.x) - around.x, p.y.min(q.y) - around.y, p.z.min(q.z) - around.z);
        let high = Pos::new(p.x.max(q.x) + around.x, p.y.max(q.y) + around.y, p.z.max(q.z) + around.z);
        (q, Box3 { low, high })
    })
}

/// The boxes around all pieces of a line, in order.
pub fn boxes(points: &[Pos]) -> impl Iterator<Item = Box3> + '_ {
    points.windows(2).flat_map(|p| pieces(p[0], p[1])).map(|(_, space)| space)
}

/// Fewer and larger boxes that hold all of `boxes`, to find a line by place.
pub fn stretches(points: &[Pos]) -> Vec<Box3> {
    let all: Vec<Box3> = boxes(points).collect();
    let around = |some: &[Box3]| {
        some.iter().copied().reduce(|a, b| Box3 {
            low: Pos::new(a.low.x.min(b.low.x), a.low.y.min(b.low.y), a.low.z.min(b.low.z)),
            high: Pos::new(a.high.x.max(b.high.x), a.high.y.max(b.high.y), a.high.z.max(b.high.z)),
        })
    };
    all.chunks(PIECES_IN_STRETCH).filter_map(around).collect()
}

/// From a place to the nearest point of a line.
pub fn distance(points: &[Pos], from: Pos) -> Option<u64> {
    points.windows(2).map(|p| to_segment(p[0], p[1], from)).min()
}

fn to_segment(a: Pos, b: Pos, from: Pos) -> u64 {
    let d = |a: i32, b: i32| i128::from(b) - i128::from(a);
    let whole = a.distance2(b) as i128;
    let along = d(a.x, b.x) * d(a.x, from.x) + d(a.y, b.y) * d(a.y, from.y) + d(a.z, b.z) * d(a.z, from.z);
    match whole {
        0 => isqrt(a.distance2(from)),
        _ => between(a, b, along.clamp(0, whole), whole).distance(from),
    }
}

/// Whether the straight way between two places meets a box. Touching a side counts, or the way
/// would lead through the seam of two walls.
pub(crate) fn goes_through(from: Pos, to: Pos, block: &Box3) -> bool {
    let each = |f: fn(Pos) -> i32| {
        let [from, to, low, high] = [from, to, block.low, block.high].map(|p| i128::from(f(p)));
        // Twice the way from middle to middle, half the line and half the box.
        (from + to - low - high, to - from, high - low)
    };
    let [x, y, z] = [each(|p| p.x), each(|p| p.y), each(|p| p.z)];
    // Apart as seen along a side of the box, or along both the line and a side.
    let aside = |(m, d, b): (i128, i128, i128)| m.abs() > b + d.abs();
    let past = |(m, d, b): (i128, i128, i128), (n, e, c): (i128, i128, i128)| {
        (m * e - n * d).abs() > b * e.abs() + c * d.abs()
    };
    !(aside(x) || aside(y) || aside(z) || past(x, y) || past(y, z) || past(z, x))
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Two walls side by side leave no seam to reach through, and what passes beside them is free.
    #[test]
    fn nothing_goes_between_two_walls() {
        let wall = |x: i32| Box3 { low: Pos::new(x, 0, -100), high: Pos::new(x + 4000, 3000, 100) };
        let walls = [wall(-4000), wall(0)];
        let through = |from: Pos, to: Pos| {
            let there = walls.iter().any(|w| goes_through(from, to, w));
            assert_eq!(there, walls.iter().any(|w| goes_through(to, from, w)));
            there
        };
        for x in [-4000, -3999, -1, 0, 1, 2000, 4000] {
            assert!(through(Pos::new(x, 1600, 2000), Pos::new(x, 1600, -2000)), "{x}");
            assert!(through(Pos::new(-x, 1600, 2000), Pos::new(x, 500, -2000)), "{x}");
        }
        assert!(!through(Pos::new(4001, 1600, 2000), Pos::new(4001, 1600, -2000)));
        assert!(!through(Pos::new(0, 1600, 2000), Pos::new(0, 1600, 101)));
        assert!(!through(Pos::new(0, 3001, 2000), Pos::new(0, 3001, -2000)));
        // Round the corner, where only seen along both the line and a side they are apart.
        assert!(!through(Pos::new(3500, 1600, 2000), Pos::new(6000, 1600, -2000)));
        assert!(!through(Pos::new(i32::MAX, i32::MAX, i32::MAX), Pos::new(i32::MIN, i32::MAX, i32::MAX)));
    }
}
