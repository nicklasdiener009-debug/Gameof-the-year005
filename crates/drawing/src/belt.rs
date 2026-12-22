//! Belts and lifts: the pieces they are laid from, and the goods on them.

use crate::vec3::{Facing, Vec3};

/// A belt's picture repeats after this many metres.
pub const BELT_CYCLE: f32 = 4.0;
/// The first piece of a belt, in metres, where goods fall onto it from a machine.
const FALL_WITHIN: f32 = 0.3;
/// Metres of belt after which a glowing good has lost most of its glow.
const COOLING: f32 = 4.0;
/// A corner has a piece of its own from so many metres before it to as many behind it, and goods follow a
/// circle of this size round its inner side.
pub const ROUND: f32 = 0.5;
/// Metres that the round end of a belt takes, as its model is made. One lies on each side of a corner.
pub const NOSE: f32 = 0.605;
/// So much shorter it may become to fit between two corners. Then plain pieces go up to them.
const NOSE_LEAST: f32 = 0.6;
/// Less way than this between two ends isn't worth a piece of its own: they become longer.
const LEFT_OVER: f32 = 0.3;

/// The round end of a belt at a corner.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Nose {
    /// Where the belt goes on, half a corner and `long` from its point, and metres from the start until there.
    pub at: Vec3,
    pub far: f32,
    /// Along the belt.
    pub way: Vec3,
    /// 1 as the model is made.
    pub long: f32,
}

/// Goods as the simulation gives them, from the end of the belt to its start.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
#[repr(C)]
pub struct OnBelt {
    pub good: u32,
    /// Metres from the start.
    pub at: f32,
}

#[derive(Clone, Debug, PartialEq)]
pub struct Path {
    points: Vec<Vec3>,
    /// Metres from the start to each point.
    far: Vec<f32>,
    /// Whether there are pieces for corners.
    round: bool,
    noses: bool,
    /// Whether it begins and ends at the edge of something with a round end of its own.
    stops: [bool; 2],
}

/// A right angle in a level belt.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Corner {
    pub at: Vec3,
    /// The direction in which goods come.
    pub facing: Facing,
    pub right: bool,
    /// Metres from the start of the belt to where its piece begins.
    pub far: f32,
}

/// One piece of about a metre.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Piece {
    /// The middle of its start.
    pub at: Vec3,
    pub facing: Facing,
    pub length: f32,
    /// Metres from the start of the belt.
    pub far: f32,
    /// Sideways slant of both ends, as metres along per metre to the right. Pieces in a bend are cut
    /// like this so that they meet without a gap.
    pub slant: [f32; 2],
}

impl Path {
    /// Points that lie on each other count once. `None` if there is no way left.
    pub fn new(points: &[Vec3]) -> Option<Self> {
        let mut out = Self { points: vec![], far: vec![], round: false, noses: false, stops: [false; 2] };
        for &p in points {
            let step = out.points.last().map_or(0.0, |&b| (p - b).length());
            if out.points.is_empty() || step > 1e-3 {
                out.far.push(out.length() + step);
                out.points.push(p);
            }
        }
        (out.points.len() > 1).then_some(out)
    }

    /// With pieces for its corners.
    pub fn rounded(self, round: bool) -> Self {
        Self { round, ..self }
    }

    /// And with a round end of the belt before and behind each.
    pub fn nosed(self, noses: bool) -> Self {
        Self { noses, ..self }
    }

    /// Whether round ends lie at its beginning and its end, inside of its length. Only for a belt that has them.
    pub fn stopping(&mut self, stops: [bool; 2]) -> bool {
        let stops = stops.map(|s| s && self.noses);
        std::mem::replace(&mut self.stops, stops) != stops
    }

    /// Whether a round end lies at a point, and how far from it, or `None` for a straight or slanted joint.
    fn gap(&self, n: usize) -> Option<f32> {
        if n == 0 || n + 1 == self.points.len() {
            return self.stops[usize::from(n > 0)].then_some(0.0);
        }
        self.corner(n).map(|_| ROUND)
    }

