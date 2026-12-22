//! The hands and the eyes of the player, as C sees them.

use crate::c::{code, numbers, FfLook, FfPoint, TURNS_BACK};
use crate::layout::c_structs;
use crate::{Choice, Eyes, Felt, Fingers, Grip};
use std::ptr::null;

const REMOVER: u32 = 100;

c_structs! {
    LAYOUT

    #[derive(Clone, Copy)]
    pub struct FfFingers {
        pub size: u32,
        pub held: u32,
        pub pressed: u32,
        pub raise: i32,
        pub seconds: f64,
        pub away: u32,
        pub reserved: u32,
    }

    #[derive(Clone, Copy, PartialEq, Debug)]
    pub struct FfFelt {
        pub what: u32,
        pub entity: u32,
        pub why: i32,
        pub on: u32,
    }

    pub struct FfHands {
        pub size: u32,
        pub list: u32,
        pub id: i32,
        pub kept: u32,
        pub fine: u32,
        pub removing: f32,
        pub look: *const FfLook,
        pub felt: *const FfFelt,
        pub felt_count: usize,
    }

    pub struct FfEyes {
        pub size: u32,
        pub tilt: f32,
        pub haste: f32,
        pub jolt: f32,
        pub place: FfPoint,
    }
}

/// How high the eyes are above the feet, in metres.
const EYES_UP: f64 = 1.66;

impl FfFingers {
    /// `None` while a screen has the mouse.
    pub fn read(&self) -> Option<Fingers> {
        let raise = self.raise.clamp(-100, 100);
        (self.away == 0).then_some(Fingers { held: self.held, pressed: self.pressed, raise })
    }
}

/// Holds what an `FfHands` points to.
pub struct Hands {
    felt: Vec<FfFelt>,
    face: FfHands,
}

impl Default for Hands {
    fn default() -> Self {
        let face = FfHands {
            size: size_of::<FfHands>() as u32,
            list: 0,
            id: -1,
            kept: 0,
            fine: 0,
            removing: 0.0,
            look: null(),
            felt: null(),
            felt_count: 0,
        };
        Self { felt: vec![], face }
    }
}

impl Hands {
    pub fn fill(&mut self, grip: &Grip, felt: &[Felt], look: *const FfLook) -> *const FfHands {
        self.felt = felt.iter().map(one).collect();
        let (list, id) = match grip.choice() {
            None => (0, -1),
            Some(Choice::Remove) => (REMOVER, -1),
            Some(Choice::Block(kind)) => numbers(kind),
            Some(Choice::Line(id)) => (4, id.0.into()),
        };
        self.face = FfHands {
            list,
            id,
            kept: grip.locked().into(),
            fine: grip.tool().fine().into(),
            removing: grip.removing() as f32,
            look,
            felt: self.felt.as_ptr(),
            felt_count: self.felt.len(),
            ..self.face
        };
        &self.face
    }
}

fn one(felt: &Felt) -> FfFelt {
    let mut new = FfFelt { what: 0, entity: 0, why: 0, on: 0 };
    match felt {
        Felt::Holds(_) => new.what = 1,
        Felt::Uses(entity) => (new.what, new.entity) = (2, entity.0),
        Felt::Strikes => new.what = 3,
        Felt::Ticks => new.what = 4,
        Felt::Refuses(why) => (new.what, new.why) = (5, why.as_ref().map_or(TURNS_BACK, code)),
        Felt::Fine(on) => (new.what, new.on) = (6, (*on).into()),
        Felt::OnlySame(on) => (new.what, new.on) = (7, (*on).into()),
    }
    new
}

/// `feet` in millimetres, `turn` where the player looks.
pub fn eyes(eyes: &Eyes, feet: [f64; 3], turn: u16) -> FfEyes {
    let (sin, cos) = (f64::from(turn) / 65536.0 * std::f64::consts::TAU).sin_cos();
    let [aside, up] = eyes.sway;
    FfEyes {
        size: size_of::<FfEyes>() as u32,
        tilt: eyes.tilt as f32,
        haste: eyes.haste as f32,
        jolt: eyes.jolt as f32,
        place: FfPoint {
            x: feet[0] / 1000.0 + aside * cos,
            y: eyes.height + EYES_UP + up,
            z: feet[2] / 1000.0 - aside * sin,
        },
    }
}
