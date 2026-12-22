//! Trees, rocks and plants: heavy, a little crooked, calm surfaces.
//!
//! Everything is solid. Leaves and blades are small folded sheets, not pictures with holes:
//! that stays sharp and smooth at any distance and is what Unreal's Nanite draws fastest.
//! Colours are painted on the corners, large and soft; there is no picture to load.

use crate::math::{v, Dice, UP, V3};
use std::f32::consts::{PI, TAU};

/// What a part is made of. Each becomes its own material in Unreal, by this name.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Stuff {
    Bark,
    Leaf,
    Stone,
    Ore,
    Water,
}

impl Stuff {
    pub fn name(self) -> &'static str {
        match self {
            Stuff::Bark => "Bark",
            Stuff::Leaf => "Leaf",
            Stuff::Stone => "Stone",
            Stuff::Ore => "Ore",
            Stuff::Water => "Water",
        }
    }
}

/// Triangles of one material, counter-clockwise seen from their front.
#[derive(Default)]
pub struct Part {
    pub points: Vec<V3>,
    pub normals: Vec<V3>,
    /// Red, green, blue as light adds them up, and in alpha how much it sways in the wind.
    pub colours: Vec<[f32; 4]>,
    pub corners: Vec<u32>,
}

impl Part {
    pub fn corner(&mut self, p: V3, normal: V3, colour: [f32; 3], sway: f32) -> u32 {
        self.points.push(p);
        self.normals.push(normal);
        self.colours.push([colour[0], colour[1], colour[2], sway.clamp(0.0, 1.0)]);
        self.points.len() as u32 - 1
    }

    /// Rows of points as one smooth skin. `round` closes each row. The front is on the right
    /// hand when going up the rows along the row's direction; `inside_out` turns it over.
    fn skin(&mut self, rows: &[Vec<(V3, [f32; 3], f32)>], round: bool, inside_out: bool) {
        let wide = rows[0].len();
        let first = self.points.len() as u32;
        for row in rows {
            for &(p, colour, sway) in row {
                self.corner(p, v(0.0, 0.0, 0.0), colour, sway);
            }
        }
        let across = if round { wide } else { wide - 1 };
        let start = self.corners.len();
        for r in 0..rows.len() as u32 - 1 {
            for c in 0..across as u32 {
                let next = (c + 1) % wide as u32;
                let at = |r: u32, c: u32| first + r * wide as u32 + c;
                let (a, b, up, over) = (at(r, c), at(r, next), at(r + 1, c), at(r + 1, next));
                if inside_out {
                    self.corners.extend([a, up, b, b, up, over]);
                } else {
                    self.corners.extend([a, b, up, b, over, up]);
                }
            }
        }
        self.soften(first as usize, start);
    }

    /// Normals as the average of the triangles that meet in a point.
    fn soften(&mut self, first: usize, start: usize) {
        for t in self.corners[start..].chunks_exact(3) {
            let [a, b, c] = [t[0], t[1], t[2]].map(|i| self.points[i as usize]);
            let normal = (b - a).cross(c - a);
            for &i in t {
                self.normals[i as usize] = self.normals[i as usize] + normal;
            }
        }
        for n in &mut self.normals[first..] {
            *n = n.unit();
        }
    }
}

#[derive(Default)]
pub struct Shape {
    pub parts: Vec<(Stuff, Part)>,
}

/// From the usual way to write a colour to light.
pub fn colour(hex: u32) -> [f32; 3] {
    [hex >> 16, hex >> 8 & 255, hex & 255].map(|c| {
        let c = c as f32 / 255.0;
        if c <= 0.04045 {
            c / 12.92
        } else {
            ((c + 0.055) / 1.055).powf(2.4)
        }
    })
}

fn times(c: [f32; 3], by: f32) -> [f32; 3] {
    c.map(|c| c * by)
}

fn mix(a: [f32; 3], b: [f32; 3], t: f32) -> [f32; 3] {
    [0, 1, 2].map(|i| a[i] + (b[i] - a[i]) * t)
}

