//! Which mesh stands for what. Simple shapes at first; finished models replace them one by one.

use crate::grid::Detail;
use crate::layout::Layout;
use crate::mesh::{Mesh, BELT_CYCLE};
use crate::model::Model;
use crate::parts::{self, Triangles};
use godot::builtin::{Basis, Rid, Vector3};
use std::f32::consts::{FRAC_PI_2, PI};

/// The one texture sheet of all models.
#[derive(Clone, Copy)]
pub struct Sheet {
    pub colour: Rid,
    pub normal: Rid,
    /// Shade, roughness, metal.
    pub orm: Rid,
    pub glow: Rid,
}

#[derive(Clone)]
pub struct Looks {
    pub sheet: Option<Sheet>,
    /// In the order of [`Layout::kinds`].
    pub kinds: Vec<Model>,
    /// 1 m along z, starting at 0, running towards +z.
    pub belt: [Mesh; 4],
    /// Up to this level a belt is laid from pieces of 1 m; beyond, one piece is stretched.
    pub belt_pieces_to: Detail,
    /// 1 m along z, starting at 0.
    pub shaft: [Mesh; 4],
    pub pipe: [Mesh; 4],
    pub joint: [Mesh; 4],
    /// 1 m high; belts run along z.
    pub leg: [Mesh; 4],
    /// Shapes of goods: near and further away.
    pub goods: Vec<[Mesh; 2]>,
}

pub const ALL: [Detail; 4] = [Detail::Near, Detail::Middle, Detail::Far, Detail::Horizon];

impl Looks {
    pub fn simple(layout: &Layout, triangles: Triangles) -> Self {
        let kind = |k| {
            let smoke: Vec<_> = parts::chimneys(k).collect();
            let lights: Vec<_> = smoke.iter().take(1).map(|_| Vector3::new(0.0, 1.5, k.size.z / 2.0)).collect();
            Model {
                levels: ALL.map(|d| parts::machine(k, d, triangles)),
                smoke,
                fires: lights.clone(),
                lights,
                ways: Default::default(),
            }
        };
        Self {
            sheet: None,
            kinds: layout.kinds.iter().map(kind).collect(),
            belt: ALL.map(parts::belt),
            belt_pieces_to: Detail::Near,
            shaft: ALL.map(|d| parts::rod(true, d)),
            pipe: ALL.map(|d| parts::rod(false, d)),
            joint: ALL.map(parts::joint),
            leg: ALL.map(parts::leg),
            goods: (0..parts::SHAPES).map(|s| [parts::good(s), parts::simple_good()]).collect(),
        }
    }

    /// Models look north, which is -z, and have their origin in the middle. Belts here run towards +z.
    pub fn use_belt(&mut self, belt: &Model) {
        let m = belt.placed(Basis::from_axis_angle(Vector3::UP, PI), 1.0, Vector3::new(0.0, 0.0, 0.5));
        let [near, middle, ..] = m.levels;
        // Far belts carry painted goods, which needs the plain strip.
        self.belt = [near, middle, parts::belt(Detail::Far), parts::belt(Detail::Horizon)];
        self.belt_pieces_to = Detail::Middle;
    }

    /// The model is 2 m long along x, at a height of 1.5 m, with its own supports.
    pub fn use_shaft(&mut self, shaft: &Model) {
        let turn = Basis::from_axis_angle(Vector3::UP, FRAC_PI_2);
        let m = shaft.placed(turn, 1.0, Vector3::new(0.0, -1.5, 1.0));
        self.shaft = m.levels.map(|mut l| {
            for v in l.at.iter_mut() {
                v.z /= 2.0;
            }
            for p in l.pivot.iter_mut() {
                p[2] /= 2.0;
            }
            l
        });
    }

    /// Everything but machines and goods, from the finished models that are there.
    pub fn use_kit<'m>(&mut self, model: impl Fn(&str) -> Option<&'m Model>) {
        if let Some(m) = model("belt_1") {
            self.use_belt(m);
        }
        if let Some(m) = model("shaft_1") {
            self.use_shaft(m);
        }
        if let Some(m) = model("belt_leg") {
            self.use_leg(m);
        }
    }

    pub fn use_leg(&mut self, leg: &Model) {
        self.leg = leg.levels.clone();
    }

    pub fn use_good(&mut self, shape: usize, good: &Model) {
        self.goods[shape] = [good.levels[0].clone(), good.levels[1].clone()];
    }
}

/// How many cycles a near belt makes per metre.
pub const NEAR_CYCLES_PER_METRE: f32 = 1.0 / BELT_CYCLE;
