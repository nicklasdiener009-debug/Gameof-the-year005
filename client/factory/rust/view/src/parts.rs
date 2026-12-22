//! Simple shapes that stand in for the real models. Each is built up to a wished number of
//! triangles, so that a limit can be measured before anybody models to it.

use crate::grid::Detail;
use crate::layout::{Kind, Roof};
use crate::mesh::{paint, Mesh, Motion};
use godot::builtin::{Color, Vector3};

const TIMBER: Color = Color::from_rgb(0.33, 0.21, 0.12);
const PLASTER: Color = Color::from_rgb(0.78, 0.70, 0.55);
const STONE: Color = Color::from_rgb(0.45, 0.43, 0.40);
const DARK: Color = Color::from_rgb(0.12, 0.10, 0.09);
const IRON: Color = Color::from_rgb(0.28, 0.29, 0.31);
const RED: Color = Color::from_rgb(0.72, 0.12, 0.08);
const FIRE: Color = Color::from_rgb(1.0, 0.45, 0.08);

fn v(x: f32, y: f32, z: f32) -> Vector3 {
    Vector3::new(x, y, z)
}

/// Triangles per machine for the four levels.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Triangles(pub [usize; 4]);

impl Default for Triangles {
    fn default() -> Self {
        Self([8000, 2000, 400, 60])
    }
}

/// The same spots at which smoke rises.
pub fn chimneys(k: &Kind) -> impl Iterator<Item = Vector3> + '_ {
    let s = k.size;
    (0..k.chimneys).map(move |i| v(s.x * 0.3 * if i % 2 == 0 { 1.0 } else { -1.0 }, s.y, -s.z * 0.25))
}

pub fn machine(k: &Kind, detail: Detail, triangles: Triangles) -> Mesh {
    let mut m = Mesh::default();
    let s = k.size;
    let limit = triangles.0[detail as usize];
    let roof_colour = match k.roof {
        Roof::Straw => Color::from_rgb(0.72, 0.56, 0.24),
        Roof::Slate => Color::from_rgb(0.30, 0.36, 0.44),
        Roof::Green => Color::from_rgb(0.28, 0.45, 0.24),
        Roof::Tile => Color::from_rgb(0.66, 0.29, 0.17),
    };
    let roof = paint(roof_colour);
    // Walls leave room for the shaft on one side and the wheel on the other.
    let (w, d) = (s.x * 0.8, s.z * 0.86);
    let eaves = s.y * 0.55;
    let top = s.y * 0.85;
    m.block(&paint(if detail == Detail::Horizon { TIMBER } else { PLASTER }), v(0.0, eaves / 2.0, 0.0), v(w, eaves, d));
    let (x, z) = (w * 0.56, d * 0.53);
    let ridge = [v(0.0, top, -z), v(0.0, top, z)];
    m.quad(&roof, [v(-x, eaves, -z), ridge[0], ridge[1], v(-x, eaves, z)]);
    m.quad(&roof, [v(x, eaves, z), ridge[1], ridge[0], v(x, eaves, -z)]);
    m.triangle(&paint(TIMBER), [v(-x, eaves, z), ridge[1], v(x, eaves, z)]);
    m.triangle(&paint(TIMBER), [v(x, eaves, -z), ridge[0], v(-x, eaves, -z)]);
    for c in chimneys(k) {
        m.block(&paint(STONE), v(c.x, s.y / 2.0, c.z), v(s.x * 0.1, s.y, s.x * 0.1));
    }
    if detail == Detail::Horizon {
        return m;
    }

    m.block(&paint(STONE), v(0.0, 0.15, 0.0), v(w * 1.05, 0.3, d * 1.05));
    // Open workshop front on both belt sides, with fire inside if the kind burns something.
    for side in [-1.0, 1.0] {
        m.block(&paint(DARK), v(0.0, eaves * 0.4, side * d / 2.0), v(w * 0.55, eaves * 0.7, 0.1));
        if k.chimneys > 0 {
            let glow = paint(FIRE).moving(Motion::Fire, Vector3::ZERO, Vector3::UP);
            m.block(&glow, v(0.0, eaves * 0.25, side * (d / 2.0 + 0.03)), v(w * 0.3, eaves * 0.3, 0.1));
        }
    }
    // The signal arm swings around its foot, high on the front.
    let foot = v(-w * 0.45, top, d * 0.4);
    m.block(&paint(TIMBER), v(foot.x, (eaves + foot.y) / 2.0, foot.z), v(0.15, foot.y - eaves, 0.15));
    m.block(&paint(RED).moving(Motion::Signal, foot, Vector3::BACK), foot + v(0.7, 0.0, 0.1), v(1.4, 0.3, 0.08));

    // Big wheel at the side, on the drive shaft at 1.5 m.
    let r = (s.y * 0.25).clamp(1.0, 5.0);
    let hub = v(w / 2.0 + 0.25, r + 0.2, 0.0);
    wheel(&mut m, hub, r, 1.0, if detail == Detail::Near { 24 } else { 8 }, detail == Detail::Near);
    if detail == Detail::Far {
        fill(&mut m, limit, w, d, eaves, x, z, top, roof_colour);
        return m;
    }
    // Smaller wheel that runs faster the other way, and a hammer that goes up and down.
    wheel(&mut m, v(w / 2.0 + 0.25, r * 0.5 + 0.1, r * 1.3), r * 0.5, -2.0, 12, detail == Detail::Near);
    let hammer = paint(IRON).moving(Motion::Slide { turns: 1.0, reach: 0.5, phase: 0.0 }, Vector3::ZERO, Vector3::UP);
    m.block(&hammer, v(0.0, eaves * 0.55, d / 2.0 + 0.4), v(0.5, 0.8, 0.5));
    let bellows = paint(TIMBER).moving(
        Motion::Swing { turns: 0.5, reach: 0.25, phase: 0.0 },
        v(w * 0.3, 1.0, d / 2.0),
        Vector3::RIGHT,
    );
    m.block(&bellows, v(w * 0.3, 1.2, d / 2.0 + 0.6), v(0.9, 0.2, 1.2));
    fill(&mut m, limit, w, d, eaves, x, z, top, roof_colour);
    m
}