fn smooth(a: f32, b: f32, x: f32) -> f32 {
    let t = ((x - a) / (b - a)).clamp(0.0, 1.0);
    t * t * (3.0 - 2.0 * t)
}

/// A soft curve through all points, `fine` steps between two of them.
fn curve(line: &[(V3, f32)], fine: usize) -> Vec<(V3, f32)> {
    let mut out = vec![];
    for i in 0..line.len() - 1 {
        let at = |j: isize| line[(i as isize + j).clamp(0, line.len() as isize - 1) as usize];
        let (a, b, c, d) = (at(-1), at(0), at(1), at(2));
        for s in 0..fine {
            let t = s as f32 / fine as f32;
            let (t2, t3) = (t * t, t * t * t);
            let w = [
                -0.5 * t3 + t2 - 0.5 * t,
                1.5 * t3 - 2.5 * t2 + 1.0,
                -1.5 * t3 + 2.0 * t2 + 0.5 * t,
                0.5 * t3 - 0.5 * t2,
            ];
            let p = a.0 * w[0] + b.0 * w[1] + c.0 * w[2] + d.0 * w[3];
            out.push((p, (b.1 + (c.1 - b.1) * t).max(0.004)));
        }
    }
    out.push(line[line.len() - 1]);
    out
}

/// How a stem looks: colour in the hollows and on the ridges, how deep and how many ridges.
#[derive(Clone, Copy)]
struct Wood {
    dark: [f32; 3],
    light: [f32; 3],
    ridges: f32,
    deep: f32,
    /// Height above which it sways, and how much more for each metre.
    sway: (f32, f32),
}

impl Shape {
    pub fn part(&mut self, stuff: Stuff) -> &mut Part {
        if let Some(i) = self.parts.iter().position(|p| p.0 == stuff) {
            return &mut self.parts[i].1;
        }
        self.parts.push((stuff, Part::default()));
        &mut self.parts.last_mut().unwrap().1
    }

    pub fn triangles(&self) -> usize {
        self.parts.iter().map(|p| p.1.corners.len() / 3).sum()
    }

    /// A heavy stem with soft ridges that wind around it.
    fn stem(&mut self, line: &[(V3, f32)], fine: usize, sides: usize, wood: Wood) {
        let line = curve(line, fine);
        let mut side = v(1.0, 0.0, 0.0);
        let mut long = 0.0;
        let mut rows = vec![];
        for (i, &(p, radius)) in line.iter().enumerate() {
            let (before, after) = (line[i.saturating_sub(1)].0, line[(i + 1).min(line.len() - 1)].0);
            let along = (after - before).unit();
            // Carried along, so that the skin never twists by itself.
            side = (side - along * side.dot(along)).unit();
            let front = side.cross(along);
            long += (p - before).length();
            let row = (0..sides).map(|k| {
                let a = k as f32 / sides as f32 * TAU;
                let wave =
                    0.6 * (a * wood.ridges + long * 1.1).sin() + 0.4 * (a * (wood.ridges - 2.0) - long * 0.8).sin();
                let q = p + (side * a.cos() + front * a.sin()) * radius * (1.0 + wood.deep * wave);
                let tone = smooth(-0.8, 0.9, wave + 0.35 * (long * 2.3).sin());
                // Damp and dark at the foot.
                let foot = 0.62 + 0.38 * smooth(0.0, 1.4, q.y);
                (q, times(mix(wood.dark, wood.light, tone), foot), (q.y - wood.sway.0) * wood.sway.1)
            });
            rows.push(row.collect::<Vec<_>>());
        }
        self.part(Stuff::Bark).skin(&rows, true, true);
    }

