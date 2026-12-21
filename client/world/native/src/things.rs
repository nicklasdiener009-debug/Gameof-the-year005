//! Trees, rocks and ore places.
//!
//! The map is cut into cells of 4 by 4 tiles. A cell far from the eye shows its trees as
//! simple shapes in one go; these are made once, when the map opens. A cell near the eye
//! shows every tile apart, with real shapes. Its tiles are put up a few a frame, and only
//! when all stand does the far picture go away.

use crate::patches::put_up;
use crate::{shapes, Owned};
use ff_terrain::{Land, Pack, Thing, TILE_MM};
use godot::classes::rendering_server::{MultimeshTransformFormat, ShadowCastingSetting};
use godot::classes::{Material, RenderingServer};
use godot::prelude::*;

/// Tiles along one side of a cell.
const CELL: usize = 4;
const TILE: f32 = TILE_MM as f32 / 1000.0;
/// Cells nearer than this show real shapes; further than the second number no longer.
const NEAR_CELL: (f32, f32) = (250.0, 310.0);
/// The same for the finest shapes of a tile, and for its middle ones.
const TILE_LEVELS: [(f32, f32); 2] = [(45.0, 60.0), (130.0, 150.0)];
/// The same for the lumps of ore in a cell.
const FINE_ORE: (f32, f32) = (60.0, 80.0);
/// Numbers for each thing: 12 for its place, 4 for its colour.
const NUMBERS: usize = 16;

/// Many things of one shape. Given back in this order.
struct Many {
    instance: Owned,
    /// The same things one shape coarser, never seen, only there to cast the shadow: it is
    /// drawn once for each part of the shadow picture, and nobody counts the leaves in it.
    shadow: Option<(Owned, Owned)>,
    multimesh: Owned,
}

impl Many {
    fn show(&self, server: &mut Gd<RenderingServer>, on: bool) {
        server.instance_set_visible(self.instance.0, on);
        if let Some((shadow, _)) = &self.shadow {
            server.instance_set_visible(shadow.0, on);
        }
    }
}

struct Tile {
    /// With the kind of each.
    many: Vec<(usize, Many)>,
    /// 0 is fine, 1 middle, 2 far.
    level: usize,
}

struct Cell {
    /// Lumps of ore, and whether they show their fine shape.
    ore: Option<(Many, bool)>,
    far: Vec<Many>,
    tiles: Vec<Option<Tile>>,
    near: bool,
}

pub struct Things {
    cells: Vec<Cell>,
    /// Cells along one side.
    across: usize,
    corner: f32,
    scenario: Rid,
    /// For each kind: fine, middle, far.
    shapes: Vec<[Option<Owned>; 3]>,
    /// Fine and coarse.
    ore_shapes: [Owned; 2],
    _material: Gd<Material>,
}

impl Things {
    pub fn new(pack: &Pack, scenario: Rid, material: Gd<Material>) -> Self {
        let land = &pack.land;
        let shapes: Vec<_> =
            land.thing_kinds().iter().map(|k| shapes::of(&k.name).map(|s| s.map(|s| s.upload(&material)))).collect();
        let across = land.side().div_ceil(CELL);
        let ore_shapes = [3, 1].map(|fine| shapes::ore(fine).upload(&material));
        let ores = ore_numbers(pack, across);
        let cells = (0..across * across)
            .map(|i| {
                let far = shapes.iter().enumerate().filter_map(|(kind, shape)| {
                    let numbers: Vec<f32> = tiles_of(i, across).flat_map(|(c, r)| buffer(land, c, r, kind)).collect();
                    let many = many(shape[2].as_ref()?, &numbers, scenario)?;
                    shadows(&many, ShadowCastingSetting::OFF);
                    Some(many)
                });
                Cell {
                    ore: many(&ore_shapes[1], &ores[i], scenario).map(|m| (m, false)),
                    far: far.collect(),
                    tiles: (0..CELL * CELL).map(|_| None).collect(),
                    near: false,
                }
            })
            .collect();
        Self {
            cells,
            across,
            corner: land.corner_mm() as f32 / 1000.0,
            scenario,
            shapes,
            ore_shapes,
            _material: material,
        }
    }

    pub fn tiles_up(&self) -> usize {
        self.cells.iter().map(|c| c.tiles.iter().flatten().count()).sum()
    }