fn wheel(m: &mut Mesh, hub: Vector3, r: f32, turns: f32, teeth: usize, spokes: bool) {
    let b = paint(TIMBER).moving(Motion::Spin { turns }, hub, Vector3::RIGHT);
    m.tube(&b, hub - v(0.15, 0.0, 0.0), hub + v(0.15, 0.0, 0.0), r * 0.85, r * 0.85, teeth);
    let iron = paint(IRON).moving(Motion::Spin { turns }, hub, Vector3::RIGHT);
    m.tube(&iron, hub - v(0.3, 0.0, 0.0), hub + v(0.3, 0.0, 0.0), r * 0.15, r * 0.15, 6);
    for i in 0..teeth {
        let (s, c) = (i as f32 / teeth as f32 * std::f32::consts::TAU).sin_cos();
        let out = v(0.0, c, s);
        let side = v(0.0, -s, c);
        m.block_along(&b, hub + out * r * 0.92, v(0.12, 0.0, 0.0), out * r * 0.08, side * r * 0.1, true);
        if spokes && i % 4 == 0 {
            m.block_along(&iron, hub + out * r * 0.45, v(0.2, 0.0, 0.0), out * r * 0.4, side * r * 0.05, true);
        }
    }
}

/// Beams on the walls and shingles on the roof, until the limit is reached.
#[allow(clippy::too_many_arguments)]
fn fill(m: &mut Mesh, limit: usize, w: f32, d: f32, eaves: f32, x: f32, z: f32, top: f32, roof: Color) {
    let beam = paint(TIMBER);
    let per_block = 10;
    let mut left = limit.saturating_sub(m.triangles()) / per_block;
    for i in 0..8 {
        if left == 0 {
            return;
        }
        let side = if i % 2 == 0 { 1.0 } else { -1.0 };
        if i < 4 {
            m.block(&beam, v(side * w / 2.0, eaves / 2.0, if i < 2 { d / 2.0 } else { -d / 2.0 }), v(0.3, eaves, 0.3));
        } else {
            m.block(&beam, v(0.0, if i < 6 { eaves } else { eaves * 0.8 }, side * d / 2.0), v(w, 0.25, 0.25));
        }
        left -= 1;
    }
    let rows = ((left as f32 / 2.0).sqrt() as usize).max(1);
    let slope = v(x, eaves - top, 0.0);
    let up = v(top - eaves, x, 0.0).normalized() * 0.04;
    for i in 0..left {
        let side = if i % 2 == 0 { 1.0 } else { -1.0 };
        let (row, column) = ((i / 2) / rows, (i / 2) % rows);
        let columns = left.div_ceil(2).div_ceil(rows);
        let down = (column as f32 + 0.5) / rows as f32;
        let along = ((row as f32 + 0.5) / columns as f32 * 2.0 - 1.0) * z;
        let p = v(0.0, top, along) + slope * down;
        let shade = 0.85 + 0.3 * ((i * 7919) % 97) as f32 / 97.0;
        let b = paint(Color::from_rgb(roof.r * shade, roof.g * shade, roof.b * shade));
        let (half_down, half_along) = (slope * 0.48 / rows as f32, v(0.0, 0.0, z * 0.95 / columns as f32));
        let flip = |p: Vector3| v(p.x * side, p.y, p.z);
        // Mirroring turns a shape inside out, so the other side swaps one direction.
        m.block_along(&b, flip(p + up), flip(half_down), flip(up), half_along * side, false);
    }
}

