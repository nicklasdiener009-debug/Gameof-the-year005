//! The land in the shape an engine draws it: points in metres, tile by tile.

use crate::layout::c_structs;
use crate::texts::Texts;
use ff_api::Ground;
use ff_terrain::{Map, CELL_MM, TILE_CELLS, TILE_MM, WATER_CELLS, WATER_MM};
use std::ffi::c_char;
use std::ptr::null;

/// Points along one side of a tile, the first ones of the next tile included, so that
/// neighbours join without a gap.
const HEIGHTS: usize = TILE_CELLS + 1;
const WATERS: usize = WATER_CELLS + 1;
/// The water level of a point that is dry.
const DRY: f32 = -100_000.0;

c_structs! {
    LAYOUT

    pub struct FfThingKind {
        pub id: *const c_char,
        pub half_width: f32,
        pub height: f32,
    }

    pub struct FfOre {
        pub number: i32,
        pub resource: i32,
        pub item: i32,
        pub purity: u32,
        pub site: u32,
        pub pos: crate::c::FfPos,
    }

    pub struct FfLand {
        pub size: u32,
        pub tiles: u32,
        pub corner: f64,
        pub thing_kinds: *const FfThingKind,
        pub thing_kind_count: usize,
        pub ores: *const FfOre,
        pub ore_count: usize,
    }

    pub struct FfThing {
        pub kind: u32,
        pub x: f32,
        pub y: f32,
        pub z: f32,
        pub turn: f32,
        pub scale: f32,
    }

    pub struct FfTile {
        pub size: u32,
        pub column: u32,
        pub row: u32,
        pub reserved: u32,
        pub heights: *const f32,
        pub ground: *const u8,
        pub water: *const f32,
        pub things: *const FfThing,
        pub thing_count: usize,
    }
}

/// Holds what an `FfLand` points to.
pub struct Land {
    _texts: Texts,
    _kinds: Vec<FfThingKind>,
    _ores: Vec<FfOre>,
    pub face: FfLand,
}

fn metres(mm: i32) -> f32 {
    (f64::from(mm) / 1000.0) as f32
}

impl Land {
    pub fn new(content: &ff_content::Content, map: &Map) -> Self {
        let mut texts = Texts::default();
        let kinds: Vec<_> = map
            .land()
            .thing_kinds()
            .iter()
            .map(|k| FfThingKind {
                id: texts.keep(&k.name),
                half_width: metres(k.half_mm.into()),
                height: metres(k.height_mm.into()),
            })
            .collect();
        let ores: Vec<_> = map
            .deposits()
            .map(|(id, ore)| FfOre {
                number: id.0.into(),
                resource: ore.resource.0.into(),
                item: content.resource(ore.resource).map_or(-1, |r| r.item.0.into()),
                purity: ore.purity_pct.into(),
                site: ore.site.0.into(),
                pos: (&ore.pos).into(),
            })
            .collect();
        let face = FfLand {
            size: size_of::<FfLand>() as u32,
            tiles: map.land().side() as u32,
            corner: f64::from(map.land().corner_mm()) / 1000.0,
            thing_kinds: kinds.as_ptr(),
            thing_kind_count: kinds.len(),
            ores: ores.as_ptr(),
            ore_count: ores.len(),
        };
        Self { _texts: texts, _kinds: kinds, _ores: ores, face }
    }
}

/// Holds what an `FfTile` points to.
pub struct Tile {
    heights: Vec<f32>,
    ground: Vec<u8>,
    water: Vec<f32>,
    things: Vec<FfThing>,
    pub face: FfTile,
}

impl Default for Tile {
    fn default() -> Self {
        let face = FfTile {
            size: size_of::<FfTile>() as u32,
            column: 0,
            row: 0,
            reserved: 0,
            heights: null(),
            ground: null(),
            water: null(),
            things: null(),
            thing_count: 0,
        };
        Self { heights: vec![], ground: vec![], water: vec![], things: vec![], face }
    }
}

/// Copies a square of points out of a larger one. Beyond the edge of the map the last
/// point goes on, as it does in the simulation.
fn cut<A: Copy, B>(all: &[A], side: usize, from: (usize, usize), n: usize, turn: impl Fn(A) -> B, out: &mut Vec<B>) {
    out.clear();
    for row in (from.1..from.1 + n).map(|r| r.min(side - 1)) {
        out.extend((from.0..from.0 + n).map(|c| turn(all[row * side + c.min(side - 1)])));
    }
}

impl Tile {
    /// Fills in the tile of this column (from the west) and row (from the south). False
    /// when there is none.
    pub fn fill(&mut self, map: &Map, column: u32, row: u32) -> bool {
        let land = map.land();
        let (c, r) = (column as usize, row as usize);
        if c >= land.side() || r >= land.side() {
            return false;
        }
        let cm = |above: u16| ((f64::from(land.base_cm()) + f64::from(above)) / 100.0) as f32;
        let from = (c * TILE_CELLS, r * TILE_CELLS);
        cut(land.heights(), land.points(), from, HEIGHTS, cm, &mut self.heights);
        cut(land.grounds(), land.points(), from, HEIGHTS, |g| g, &mut self.ground);
        let (from, side) = ((c * WATER_CELLS, r * WATER_CELLS), land.side() * WATER_CELLS);
        let level = |w: u16| w.checked_sub(1).map_or(DRY, cm);
        cut(land.water_levels(), side, from, WATERS, level, &mut self.water);

        let corner = |tile: usize| land.corner_mm() + tile as i32 * TILE_MM;
        self.things.clear();
        self.things.extend(land.things(c, r).iter().map(|t| {
            let (x, z) = (corner(c) + i32::from(t.x_cm) * 10, corner(r) + i32::from(t.z_cm) * 10);
            FfThing {
                kind: t.kind.into(),
                x: metres(x),
                y: metres(map.height(x, z)),
                z: metres(z),
                turn: f32::from(t.turn) / 256.0,
                scale: f32::from(t.size_pct) / 100.0,
            }
        }));
        self.face = FfTile {
            column,
            row,
            heights: self.heights.as_ptr(),
            ground: self.ground.as_ptr(),
            water: self.water.as_ptr(),
            things: self.things.as_ptr(),
            thing_count: self.things.len(),
            ..self.face
        };
        true
    }
}

/// The header says these as numbers.
const _: () = assert!(HEIGHTS == 65 && WATERS == 17 && CELL_MM == 2000 && WATER_MM == 8000 && TILE_MM == 128_000);