    /// One folded sheet from its stalk to its tip. Light falls on it as on the round mass it
    /// belongs to, so that a crown reads as one calm shape.
    #[allow(clippy::too_many_arguments)]
    fn leaf(&mut self, root: V3, along: V3, face: V3, long: f32, wide: f32, light: V3, colour: [f32; 3], sway: f32) {
        let side = along.cross(face).unit() * (wide * 0.5);
        let face = side.cross(along).unit();
        let part = self.part(Stuff::Leaf);
        let first = root;
        let mid = root + along * (long * 0.5) + face * (wide * 0.16);
        let tip = root + along * long - face * (long * 0.14);
        let n = |lean: V3| (light * 0.75 + face * 0.25 + lean * 0.18).unit();
        let out = side.unit();
        let root = part.corner(root, n(V3::default()), times(colour, 0.70), sway * 0.8);
        let mut edge = |t: f32, w: f32, tone: f32| {
            let p = first + along * (long * t) - face * (long * 0.10 * t * t);
            let l = part.corner(p - side * w, n(-out), times(colour, tone * 0.92), sway);
            let r = part.corner(p + side * w, n(out), times(colour, tone * 1.05), sway);
            (l, r)
        };
        let (l, r) = edge(0.30, 0.92, 0.88);
        let (l2, r2) = edge(0.68, 0.80, 1.02);
        let m = part.corner(mid, n(V3::default()), colour, sway);
        let t = part.corner(tip, n(along), times(colour, 1.15), sway);
        part.corners.extend([root, r, m, root, m, l, m, r, r2, m, l2, l, m, r2, t, m, t, l2]);
    }

    /// A cloud of leaves that overlap like scales around a dark heart.
    #[allow(clippy::too_many_arguments)]
    fn cloud(
        &mut self,
        dice: &mut Dice,
        middle: V3,
        size: V3,
        count: usize,
        long: f32,
        paint: [[f32; 3]; 3],
        droop: f32,
        crown: V3,
    ) {
        let sway = |p: V3| 0.35 + 0.05 * p.y;
        // The heart closes the gaps between the leaves.
        let rows: Vec<_> = (0..=6)
            .map(|i| {
                let a = (i as f32 / 6.0 - 0.5) * PI;
                (0..10).map(move |k| {
                    let b = k as f32 / 10.0 * TAU;
                    middle + v(a.cos() * b.cos(), a.sin(), a.cos() * b.sin()).scale(size) * 0.72
                })
            })
            .map(|row| row.map(|p| (p, times(paint[0], 0.6), sway(p))).collect::<Vec<_>>())
            .collect();
        self.part(Stuff::Leaf).skin(&rows, true, true);
        for i in 0..count {
            // Evenly over the ball, with a little luck.
            let y = 1.0 - 2.0 * (i as f32 + 0.5) / count as f32;
            let a = i as f32 * 2.399_963 + dice.between(-0.25, 0.25);
            let flat = (1.0 - y * y).sqrt();
            let way = v(a.cos() * flat, y, a.sin() * flat);
            let p = middle + way.scale(size) * dice.between(0.74, 0.96);
            let light = ((p - crown).unit() * 0.55 + way * 0.45).unit();
            let out = v(way.x, way.y * 0.4 - droop, way.z) + dice.way() * 0.35;
            let face = (way + dice.way() * 0.25).unit();
            let along = (out - face * out.dot(face) * 0.75).unit();
            // Large patches of tone, light on top and dark below.
            let tone = 0.5 + 0.38 * way.y + 0.12 * (p.x * 1.3 + p.z * 1.7).sin() + dice.between(-0.10, 0.10);
            let c = if tone < 0.5 {
                mix(paint[0], paint[1], (tone * 2.0).clamp(0.0, 1.0))
            } else {
                mix(paint[1], paint[2], (tone * 2.0 - 1.0).clamp(0.0, 1.0))
            };
            let s = long * dice.between(0.85, 1.2);
            self.leaf(p, along, face, s, s * 0.62, light, c, sway(p));
        }
    }

