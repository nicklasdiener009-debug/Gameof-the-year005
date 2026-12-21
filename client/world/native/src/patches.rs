//! The land as square patches of one mesh, and the water on it.

use crate::shapes::Shape;
use crate::Owned;
use ff_terrain::{Land, CELL_MM, TILE_CELLS, WATER_CELLS, WATER_MM};
use godot::classes::rendering_server::ShadowCastingSetting;
use godot::classes::{Material, RenderingServer};
use godot::prelude::*;
use std::collections::BTreeMap;

/// Squares along one side of a patch. The smallest patch has squares of 2 m.
const SQUARES: usize = 32;
/// Patches of the smallest size reach this far from the eye, in metres; each larger size
/// twice as far. Has to be 5 times the size of a patch: then the sizes fit together without
/// gaps, because a patch has fully taken the shape of the next size before they meet.
pub const RANGE: f32 = 320.0;

/// Lowest and highest point of each patch, for every size of patch.
pub struct Limits(Vec<(usize, Vec<(u16, u16)>)>);

impl Limits {
    pub fn of(land: &Land) -> Self {
        let n = land.points();
        let side = n / SQUARES;
        let mut finest = vec![(u16::MAX, 0); side * side];
        for r in 0..side {
            for c in 0..side {
                let out = &mut finest[r * side + c];
                for row in r * SQUARES..=((r + 1) * SQUARES).min(n - 1) {
                    let from = row * n + c * SQUARES;
                    for &h in &land.heights()[from..=(from + SQUARES).min(row * n + n - 1)] {
                        *out = (out.0.min(h), out.1.max(h));
                    }
                }
            }
        }
        let mut all = vec![(side, finest)];
        while all[all.len() - 1].0 > 1 {
            let (side, fine) = &all[all.len() - 1];
            let half = side.div_ceil(2);
            let mut next = vec![(u16::MAX, 0); half * half];
            for (i, &(low, high)) in fine.iter().enumerate() {
                let out = &mut next[i / side / 2 * half + i % side / 2];
                *out = (out.0.min(low), out.1.max(high));
            }
            all.push((half, next));
        }
        Self(all)
    }
}

/// Size (0 is the smallest), column and row.
type Patch = (u8, u16, u16);

pub struct Patches {
    limits: Vec<(usize, Vec<(u16, u16)>)>,
    corner: f32,
    base: f32,
    mesh: Owned,
    scenario: Rid,
    up: BTreeMap<Patch, Owned>,
    /// Taken down, kept for the next patch.
    spare: Vec<Owned>,
    _water: Vec<Owned>,
    // The server only knows their numbers, so they must live as long as the patches.
    _materials: [Gd<Material>; 2],
}

impl Patches {
    pub fn new(land: &Land, limits: &Limits, scenario: Rid, ground: Gd<Material>, water: Gd<Material>) -> Self {
        let mesh = square_mesh().upload(&ground);
        let water_up = water_cells(land)
            .into_iter()
            .flat_map(|shape| {
                let mesh = shape.upload(&water);
                let instance = put_up(mesh.0, scenario);
                RenderingServer::singleton()
                    .instance_geometry_set_cast_shadows_setting(instance.0, ShadowCastingSetting::OFF);
                // Given back in this order: first what stands in the world, then its shape.
                [instance, mesh]
            })
            .collect();
        Self {
            limits: limits.0.clone(),
            corner: land.corner_mm() as f32 / 1000.0,
            base: land.base_cm() as f32 / 100.0,
            mesh,
            scenario,
            up: BTreeMap::new(),
            spare: vec![],
            _water: water_up,
            _materials: [ground, water],
        }
    }

    pub fn shown(&self) -> usize {
        self.up.len()
    }

    pub fn follow(&mut self, eye: Vector3) {
        let mut wanted = Vec::with_capacity(self.up.len() + 16);
        let top = self.limits.len() - 1;
        self.choose((top as u8, 0, 0), eye, &mut wanted);
        wanted.sort_unstable();
        let gone: Vec<Patch> = self.up.keys().filter(|p| wanted.binary_search(p).is_err()).copied().collect();
        let mut server = RenderingServer::singleton();
        for patch in gone {
            if let Some(instance) = self.up.remove(&patch) {
                server.instance_set_visible(instance.0, false);
                self.spare.push(instance);
            }
        }
        for patch in wanted {
            if self.up.contains_key(&patch) {
                continue;
            }
            let instance = self.spare.pop().unwrap_or_else(|| put_up(self.mesh.0, self.scenario));
            let (size, column, row) = patch;
            let metres = self.metres(size);
            let (side, limits) = &self.limits[usize::from(size)];
            let (low, high) = limits[usize::from(row) * side + usize::from(column)];
            let place =
                Vector3::new(self.corner + f32::from(column) * metres, 0.0, -(self.corner + f32::from(row) * metres));
            let basis = Basis::from_scale(Vector3::new(metres, metres, metres));
            server.instance_set_transform(instance.0, Transform3D::new(basis, place));
            // The box is measured before the transform makes it larger.
            let y = |h: u16| (self.base + f32::from(h) / 100.0) / metres;
            let position = Vector3::new(0.0, y(low), -1.0);
            server.instance_set_custom_aabb(instance.0, Aabb::new(position, Vector3::new(1.0, y(high) - y(low), 1.0)));
            server.instance_set_visible(instance.0, true);
            self.up.insert(patch, instance);
        }
    }

