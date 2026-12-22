//! Whole-number geometry. Lengths in 1/16 mm, angles in 1/100 degree, sine in 1/2^20.
use std::sync::OnceLock;
pub type V = [i64; 3];
pub const Q: i64 = 1 << 20;
static SIN: OnceLock<Vec<i64>> = OnceLock::new();
fn table() -> &'static [i64] {
    SIN.get_or_init(|| (0..=9000i128).map(|c| {
        // Taylor series in 2^-60, whole numbers only: the same table on every machine
        let x = c * 3622009729038561421 / 18000; let x2 = (x * x) >> 60; let (mut t, mut s) = (x, x);
        for k in 1..9i128 { t = -((t * x2) >> 60) / (2 * k * (2 * k + 1)); s += t; }
        ((s + (1 << 39)) >> 40) as i64 }).collect())
}
pub fn sin(a: i64) -> i64 {
    let t = table(); let mut a = a; if a < 0 { a += 36000 } if !(0..36000).contains(&a) { a = a.rem_euclid(36000) }
    match a { 0..=9000 => t[a as usize], 9001..=18000 => t[(18000 - a) as usize], 18001..=27000 => -t[(a - 18000) as usize], _ => -t[(36000 - a) as usize] }
}
pub fn cos(a: i64) -> i64 { sin(a + 9000) }
pub fn isqrt(n: i64) -> i64 { if n <= 0 { 0 } else { n.isqrt() } }
/// angle of (x, y) in 1/100 degree, by halving on the sine table
pub fn atan2(y: i64, x: i64) -> i64 {
    if x == 0 && y == 0 { return 0; }
    let (ax, ay) = (x.abs(), y.abs()); let (mut lo, mut hi) = (0, 9000);
    let (mut ax, mut ay) = (ax, ay); while ax.max(ay) > 1 << 40 { ax >>= 8; ay >>= 8 } // products stay inside 64 bits
    while lo < hi { let m = (lo + hi) / 2; if sin(m) * ax < cos(m) * ay { lo = m + 1 } else { hi = m } }
    let a = if x < 0 { 18000 - lo } else { lo }; if y < 0 { -a } else { a }
}
pub fn wrap(a: i64) -> i64 { let a = a.rem_euclid(36000); if a > 18000 { a - 36000 } else { a } }
pub fn sub(a: V, b: V) -> V { [a[0] - b[0], a[1] - b[1], a[2] - b[2]] }
pub fn add(a: V, b: V) -> V { [a[0] + b[0], a[1] + b[1], a[2] + b[2]] }
pub fn dot(a: V, b: V) -> i64 { a[0] * b[0] + a[1] * b[1] + a[2] * b[2] }
pub fn len(a: V) -> i64 { isqrt(dot(a, a)) }
pub fn lerp(a: V, b: V, n: i64, d: i64) -> V { [a[0] + (b[0] - a[0]) * n / d, a[1] + (b[1] - a[1]) * n / d, a[2] + (b[2] - a[2]) * n / d] }
/// a + dir (in 2^-20) * l
pub fn along(a: V, d: V, l: i64) -> V { [a[0] + d[0] * l / Q, a[1] + d[1] * l / Q, a[2] + d[2] * l / Q] }
/// Closest points of two line pieces. Returns squared distance and the two places in 1/1000 of their length.
pub fn closest(p1: V, q1: V, p2: V, q2: V) -> (i64, i64, i64) {
    let (d1, d2, r) = (sub(q1, p1), sub(q2, p2), sub(p1, p2));
    let (a, e, f) = (dot(d1, d1).max(1), dot(d2, d2).max(1), dot(d2, r)); let (c, b) = (dot(d1, r), dot(d1, d2));
    let den = a as i128 * e as i128 - b as i128 * b as i128;
    let cl = |x: i64| x.clamp(0, 1000);
    let mut s = if den * 1000 > a as i128 * e as i128 { ((b as i128 * f as i128 - c as i128 * e as i128) * 1000 / den).clamp(0, 1000) as i64 } else { 500 };
    let mut t = (b * s / 1000 + f) * 1000 / e;
    if t < 0 || t > 1000 { t = cl(t); s = cl((b * t / 1000 - c) * 1000 / a); }
    let d = sub(lerp(p1, q1, s, 1000), lerp(p2, q2, t, 1000)); (dot(d, d), s, t)
}
