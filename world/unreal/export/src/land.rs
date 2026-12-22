//! The land of a map pack as the plain files Unreal reads.
//!
//! Unreal: X north, Y east, Z up, in cm, 0 in the middle of the map. Pictures have their
//! first row in the south and their first column in the west: u is east, v is north.

use crate::math::{v, UP};
use crate::shapes::{colour, Shape, Stuff};
use ff_terrain::{Kind, Land, Pack, CELL_MM, TILE_MM, WATER_CELLS, WATER_MM};

/// Squares along one side of a landscape component: two by two sections of 63.
pub const COMPONENT: usize = 126;
/// Unreal's 0 in a height of 16 bits. With a scale of 128 one step is exactly 1 cm.
pub const ZERO: i32 = 32768;
/// Squares of water in one mesh, along one side: 1,024 m.
const WET: usize = 128;
/// Points along one side of the picture of regions, 16 m each.
pub const REGION_POINTS: usize = 512;
/// Metres of water level where it is dry, as in ff_client.h.
pub const DRY: f32 = -100_000.0;

/// The map with its edge drawn out, so that it fills whole components.
pub struct Frame {
    /// Points along one side.
    pub points: usize,
    /// Points added in the south and west.
    pub before: usize,
}

pub fn frame(land: &Land) -> Frame {
    let points = land.points().next_multiple_of(COMPONENT) + 1;
    Frame { points, before: (points - land.points()) / 2 }
}

/// Heights in the order Unreal's landscape wants them: X (north) runs fastest.
pub fn heights(land: &Land) -> Vec<u16> {
    let (n, f) = (land.points(), frame(land));
    let inside = |i: usize| i.saturating_sub(f.before).min(n - 1);
    let h = land.heights();
    (0..f.points)
        .flat_map(|east| (0..f.points).map(move |north| (east, north)))
        .map(|(east, north)| h[inside(north) * n + inside(east)])
        .collect()
}

/// Per point: the kind of ground, the distance to the middle of a road in 4 cm steps,
/// and how deep under water in 4 cm steps.
pub fn ground(pack: &Pack) -> Vec<u8> {
    let land = &pack.land;
    let n = land.points();
    let far = road_distance(pack);
    let mut out = Vec::with_capacity(n * n * 3);
    for (i, &d) in far.iter().enumerate() {
        // Trodden ground away from the roads stays as it is.
        let kind = if d < 150 { beside_road(land.grounds(), n, i) } else { land.grounds()[i] };
        let at = |i: usize| land.corner_mm() + i as i32 * CELL_MM;
        let (x, z) = (at(i % n), at(i / n));
        let deep = land.water(x, z).map_or(0, |w| (w - land.height(x, z)).clamp(0, 10_200) / 40);
        out.extend([kind, d, deep as u8]);
    }
    out
}

/// The kind of ground, and on a road the kind next to it: the shader draws the road on top,
/// with a smooth edge.
fn beside_road(kinds: &[u8], n: usize, at: usize) -> u8 {
    const ROAD: u8 = Kind::Road as u8;
    if kinds[at] != ROAD {
        return kinds[at];
    }
    let (r, c) = ((at / n) as isize, (at % n) as isize);
    let near = (1..=4).flat_map(|d| [(0, d), (0, -d), (d, 0), (-d, 0), (d, d), (d, -d), (-d, d), (-d, -d)]);
    let inside = |v: isize| (0..n as isize).contains(&v);
    near.map(|(dr, dc)| (r + dr, c + dc))
        .filter(|&(r, c)| inside(r) && inside(c))
        .map(|(r, c)| kinds[r as usize * n + c as usize])
        .find(|&k| k != ROAD)
        .unwrap_or(ROAD)
}

