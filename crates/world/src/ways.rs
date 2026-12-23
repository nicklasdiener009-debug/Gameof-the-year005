//! Where a guard can walk: straight ahead, or round what stands in the way. A search looks only at the squares near it
//! and gives up after a while, so it costs a step of the server little however large the map is.

use crate::World;
use ff_api::{Box3, Ground, Solids};
use ff_base::Pos;
use std::cmp::Reverse;
use std::collections::{BTreeMap, BinaryHeap};

/// The side of a square of the search.
const SQUARE: i32 = 500;
/// So many squares are looked at before a search gives up.
const MOST_SQUARES: usize = 900;
/// No way has more corners than this.
pub(crate) const MOST_CORNERS: usize = 64;
/// Half as wide as a body, with a little room.
const HALF: i32 = 330;
const TALL: i32 = 1800;
/// Up a stair, and down one.
const STAIR: i32 = 500;
const WADES: i32 = 1000;
/// Straight and slanting, in thousandths of a square.
const STRAIGHT: u32 = 1000;
const SLANTING: u32 = 1414;

/// Two floors above each other are never in the same storey.
const STOREY: i32 = 1800;

/// A square to the east and north of the start, and the storey of its floor.
type Square = (i32, i32, i32);

impl World {
    /// The height at which a body stands at x and z that comes from beside it at height `y`, if it can.
    fn stands_at(&self, x: i32, z: i32, y: i32) -> Option<i32> {
        if !self.map.inside(x, z) {
            return None;
        }
        let land = self.map.height(x, z);
        if self.map.land().water(x, z).is_some_and(|w| w - land > WADES) {
            return None;
        }
        let column = Box3 {
            low: Pos::new(x - HALF, y - 2 * STAIR, z - HALF),
            high: Pos::new(x + HALF, y + STAIR + TALL, z + HALF),
        };
        let mut near = vec![];
        self.map.solids(&column, &mut |b| near.push((b.low.y, b.high.y)));
        let floor = near.iter().map(|b| b.1).filter(|top| *top <= y + STAIR).fold(land, i32::max);
        let free = near.iter().all(|(low, high)| *low >= floor + TALL || *high <= floor);
        (free && (floor - y).abs() <= STAIR).then_some(floor)
    }

    /// Can a body walk from one place to the other without turning, and not only to below or above it?
    pub(crate) fn walks_straight(&self, from: Pos, to: Pos) -> bool {
        let (dx, dz) = (i64::from(to.x) - i64::from(from.x), i64::from(to.z) - i64::from(from.z));
        let parts = (dx.abs().max(dz.abs()) / 350).max(1);
        let mut y = from.y;
        let all = (1..=parts).all(|n| {
            let at = |a: i32, d: i64| (i64::from(a) + d * n / parts) as i32;
            match self.stands_at(at(from.x, dx), at(from.z, dz), y) {
                Some(floor) => {
                    y = floor;
                    true
                }
                None => false,
            }
        });
        all && y.abs_diff(to.y) <= 2 * STAIR as u32
    }

    /// The corners of a way from one place to the other. Where none is found: of one that ends nearer to it, or nothing.
    pub(crate) fn way(&self, from: Pos, to: Pos) -> Vec<Pos> {
        let place = |(c, r, _): Square| (from.x + c * SQUARE, from.z + r * SQUARE);
        let storey = |y: i32| y.div_euclid(STOREY);
        let far = |s: Square, y: i32| {
            let (x, z) = place(s);
            // a millimetre is two thousandths of a square
            let (x, z) = (x.abs_diff(to.x) * 2, z.abs_diff(to.z) * 2);
            let (short, long) = (x.min(z), x.max(z));
            // nobody climbs more than they walk
            (short / 1000 * SLANTING + (long - short)).max(y.abs_diff(to.y) * 2)
        };
        let start = (0, 0, storey(from.y));
        // the height, the cost from the start, and the square before
        let mut seen: BTreeMap<Square, (i32, u32, Square)> = BTreeMap::from([(start, (from.y, 0, start))]);
        let mut next = BinaryHeap::from([Reverse((far(start, from.y), 0, start))]);
        let mut best = (far(start, from.y), start);
        for _ in 0..MOST_SQUARES {
            let Some(Reverse((_, cost, at))) = next.pop() else { break };
            let (y, least, _) = seen[&at];
            if cost > least {
                continue;
            }
            if far(at, y) < best.0 {
                best = (far(at, y), at);
            }
            let (x, z) = place(at);
            if x.abs_diff(to.x).max(z.abs_diff(to.z)) <= SQUARE as u32 && y.abs_diff(to.y) <= 2 * STAIR as u32 {
                best.1 = at;
                break;
            }
            let step = |(c, r): (i32, i32), y: i32| {
                let (x, z) = place((at.0 + c, at.1 + r, 0));
                self.stands_at(x, z, y)
            };
            let sides = [(1, 0), (0, 1), (-1, 0), (0, -1)].map(|way| (way, step(way, y)));
            let mut go = |(c, r): (i32, i32), y: i32, more: u32| {
                let (to, cost) = ((at.0 + c, at.1 + r, storey(y)), cost + more);
                if seen.get(&to).is_none_or(|(_, old, _)| cost < *old) {
                    seen.insert(to, (y, cost, at));
                    next.push(Reverse((cost + far(to, y), cost, to)));
                }
            };
            for (way, y) in sides {
                if let Some(y) = y {
                    go(way, y, STRAIGHT);
                }
            }
            // slanting only where both squares beside it are free, so nobody scrapes along a corner
            for n in 0..4 {
                let ((a, one), (b, other)) = (sides[n], sides[(n + 1) % 4]);
                if let (Some(y), Some(_)) = (one, other) {
                    let way = (a.0 + b.0, a.1 + b.1);
                    if let Some(y) = step(way, y) {
                        go(way, y, SLANTING);
                    }
                }
            }
        }
        let (mut corners, mut at, mut before) = (vec![], best.1, None);
        while at != start {
            let (y, _, from) = seen[&at];
            let way = (at.0 - from.0, at.1 - from.1);
            // only where the way turns
            if before != Some(way) {
                let (x, z) = place(at);
                corners.push(Pos::new(x, y, z));
            }
            (at, before) = (from, Some(way));
        }
        corners.reverse();
        corners.truncate(MOST_CORNERS);
        corners
    }
}