    fn metres(&self, size: u8) -> f32 {
        (SQUARES as i32 * CELL_MM / 1000) as f32 * f32::from(1u16 << size)
    }

    fn choose(&self, patch: Patch, eye: Vector3, wanted: &mut Vec<Patch>) {
        let (size, column, row) = patch;
        let (finest_side, side) = (self.limits[0].0, self.limits[usize::from(size)].0);
        if usize::from(column) >= side || usize::from(row) >= side {
            return;
        }
        let metres = self.metres(size);
        let (x, z) = (self.corner + f32::from(column) * metres, self.corner + f32::from(row) * metres);
        let away = |low: f32, v: f32| (low - v).max(v - low - metres).max(0.0);
        let distance = away(x, eye.x).hypot(away(z, -eye.z));
        let fits = (usize::from(column.max(row)) + 1) << size <= finest_side;
        if size == 0 || (fits && distance >= RANGE * f32::from(1u16 << (size - 1))) {
            wanted.push(patch);
            return;
        }
        for (c, r) in [(0, 0), (1, 0), (0, 1), (1, 1)] {
            self.choose((size - 1, column * 2 + c, row * 2 + r), eye, wanted);
        }
    }
}

pub fn put_up(shape: Rid, scenario: Rid) -> Owned {
    let mut server = RenderingServer::singleton();
    let instance = server.instance_create();
    server.instance_set_base(instance, shape);
    server.instance_set_scenario(instance, scenario);
    Owned(instance)
}

/// A square of 1 by 1, to the east and north of its place, split like the land.
fn square_mesh() -> Shape {
    let mut shape = Shape::default();
    let wide = SQUARES as i32 + 1;
    for r in 0..wide {
        for c in 0..wide {
            shape.points.push(Vector3::new(c as f32, 0.0, -r as f32) / SQUARES as f32);
        }
    }
    for r in 0..SQUARES as i32 {
        for c in 0..SQUARES as i32 {
            let a = r * wide + c;
            shape.corners.extend([a, a + wide + 1, a + 1, a, a + wide, a + wide + 1]);
        }
    }
    shape
}

/// All water, in cells of 8 by 8 tiles.
fn water_cells(land: &Land) -> Vec<Shape> {
    const CELL: usize = 8;
    let wide = land.side() * WATER_CELLS;
    let levels = land.water_levels();
    let metres = WATER_MM as f32 / 1000.0;
    let corner = land.corner_mm() as f32 / 1000.0;
    let point = |r: usize, c: usize| {
        let y = (land.base_cm() + i32::from(levels[r * wide + c]) - 1) as f32 / 100.0;
        Vector3::new(corner + c as f32 * metres, y, -(corner + r as f32 * metres))
    };
    let mut cells = vec![];
    for cell in 0..land.side().div_ceil(CELL).pow(2) {
        let across = land.side().div_ceil(CELL);
        let mut shape = Shape::default();
        let mut quad = |r: usize, c: usize, size: usize| {
            let first = shape.points.len() as i32;
            shape.points.extend([point(r, c), point(r, c + size), point(r + size, c), point(r + size, c + size)]);
            shape.corners.extend([0, 3, 1, 0, 2, 3].map(|i| first + i));
        };
        for tile in 0..CELL * CELL {
            let (tr, tc) = (cell / across * CELL + tile / CELL, cell % across * CELL + tile % CELL);
            if tr >= land.side() || tc >= land.side() {
                continue;
            }
            let (r0, c0) = (tr * WATER_CELLS, tc * WATER_CELLS);
            let (r1, c1) = ((r0 + WATER_CELLS).min(wide - 1), (c0 + WATER_CELLS).min(wide - 1));
            let first = levels[r0 * wide + c0];
            let whole = r1 - r0 == WATER_CELLS && c1 - c0 == WATER_CELLS;
            if whole && first > 0 && (r0..=r1).all(|r| (c0..=c1).all(|c| levels[r * wide + c] == first)) {
                quad(r0, c0, WATER_CELLS);
                continue;
            }
            for r in r0..r1 {
                for c in c0..c1 {
                    let corners = [(r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1)];
                    if corners.iter().all(|&(r, c)| levels[r * wide + c] > 0) {
                        quad(r, c, 1);
                    }
                }
            }
        }
        if !shape.points.is_empty() {
            cells.push(shape);
        }
    }
    cells
}

const _: () = assert!(TILE_CELLS.is_multiple_of(SQUARES), "a tile holds whole patches");
