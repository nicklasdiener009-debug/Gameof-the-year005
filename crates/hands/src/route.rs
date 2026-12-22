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

/// A route, and whether it can be built: false when it runs back over itself.
pub struct Route {
    pub points: Vec<Pos>,
    pub clean: bool,
}

/// The points of a line from `from` to `to` over the points the player clicked.
///
/// Between two of them it runs along the axes, with as few corners as it takes to avoid
/// what stands there and never turn back on itself. Height changes evenly over the
/// length; a `lift` goes up in one place instead.
pub fn route(scene: &Scene, from: End, clicked: &[Pos], to: End, lift: bool) -> Route {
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
    stops.dedup();

    let mut points = vec![stops[0]];
    for (i, pair) in stops.windows(2).enumerate() {
        let (mut a, b) = (pair[0], pair[1]);
        let before = points.len().checked_sub(2).map(|k| heading(points[k], a)).filter(|h| *h != (0, 0));
        let after = stops.get(i + 2).map(|c| heading(b, *c)).filter(|h| (h.0 == 0) != (h.1 == 0));
        if lift && a.y != b.y {
            a.y = b.y;
            points.push(a);
        }
        // The straight piece at an opening is what it is.
        let fixed = !short && (i == 0 && from.out.is_some() || i + 2 == stops.len() && to.out.is_some());
        let corners = if fixed { vec![vec![]] } else { ways(a, b) }
            .into_iter()
            .min_by_key(|w| cost(scene, before, a, w, b, after))
            .unwrap_or_default();
        let mut leg = vec![a];
        leg.extend(corners);
        leg.push(b);
        let long: i64 = leg.windows(2).map(|w| flat(w[0], w[1])).sum();
        let mut gone = 0;
        for k in 1..leg.len() {
            gone += flat(leg[k - 1], leg[k]);
            leg[k].y = a.y + (i64::from(b.y - a.y) * gone / long.max(1)) as i32;
        }
        // Straight up or down, without any way to climb along.
        if long == 0 {
            leg = vec![a, b];
        }
        points.extend(&leg[1..]);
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
    let clean = !folds(&points);
    Route { points, clean }
}

/// Possible corners between two places: none, one, or two with a piece between them that
/// may also lie outside, to get around something. Heights are filled in later.
fn ways(a: Pos, b: Pos) -> Vec<Vec<Pos>> {
    let mut all = vec![];
    if a.x == b.x || a.z == b.z {
        all.push(vec![]);
    } else {
        all.push(vec![Pos { x: b.x, ..a }]);
        all.push(vec![Pos { z: b.z, ..a }]);
    }
    let between = |p: i32, q: i32| {
        let (low, high) = (p.min(q), p.max(q));
        let middle = (low + (high - low) / 2).div_euclid(500) * 500;
        let mut lanes = vec![middle];
        lanes.extend([2000, 4000, 6000, 8000].into_iter().flat_map(|d| [low - d, high + d]));
        lanes
    };
    all.extend(between(a.x, b.x).into_iter().map(|x| vec![Pos { x, ..a }, Pos { x, z: b.z, ..a }]));
    all.extend(between(a.z, b.z).into_iter().map(|z| vec![Pos { z, ..a }, Pos { z, x: b.x, ..a }]));
    all
}

/// True when a line lies on or crosses an earlier piece of itself at the same height.
fn folds(points: &[Pos]) -> bool {
    let pieces: Vec<(Pos, Pos)> = points.windows(2).map(|w| (w[0], w[1])).collect();
    let body = |(a, b): (Pos, Pos)| {
        let edge = 300;
        Box3 {
            low: Pos::new(a.x.min(b.x) - edge, a.y.min(b.y) - edge, a.z.min(b.z) - edge),
            high: Pos::new(a.x.max(b.x) + edge, a.y.max(b.y) + edge, a.z.max(b.z) + edge),
        }
    };
    pieces.iter().enumerate().any(|(i, p)| {
        let h = heading(p.0, p.1);
        pieces.iter().enumerate().skip(i + 1).any(|(k, q)| {
            let g = heading(q.0, q.1);
            if h == (0, 0) || g == (0, 0) {
                return false;
            }
            let turn = h.0 * g.0 + h.1 * g.1;
            // Neighbours always touch at their corner; pieces in the same direction follow
            // each other.
            if k == i + 1 {
                turn < 0
            } else {
                turn <= 0 && body(*p).overlaps(&body(*q))
            }
        })
    })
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

fn cost(scene: &Scene, before: Option<(i32, i32)>, a: Pos, corners: &[Pos], b: Pos, after: Option<(i32, i32)>) -> i64 {
    let mut stops = vec![a];
    stops.extend(corners);
    stops.push(b);
    let (mut sum, mut last) = (0, before);
    for w in stops.windows(2) {
        let h = heading(w[0], w[1]);
        if h == (0, 0) {
            continue;
        }
        sum += bend(last, h)
            + flat(w[0], w[1])
            + 50_000 * i64::from(blocked(scene, w[0], w[1], a.y.min(b.y), a.y.max(b.y)));
        last = Some(h);
    }
    sum + after.map_or(0, |h| bend(last, h))
}

/// What a corner is worth in millimetres of way; turning back is out of the question.
fn bend(from: Option<(i32, i32)>, to: (i32, i32)) -> i64 {
    match from.map(|f| f.0 * to.0 + f.1 * to.1) {
        None | Some(1) => 0,
        Some(0) => 3000,
        _ => 10_000_000,
    }
}

/// How many blocks stand in the way of a piece between two heights.
fn blocked(scene: &Scene, a: Pos, b: Pos, low: i32, high: i32) -> i32 {
    let area = Box3 {
        low: Pos::new(a.x.min(b.x) - 400, low - 200, a.z.min(b.z) - 400),
        high: Pos::new(a.x.max(b.x) + 400, high + 500, a.z.max(b.z) + 400),
    };
    let hit = |e: &ff_api::EntityId| {
        scene.get(*e).is_some_and(|t| matches!(t.what, crate::What::Block { .. }) && t.bounds.overlaps(&area))
    };
    scene.near(&area).iter().filter(|e| hit(e)).count() as i32
}