/// For each point the distance to the nearest road, 25 to a metre, 255 for far.
fn road_distance(pack: &Pack) -> Vec<u8> {
    const REACH: f32 = 10.2;
    let n = pack.land.points();
    let (corner, cell) = (pack.land.corner_mm() as f32 / 1000.0, CELL_MM as f32 / 1000.0);
    let mut out = vec![255u8; n * n];
    for piece in pack.roads.iter().flat_map(|r| r.windows(2)) {
        let [a, b] = [piece[0], piece[1]].map(|(x, z)| (x as f32 / 1000.0, z as f32 / 1000.0));
        let way = (b.0 - a.0, b.1 - a.1);
        let long = (way.0 * way.0 + way.1 * way.1).max(1e-6);
        let first = |v: f32| (((v - REACH - corner) / cell).ceil().max(0.0) as usize).min(n);
        let last = |v: f32| (((v + REACH - corner) / cell).floor() + 1.0).clamp(0.0, n as f32) as usize;
        for r in first(a.1.min(b.1))..last(a.1.max(b.1)) {
            for c in first(a.0.min(b.0))..last(a.0.max(b.0)) {
                let p = (corner + c as f32 * cell - a.0, corner + r as f32 * cell - a.1);
                let t = ((p.0 * way.0 + p.1 * way.1) / long).clamp(0.0, 1.0);
                let d = (p.0 - way.0 * t).hypot(p.1 - way.1 * t);
                let old = &mut out[r * n + c];
                *old = (*old).min((d * 25.0).min(255.0) as u8);
            }
        }
    }
    out
}

/// How much each spot belongs to regions 1 to 4, in red, green, blue and alpha; what is left
/// is region 5 (the pack's order). The wild lands take after the nearest home land, and the
/// change from one to the next is about 300 m wide.
pub fn regions(pack: &Pack) -> Vec<u8> {
    const N: usize = REGION_POINTS;
    let land = &pack.land;
    let step = -2 * land.corner_mm() / N as i32;
    let at = |i: usize| land.corner_mm() + i as i32 * step + step / 2;
    let mut mine: Vec<Option<usize>> = (0..N * N).map(|i| land.home_of(at(i % N), at(i / N))).collect();
    // Home lands grow outwards, a ring at a time, until they meet.
    let mut edge: std::collections::VecDeque<usize> = (0..N * N).filter(|&i| mine[i].is_some()).collect();
    while let Some(i) = edge.pop_front() {
        let (r, c) = (i / N, i % N);
        for (r, c) in [(r + 1, c), (r.wrapping_sub(1), c), (r, c + 1), (r, c.wrapping_sub(1))] {
            if r < N && c < N && mine[r * N + c].is_none() {
                mine[r * N + c] = mine[i];
                edge.push_back(r * N + c);
            }
        }
    }
    let mut share: Vec<Vec<f32>> =
        (0..4).map(|k| mine.iter().map(|m| if *m == Some(k) { 1.0 } else { 0.0 }).collect()).collect();
    for s in &mut share {
        for _ in 0..3 {
            blur(s, N, 6);
        }
    }
    (0..N * N).flat_map(|i| [0, 1, 2, 3].map(|k| (share[k][i] * 255.0).round() as u8)).collect()
}

/// The average over a square, along rows and then along columns.
fn blur(a: &mut [f32], n: usize, reach: usize) {
    for (stride, line) in [(1, n), (n, 1)] {
        for l in 0..n {
            let old: Vec<f32> = (0..n).map(|i| a[l * line + i * stride]).collect();
            for i in 0..n {
                let part = &old[i.saturating_sub(reach)..(i + reach + 1).min(n)];
                a[l * line + i * stride] = part.iter().sum::<f32>() / part.len() as f32;
            }
        }
    }
}

/// Water in squares of 1,024 m, those that have any. The same triangles as the simulation's.
pub fn water(land: &Land) -> Vec<(String, Shape)> {
    let n = land.side() * WATER_CELLS;
    let levels = land.water_levels();
    let metres = |i: usize| (land.corner_mm() + i as i32 * WATER_MM) as f32 / 1000.0;
    let level = |r: usize, c: usize| levels[r.min(n - 1) * n + c.min(n - 1)];
    let mut out = vec![];
    for row in 0..n.div_ceil(WET) {
        for column in 0..n.div_ceil(WET) {
            let mut shape = Shape::default();
            let part = shape.part(Stuff::Water);
            let mut made = std::collections::HashMap::new();
            for r in row * WET..((row + 1) * WET).min(n) {
                for c in column * WET..((column + 1) * WET).min(n) {
                    let square = [(r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c)];
                    if square.iter().any(|&(r, c)| level(r, c) == 0) {
                        continue;
                    }
                    let [sw, se, ne, nw] = square.map(|(r, c)| {
                        *made.entry((r, c)).or_insert_with(|| {
                            let high = (land.base_cm() + i32::from(level(r, c)) - 1) as f32 / 100.0;
                            part.corner(v(metres(r), high, metres(c)), UP, colour(0x2A3B38), 0.0)
                        })
                    });
                    part.corners.extend([sw, se, ne, sw, ne, nw]);
                }
            }
            if !part.corners.is_empty() {
                out.push((format!("water_{row}_{column}"), shape));
            }
        }
    }
    out
}