    /// A stone cut by planes whose edges are worn round. `n` pieces along each of its edges.
    #[allow(clippy::too_many_arguments)]
    fn rock(
        &mut self,
        seed: u32,
        size: V3,
        lean: V3,
        at: V3,
        n: usize,
        stuff: Stuff,
        paint: [[f32; 3]; 2],
        cuts: usize,
    ) {
        const WORN: i32 = 26;
        let mut dice = Dice(seed);
        let cuts: Vec<(V3, f32)> = (0..cuts).map(|_| (dice.way(), dice.between(0.60, 0.95))).collect();
        let far = |d: V3| {
            let sum: f32 =
                cuts.iter().map(|c| (d.dot(c.0) / c.1).max(0.0).powi(WORN)).sum::<f32>() + 0.75f32.powi(WORN);
            sum.powf(-1.0 / WORN as f32)
        };
        let place = |d: V3| {
            let p = (d * far(d)).scale(size) + UP * (size.y * 0.35);
            p + v(lean.x * p.y, 0.0, lean.z * p.y) + at
        };
        let part = self.part(stuff);
        // Six sides of a box, blown up to a ball. Corners on the seams are made twice, with
        // the same normal, because it comes from the surface itself.
        for side in 0..6 {
            let (axis, sign) = (side / 2, if side % 2 == 0 { 1.0 } else { -1.0 });
            let way = |i: f32, j: f32| {
                let (a, b) = ((i / n as f32 * 2.0 - 1.0) * PI / 4.0, (j / n as f32 * 2.0 - 1.0) * PI / 4.0);
                let (a, b) = (a.tan(), b.tan() * sign);
                match axis {
                    0 => v(sign, a, b),
                    1 => v(b, sign, a),
                    _ => v(a, b, sign),
                }
                .unit()
            };
            let first = part.points.len() as u32;
            for j in 0..=n {
                for i in 0..=n {
                    let d = way(i as f32, j as f32);
                    let p = place(d);
                    // Two directions along the surface, the same from whichever side.
                    let s = d.cross(if d.y.abs() < 0.9 { UP } else { v(1.0, 0.0, 0.0) }).unit();
                    let t = s.cross(d);
                    let step = |w: V3| place((d + w * 0.02).unit()) - place((d - w * 0.02).unit());
                    let mut normal = step(s).cross(step(t)).unit();
                    if normal.dot(d) < 0.0 {
                        normal = -normal;
                    }
                    let tone = 0.5 + 0.5 * (p.y * 2.4 + 1.2 * (p.x * 1.1 + p.z * 0.9).sin()).sin();
                    let c = mix(paint[0], paint[1], 0.35 * tone + 0.65 * smooth(-0.5, 0.9, normal.y));
                    let foot = 0.6 + 0.4 * smooth(0.0, 0.7, p.y);
                    part.corner(p, normal, times(c, foot), 0.0);
                }
            }
            let row = n as u32 + 1;
            for j in 0..n as u32 {
                for i in 0..n as u32 {
                    let a = first + j * row + i;
                    part.corners.extend([a, a + 1, a + row, a + 1, a + row + 1, a + row]);
                }
            }
        }
    }
}

const OAK_WOOD: (u32, u32) = (0x35261C, 0x6E4B33);
const OAK_LEAVES: [u32; 3] = [0x2B2F19, 0x566031, 0x8C8440];
const FIR: [u32; 3] = [0x14231F, 0x1F3530, 0x3B5140];
const BIRCH_LEAVES: [u32; 3] = [0x3A3F1E, 0x747436, 0xB09A48];
const BUSH_LEAVES: [u32; 3] = [0x232A18, 0x454E2C, 0x6E6F3C];

