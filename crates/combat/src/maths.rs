//! Whole-number geometry for fast blades: finer than `ff_base`, where a place is a whole mm and a turn a 16 bit number.
//! Lengths are 1/100 mm ("u"), angles 1/1000 degree, unit vectors Q20.
pub const Q: i64 = 1 << 20;
pub const MM: i64 = 100;
pub const TURN: i64 = 360_000;

pub fn sin(a: i64) -> i64 {
    let mut a = a.rem_euclid(TURN);
    if a > 270_000 {
        a -= TURN
    } else if a > 90_000 {
        a = 180_000 - a
    }
    let z = a * Q / 90_000; // -1..1 of a quarter turn
    let z2 = (z * z) >> 20;
    // Taylor terms of sin(pi/2 z), scaled by 2^20
    let c = [1_647_099i64, -677_342, 83_564, -4_909, 168];
    let mut r = c[4];
    for k in (0..4).rev() {
        r = c[k] + ((r * z2) >> 20)
    }
    ((r * z) >> 20).clamp(-Q, Q)
}
pub fn cos(a: i64) -> i64 {
    sin(a + 90_000)
}
/// Shortest signed way from b to a.
pub fn turn(a: i64, b: i64) -> i64 {
    (a - b + 180_000).rem_euclid(TURN) - 180_000
}
/// Angle whose sine/cosine match (x = sine part, z = cosine part).
pub fn atan2(x: i64, z: i64) -> i64 {
    if x == 0 && z == 0 {
        return 0;
    }
    let (mut lo, mut hi) = if x >= 0 { (0, 180_000) } else { (-180_000, 0) };
    while hi - lo > 1 {
        let m = (lo + hi) / 2; // is the vector to the left of angle m?
        if x * cos(m) - z * sin(m) > 0 {
            lo = m
        } else {
            hi = m
        }
    }
    if (x * cos(hi) - z * sin(hi)).abs() < (x * cos(lo) - z * sin(lo)).abs() {
        hi
    } else {
        lo
    }
}
pub fn hyp(a: i64, b: i64) -> i64 {
    ((a * a + b * b) as u64).isqrt() as i64
}

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, PartialOrd, Ord)]
pub struct V3 {
    pub x: i64,
    pub y: i64,
    pub z: i64,
}
pub const fn v(x: i64, y: i64, z: i64) -> V3 {
    V3 { x, y, z }
}
impl std::ops::Add for V3 {
    type Output = V3;
    fn add(self, o: V3) -> V3 {
        v(self.x + o.x, self.y + o.y, self.z + o.z)
    }
}
impl std::ops::Sub for V3 {
    type Output = V3;
    fn sub(self, o: V3) -> V3 {
        v(self.x - o.x, self.y - o.y, self.z - o.z)
    }
}
impl V3 {
    pub fn mul(self, n: i64, d: i64) -> V3 {
        v(self.x * n / d, self.y * n / d, self.z * n / d)
    }
    pub fn dot(self, o: V3) -> i64 {
        self.x * o.x + self.y * o.y + self.z * o.z
    }
    /// Dot with a Q20 unit vector, result in the units of self.
    pub fn along(self, n: V3) -> i64 {
        self.dot(n) >> 20
    }
    pub fn length(self) -> i64 {
        (self.dot(self) as u64).isqrt() as i64
    }
    pub fn unit(self) -> V3 {
        let l = self.length();
        if l == 0 {
            v(0, Q, 0)
        } else {
            self.mul(Q, l)
        }
    }
    pub fn lerp(self, o: V3, n: i64, d: i64) -> V3 {
        self + (o - self).mul(n, d)
    }
}
/// Direction from yaw and pitch, Q20.
pub fn dir(yaw: i64, pitch: i64) -> V3 {
    let c = cos(pitch);
    v((sin(yaw) * c) >> 20, sin(pitch), (cos(yaw) * c) >> 20)
}

/// Closest points of two line pieces: positions along each in 0..=65536, and the points.
pub fn closest(p1: V3, q1: V3, p2: V3, q2: V3) -> (i64, i64, V3, V3) {
    const O: i64 = 65536;
    // tenths of a mm are enough for the ratios and keep everything in 64 bits (points up to 10 m apart)
    let small = |a: V3| v(a.x / 10, a.y / 10, a.z / 10);
    let (d1, d2) = (q1 - p1, q2 - p2);
    let (s1, s2, r) = (small(d1), small(d2), small(p1 - p2));
    let (a, e, f, b, c) = (s1.dot(s1), s2.dot(s2), s2.dot(r), s1.dot(s2), s1.dot(r));
    let (mut s, mut t);
    if a == 0 && e == 0 {
        s = 0;
        t = 0
    } else if a == 0 {
        s = 0;
        t = (f * O / e).clamp(0, O)
    } else if e == 0 {
        t = 0;
        s = (-c * O / a).clamp(0, O)
    } else {
        let den = (a * e - b * b) >> 16;
        s = if den > 0 { ((b * f - c * e) / den).clamp(0, O) } else { O / 2 };
        t = (b * s + f * O) / e;
        if t < 0 {
            t = 0;
            s = (-c * O / a).clamp(0, O)
        } else if t > O {
            t = O;
            s = ((b - c) * O / a).clamp(0, O)
        }
    }
    (s, t, p1 + d1.mul(s, 65536), p2 + d2.mul(t, 65536))
}
