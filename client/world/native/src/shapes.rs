//! Shapes of trees and rocks, made here from tubes, cards and cut stone.
//!
//! Every corner carries the place on its picture and, in the alpha of its colour, which
//! picture: the order of `PLANTS` in `make_textures.py`. The colour itself is a tint,
//! where 0.8 leaves the picture as it is.

use crate::Owned;
use godot::classes::rendering_server::{ArrayType, PrimitiveType};
use godot::classes::{Material, RenderingServer};
use godot::prelude::*;
use std::f32::consts::{PI, TAU};

/// Pictures, in the order of `PLANTS`. `Ore` is stone with veins in the colour of the thing.
#[derive(Clone, Copy)]
enum Skin {
    Bark = 0,
    BirchBark = 1,
    OakLeaves = 2,
    Needles = 3,
    BirchLeaves = 4,
    FarOak = 11,
    FarPine = 12,
    FarBirch = 13,
    FarDead = 14,
    Stone = 15,
    Ore = 16,
}

/// Triangles, clockwise seen from their front.
#[derive(Default)]
pub struct Shape {
    pub points: Vec<Vector3>,
    pub corners: Vec<i32>,
    /// All three empty, or one for each point.
    pub normals: Vec<Vector3>,
    pub colours: Vec<Color>,
    pub uvs: Vec<Vector2>,
}

/// Same numbers on every machine, so that a tree is the same tree for everybody.
struct Dice(u32);

impl Dice {
    /// From 0 up to 1.
    fn next(&mut self) -> f32 {
        self.0 = self.0.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
        (self.0 >> 8) as f32 / (1 << 24) as f32
    }

    fn between(&mut self, low: f32, high: f32) -> f32 {
        low + (high - low) * self.next()
    }

    /// Any direction, all equally likely.
    fn way(&mut self) -> Vector3 {
        let (y, a) = (self.between(-1.0, 1.0), self.between(0.0, TAU));
        let r = (1.0 - y * y).sqrt();
        Vector3::new(a.cos() * r, y, a.sin() * r)
    }
}

fn v(x: f32, y: f32, z: f32) -> Vector3 {
    Vector3::new(x, y, z)
}

impl Shape {
    pub fn arrays(&self) -> VarArray {
        let mut arrays = VarArray::new();
        arrays.resize(ArrayType::MAX.ord() as usize, &Variant::nil());
        let mut set = |at: ArrayType, v: Variant| arrays.set(at.ord() as usize, &v);
        set(ArrayType::VERTEX, PackedVector3Array::from(self.points.as_slice()).to_variant());
        if !self.normals.is_empty() {
            set(ArrayType::NORMAL, PackedVector3Array::from(self.normals.as_slice()).to_variant());
            set(ArrayType::COLOR, PackedColorArray::from(self.colours.as_slice()).to_variant());
            set(ArrayType::TEX_UV, PackedVector2Array::from(self.uvs.as_slice()).to_variant());
        }
        if !self.corners.is_empty() {
            set(ArrayType::INDEX, PackedInt32Array::from(self.corners.as_slice()).to_variant());
        }
        arrays
    }

    pub fn upload(&self, material: &Gd<Material>) -> Owned {
        let arrays = self.arrays();
        let mut server = RenderingServer::singleton();
        let mesh = server.mesh_create();
        server.mesh_add_surface_from_arrays(mesh, PrimitiveType::TRIANGLES, &arrays);
        server.mesh_surface_set_material(mesh, 0, material.get_rid());
        Owned(mesh)
    }

    fn corner(&mut self, p: Vector3, normal: Vector3, uv: (f32, f32), tint: f32, skin: Skin) -> i32 {
        self.points.push(p);
        self.normals.push(normal);
        self.uvs.push(Vector2::new(uv.0, uv.1));
        self.colours.push(Color::from_rgba(tint, tint, tint, skin as u8 as f32 / 255.0));
        self.points.len() as i32 - 1
    }