/// Every shape of this module by the name of its file: things of the map first.
pub fn all() -> Vec<(&'static str, Shape)> {
    let make = |f: fn(&mut Shape)| {
        let mut s = Shape::default();
        f(&mut s);
        s
    };
    vec![
        ("oak", make(oak)),
        ("pine", make(fir)),
        ("birch", make(birch)),
        ("dead_tree", make(dead)),
        ("boulder", make(crag)),
        ("stone", make(|s| rock(s, 5, v(0.62, 0.45, 0.52), 8, Stuff::Stone))),
        ("ore", make(|s| rock(s, 29, v(1.0, 1.75, 0.9), 14, Stuff::Ore))),
        ("grass", make(|s| tuft(s, 3, 9, 0.46, 0.055, &[0x2C3118, 0x525A2E, 0x7C7A42]))),
        ("dry_grass", make(|s| tuft(s, 8, 8, 0.58, 0.045, &[0x3A2F1B, 0x6B5A33, 0x9A8250]))),
        ("reed", make(|s| tuft(s, 13, 8, 1.35, 0.05, &[0x23281A, 0x4B5230, 0x857B4B]))),
        ("flowers", make(flowers)),
        ("fern", make(fern)),
        ("bush", make(bush)),
        ("pebble", make(|s| rock(s, 17, v(0.26, 0.17, 0.21), 4, Stuff::Stone))),
    ]
}

fn oak(s: &mut Shape) {
    let mut dice = Dice(7);
    let crown = v(0.0, 3.6, 0.0);
    let wood = Wood { dark: colour(OAK_WOOD.0), light: colour(OAK_WOOD.1), ridges: 7.0, deep: 0.10, sway: (3.0, 0.03) };
    let trunk = [
        (v(0.0, -0.7, 0.0), 0.80),
        (v(0.02, 0.15, 0.0), 0.58),
        (v(0.22, 1.0, 0.10), 0.43),
        (v(0.12, 1.8, 0.30), 0.41),
        (v(-0.22, 2.6, 0.16), 0.37),
        (v(-0.10, 3.4, -0.10), 0.26),
        (v(0.12, 4.6, -0.05), 0.12),
    ];
    s.stem(&trunk, 4, 22, wood);
    // Roots like claws that run into the ground.
    for i in 0..6 {
        let a = i as f32 * TAU / 6.0 + dice.between(-0.3, 0.3);
        let (out, long) = (v(a.cos(), 0.0, a.sin()), dice.between(1.0, 1.7));
        let bend = v(-out.z, 0.0, out.x) * dice.between(-0.3, 0.3);
        let root = [
            (out * 0.12 + UP * 1.0, 0.16),
            (out * 0.46 + UP * 0.36, 0.23),
            (out * 0.95 * long + UP * 0.04 + bend, 0.15),
            (out * 1.5 * long - UP * 0.35 + bend * 1.6, 0.05),
        ];
        s.stem(&root, 3, 10, Wood { ridges: 4.0, ..wood });
    }
    let paint = OAK_LEAVES.map(colour);
    let limbs = [
        (0.2, 2.3, 3.9, 2.2),
        (1.35, 1.7, 4.8, 2.9),
        (2.5, 2.7, 4.1, 2.4),
        (3.6, 1.9, 5.2, 3.1),
        (4.7, 2.5, 4.4, 2.6),
        (5.6, 1.1, 6.0, 3.3),
    ];
    for (a, out, high, from) in limbs {
        let way = v(f32::cos(a), 0.0, f32::sin(a));
        let side = v(-way.z, 0.0, way.x);
        let end = way * out + UP * high;
        let start = v(-0.1, from, 0.1);
        // Out, then sharply up, then out again.
        let line = [
            (start, 0.27),
            (start.lerp(end, 0.35) + side * 0.30 - UP * 0.24, 0.19),
            (start.lerp(end, 0.68) - side * 0.25 + UP * 0.18, 0.13),
            (end, 0.05),
        ];
        s.stem(&line, 4, 10, Wood { ridges: 4.0, ..wood });
        s.cloud(&mut dice, end + UP * 0.35, v(1.55, 0.72, 1.55), 130, 0.62, paint, 0.25, crown);
        let low = start.lerp(end, 0.72) + side * 0.95;
        s.cloud(&mut dice, low + UP * 0.3, v(0.95, 0.50, 0.95), 60, 0.54, paint, 0.25, crown);
    }
}

