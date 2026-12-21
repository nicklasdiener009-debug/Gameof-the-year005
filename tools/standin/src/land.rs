use ff_api::{Box3, Ground};
use ff_base::Pos;

/// The test land has a flat place of 80 m, a hill to walk up in the north, a steep one in
/// the east and rolling land around them. The yard is flat, with buildings to bump into.
#[derive(Default)]
pub struct Land {
    yard: bool,
    pub solids: Vec<Box3>,
}

/// Low and high corner of every building in the yard. Written by client/yard/make/yard.py.
const YARD: &str = include_str!("../yard/solids.txt");
/// Heights around the middle of the yard on a net of 2 m, row by row from the north-west.
/// Made by the world area, for the same land as it draws.
const HEIGHTS: &[u8] = include_bytes!("../yard/heights.i32");
const ACROSS: i32 = 101;
/// The middle of the yard on the map.
pub const MIDDLE: Pos = Pos { x: 1_769_600, y: 114_000, z: 2_040_000 };
/// How far from the middle of the yard one can walk.
const YARD_EDGE: i32 = 90_000;

const SIDE: i32 = 2000;
const EDGE: i32 = 200_000;

impl Land {
    pub fn yard() -> Self {
        let number = |v: &str| v.parse::<i32>().expect("a whole number");
        let solids = YARD.lines().map(|line| {
            let v: Vec<i32> = line.split(' ').map(number).collect();
            Box3 { low: MIDDLE.plus(Pos::new(v[0], v[1], v[2])), high: MIDDLE.plus(Pos::new(v[3], v[4], v[5])) }
        });
        Self { yard: true, solids: solids.collect() }
    }

    /// Where a player starts, and the way they look.
    pub fn start(&self) -> (Pos, u16) {
        if self.yard {
            (MIDDLE.plus(Pos::new(-1600, 0, -13_600)), 0)
        } else {
            (Pos::default(), 0)
        }
    }

    pub fn height(&self, x: i32, z: i32) -> i32 {
        // The net of the map starts at the middle of the yard, not at a whole 2 m.
        let (x, z) = if self.yard { (x - MIDDLE.x, z - MIDDLE.z) } else { (x, z) };
        let (cx, cz) = (x.div_euclid(SIDE), z.div_euclid(SIDE));
        let (u, v) = (x.rem_euclid(SIDE), z.rem_euclid(SIDE));
        let h = |i, k| if self.yard { yard_knot(cx + i, cz + k) } else { knot(cx + i, cz + k) };
        let (a, b, c, d) = (h(0, 0), h(1, 0), h(0, 1), h(1, 1));
        // Two flat triangles, split from the low corner to the high one.
        if u >= v {
            a + ((b - a) * u + (d - b) * v) / SIDE
        } else {
            a + ((c - a) * v + (d - c) * u) / SIDE
        }
    }
}

fn yard_knot(i: i32, k: i32) -> i32 {
    let half = ACROSS / 2;
    let row = (half - k).clamp(0, ACROSS - 1);
    let at = ((row * ACROSS + (half + i).clamp(0, ACROSS - 1)) * 4) as usize;
    i32::from_le_bytes([HEIGHTS[at], HEIGHTS[at + 1], HEIGHTS[at + 2], HEIGHTS[at + 3]])
}

/// Height at a crossing of the 2 m net.
fn knot(i: i32, k: i32) -> i32 {
    let (x, z) = (i * SIDE, k * SIDE);
    let out = (x.abs().max(z.abs()) - 40_000).clamp(0, 30_000);
    let wave = |v: i32, long: i32| {
        // A parabola in place of a sine: smooth enough for a hill.
        let p = i64::from(v.rem_euclid(2 * long) - long);
        (i64::from(long) * i64::from(long) - p * p) * 1000 / (i64::from(long) * i64::from(long))
    };
    let rolling = (wave(x + 9000, 46_000) * wave(z, 38_000) / 1000 * 6) as i32;
    let slope = if z > 14_000 && x.abs() < 9000 { (z - 14_000).min(16_000) * 3 / 8 } else { 0 };
    let steep = if x > 20_000 && x < 40_000 && z.abs() < 12_000 { (x - 20_000).min(40_000 - x) * 11 / 10 } else { 0 };
    ((i64::from(rolling) * i64::from(out) / 30_000) as i32).max(slope).max(steep)
}

impl Ground for Land {
    fn height(&self, x: i32, z: i32) -> i32 {
        Land::height(self, x, z)
    }
    fn inside(&self, x: i32, z: i32) -> bool {
        let (middle, edge) = if self.yard { (MIDDLE, YARD_EDGE) } else { (Pos::default(), EDGE) };
        (x - middle.x).abs() < edge && (z - middle.z).abs() < edge
    }
}