    /// A round stem through some points, each with its thickness.
    fn tube(&mut self, line: &[(Vector3, f32)], sides: i32, tint: f32, skin: Skin) {
        let mut rows = vec![];
        let mut long = 0.0;
        for (i, &(p, radius)) in line.iter().enumerate() {
            let (before, after) = (line[i.saturating_sub(1)].0, line[(i + 1).min(line.len() - 1)].0);
            let along = (after - before).normalized_or_zero();
            let side =
                along.cross(if along.x.abs() < 0.8 { Vector3::RIGHT } else { Vector3::BACK }).normalized_or_zero();
            let front = along.cross(side);
            long += (p - before).length();
            let row = (0..=sides).map(|k| {
                let a = k as f32 / sides as f32 * TAU;
                let out = side * a.cos() + front * a.sin();
                self.corner(p + out * radius, out, (k as f32 / sides as f32, long * 0.4), tint, skin)
            });
            rows.push(row.collect::<Vec<_>>());
        }
        for pair in rows.windows(2) {
            for k in 0..sides as usize {
                let (a, b, c, d) = (pair[0][k], pair[0][k + 1], pair[1][k], pair[1][k + 1]);
                self.corners.extend([a, c, b, b, c, d]);
            }
        }
    }

    /// A flat piece of picture. `right` and `up` reach from its middle to its edges.
    /// Light falls on it as on the round crown it belongs to, not as on a sheet of paper.
    fn card(&mut self, middle: Vector3, right: Vector3, up: Vector3, crown: Vector3, tint: f32, skin: Skin) {
        let at = [(-1.0, 1.0), (1.0, 1.0), (1.0, -1.0), (-1.0, -1.0)];
        let c = at.map(|(x, y)| {
            let p = middle + right * x + up * y;
            let light = (p - crown).normalized_or_zero();
            self.corner(p, light, (0.5 + 0.5 * x, 0.5 - 0.5 * y), tint, skin)
        });
        self.corners.extend([c[0], c[1], c[2], c[0], c[2], c[3]]);
    }

    /// Cards in every direction through a lump of leaves.
    fn leaves(
        &mut self,
        dice: &mut Dice,
        middle: Vector3,
        size: Vector3,
        count: i32,
        card: f32,
        crown: Vector3,
        skin: Skin,
    ) {
        for _ in 0..count {
            let way = dice.way();
            let p = middle + way * size * dice.between(0.45, 1.0);
            let face = (way + dice.way() * 0.8).normalized_or_zero();
            let right = face.cross(dice.way()).normalized_or_zero();
            let up = right.cross(face);
            let s = card * dice.between(0.8, 1.2) * 0.5;
            // Darker inside and below.
            let tint = 0.62 + 0.16 * ((p - crown).length() / 2.6).min(1.0) + 0.08 * way.y;
            self.card(p, right * s, up * s, crown, tint, skin);
        }
    }

    /// The whole tree as a picture on crossed cards, for far away.
    fn picture(&mut self, wide: f32, high: f32, skin: Skin) {
        for i in 0..2 {
            let a = i as f32 * PI / 2.0;
            let right = v(a.cos(), 0.0, a.sin()) * wide / 2.0;
            self.card(
                v(0.0, high / 2.0 - 0.15, 0.0),
                right,
                v(0.0, high / 2.0, 0.0),
                v(0.0, high * 0.1, 0.0),
                0.8,
                skin,
            );
        }
    }

    /// A stone cut by flat planes: `fine` 1 is 32 triangles, each more is four times as many.
    fn rock(&mut self, seed: u32, size: Vector3, fine: i32, skin: Skin) {
        let mut dice = Dice(seed);
        let cuts: Vec<(Vector3, f32)> = (0..12).map(|_| (dice.way(), dice.between(0.58, 0.95))).collect();
        let n = 1 << fine;
        let cut = |d: Vector3| {
            let far = cuts.iter().filter(|c| d.dot(c.0) > 0.05).map(|c| c.1 / d.dot(c.0)).fold(1.25, f32::min);
            d * far * size + v(0.0, size.y * 0.35, 0.0)
        };
        for face in 0..8 {
            let sign = |bit: i32| if face & bit == 0 { 1.0 } else { -1.0 };
            let (x, y, z) = (v(sign(1), 0.0, 0.0), v(0.0, sign(2), 0.0), v(0.0, 0.0, sign(4)));
            let at = |i: i32, j: i32| {
                let (a, b) = (i as f32 / n as f32, j as f32 / n as f32);
                cut((x * a + y * b + z * (1.0 - a - b)).normalized_or_zero())
            };
            for i in 0..n {
                for j in 0..n - i {
                    let mut three = vec![[at(i, j), at(i + 1, j), at(i, j + 1)]];
                    if i + j + 1 < n {
                        three.push([at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]);
                    }
                    for [a, mut b, mut c] in three {
                        let mut normal = (c - a).cross(b - a).normalized_or_zero();
                        if normal.dot(a + b + c - v(0.0, size.y, 0.0)) < 0.0 {
                            (b, c, normal) = (c, b, -normal);
                        }
                        let first = [a, b, c].map(|p| {
                            let flat = if normal.y.abs() > 0.6 {
                                (p.x, p.z)
                            } else if normal.x.abs() > normal.z.abs() {
                                (p.z, p.y)
                            } else {
                                (p.x, p.y)
                            };
                            self.corner(p, normal, (flat.0 * 0.5, flat.1 * 0.5), 0.8, skin)
                        });
                        self.corners.extend(first);
                    }
                }
            }
        }
    }
}