/// A fir as a stack of heavy skirts with ragged hems, each a little askew.
fn fir(s: &mut Shape) {
    let mut dice = Dice(41);
    let wood = Wood { dark: colour(0x2B211B), light: colour(0x594334), ridges: 6.0, deep: 0.09, sway: (2.0, 0.03) };
    let trunk = [
        (v(0.0, -0.5, 0.0), 0.46),
        (v(0.0, 0.5, 0.0), 0.29),
        (v(0.16, 3.2, 0.05), 0.21),
        (v(-0.10, 6.2, -0.06), 0.13),
        (v(0.42, 9.9, 0.10), 0.02),
    ];
    s.stem(&trunk, 3, 14, wood);
    let paint = FIR.map(colour);
    const SKIRTS: usize = 8;
    for i in 0..SKIRTS {
        let t = i as f32 / (SKIRTS - 1) as f32;
        let wide = (2.6 * (1.0 - t).powf(0.85) + 0.40) * dice.between(0.90, 1.10);
        let high = 2.6 - 1.0 * t;
        let foot = 1.35 + 6.7 * t;
        let lean = v(0.12 * (t * 7.0).sin() + 0.36 * t * t * t, 0.0, 0.08 * (t * 5.0).cos());
        let tilt = (dice.between(-0.09, 0.09), dice.between(-0.09, 0.09));
        let points = 11 - i / 2;
        let around = points * 6;
        let hems: Vec<(f32, f32)> = (0..points).map(|_| (dice.between(0.90, 1.12), dice.between(0.22, 0.62))).collect();
        let turn = dice.between(0.0, TAU);
        // From the hem to the tip, and back under it to the trunk.
        let ring = |down: f32, under: bool| {
            (0..around)
                .map(|k| {
                    let u = k as f32 / around as f32 * points as f32;
                    let (far, drop) = hems[u as usize % points];
                    // Each bough is a rounded tongue; between two the hem draws in.
                    let tongue = (u.fract() * PI).sin().powf(0.7);
                    let a = k as f32 / around as f32 * TAU + turn;
                    let edge = down.powf(1.6);
                    let reach = wide * down.powf(0.82) * (1.0 + edge * (far * (0.72 + 0.28 * tongue) - 1.0));
                    let (x, z) = (a.cos() * reach, a.sin() * reach);
                    let curl = high * (1.0 - down.powf(1.25)) - edge * drop * tongue;
                    let y = foot + curl + down * (tilt.0 * x + tilt.1 * z) - if under { 0.10 } else { 0.0 };
                    let p = lean + v(x, y, z);
                    let tone = 0.15 + 0.55 * edge * tongue + 0.30 * t + 0.10 * (a * 3.0 + t * 9.0).sin();
                    let c = if under {
                        times(paint[0], 0.45)
                    } else if tone < 0.5 {
                        mix(paint[0], paint[1], tone * 2.0)
                    } else {
                        mix(paint[1], paint[2], (tone * 2.0 - 1.0).min(1.0))
                    };
                    (p, c, 0.05 + 0.035 * p.y + 0.12 * edge)
                })
                .collect::<Vec<_>>()
        };
        let mut rows: Vec<_> = [1.0, 0.86, 0.66, 0.44, 0.22, 0.02].map(|d| ring(d, false)).into();
        s.part(Stuff::Leaf).skin(&rows, true, true);
        rows = [0.25, 0.7, 1.0].map(|d| ring(d, true)).into();
        // The lower edge of both is the same line.
        rows[2] = ring(1.0, false).into_iter().map(|(p, _, w)| (p, times(paint[0], 0.6), w)).collect();
        s.part(Stuff::Leaf).skin(&rows, true, true);
    }
}