    /// Metres that the corners take of the way from point `i` to the next, before and behind it, and the length of
    /// a round end there, where 1 is as the model is made and 0 is none.
    fn cut(&self, i: usize) -> ([f32; 2], f32) {
        let gaps = [i, i + 1].map(|n| self.gap(n));
        let count = gaps.iter().flatten().count() as f32;
        let left = self.far[i + 1] - self.far[i] - gaps.iter().flatten().sum::<f32>();
        let mut long = 0.0;
        if self.noses && count > 0.0 {
            let fits = left / (count * NOSE);
            let over = left - count * NOSE;
            long = if fits < NOSE_LEAST { 0.0 } else { fits.min(if over < LEFT_OVER { fits } else { 1.0 }) };
        }
        (gaps.map(|g| g.map_or(0.0, |g| g + long * NOSE)), long)
    }

    /// The round ends of the belt before and behind a point.
    pub fn noses(&self, i: usize) -> [Option<Nose>; 2] {
        let Some(gap) = self.gap(i) else { return [None; 2] };
        let one = |from: usize, side: f32| {
            let (_, long) = self.cut(from);
            let way = self.points[from + 1] - self.points[from];
            let way = way * (1.0 / way.length());
            let away = side * (gap + long * NOSE);
            (long > 0.0).then(|| Nose { at: self.points[i] + way * away, far: self.far[i] + away, way, long })
        };
        [i.checked_sub(1).and_then(|n| one(n, -1.0)), if i + 1 < self.points.len() { one(i, 1.0) } else { None }]
    }

    pub fn places(&self) -> impl DoubleEndedIterator<Item = Vec3> + '_ {
        self.points.iter().copied()
    }

    pub fn points(&self) -> usize {
        self.points.len()
    }

    /// The corner at a point, if it is one that has a piece.
    pub fn corner(&self, i: usize) -> Option<Corner> {
        if !self.round || i == 0 || i + 1 >= self.points.len() {
            return None;
        }
        let (a, b) = (self.points[i] - self.points[i - 1], self.points[i + 1] - self.points[i]);
        let (long, wide) = (a.length(), b.length());
        let level = a.y.abs().max(b.y.abs()) < 1e-3;
        // Two corners must not reach into each other.
        let fits = long.min(wide) >= 2.0 * ROUND - 1e-3;
        let square = (a.x * b.x + a.z * b.z).abs() < 0.02 * long * wide;
        let right = a.z * b.x - a.x * b.z > 0.0;
        (level && fits && square).then(|| Corner {
            at: self.points[i],
            facing: Facing::along(a),
            right,
            far: self.far[i] - ROUND,
        })
    }

    pub fn corners(&self) -> impl Iterator<Item = (usize, Corner)> + '_ {
        (1..self.points.len()).filter_map(|i| Some((i, self.corner(i)?)))
    }

    /// The points where the way bends: which one, the place, and the way behind it.
    pub fn bends(&self) -> impl Iterator<Item = (usize, Vec3, Vec3)> + '_ {
        let bent = |a: Vec3, b: Vec3| (a * (1.0 / a.length()) - b * (1.0 / b.length())).length() > 0.03;
        self.points.windows(3).enumerate().filter_map(move |(i, p)| {
            let (a, b) = (p[1] - p[0], p[2] - p[1]);
            bent(a, b).then_some((i + 1, p[1], b))
        })
    }

    pub fn length(&self) -> f32 {
        self.far.last().copied().unwrap_or(0.0)
    }

    pub fn start(&self) -> Vec3 {
        self.points[0]
    }

    pub fn end(&self) -> Vec3 {
        self.points[self.points.len() - 1]
    }

    /// Place and way at some distance from the start.
    pub fn at(&self, far: f32) -> (Vec3, Vec3) {
        let i = self.far.partition_point(|&f| f < far).clamp(1, self.points.len() - 1);
        let (a, b) = (self.points[i - 1], self.points[i]);
        for n in [i - 1, i] {
            let into = far - (self.far[n] - ROUND);
            if (0.0..=2.0 * ROUND).contains(&into) && self.corner(n).is_some() {
                let along = |from: usize| {
                    let way = self.points[from + 1] - self.points[from];
                    way * (1.0 / way.length())
                };
                let (from, to) = (along(n - 1), along(n));
                let (sin, cos) = (into / (2.0 * ROUND) * std::f32::consts::FRAC_PI_2).sin_cos();
                let at = self.points[n] + from * (ROUND * (sin - 1.0)) + to * (ROUND * (1.0 - cos));
                return (at, from * cos + to * sin);
            }
        }
        let part = ((far - self.far[i - 1]) / (self.far[i] - self.far[i - 1])).clamp(0.0, 1.0);
        (a.lerp(b, part), b - a)
    }

    /// Sideways slant at a point, half of the bend there.
    fn slant(&self, i: usize) -> f32 {
        if i == 0 || i + 1 == self.points.len() {
            return 0.0;
        }
        let (a, b) = (self.points[i] - self.points[i - 1], self.points[i + 1] - self.points[i]);
        let turn = (a.z * b.x - a.x * b.z).atan2(a.x * b.x + a.z * b.z);
        // A sharp corner has its own model.
        if turn.abs() < 0.7 {
            (turn / 2.0).tan()
        } else {
            0.0
        }
    }

    pub fn pieces(&self) -> impl Iterator<Item = Piece> + '_ {
        self.points.windows(2).enumerate().flat_map(move |(i, ends)| {
            let (whole, ([before, behind], _)) = (ends[1] - ends[0], self.cut(i));
            let along = whole * (1.0 / whole.length());
            let (start, way) = (ends[0] + along * before, whole - along * (before + behind));
            // Between two corners there may be nothing left.
            let left = way.length() > 1e-3 && (whole.length() - before - behind) > 1e-3;
            let count = way.length().round().max(1.0);
            let length = way.length() / count;
            let (facing, first, last) = (Facing::along(whole), self.slant(i), -self.slant(i + 1));
            (0..if left { count as usize } else { 0 }).map(move |n| Piece {
                at: start + way * (n as f32 / count),
                facing,
                length,
                far: self.far[i] + before + length * n as f32,
                slant: [if n == 0 { first } else { 0.0 }, if n + 1 == count as usize { last } else { 0.0 }],
            })
        })
    }
}