/// How a kind of thing looks: near, at middle distance, and far away. Sizes in metres.
/// Rocks are not drawn far away.
pub fn of(name: &str) -> [Option<Shape>; 3] {
    let make = |f: &dyn Fn(&mut Shape)| {
        let mut s = Shape::default();
        f(&mut s);
        Some(s)
    };
    match name {
        "pine" => [
            make(&|s| pine(s, 7, 9, true)),
            make(&|s| pine(s, 5, 6, false)),
            make(&|s| s.picture(6.6, 9.8, Skin::FarPine)),
        ],
        "birch" => [
            make(&|s| birch(s, 5, 12, 1.1, true)),
            make(&|s| birch(s, 3, 5, 1.9, false)),
            make(&|s| s.picture(8.2, 8.6, Skin::FarBirch)),
        ],
        "dead_tree" => {
            [make(&|s| dead(s, true)), make(&|s| dead(s, false)), make(&|s| s.picture(7.6, 7.6, Skin::FarDead))]
        }
        "boulder" => [make(&|s| crag(s, 3)), make(&|s| crag(s, 1)), None],
        "stone" => [
            make(&|s| s.rock(5, v(0.62, 0.45, 0.52), 2, Skin::Stone)),
            make(&|s| s.rock(5, v(0.62, 0.45, 0.52), 1, Skin::Stone)),
            None,
        ],
        // Oak, and whatever is new and has no shape of its own yet.
        _ => [
            make(&|s| oak(s, 18, 1.35, true)),
            make(&|s| oak(s, 7, 2.1, false)),
            make(&|s| s.picture(8.6, 8.4, Skin::FarOak)),
        ],
    }
}

/// An old oak: a thick twisted trunk, heavy crooked limbs, leaves in flat clouds.
fn oak(s: &mut Shape, cards: i32, size: f32, fine: bool) {
    let mut dice = Dice(7);
    let crown = v(0.0, 4.0, 0.0);
    let (sides, thin) = if fine { (10, 5) } else { (5, 3) };
    let trunk = [
        (v(0.0, -0.6, 0.0), 0.86),
        (v(0.02, 0.25, 0.0), 0.56),
        (v(0.22, 1.0, 0.10), 0.43),
        (v(0.12, 1.8, 0.30), 0.42),
        (v(-0.22, 2.6, 0.16), 0.36),
        (v(-0.10, 3.3, -0.10), 0.27),
    ];
    s.tube(&trunk, sides, 0.8, Skin::Bark);
    if fine {
        // Roots like claws that run into the ground.
        for i in 0..6 {
            let a = i as f32 * TAU / 6.0 + dice.between(-0.3, 0.3);
            let (out, long) = (v(a.cos(), 0.0, a.sin()), dice.between(0.9, 1.6));
            let bend = v(-out.z, 0.0, out.x) * dice.between(-0.3, 0.3);
            let root = [
                (out * 0.2 + v(0.0, 0.75, 0.0), 0.2),
                (out * 0.6 * long + v(0.0, 0.12, 0.0) + bend, 0.17),
                (out * 1.35 * long - v(0.0, 0.3, 0.0), 0.05),
            ];
            s.tube(&root, 5, 0.70, Skin::Bark);
        }
        // Stubs of limbs lost long ago.
        for (y, a, long) in [(1.5, 0.6_f32, 0.55), (2.3, 3.4, 0.7)] {
            let out = v(a.cos(), 0.25, a.sin());
            s.tube(
                &[
                    (v(0.1, y, 0.2), 0.2),
                    (v(0.1, y, 0.2) + out * long, 0.11),
                    (v(0.1, y + 0.12, 0.2) + out * long * 1.25, 0.03),
                ],
                5,
                0.66,
                Skin::Bark,
            );
        }
    }
    let limbs = [
        (0.2, 2.3, 3.7, 2.2),
        (1.35, 1.7, 4.6, 2.9),
        (2.5, 2.7, 3.9, 2.4),
        (3.6, 1.9, 5.0, 3.1),
        (4.7, 2.5, 4.2, 2.6),
        (5.6, 1.2, 5.9, 3.2),
    ];
    for (a, out, high, from) in limbs {
        let way = v(f32::cos(a), 0.0, f32::sin(a));
        let side = v(-way.z, 0.0, way.x);
        let end = way * out + v(0.0, high, 0.0);
        let start = v(-0.1, from, 0.1);
        // Out, then sharply up, then out again.
        let line = [
            (start, 0.24),
            (start.lerp(end, 0.35) + side * 0.28 - v(0.0, 0.22, 0.0), 0.17),
            (start.lerp(end, 0.68) - side * 0.25 + v(0.0, 0.18, 0.0), 0.11),
            (end, 0.04),
        ];
        s.tube(&line, thin, 0.74, Skin::Bark);
        s.leaves(&mut dice, end + v(0.0, 0.35, 0.0), v(1.45, 0.62, 1.45), cards, size, crown, Skin::OakLeaves);
        let low = start.lerp(end, 0.7) + side * 0.8;
        s.leaves(
            &mut dice,
            low + v(0.0, 0.25, 0.0),
            v(0.85, 0.42, 0.85),
            cards / 2,
            size * 0.85,
            crown,
            Skin::OakLeaves,
        );
    }
}

