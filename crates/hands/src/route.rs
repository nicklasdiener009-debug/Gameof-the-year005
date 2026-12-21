use crate::scene::Scene;
use ff_api::Box3;
use ff_base::Pos;

/// A line leaves a port straight for this far before it may bend.
const STRAIGHT: i32 = 1000;

/// One end of a line: a place, and the way it must leave there if it hangs on a port.
#[derive(Clone, Copy, Debug)]
pub struct End {
    pub pos: Pos,
    pub out: Option<Pos>,
}

fn times(p: Pos, by: i32) -> Pos {
    Pos::new(p.x * by, p.y * by, p.z * by)
}

/// Step in the direction from `a` to `b`, flat.
fn heading(a: Pos, b: Pos) -> (i32, i32) {
    ((b.x - a.x).signum(), (b.z - a.z).signum())
}

fn flat(a: Pos, b: Pos) -> i64 {
    i64::from((b.x - a.x).abs()) + i64::from((b.z - a.z).abs())
}

/// All points of a line from `from` to `to` over the points the player clicked.
///
/// Between two of them it runs along the axes with one corner, whichever way bends less,
/// avoids what stands there and never turns back on itself. Height changes evenly over
/// the length; a `lift` goes up in one place instead.
pub fn route(scene: &Scene, from: End, clicked: &[Pos], to: End, lift: bool) -> Vec<Pos> {
    let mut stops = vec![from.pos];
    // Two ports that face each other closely need no straight pieces.
    let short = clicked.is_empty() && faces(from, to);
    if let (Some(out), false) = (from.out, short) {
        stops.push(from.pos.plus(times(out, STRAIGHT)));
    }
    stops.extend(clicked);
    if let (Some(out), false) = (to.out, short) {
        stops.push(to.pos.plus(times(out, STRAIGHT)));
    }
    stops.push(to.pos);

    let mut points = vec![stops[0]];
    for (i, pair) in stops.windows(2).enumerate() {
        let (a, b) = (pair[0], pair[1]);
        let before = points.len().checked_sub(2).map(|k| heading(points[k], a));
        let after = stops.get(i + 2).map(|c| heading(b, *c)).filter(|h| h.0 == 0 || h.1 == 0);
        if lift && a.y != b.y {
            points.push(Pos::new(a.x, b.y, a.z));
        }
        if a.x != b.x && a.z != b.z {
            let corner = [Pos::new(b.x, 0, a.z), Pos::new(a.x, 0, b.z)]
                .into_iter()
                .min_by_key(|c| cost(scene, before, a, *c, b, after))
                .unwrap_or(b);
            let y = if lift {
                b.y
            } else {
                let rise = i64::from(b.y - a.y) * flat(a, corner) / flat(a, b).max(1);
                a.y + rise as i32
            };
            points.push(Pos { y, ..corner });
        }
        points.push(b);
    }
    points.dedup();
    // A point in the middle of a straight piece says nothing.
    let mut i = 1;
    while i + 1 < points.len() {
        if straight(points[i - 1], points[i], points[i + 1]) {
            points.remove(i);
        } else {
            i += 1;
        }
    }
    points
}

fn faces(a: End, b: End) -> bool {
    let (Some(out), Some(back)) = (a.out, b.out) else { return false };
    let way = heading(a.pos, b.pos);
    out == times(back, -1) && way == (out.x, out.z)
}

fn straight(a: Pos, b: Pos, c: Pos) -> bool {
    let d = |p: Pos, q: Pos| [q.x - p.x, q.y - p.y, q.z - p.z].map(i64::from);
    let (u, v) = (d(a, b), d(b, c));
    let cross = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    cross == [0, 0, 0] && u[0] * v[0] + u[1] * v[1] + u[2] * v[2] > 0
}

fn cost(scene: &Scene, before: Option<(i32, i32)>, a: Pos, c: Pos, b: Pos, after: Option<(i32, i32)>) -> i32 {
    let bend = |p: (i32, i32), q: (i32, i32)| match p.0 * q.0 + p.1 * q.1 {
        1 => 0,
        0 => 1,
        _ => 20,
    };
    let (one, two) = (heading(a, c), heading(c, b));
    before.map_or(0, |h| bend(h, one))
        + after.map_or(0, |h| bend(two, h))
        + 5 * (blocked(scene, a, c, a.y) + blocked(scene, c, b, b.y))
}

/// How many blocks stand in the way of a flat piece at height `y`.
fn blocked(scene: &Scene, a: Pos, b: Pos, y: i32) -> i32 {
    let area = Box3 {
        low: Pos::new(a.x.min(b.x) - 400, y - 200, a.z.min(b.z) - 400),
        high: Pos::new(a.x.max(b.x) + 400, y + 500, a.z.max(b.z) + 400),
    };
    let hit = |e: &ff_api::EntityId| {
        scene.get(*e).is_some_and(|t| matches!(t.what, crate::What::Block { .. }) && t.bounds.overlaps(&area))
    };
    scene.near(&area).iter().filter(|e| hit(e)).count() as i32
}