/// A belt of 1 m along z, or any length when stretched. Its surface is marked by alpha 0.
pub fn belt(detail: Detail) -> Mesh {
    let mut m = Mesh::default();
    let surface = paint(Color::from_rgba(0.36, 0.27, 0.18, 0.0));
    let wood = paint(TIMBER);
    let half = 0.5;
    if detail >= Detail::Far {
        let y = v(0.0, 0.0, 0.0);
        m.quad(&surface, [y + v(-half, 0., 0.), y + v(half, 0., 0.), y + v(half, 0., 1.), y + v(-half, 0., 1.)]);
        if detail == Detail::Far {
            m.quad(&wood, [v(half, -0.3, 0.), v(-half, -0.3, 0.), v(-half, -0.3, 1.), v(half, -0.3, 1.)]);
            m.quad(&wood, [v(half, -0.3, 1.), v(half, 0., 1.), v(half, 0., 0.), v(half, -0.3, 0.)]);
            m.quad(&wood, [v(-half, -0.3, 0.), v(-half, 0., 0.), v(-half, 0., 1.), v(-half, -0.3, 1.)]);
        }
        return m;
    }
    m.block_along(&surface, v(0., -0.05, 0.5), v(half * 0.9, 0., 0.), v(0., 0.05, 0.), v(0., 0., 0.5), true);
    for side in [-1.0, 1.0] {
        m.block_along(&wood, v(side * half, -0.05, 0.5), v(0.05, 0., 0.), v(0., 0.12, 0.), v(0., 0., 0.5), true);
    }
    if detail == Detail::Near {
        let iron = paint(IRON);
        for i in 0..5 {
            let z = 0.1 + i as f32 * 0.2;
            m.tube(&iron, v(-half, -0.12, z), v(half, -0.12, z), 0.05, 0.05, 12);
        }
        m.block_along(&wood, v(0., -0.25, 0.5), v(half, 0., 0.), v(0., 0.05, 0.), v(0., 0., 0.05), true);
    }
    m
}

/// A round bar of 1 m along z.
pub fn rod(shaft: bool, detail: Detail) -> Mesh {
    let mut m = Mesh::default();
    let sides = [12, 8, 4, 3][detail as usize];
    let b = if shaft {
        // Four sides, so that you see it turn.
        paint(TIMBER).moving(Motion::Spin { turns: 1.0 }, Vector3::ZERO, Vector3::BACK)
    } else {
        paint(Color::from_rgb(0.62, 0.36, 0.20))
    };
    m.tube(&b, Vector3::ZERO, Vector3::BACK, 0.2, 0.2, if shaft { sides.min(4) } else { sides });
    m
}

/// Splitter, merger or sorter: a box over the crossing with a wheel on top.
pub fn joint(detail: Detail) -> Mesh {
    let mut m = Mesh::default();
    m.block(&paint(TIMBER), v(0., 0.35, 0.), v(1.3, 1.1, 1.3));
    if detail <= Detail::Middle {
        m.block(&paint(IRON), v(0., 0.3, 0.), v(1.4, 0.15, 1.4));
        let b = paint(IRON).moving(Motion::Spin { turns: 0.5 }, v(0., 1., 0.), Vector3::UP);
        m.tube(&b, v(0., 0.9, 0.), v(0., 1.05, 0.), 0.5, 0.5, if detail == Detail::Near { 16 } else { 8 });
    }
    m
}