fn birch(s: &mut Shape) {
    let mut dice = Dice(23);
    let wood = Wood { dark: colour(0x4A443D), light: colour(0xB9B1A2), ridges: 5.0, deep: 0.05, sway: (1.5, 0.05) };
    let trunk =
        [(v(0.0, -0.5, 0.0), 0.24), (v(0.10, 1.5, 0.0), 0.16), (v(-0.14, 4.0, 0.16), 0.11), (v(0.12, 7.4, 0.0), 0.02)];
    s.stem(&trunk, 5, 12, wood);
    let paint = BIRCH_LEAVES.map(colour);
    for i in 0..9 {
        let (a, t) = (i as f32 * 2.4, i as f32 / 8.0);
        let out = 1.25 * (1.0 - t * 0.75);
        let lump = v(a.cos() * out, 3.1 + 4.2 * t, a.sin() * out);
        s.stem(
            &[(v(-0.02, lump.y - 1.0, 0.05), 0.07), (lump * 0.6 + UP * (lump.y * 0.4 - 0.15), 0.045), (lump, 0.015)],
            3,
            6,
            wood,
        );
        s.cloud(&mut dice, lump, v(0.80, 0.86, 0.80) * (1.0 - 0.25 * t), 60, 0.44, paint, 0.7, v(0.0, 4.4, 0.0));
    }
}

fn dead(s: &mut Shape) {
    fn limb(s: &mut Shape, dice: &mut Dice, from: V3, way: V3, long: f32, thick: f32, left: i32, wood: Wood) {
        let bent = (way + dice.way() * 0.32).unit();
        let (knee, tip) = (from + way * (long * 0.5), from + (way + bent) * (long * 0.5));
        let sides = if thick > 0.2 {
            16
        } else if thick > 0.08 {
            8
        } else {
            5
        };
        s.stem(&[(from, thick), (knee, thick * 0.72), (tip, thick * 0.30)], 4, sides, wood);
        if left > 0 {
            for t in [0.45, 0.72, 0.98] {
                let next = (bent + dice.way() * 0.85 + UP * 0.15).unit();
                let shorter = long * dice.between(0.42, 0.62);
                limb(s, dice, from.lerp(tip, t), next, shorter, thick * 0.42, left - 1, wood);
            }
        }
    }
    let wood = Wood { dark: colour(0x2E2925), light: colour(0x6F675C), ridges: 6.0, deep: 0.12, sway: (3.0, 0.02) };
    limb(s, &mut Dice(3), v(0.0, -0.5, 0.0), v(0.06, 1.0, 0.03).unit(), 4.0, 0.36, 3, wood);
}

const STONES: [u32; 2] = [0x3A3B40, 0x85837F];

fn rock(s: &mut Shape, seed: u32, size: V3, n: usize, stuff: Stuff) {
    s.rock(seed, size, V3::default(), V3::default(), n, stuff, STONES.map(colour), 12);
}

/// Three slabs that lean on each other, split by frost.
fn crag(s: &mut Shape) {
    for (seed, at, size, lean) in [
        (11, v(0.0, 0.0, 0.0), v(0.85, 1.75, 0.75), v(0.22, 0.0, 0.05)),
        (19, v(0.75, -0.1, 0.35), v(0.7, 1.0, 0.6), v(0.35, 0.0, -0.1)),
        (31, v(-0.7, -0.15, -0.25), v(0.65, 0.75, 0.8), v(0.1, 0.0, 0.25)),
    ] {
        s.rock(seed, size, lean, at, 16, Stuff::Stone, STONES.map(colour), 12);
    }
}

/// Broad blades from one root, dark at the foot. Lit from above like the ground.
fn tuft(s: &mut Shape, seed: u32, blades: usize, high: f32, wide: f32, paint: &[u32; 3]) {
    let mut dice = Dice(seed);
    let paint = paint.map(colour);
    for i in 0..blades {
        let a = i as f32 * 2.399_963 + dice.between(-0.3, 0.3);
        let way = v(a.cos(), 0.0, a.sin());
        let long = high * dice.between(0.65, 1.15);
        let bend = dice.between(0.25, 0.75);
        let root = way * dice.between(0.01, 0.10);
        blade(s, root, way, long, wide * dice.between(0.8, 1.3), bend, paint);
    }
}

