//! Places goods along belts, ready for the graphics card.
//!
//! Positions arrive once per tick (50 ms). Each good carries how far it moved in that tick, and the
//! shader slides it along between ticks, one tick behind the simulation. So a frame between two
//! ticks sends nothing.

use crate::inside::{Carried, Work};
use crate::layout::Layout;
use godot::builtin::Vector3;

/// A good on a belt: where it is now and how far it moved during the last tick, in metres.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct OnBelt {
    pub at: f32,
    pub moved: f32,
    pub good: u16,
}

/// Whoever knows where the goods are: the client core in the game, a stand-in in the benchmark.
pub trait Goods {
    fn on_belt(&self, belt: u32, out: &mut Vec<OnBelt>);

    /// What a machine works on, and what lies in it. Returns whether that is known.
    fn in_machine(&self, _machine: u32, _out: &mut Work) -> bool {
        false
    }
}

/// Numbers per copy in every buffer: three rows of the transform, then four free values.
pub const STRIDE: usize = 16;

pub fn copy(x: Vector3, y: Vector3, z: Vector3, at: Vector3, free: [f32; 4]) -> [f32; STRIDE] {
    [
        x.x, y.x, z.x, at.x, //
        x.y, y.y, z.y, at.y, //
        x.z, y.z, z.z, at.z, //
        free[0], free[1], free[2], free[3],
    ]
}

/// Side, up and forward for something that lies along `forward`.
pub fn frame(forward: Vector3) -> (Vector3, Vector3, Vector3) {
    let flat = forward.x.hypot(forward.z);
    // Straight up or down has no sideways of its own.
    let side = if flat > 1e-4 { Vector3::new(forward.z / flat, 0.0, -forward.x / flat) } else { Vector3::RIGHT };
    (side, forward.cross(side), forward)
}

/// Walks along a path. Distances must not go down between calls.
pub struct Walker<'a> {
    path: &'a [Vector3],
    part: usize,
    start: f32,
    length: f32,
}

impl<'a> Walker<'a> {
    pub fn new(path: &'a [Vector3]) -> Self {
        Self { path, part: 0, start: 0.0, length: (path[1] - path[0]).length() }
    }

    pub fn at(&mut self, distance: f32) -> (Vector3, Vector3) {
        while distance > self.start + self.length && self.part + 2 < self.path.len() {
            self.start += self.length;
            self.part += 1;
            self.length = (self.path[self.part + 1] - self.path[self.part]).length();
        }
        let (a, b) = (self.path[self.part], self.path[self.part + 1]);
        let forward = (b - a) / self.length.max(1e-6);
        (a + forward * (distance - self.start).clamp(0.0, self.length), forward)
    }
}

/// Keeps what is ahead of the camera, a little wider than the picture, because it is sent per tick
/// while the camera turns every frame.
#[derive(Clone, Copy, Debug)]
pub struct Sight {
    pub eye: Vector3,
    pub ahead: Vector3,
    /// Half the angle of the cone in radians; more than a quarter turn means everything.
    pub half_angle: f32,
}

impl Sight {
    pub fn sees(&self, middle: Vector3, radius: f32) -> bool {
        let to = middle - self.eye;
        let far = to.length();
        if far <= radius || self.half_angle >= std::f32::consts::FRAC_PI_2 {
            return true;
        }
        let extra = (radius / far).min(1.0).asin();
        (to.dot(self.ahead) / far).clamp(-1.0, 1.0).acos() <= self.half_angle + extra
    }
}

/// The first piece of a belt, in metres, where goods fall onto it from a machine.
const FALL_WITHIN: f32 = 0.3;

/// Hands out the goods of one belt: item number, distance to the eye and the numbers for the buffer.
pub fn place(
    layout: &Layout,
    belt: u32,
    goods: &[OnBelt],
    eye: Vector3,
    range: f32,
    mut each: impl FnMut(u16, f32, [f32; STRIDE]),
) {
    let path = layout.path(belt);
    let line = &layout.belts[belt as usize];
    let above = |at: f32| Vector3::UP * (line.drop * (1.0 - (at / FALL_WITHIN).powi(2)).max(0.0));
    let (mut now, mut before) = (Walker::new(path), Walker::new(path));
    for g in goods {
        let (at, forward) = now.at(g.at);
        let (was, _) = before.at((g.at - g.moved).max(0.0));
        // What just left the machine is still as high as there. Later nothing may hang in the air on a
        // stopped belt.
        let falls = g.moved > 0.0 || g.at <= 0.0;
        let (at, was) = if falls { (at + above(g.at), was + above((g.at - g.moved).max(0.0))) } else { (at, was) };
        let far = (at - eye).length();
        if far > range {
            continue;
        }
        let (side, up, ahead) = frame(forward);
        // Lifts carry their goods upright.
        let lifted = up.y.abs() < 0.3;
        let back = at - was;
        let at = if lifted { at + up * 0.3 } else { at };
        let (side, up, ahead) = if lifted { (Vector3::RIGHT, Vector3::UP, Vector3::BACK) } else { (side, up, ahead) };
        each(
            g.good,
            far,
            copy(side, up, ahead, at, [back.x, back.y, back.z, dyed(g.good, line.hot * (-g.at / COOLING).exp())]),
        );
    }
}

