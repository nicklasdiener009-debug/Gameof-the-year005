//! Turns the land into pictures for the graphics card.

use ff_terrain::{Kind, Land, Pack, CELL_MM};
use godot::classes::{image::Format, Image};
use godot::prelude::*;
use std::thread;

struct Picture {
    side: usize,
    format: Format,
    bytes: Vec<u8>,
}

/// Rows go from south to north, as in the pack.
pub struct Pictures {
    /// Height above the lowest one in centimetres, high byte in red, low byte in green.
    heights: Option<Picture>,
    /// How far the land leans east and north, 0.5 is level; for light. With smaller copies.
    normals: Option<Picture>,
    /// Red is the kind of ground, green the distance to the middle of a road in 4 cm steps.
    ground: Option<Picture>,
    /// Colour of the ground as seen from afar, half as fine. With smaller copies.
    colours: Option<Picture>,
    water: Option<Picture>,
}

impl Pictures {
    pub fn of(pack: &Pack, palette: &[[f32; 3]]) -> Self {
        let land = &pack.land;
        let n = land.points();
        let two = |v: &[u16]| v.iter().flat_map(|h| h.to_be_bytes()).collect::<Vec<u8>>();
        let palette: Vec<[u32; 3]> = palette.iter().map(|c| c.map(|v| (v * 255.0) as u32)).collect();
        thread::scope(|s| {
            let normals = s.spawn(|| {
                let fine = normals(land);
                Picture { side: n, format: Format::RG8, bytes: with_smaller::<2>(fine, n) }
            });
            let colours = s.spawn(|| {
                let half = n / 2;
                let g = land.grounds();
                let mut fine = vec![0u8; half * half * 3];
                for (i, out) in fine.chunks_exact_mut(3).enumerate() {
                    let at = i / half * 2 * n + i % half * 2;
                    for (c, o) in out.iter_mut().enumerate() {
                        let sum: u32 =
                            [at, at + 1, at + n, at + n + 1].iter().map(|&a| palette[usize::from(g[a])][c]).sum();
                        *o = (sum / 4) as u8;
                    }
                }
                Picture { side: half, format: Format::RGB8, bytes: with_smaller::<3>(fine, half) }
            });
            let ground = s.spawn(|| {
                let far = road_distance(pack);
                // Trodden ground away from the roads stays as it is.
                let kind =
                    |i: usize, d: u8| if d < 150 { beside_road(land.grounds(), n, i) } else { land.grounds()[i] };
                let bytes = far.iter().enumerate().flat_map(|(i, &d)| [kind(i, d), d]).collect();
                Picture { side: n, format: Format::RG8, bytes }
            });
            let heights = Picture { side: n, format: Format::RG8, bytes: two(land.heights()) };
            let water = Picture { side: n / 4, format: Format::RG8, bytes: two(land.water_levels()) };
            Self {
                heights: Some(heights),
                normals: normals.join().ok(),
                ground: ground.join().ok(),
                colours: colours.join().ok(),
                water: Some(water),
            }
        })
    }

    pub fn take(&mut self, name: &str) -> Option<Gd<Image>> {
        let (picture, smaller) = match name {
            "heights" => (&mut self.heights, false),
            "normals" => (&mut self.normals, true),
            "ground" => (&mut self.ground, false),
            "colours" => (&mut self.colours, true),
            "water" => (&mut self.water, false),
            _ => return None,
        };
        let p = picture.take()?;
        let bytes = PackedByteArray::from(p.bytes);
        Image::create_from_data(p.side as i32, p.side as i32, smaller, p.format, &bytes)
    }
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
        let [a, b] = [piece[0], piece[1]].map(|(x, z)| Vector2::new(x as f32 / 1000.0, z as f32 / 1000.0));
        let long = (b - a).length_squared().max(1e-6);
        let first = |v: f32| (((v - REACH - corner) / cell).ceil().max(0.0) as usize).min(n);
        let last = |v: f32| (((v + REACH - corner) / cell).floor() + 1.0).clamp(0.0, n as f32) as usize;
        for r in first(a.y.min(b.y))..last(a.y.max(b.y)) {
            for c in first(a.x.min(b.x))..last(a.x.max(b.x)) {
                let p = Vector2::new(corner + c as f32 * cell, corner + r as f32 * cell);
                let t = ((p - a).dot(b - a) / long).clamp(0.0, 1.0);
                let d = p.distance_to(a + (b - a) * t);
                let old = &mut out[r * n + c];
                *old = (*old).min((d * 25.0).min(255.0) as u8);
            }
        }
    }
    out
}

fn normals(land: &Land) -> Vec<u8> {
    let n = land.points();
    let h = land.heights();
    let mut out = vec![0u8; n * n * 2];
    let step = CELL_MM as f32 / 10.0;
    let share = n.div_ceil(4);
    thread::scope(|s| {
        for (part, rows) in out.chunks_mut(share * n * 2).enumerate() {
            s.spawn(move || {
                for (i, o) in rows.chunks_exact_mut(2).enumerate() {
                    let (r, c) = (part * share + i / n, i % n);
                    let at = |r: usize, c: usize| f32::from(h[r * n + c]);
                    let (w, e) = (c.saturating_sub(1), (c + 1).min(n - 1));
                    let (so, no) = (r.saturating_sub(1), (r + 1).min(n - 1));
                    let x = (at(r, w) - at(r, e)) / ((e - w) as f32 * step);
                    let z = (at(so, c) - at(no, c)) / ((no - so) as f32 * step);
                    let long = (x * x + z * z + 1.0).sqrt();
                    o[0] = (x / long * 127.0 + 128.0) as u8;
                    o[1] = (z / long * 127.0 + 128.0) as u8;
                }
            });
        }
    });
    out
}

/// Adds the picture at half the size, a quarter and so on, down to one point.
fn with_smaller<const C: usize>(mut all: Vec<u8>, mut side: usize) -> Vec<u8> {
    let mut start = 0;
    while side > 1 {
        let half = side / 2;
        let next = all.len();
        all.resize(next + half * half * C, 0);
        let (large, small) = all.split_at_mut(next);
        let large = &large[start..];
        for (i, out) in small.chunks_exact_mut(C).enumerate() {
            let at = i / half * 2 * side + i % half * 2;
            for (c, o) in out.iter_mut().enumerate() {
                let sum: u32 = [at, at + 1, at + side, at + side + 1].iter().map(|a| u32::from(large[a * C + c])).sum();
                *o = ((sum + 2) / 4) as u8;
            }
        }
        start = next;
        side = half;
    }
    all
}