fn blade(s: &mut Shape, root: V3, way: V3, long: f32, wide: f32, bend: f32, paint: [[f32; 3]; 3]) {
    let side = v(-way.z, 0.0, way.x);
    let part = s.part(Stuff::Leaf);
    let first = part.points.len() as u32;
    for (t, w) in [(0.0f32, 0.75), (0.4, 1.0), (0.75, 0.72), (1.0, 0.0)] {
        let p = root + UP * (long * (t - 0.18 * bend * t * t)) + way * (long * bend * t * t);
        let c = if t < 0.5 { mix(paint[0], paint[1], t * 2.0) } else { mix(paint[1], paint[2], t * 2.0 - 1.0) };
        let lean = side * (wide * 0.5 * w);
        // Light as on the meadow, with a little of the blade's own turn.
        let normal = (UP + way * 0.25).unit();
        let sway = t * t * (0.35 + 0.5 * long);
        part.corner(p - lean, (normal - side * 0.2).unit(), c, sway);
        if w > 0.0 {
            part.corner(p + lean, (normal + side * 0.2).unit(), c, sway);
        }
    }
    for r in 0..2 {
        let a = first + r * 2;
        part.corners.extend([a, a + 1, a + 2, a + 1, a + 3, a + 2]);
    }
    part.corners.extend([first + 4, first + 5, first + 6]);
}

fn flowers(s: &mut Shape) {
    tuft(s, 21, 6, 0.40, 0.05, &[0x2C3118, 0x525A2E, 0x7C7A42]);
    let mut dice = Dice(5);
    let stalk = [0x2C3118, 0x4C5230, 0x5F6438].map(colour);
    for (i, c) in [0xC98A3A, 0xB8B09A, 0x9C4A34].into_iter().enumerate() {
        let a = i as f32 * 2.1 + 0.4;
        let way = v(a.cos(), 0.0, a.sin());
        let long = dice.between(0.38, 0.55);
        blade(s, way * 0.05, way, long, 0.018, 0.35, stalk);
        let head = way * (0.05 + long * 0.35) + UP * (long * 0.95);
        for k in 0..5 {
            let b = k as f32 / 5.0 * TAU;
            let out = (v(b.cos(), 0.55, b.sin())).unit();
            s.leaf(head, out, UP, 0.075, 0.07, UP, colour(c), 0.5);
        }
    }
}

fn fern(s: &mut Shape) {
    let mut dice = Dice(77);
    let paint = [0x1E2917, 0x3C4A28, 0x66693A].map(colour);
    for i in 0..7 {
        let a = i as f32 * TAU / 7.0 + dice.between(-0.25, 0.25);
        let way = v(a.cos(), 0.0, a.sin());
        let side = v(-way.z, 0.0, way.x);
        let long = dice.between(0.6, 0.9);
        let at = |t: f32| way * (long * t) + UP * (long * (1.5 * t - 1.05 * t * t));
        for k in 1..9 {
            let t = k as f32 / 9.0;
            let leaf = 0.30 * (1.0 - t * 0.85) * smooth(0.0, 0.25, t).max(0.4);
            let c = mix(paint[0], paint[2], t);
            for sign in [-1.0, 1.0] {
                let along = (side * sign + way * 0.45 - UP * 0.15).unit();
                s.leaf(at(t), along, UP, leaf, leaf * 0.55, UP, c, 0.3 * t);
            }
        }
        s.leaf(at(0.95), (at(1.0) - at(0.9)).unit(), UP, 0.12, 0.05, UP, paint[1], 0.3);
    }
}

fn bush(s: &mut Shape) {
    let mut dice = Dice(61);
    let paint = BUSH_LEAVES.map(colour);
    for (at, size, count) in
        [(v(0.0, 0.42, 0.0), 0.62, 60), (v(0.55, 0.28, 0.2), 0.44, 34), (v(-0.38, 0.25, 0.48), 0.40, 30)]
    {
        s.cloud(&mut dice, at, v(size, size * 0.85, size), count, 0.33, paint, 0.1, V3::default());
    }
}