/// One tree, rock or lump of ore: where in cm, yaw in degrees, size, tint
/// as light adds up.
pub struct Put {
    pub at: [f32; 3],
    pub yaw: f32,
    pub size: f32,
    pub tint: [u8; 4],
}

/// Everything that stands on the land, by the name of its shape.
pub fn things(pack: &Pack) -> Vec<(String, Vec<Put>)> {
    let land = &pack.land;
    let put = |x: i32, z: i32, yaw: f32, size: f32, tint: [u8; 4]| Put {
        at: [z, x, land.height(x, z)].map(|mm| mm as f32 / 10.0),
        yaw,
        size,
        tint,
    };
    let mut out: Vec<(String, Vec<Put>)> = land.thing_kinds().iter().map(|k| (k.name.clone(), vec![])).collect();
    for row in 0..land.side() {
        for column in 0..land.side() {
            for t in land.things(column, row) {
                let at = |tile: usize, cm: u16| land.corner_mm() + tile as i32 * TILE_MM + i32::from(cm) * 10;
                // A little lighter or darker, so that a wood is not one flat colour.
                let shade = 196 + (t.x_cm % 32) as u8;
                let warm = shade + (t.z_cm % 16) as u8;
                out[usize::from(t.kind)].1.push(put(
                    at(column, t.x_cm),
                    at(row, t.z_cm),
                    f32::from(t.turn) * 360.0 / 256.0,
                    f32::from(t.size_pct) / 100.0,
                    [warm, shade, shade - 8, 255],
                ));
            }
        }
    }
    let mut ore = vec![];
    for d in &pack.deposits {
        // Fields, pastures and springs get their own look later.
        let Some(hex) = ore_colour(&pack.resources[usize::from(d.resource)]) else { continue };
        for i in 0..5 + i32::from(d.purity_pct / 50) * 2 {
            let (a, far) = (i as f32 * 2.399_963, 1600.0 * (i as f32).sqrt());
            let (x, z) = (d.x + (a.cos() * far) as i32, d.z + (a.sin() * far) as i32);
            let [r, g, b] = colour(hex).map(|c| (c * 255.0).round() as u8);
            ore.push(put(x, z, a.to_degrees() % 360.0, 1.35 - i as f32 * 0.06, [r, g, b, 255]));
        }
    }
    out.push(("ore".into(), ore));
    out
}

/// A file of things: "FFTH", version 1, how many shapes; each shape's name (its length first),
/// how many, and for each 3 numbers for the place, the yaw, the size and 4 bytes of tint.
/// All numbers take 4 bytes, low byte first.
pub fn write_things(things: &[(String, Vec<Put>)]) -> Vec<u8> {
    let mut out = b"FFTH".to_vec();
    out.extend(1u32.to_le_bytes());
    out.extend((things.len() as u32).to_le_bytes());
    for (name, all) in things {
        out.extend((name.len() as u32).to_le_bytes());
        out.extend(name.as_bytes());
        out.extend((all.len() as u32).to_le_bytes());
        for p in all {
            out.extend([p.at[0], p.at[1], p.at[2], p.yaw, p.size].iter().flat_map(|n| n.to_le_bytes()));
            out.extend(p.tint);
        }
    }
    out
}

fn ore_colour(resource: &str) -> Option<u32> {
    Some(match resource {
        "iron_ore_vein" => 0x8A4F3C,
        "copper_ore_vein" => 0x4A8C78,
        "tin_ore_vein" => 0x8F9299,
        "lead_ore_vein" => 0x5C5F70,
        "gold_ore_vein" => 0xC99A3C,
        "coal_vein" => 0x212125,
        "limestone_vein" => 0xC2BBA0,
        "marble_vein" => 0xD6D3D4,
        "clay_vein" => 0xA2684A,
        "sand_vein" => 0xC4AD78,
        "brimstone_vein" => 0xC2B83A,
        "cinnabar_vein" => 0xA5302A,
        "amber_vein" => 0xC9802C,
        "rock_salt_vein" => 0xD4BFBF,
        "rough_garnet_vein" => 0x721C32,
        "sky_iron_vein" => 0x4F72A8,
        name if name.ends_with("_vein") => 0x9C948A,
        _ => return None,
    })
}