fn birch(s: &mut Shape, sides: i32, cards: i32, size: f32, fine: bool) {
    let mut dice = Dice(23);
    let trunk =
        [(v(0.0, -0.5, 0.0), 0.22), (v(0.05, 1.5, 0.0), 0.15), (v(-0.08, 4.0, 0.1), 0.10), (v(0.05, 7.4, 0.0), 0.02)];
    s.tube(&trunk, if fine { sides + 2 } else { sides }, 0.8, Skin::BirchBark);
    for i in 0..8 {
        let (a, t) = (i as f32 * 2.4, i as f32 / 7.0);
        let out = 1.05 * (1.0 - t * 0.7);
        let lump = v(a.cos() * out, 3.3 + 4.0 * t, a.sin() * out);
        if fine {
            s.tube(&[(v(0.0, lump.y - 0.8, 0.0), 0.06), (lump, 0.015)], 3, 0.6, Skin::BirchBark);
        }
        s.leaves(&mut dice, lump, v(0.75, 0.85, 0.75), cards, size, v(0.0, 4.6, 0.0), Skin::BirchLeaves);
    }
}

/// A fir as a stack of heavy skirts with ragged hems, each a little askew.
fn pine(s: &mut Shape, skirts: i32, around: i32, fine: bool) {
    let mut dice = Dice(41);
    let trunk = [
        (v(0.0, -0.5, 0.0), 0.44),
        (v(0.0, 0.4, 0.0), 0.28),
        (v(0.16, 3.2, 0.05), 0.21),
        (v(-0.10, 6.2, -0.06), 0.13),
        (v(0.42, 9.8, 0.10), 0.02),
    ];
    s.tube(&trunk, if fine { 8 } else { 3 }, 0.8, Skin::Bark);
    for i in 0..skirts {
        let t = i as f32 / (skirts - 1) as f32;
        let wide = (2.55 * (1.0 - t).powf(0.85) + 0.42) * dice.between(0.88, 1.1);
        let high = 2.5 - 0.9 * t;
        let foot = 1.5 + 6.5 * t;
        let lean = v(0.12 * (t * 7.0).sin() + 0.34 * t * t * t, 0.0, 0.08 * (t * 5.0).cos());
        let tilt = (dice.between(-0.10, 0.10), dice.between(-0.10, 0.10));
        let tint = 0.62 + 0.24 * t;
        let mut ring = vec![];
        for k in 0..=around * 2 {
            let hem = k % (around * 2);
            // Each skirt has its own hem; the first and last corner are the same one.
            let ragged = ((hem as f32 * 12.9898 + i as f32 * 78.233).sin() * 43_758.547).fract().abs();
            let point = hem % 2 == 0;
            let a = (hem as f32 / (around * 2) as f32 + i as f32 * 0.13) * TAU;
            let far = wide * if point { 0.94 + 0.16 * ragged } else { 0.70 + 0.10 * ragged };
            let out = v(a.cos(), 0.0, a.sin());
            let drop = if point { -0.28 - 0.30 * ragged } else { 0.10 };
            let low = lean + out * far + v(0.0, foot + drop + far * (tilt.0 * a.cos() + tilt.1 * a.sin()), 0.0);
            let mid = lean + out * wide * 0.42 + v(0.0, foot + high * 0.50, 0.0);
            let light = (out + v(0.0, 0.55, 0.0)).normalized_or_zero();
            let u = k as f32 / (around * 2) as f32 * 2.0;
            ring.push([
                s.corner(low, light, (u, 1.0), tint * if point { 1.12 } else { 0.8 }, Skin::Needles),
                s.corner(mid, light, (u, 0.45), tint * 0.86, Skin::Needles),
            ]);
        }
        let tip = s.corner(lean + v(0.0, foot + high, 0.0), Vector3::UP, (0.5, 0.0), tint * 0.7, Skin::Needles);
        for pair in ring.windows(2) {
            let ([a, b], [c, d]) = (pair[0], pair[1]);
            s.corners.extend([a, b, c, c, b, d, b, tip, d]);
        }
    }
}

