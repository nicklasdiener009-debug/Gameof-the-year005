use std::ops::{Add, Mul, Neg, Sub};

/// Metres: x east, y up, z north.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
#[repr(C)]
pub struct Vec3 {
    pub x: f32,
    pub y: f32,
    pub z: f32,
}

impl Vec3 {
    pub const ZERO: Self = Self::new(0.0, 0.0, 0.0);

    pub const fn new(x: f32, y: f32, z: f32) -> Self {
        Self { x, y, z }
    }

    pub fn up(y: f32) -> Self {
        Self::new(0.0, y, 0.0)
    }

    pub fn dot(self, o: Self) -> f32 {
        self.x * o.x + self.y * o.y + self.z * o.z
    }

    pub fn length(self) -> f32 {
        self.dot(self).sqrt()
    }

    pub fn lerp(self, to: Self, part: f32) -> Self {
        self + (to - self) * part
    }

    /// Clockwise as seen from above, so a quarter turn takes north to east.
    pub fn turned(self, turn: f32) -> Self {
        let (s, c) = turn.sin_cos();
        Self::new(self.x * c + self.z * s, self.y, self.z * c - self.x * s)
    }

    pub fn flat(self) -> f32 {
        self.x.hypot(self.z)
    }
}

impl Add for Vec3 {
    type Output = Self;
    fn add(self, o: Self) -> Self {
        Self::new(self.x + o.x, self.y + o.y, self.z + o.z)
    }
}

impl Sub for Vec3 {
    type Output = Self;
    fn sub(self, o: Self) -> Self {
        self + -o
    }
}

impl Neg for Vec3 {
    type Output = Self;
    fn neg(self) -> Self {
        self * -1.0
    }
}

impl Mul<f32> for Vec3 {
    type Output = Self;
    fn mul(self, by: f32) -> Self {
        Self::new(self.x * by, self.y * by, self.z * by)
    }
}

/// Which way something faces: `turn` clockwise from north, `rise` up from level, in radians.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
#[repr(C)]
pub struct Facing {
    pub turn: f32,
    pub rise: f32,
}

impl Facing {
    pub fn along(v: Vec3) -> Self {
        Self { turn: v.x.atan2(v.z), rise: v.y.atan2(v.flat()) }
    }

    /// Goods stay upright on lifts, where the way has no direction seen from above.
    pub fn carried(v: Vec3) -> Self {
        let facing = Self::along(v);
        if facing.rise.abs() > 1.2 {
            Self::default()
        } else {
            facing
        }
    }
}
