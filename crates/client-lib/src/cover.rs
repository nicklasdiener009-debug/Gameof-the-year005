//! How high land and buildings reach around a place, so that rain and leaves stop at roofs.

use crate::draw::{square, Drawing};
use ff_api::{Box3, Ground, Solids};
use ff_base::Pos;
use ff_client_core::Client;

/// The fields of `FfCover` in `ff_game.h`.
#[repr(C)]
#[derive(Clone, Copy, Debug, Default)]
pub struct FfCover {
    pub size: u32,
    pub east: i32,
    pub north: i32,
    pub cell: i32,
    pub cells: u32,
    pub trees: f32,
}

impl FfCover {
    /// Whether it can be answered. More cells than this would be felt in a picture.
    pub fn fits(&self) -> bool {
        const FAR: i32 = 1_000_000_000;
        let near = |v: i32| (-FAR..=FAR).contains(&v);
        (100..=8000).contains(&self.cell) && (1..=128).contains(&self.cells) && near(self.east) && near(self.north)
    }
}

/// Every so many cells it is looked up what grows there.
const TREES_EVERY: usize = 8;

/// Fills in the metres above nought of every cell's middle, rows from south to north, and the share of forest.
pub fn cover(drawing: &Drawing, client: &Client, about: &mut FfCover, heights: &mut [f32]) {
    const FOREST: usize = 1;
    let (n, cell) = (about.cells as usize, about.cell);
    let east = |i: usize| about.east + cell / 2 + i as i32 * cell;
    let north = |i: usize| about.north + cell / 2 + i as i32 * cell;
    let land = client.land();
    let (mut forest, mut looked) = (0, 0);
    for row in 0..n {
        for column in 0..n {
            let (x, z) = (east(column), north(row));
            heights[row * n + column] = land.height(x, z) as f32 / 1000.0;
            if row % TREES_EVERY == 0 && column % TREES_EVERY == 0 {
                looked += 1;
                forest += usize::from(land.land().ground(x, z) as usize == FOREST);
            }
        }
    }
    about.trees = forest as f32 / looked as f32;

    // The cells whose middle a box holds, along one side.
    let held = |low: i32, high: i32, from: i32| {
        let first = (low - from - cell / 2 + cell - 1).div_euclid(cell).clamp(0, n as i32) as usize;
        let end = ((high - from - cell / 2).div_euclid(cell) + 1).clamp(0, n as i32) as usize;
        first..end.max(first)
    };
    let (from, to) = (square(east(0), north(0)), square(east(n - 1), north(n - 1)));
    let near = (from.0..=to.0).flat_map(|x| (from.1..=to.1).map(move |z| (x, z)));
    let mut under = |b: &Box3| {
        let top = b.high.y as f32 / 1000.0;
        for row in held(b.low.z, b.high.z, about.north) {
            for height in &mut heights[row * n..][held(b.low.x, b.high.x, about.east)] {
                *height = height.max(top);
            }
        }
    };
    near.filter_map(|s| drawing.blocks_in(s))
        .flatten()
        .filter_map(|block| client.building().solid(*block))
        .for_each(|b| under(&b));
    // What stands on the land from the start, such as the halls of an abbey.
    let deep = 1_000_000;
    let all = Box3 { low: Pos::new(east(0), -deep, north(0)), high: Pos::new(east(n - 1) + 1, deep, north(n - 1) + 1) };
    land.blocks().solids(&all, &mut under);
}