    /// Returns how many tiles still wait.
    pub fn follow(&mut self, land: &Land, eye: Vector3, at_most: usize) -> usize {
        let (x, z) = (eye.x - self.corner, -eye.z - self.corner);
        let distance = |column: usize, row: usize, size: f32| {
            let away = |i: usize, v: f32| (i as f32 * size - v).max(v - (i + 1) as f32 * size).max(0.0);
            away(column, x).hypot(away(row, z))
        };
        let mut server = RenderingServer::singleton();
        // Nearest first, so that the tile under your feet never waits for one behind you.
        let mut missing = vec![];
        for (i, cell) in self.cells.iter_mut().enumerate() {
            let away = distance(i % self.across, i / self.across, TILE * CELL as f32);
            if let Some((many, fine)) = &mut cell.ore {
                let now = away < if *fine { FINE_ORE.1 } else { FINE_ORE.0 };
                if now != *fine {
                    *fine = now;
                    server.multimesh_set_mesh(many.multimesh.0, self.ore_shapes[usize::from(!now)].0);
                }
            }
            if away > if cell.near { NEAR_CELL.1 } else { NEAR_CELL.0 } {
                if cell.near {
                    cell.near = false;
                    cell.far.iter().for_each(|m| m.show(&mut server, true));
                }
                // Taking down costs as much as putting up, so it is spread out too.
                if let Some(tile) = cell.tiles.iter_mut().find(|t| t.is_some()) {
                    *tile = None;
                }
                continue;
            }
            for (slot, (column, row)) in tiles_of(i, self.across).enumerate() {
                let away = distance(column, row, TILE);
                match &mut cell.tiles[slot] {
                    None => missing.push((away, i, slot, column, row)),
                    Some(tile) => {
                        let level = level(away, tile.level);
                        if level != tile.level {
                            tile.level = level;
                            for (kind, many) in &tile.many {
                                if let Some(shape) = at_level(&self.shapes[*kind], level) {
                                    server.multimesh_set_mesh(many.multimesh.0, shape.0);
                                }
                                if let (Some((_, cast)), Some(shape)) =
                                    (&many.shadow, at_level(&self.shapes[*kind], level + 1))
                                {
                                    server.multimesh_set_mesh(cast.0, shape.0);
                                }
                            }
                        }
                    }
                }
            }
        }
        missing.sort_by(|a, b| a.0.total_cmp(&b.0));
        let waiting = missing.len().saturating_sub(at_most);
        for (away, cell, slot, column, row) in missing.into_iter().take(at_most) {
            let level = level(away, 2);
            let up = self.shapes.iter().enumerate().filter_map(|(kind, shape)| {
                let numbers = buffer(land, column, row, kind);
                let mut seen = many(at_level(shape, level)?, &numbers, self.scenario)?;
                if let Some(cast) = many(at_level(shape, level + 1)?, &numbers, self.scenario) {
                    shadows(&seen, ShadowCastingSetting::OFF);
                    shadows(&cast, ShadowCastingSetting::SHADOWS_ONLY);
                    seen.shadow = Some((cast.instance, cast.multimesh));
                }
                Some((kind, seen))
            });
            self.cells[cell].tiles[slot] = Some(Tile { many: up.collect(), level });
            let cell = &mut self.cells[cell];
            // Until the last tile stands, the far picture stays and the new ones wait unseen.
            let whole = cell.tiles.iter().all(Option::is_some);
            for (_, many) in cell.tiles[slot].iter().flat_map(|t| &t.many) {
                many.show(&mut server, false);
            }
            if whole {
                cell.near = true;
                cell.far.iter().for_each(|m| m.show(&mut server, false));
                for (_, many) in cell.tiles.iter().flatten().flat_map(|t| &t.many) {
                    many.show(&mut server, true);
                }
            }
        }
        waiting
    }
}

/// How finely to draw a tile. It keeps its level a little longer than it needs to, so that
/// it does not flicker between two.
fn level(away: f32, now: usize) -> usize {
    let within = |i: usize| away < if now <= i { TILE_LEVELS[i].1 } else { TILE_LEVELS[i].0 };
    (0..2).find(|&i| within(i)).unwrap_or(2)
}

/// The shape for a level, or the coarsest there is.
fn at_level(shapes: &[Option<Owned>; 3], level: usize) -> Option<&Owned> {
    shapes[..=level.min(2)].iter().rev().flatten().next()
}

/// Columns and rows of the tiles in a cell. Some may lie outside the map; they are empty.
fn tiles_of(cell: usize, across: usize) -> impl Iterator<Item = (usize, usize)> {
    let (column, row) = (cell % across * CELL, cell / across * CELL);
    (0..CELL * CELL).map(move |i| (column + i % CELL, row + i / CELL))
}

fn buffer(land: &Land, column: usize, row: usize, kind: usize) -> Vec<f32> {
    let things = land.things(column, row).iter().filter(|t| usize::from(t.kind) == kind);
    things.flat_map(|t| numbers(land, column, row, t)).collect()
}