/// Where goods came from when they start on a belt.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Source {
    /// Metres that they fall onto the belt.
    pub drop: f32,
    /// How much they still glow, 0 to 1.
    pub hot: f32,
}

impl Source {
    /// Height above the belt.
    pub fn above(&self, far: f32) -> f32 {
        self.drop * (1.0 - (far / FALL_WITHIN).powi(2)).max(0.0)
    }

    pub fn heat(&self, far: f32) -> f32 {
        self.hot * (-far / COOLING).exp()
    }
}

/// How far each good moved since the tick before, and how many left; `step` is the most it can have moved. Goods
/// never overtake each other, so those that are missing left at the end.
pub fn moved(before: &[OnBelt], now: &[OnBelt], step: f32) -> (usize, Vec<f32>) {
    // Room for numbers that were rounded on the way here.
    let most = step * 1.5 + 0.002;
    let way = |b: &OnBelt, n: &OnBelt| {
        let d = n.at - b.at;
        (b.good == n.good && (-0.002..=most).contains(&d)).then_some(d.max(0.0))
    };
    let fits = |left: &usize| before[*left..].iter().zip(now).all(|(b, n)| way(b, n).is_some());
    let least = before.len().saturating_sub(now.len());
    let left = (least..=before.len()).find(fits).unwrap_or(before.len());
    let same = &before[left..];
    let each =
        |(i, n): (usize, &OnBelt)| same.get(i).and_then(|b| way(b, n)).unwrap_or(if n.at <= most { n.at } else { 0.0 });
    (left, now.iter().enumerate().map(each).collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn path(points: &[[f32; 3]]) -> Path {
        Path::new(&points.iter().map(|p| Vec3::new(p[0], p[1], p[2])).collect::<Vec<_>>()).expect("a way")
    }

    #[test]
    fn pieces_fill_the_whole_way() {
        let p = path(&[[0.0, 0.0, 0.0], [0.0, 0.0, 0.0], [0.0, 0.0, 3.4], [2.0, 1.0, 3.4]]);
        let pieces: Vec<Piece> = p.pieces().collect();
        let mut far = 0.0;
        for piece in &pieces {
            assert!((piece.far - far).abs() < 1e-4 && (0.7..1.5).contains(&piece.length));
            assert!((p.at(far).0 - piece.at).length() < 1e-3);
            far += piece.length;
        }
        assert!((far - p.length()).abs() < 1e-3);
        assert!(Path::new(&[Vec3::ZERO, Vec3::ZERO]).is_none());
    }

    /// The ends of two pieces at both edges of the belt lie on each other.
    #[test]
    fn pieces_in_a_bend_meet_without_a_gap() {
        let p = path(&[[0.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.3, 0.0, 1.95], [0.9, 0.0, 2.75]]);
        let p: Vec<Piece> = p.pieces().collect();
        for pair in p.windows(2) {
            for right in [-0.4, 0.4] {
                let corner = |p: &Piece, end: usize| {
                    let along = p.length * end as f32 + p.slant[end] * right;
                    p.at + Vec3::new(right, 0.0, along).turned(p.facing.turn)
                };
                let gap = (corner(&pair[0], 1) - corner(&pair[1], 0)).length();
                assert!(gap < 1e-3, "{gap}: {pair:?}");
            }
        }
    }

    #[test]
    fn a_corner_has_its_own_piece_and_goods_go_round_it() {
        let points = [[0.0, 1.0, 0.0], [0.0, 1.0, 3.0], [2.0, 1.0, 3.0], [2.0, 1.0, 5.0], [5.0, 2.0, 5.0]];
        let (sharp, p) = (path(&points), path(&points).rounded(true));
        assert_eq!(sharp.corners().count(), 0);
        let corners: Vec<(usize, bool, f32)> = p.corners().map(|(i, c)| (i, c.right, c.far)).collect();
        // The last one rises, so it stays as it was.
        assert_eq!(corners, [(1, true, 2.5), (2, false, 4.5)]);
        // Pieces and corners fill the whole way.
        let whole: f32 = p.pieces().map(|p| p.length).sum::<f32>() + 2.0 * 2.0 * ROUND;
        assert!((whole - p.length()).abs() < 1e-3);
        for piece in p.pieces() {
            assert!((p.at(piece.far).0 - piece.at).length() < 1e-3, "{piece:?}");
        }
        // No jump, no sharp turn, and never far from the inner side of the corner.
        let mut last = p.at(0.0);
        for n in 1..=(p.length() * 100.0) as usize {
            let now = p.at(n as f32 / 100.0);
            let (step, turn) = (
                (now.0 - last.0).length(),
                (now.1 * (1.0 / now.1.length()) - last.1 * (1.0 / last.1.length())).length(),
            );
            assert!((0.007..0.0101).contains(&step), "{n}: {step}");
            assert!(turn < 0.02 || n > 690, "{n}: {turn}");
            last = now;
        }
        let middle = p.at(3.0).0;
        assert!((middle - Vec3::new(0.5, 1.0, 2.5)).length() - ROUND < 1e-3, "{middle:?}");
        assert!(path(&[[0.0; 3], [0.0, 0.0, 0.8], [3.0, 0.0, 0.8]]).rounded(true).corner(1).is_none(), "too short");
    }

    #[test]
    fn goods_are_recognised_from_tick_to_tick() {
        let g = |good, at| OnBelt { good, at };
        let before = [g(1, 9.98), g(1, 5.0), g(2, 4.0)];
        assert_eq!(moved(&before, &[g(1, 5.0625), g(2, 4.0625), g(1, 0.03)], 0.06), (1, vec![0.0625, 0.0625, 0.03]));
        // A queue stands still.
        assert_eq!(moved(&before, &before, 0.06), (0, vec![0.0; 3]));
        // Seen for the first time: nothing is known, so nothing slides.
        assert_eq!(moved(&[], &[g(1, 5.0)], 0.06), (0, vec![0.0]));
    }
}