/// A trestle, 1 m high.
pub fn leg(detail: Detail) -> Mesh {
    let mut m = Mesh::default();
    let wood = paint(TIMBER);
    if detail == Detail::Horizon {
        return m;
    }
    for side in [-0.45, 0.45] {
        m.block(&wood, v(side, 0.45, 0.), v(0.12, 0.9, 0.12));
    }
    if detail <= Detail::Middle {
        m.block(&wood, v(0., 0.82, 0.), v(1.1, 0.1, 0.14));
    }
    m
}

pub const SHAPES: usize = 6;

/// Goods lie on y = 0 and are about half a metre long. White: the shader gives the colour.
pub fn good(shape: usize) -> Mesh {
    let mut m = Mesh::default();
    let b = paint(Color::WHITE);
    let dim = paint(Color::from_rgb(0.6, 0.6, 0.6));
    match shape {
        // Crate, bars, barrel, sack, plate stack, lump.
        0 => {
            m.block(&b, v(0., 0.2, 0.), v(0.4, 0.4, 0.4));
            for side in [-0.17, 0.17] {
                m.block(&dim, v(side, 0.21, 0.), v(0.06, 0.42, 0.42));
                m.block(&dim, v(0., 0.21, side), v(0.42, 0.42, 0.06));
            }
        }
        1 => (0..5).for_each(|i| {
            let row = i / 3;
            m.block(
                &b,
                v((i % 3) as f32 * 0.16 - 0.16 + row as f32 * 0.08, 0.06 + row as f32 * 0.12, 0.),
                v(0.13, 0.11, 0.45),
            );
        }),
        2 => {
            m.tube(&b, v(0., 0., 0.), v(0., 0.25, 0.), 0.16, 0.21, 8);
            m.tube(&b, v(0., 0.25, 0.), v(0., 0.5, 0.), 0.21, 0.16, 8);
        }
        3 => {
            m.tube(&b, v(0., 0., 0.), v(0., 0.3, 0.), 0.22, 0.18, 8);
            m.tube(&dim, v(0., 0.3, 0.), v(0., 0.42, 0.), 0.18, 0.05, 8);
        }
        4 => (0..5).for_each(|i| {
            m.block(if i % 2 == 0 { &b } else { &dim }, v(0., 0.03 + i as f32 * 0.06, 0.), v(0.42, 0.05, 0.42))
        }),
        _ => {
            m.tube(&b, v(0., 0., 0.), v(0., 0.15, 0.), 0.15, 0.22, 6);
            m.tube(&b, v(0., 0.15, 0.), v(0., 0.3, 0.), 0.22, 0.08, 6);
        }
    }
    m
}

pub fn simple_good() -> Mesh {
    let mut m = Mesh::default();
    m.block(&paint(Color::WHITE), v(0., 0.18, 0.), v(0.38, 0.36, 0.38));
    m
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn machines_reach_their_triangles_and_stay_in_their_box() {
        for size in [v(6., 7., 5.), v(38., 18., 30.)] {
            let k = Kind { id: "k".into(), size, roof: Roof::Slate, chimneys: 1, turns: 1.0 };
            for (d, share) in [(Detail::Near, 0.95), (Detail::Middle, 0.95), (Detail::Far, 0.8), (Detail::Horizon, 0.3)]
            {
                let limits = Triangles::default();
                let m = machine(&k, d, limits);
                let limit = limits.0[d as usize] as f32;
                assert!((limit * share..=limit).contains(&(m.triangles() as f32)), "{d:?}: {}", m.triangles());
                for p in &m.at {
                    assert!(
                        p.x.abs() <= size.x / 2. + 0.4 && p.z.abs() <= size.z / 2. + 1.3 && p.y <= size.y + 0.5,
                        "{p}"
                    );
                }
            }
        }
    }

    #[test]
    fn every_turn_fits_the_master_cycle() {
        let k = Kind { id: "k".into(), size: v(6., 7., 5.), roof: Roof::Slate, chimneys: 1, turns: 1.0 };
        for a in machine(&k, Detail::Near, Triangles::default()).axis {
            assert_eq!((a[3] * crate::mesh::TURNS).fract(), 0.0);
        }
    }

    #[test]
    fn belts_and_goods_stay_within_their_limits() {
        let count = |d| belt(d).triangles();
        assert!(count(Detail::Near) <= 300 && count(Detail::Middle) <= 60 && count(Detail::Far) <= 12);
        assert!((0..SHAPES).all(|s| good(s).triangles() <= 80));
        assert!(simple_good().triangles() <= 12);
    }
}