/// Metres of belt after which a glowing good has lost most of its glow.
const COOLING: f32 = 4.0;

/// Item number, with how much it glows behind the point.
fn dyed(good: u16, hot: f32) -> f32 {
    good as f32 + hot.clamp(0.0, 1.0) * 0.9
}

/// The same numbers for a good inside a machine that stands at `at`, turned by `turn`.
pub fn place_inside(c: &Carried, machine: Vector3, turn: f32) -> (Vector3, [f32; STRIDE]) {
    let round = |v: Vector3| v.rotated(Vector3::UP, turn);
    let (at, moved, forward) = (machine + round(c.at), round(c.moved), round(c.forward));
    let (side, up, ahead) = frame(forward);
    let upright = up.y.abs() < 0.3;
    let (side, up, ahead) = if upright { (Vector3::RIGHT, Vector3::UP, Vector3::BACK) } else { (side, up, ahead) };
    (at, copy(side, up, ahead, at, [moved.x, moved.y, moved.z, dyed(c.good, c.hot)]))
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::layout::Good;
    use godot::builtin::Color;

    fn corner() -> Layout {
        let mut l = Layout { goods: vec![Good { shape: 0, colour: Color::WHITE }], ..Default::default() };
        l.add_belt(&[Vector3::ZERO, Vector3::new(3.0, 0.0, 0.0), Vector3::new(3.0, 4.0, 0.0)], 2.0, 0);
        l
    }

    fn placed(goods: &[OnBelt], range: f32) -> Vec<f32> {
        let mut out = vec![];
        place(&corner(), 0, goods, Vector3::ZERO, range, |_, _, c| out.extend(c));
        out
    }

    #[test]
    fn goods_follow_the_corner_and_know_where_they_came_from() {
        let b = placed(&[OnBelt { at: 4.0, moved: 2.0, good: 0 }], 100.0);
        // On the lift it hangs a little in front.
        assert_eq!([b[3], b[7], b[11]], [3.0, 1.0, -0.3]);
        assert_eq!([b[12], b[13], b[14]], [1.0, 1.0, 0.0]);
        assert_eq!(b.len(), STRIDE);
    }

    #[test]
    fn a_good_that_just_arrived_starts_at_the_beginning() {
        let b = placed(&[OnBelt { at: 0.5, moved: 2.0, good: 0 }], 100.0);
        assert_eq!([b[3], b[12]], [0.5, 0.5]);
    }

    #[test]
    fn goods_from_a_machine_drop_onto_the_belt() {
        let mut l = corner();
        l.belts[0].drop = 0.15;
        let height = |at: f32, moved: f32| {
            let mut out = [0.0; STRIDE];
            place(&l, 0, &[OnBelt { at, moved, good: 0 }], Vector3::ZERO, 100.0, |_, _, c| out = c);
            (out[7], out[13])
        };
        assert_eq!(height(0.0, 0.0), (0.15, 0.0));
        let (high, back) = height(0.2, 0.1);
        assert!(high > 0.0 && high < 0.15 && back < 0.0);
        assert_eq!(height(0.4, 0.0).0, 0.0);
        assert_eq!(height(0.1, 0.0), (0.0, 0.0));
    }

    #[test]
    fn far_goods_are_left_to_the_painted_belt() {
        assert!(placed(&[OnBelt { at: 3.0, moved: 0.0, good: 0 }], 2.0).is_empty());
    }

    #[test]
    fn frames_are_right_angled_and_not_mirrored() {
        for f in [Vector3::RIGHT, Vector3::UP, Vector3::DOWN, Vector3::new(0.6, 0.48, 0.64)] {
            let (x, y, z) = frame(f);
            assert!(x.dot(y).abs() < 1e-5 && y.dot(z).abs() < 1e-5 && x.dot(z).abs() < 1e-5);
            assert!((x.cross(y) - z).length() < 1e-5, "{f}");
        }
    }

    #[test]
    fn sight_never_drops_what_touches_the_cone() {
        let s = Sight { eye: Vector3::ZERO, ahead: Vector3::FORWARD, half_angle: 0.6 };
        assert!(s.sees(Vector3::new(0.0, 0.0, -50.0), 1.0));
        assert!(s.sees(Vector3::new(0.0, 0.0, 5.0), 6.0));
        assert!(!s.sees(Vector3::new(0.0, 0.0, 50.0), 6.0));
        // Just outside the cone, but large enough to reach into it.
        let edge = Vector3::new(0.7f32.sin(), 0.0, -0.7f32.cos()) * 50.0;
        assert!(!s.sees(edge, 1.0) && s.sees(edge, 6.0));
    }
}