fn dead(s: &mut Shape, fine: bool) {
    fn limb(s: &mut Shape, dice: &mut Dice, from: Vector3, way: Vector3, long: f32, thick: f32, left: i32) {
        let bent = (way + dice.way() * 0.28).normalized_or_zero();
        let (knee, tip) = (from + way * long * 0.5, from + (way + bent) * long * 0.5);
        s.tube(
            &[(from, thick), (knee, thick * 0.75), (tip, thick * 0.4)],
            if thick > 0.12 { 7 } else { 3 },
            0.95,
            Skin::Bark,
        );
        if left > 0 {
            for t in [0.45, 0.72, 1.0] {
                let next = (bent + dice.way() * 0.85 + v(0.0, 0.15, 0.0)).normalized_or_zero();
                let shorter = long * dice.between(0.42, 0.62);
                limb(s, dice, from.lerp(tip, t), next, shorter, thick * 0.42, left - 1);
            }
        }
    }
    limb(
        s,
        &mut Dice(3),
        v(0.0, -0.5, 0.0),
        v(0.06, 1.0, 0.03).normalized_or_zero(),
        4.0,
        0.32,
        if fine { 3 } else { 1 },
    );
}

/// Three slabs that lean on each other, split by frost.
fn crag(s: &mut Shape, fine: i32) {
    for (seed, at, size, lean) in [
        (11, v(0.0, 0.0, 0.0), v(0.85, 1.75, 0.75), v(0.22, 1.0, 0.05)),
        (19, v(0.75, -0.1, 0.35), v(0.7, 1.0, 0.6), v(0.35, 1.0, -0.1)),
        (31, v(-0.7, -0.15, -0.25), v(0.65, 0.75, 0.8), v(0.1, 1.0, 0.25)),
    ] {
        let first = s.points.len();
        s.rock(seed, size, fine, Skin::Stone);
        for p in &mut s.points[first..] {
            *p = v(p.x + lean.x * p.y, p.y, p.z + lean.z * p.y) + at;
        }
    }
}

/// A lump of ore: stone with veins, whose colour comes from each one.
pub fn ore(fine: i32) -> Shape {
    let mut s = Shape::default();
    s.rock(29, v(1.0, 1.75, 0.9), fine, Skin::Ore);
    s
}

pub fn pebble() -> Shape {
    let mut s = Shape::default();
    s.rock(17, v(0.26, 0.17, 0.21), 1, Skin::Stone);
    s
}

pub fn bush() -> Shape {
    let mut s = Shape::default();
    let mut dice = Dice(61);
    for (at, size, cards) in
        [(v(0.0, 0.5, 0.0), 0.55, 10), (v(0.55, 0.35, 0.2), 0.38, 6), (v(-0.35, 0.3, 0.45), 0.36, 6)]
    {
        s.leaves(&mut dice, at, v(size, size * 0.85, size), cards, 0.85, v(0.0, 0.1, 0.0), Skin::OakLeaves);
    }
    s
}