fn numbers(land: &Land, column: usize, row: usize, thing: &Thing) -> [f32; NUMBERS] {
    let at = |tile: usize, cm: u16| land.corner_mm() + tile as i32 * TILE_MM + i32::from(cm) * 10;
    let (x, z) = (at(column, thing.x_cm), at(row, thing.z_cm));
    let place = Vector3::new(x as f32, land.height(x, z) as f32, -z as f32) / 1000.0;
    // A little lighter or darker, so that a wood is not one flat colour.
    let shade = 0.84 + f32::from(thing.x_cm % 32) / 100.0;
    let warm = shade * (0.96 + f32::from(thing.z_cm % 16) / 130.0);
    one(place, f32::from(thing.turn) / 256.0, f32::from(thing.size_pct) / 100.0, [warm, shade, shade * 0.95])
}

fn one(p: Vector3, turn: f32, size: f32, colour: [f32; 3]) -> [f32; NUMBERS] {
    let (sin, cos) = (turn * std::f32::consts::TAU).sin_cos();
    let (s, c) = (sin * size, cos * size);
    [c, 0.0, s, p.x, 0.0, size, 0.0, p.y, -s, 0.0, c, p.z, colour[0], colour[1], colour[2], 1.0]
}

fn many(shape: &Owned, numbers: &[f32], scenario: Rid) -> Option<Many> {
    if numbers.is_empty() {
        return None;
    }
    let mut server = RenderingServer::singleton();
    let multimesh = Owned(server.multimesh_create());
    let count = (numbers.len() / NUMBERS) as i32;
    server
        .multimesh_allocate_data_ex(multimesh.0, count, MultimeshTransformFormat::TRANSFORM_3D)
        .color_format(true)
        .done();
    server.multimesh_set_mesh(multimesh.0, shape.0);
    server.multimesh_set_buffer(multimesh.0, &PackedFloat32Array::from(numbers));
    let instance = put_up(multimesh.0, scenario);
    Some(Many { instance, shadow: None, multimesh })
}

fn shadows(many: &Many, setting: ShadowCastingSetting) {
    RenderingServer::singleton().instance_geometry_set_cast_shadows_setting(many.instance.0, setting);
}

/// Every ore place is a ring of lumps in the colour of what lies there. Sorted by cell.
fn ore_numbers(pack: &Pack, across: usize) -> Vec<Vec<f32>> {
    let mut out = vec![vec![]; across * across];
    let cell = |v: i32| ((v - pack.land.corner_mm()) / (TILE_MM * CELL as i32)).clamp(0, across as i32 - 1) as usize;
    for d in &pack.deposits {
        let colour = ore_colour(&pack.resources[usize::from(d.resource)]);
        // Fields, pastures and springs get their own look later.
        let Some(colour) = colour else { continue };
        let lumps = 5 + i32::from(d.purity_pct / 50) * 2;
        for i in 0..lumps {
            let a = i as f32 * 2.399_963;
            let far = 1.6 * (i as f32).sqrt();
            let (x, z) = (d.x + (a.cos() * far * 1000.0) as i32, d.z + (a.sin() * far * 1000.0) as i32);
            let place = Vector3::new(x as f32, pack.land.height(x, z) as f32, -z as f32) / 1000.0;
            out[cell(d.z) * across + cell(d.x)].extend(one(
                place,
                a / std::f32::consts::TAU,
                1.35 - i as f32 * 0.06,
                colour,
            ));
        }
    }
    out
}

fn ore_colour(resource: &str) -> Option<[f32; 3]> {
    Some(match resource {
        "iron_ore_vein" => [0.60, 0.36, 0.28],
        "copper_ore_vein" => [0.30, 0.62, 0.52],
        "tin_ore_vein" => [0.62, 0.64, 0.68],
        "lead_ore_vein" => [0.38, 0.40, 0.48],
        "gold_ore_vein" => [0.95, 0.76, 0.25],
        "coal_vein" => [0.13, 0.13, 0.15],
        "limestone_vein" => [0.86, 0.83, 0.72],
        "marble_vein" => [0.95, 0.94, 0.95],
        "clay_vein" => [0.72, 0.46, 0.33],
        "sand_vein" => [0.90, 0.80, 0.55],
        "brimstone_vein" => [0.92, 0.88, 0.25],
        "cinnabar_vein" => [0.80, 0.18, 0.16],
        "amber_vein" => [0.92, 0.58, 0.15],
        "rock_salt_vein" => [0.95, 0.86, 0.86],
        "rough_garnet_vein" => [0.52, 0.10, 0.20],
        "sky_iron_vein" => [0.35, 0.50, 0.75],
        name if name.ends_with("_vein") => [0.70, 0.66, 0.60],
        _ => return None,
    })
}
