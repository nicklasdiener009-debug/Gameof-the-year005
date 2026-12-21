use ff_api::Ground;

/// A flat place of 80 m, a hill to walk up in the north, a steep one in the east and
/// rolling land around them.
pub struct Land;

const SIDE: i32 = 2000;
const EDGE: i32 = 200_000;

impl Land {
    pub fn height(&self, x: i32, z: i32) -> i32 {
        let (cx, cz) = (x.div_euclid(SIDE), z.div_euclid(SIDE));
        let (u, v) = (x.rem_euclid(SIDE), z.rem_euclid(SIDE));
        let h = |i, k| knot(cx + i, cz + k);
        let (a, b, c, d) = (h(0, 0), h(1, 0), h(0, 1), h(1, 1));
        // Two flat triangles, split from the low corner to the high one.
        if u >= v {
            a + ((b - a) * u + (d - b) * v) / SIDE
        } else {
            a + ((c - a) * v + (d - c) * u) / SIDE
        }
    }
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
        x.abs() < EDGE && z.abs() < EDGE
    }
}
