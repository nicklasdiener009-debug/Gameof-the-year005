//! Stand-ins for the land and the buildings, which other crates own.
#![allow(dead_code)]

use ff_api::{Box3, Ground, Solids};
use ff_base::{Pos, Rng};
use ff_content::Content;
use std::collections::BTreeMap;
use std::path::Path;

pub fn content() -> Content {
    Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data")).unwrap()
}

/// 1 km across, rising towards the east by so many percent.
pub struct Slope(pub i32);
impl Ground for Slope {
    fn height(&self, x: i32, _: i32) -> i32 {
        (i64::from(x.clamp(-500_000, 500_000)) * i64::from(self.0) / 100) as i32
    }
    fn inside(&self, x: i32, z: i32) -> bool {
        x.unsigned_abs() <= 500_000 && z.unsigned_abs() <= 500_000
    }
}

/// Random heights every 2 m with straight lines between them, like a real map.
pub struct Hills {
    points: i32,
    heights: Vec<i32>,
}
impl Hills {
    pub fn new(points: i32, highest: u64, seed: u64) -> Self {
        let mut rng = Rng::new(seed, "hills");
        Self { points, heights: (0..points * points).map(|_| rng.below(highest) as i32).collect() }
    }
    pub fn edge(&self) -> i32 {
        (self.points - 1) * 2000
    }
}
impl Ground for Hills {
    fn height(&self, x: i32, z: i32) -> i32 {
        let cell = |v: i32| {
            let v = v.clamp(0, self.edge());
            let i = (v / 2000).min(self.points - 2);
            (i, i64::from(v - i * 2000))
        };
        let ((i, along), (k, up)) = (cell(x), cell(z));
        let at = |i, k| i64::from(self.heights[(k * self.points + i) as usize]);
        let south = at(i, k) * (2000 - along) + at(i + 1, k) * along;
        let north = at(i, k + 1) * (2000 - along) + at(i + 1, k + 1) * along;
        ((south * (2000 - up) + north * up) / 4_000_000) as i32
    }
    fn inside(&self, x: i32, z: i32) -> bool {
        (0..=self.edge()).contains(&x) && (0..=self.edge()).contains(&z)
    }
}

/// Solid boxes in cells of 8 m, like the real buildings.
#[derive(Default)]
pub struct Boxes {
    pub all: Vec<Box3>,
    cells: BTreeMap<(i32, i32), Vec<usize>>,
}
impl Boxes {
    fn cells_of(b: &Box3) -> impl Iterator<Item = (i32, i32)> {
        let (x, z) = (
            (b.low.x.div_euclid(8000), b.high.x.div_euclid(8000)),
            (b.low.z.div_euclid(8000), b.high.z.div_euclid(8000)),
        );
        (x.0..=x.1).flat_map(move |i| (z.0..=z.1).map(move |k| (i, k)))
    }
    pub fn add(&mut self, b: Box3) {
        for cell in Self::cells_of(&b) {
            self.cells.entry(cell).or_default().push(self.all.len());
        }
        self.all.push(b);
    }
}
impl Solids for Boxes {
    fn solids(&self, area: &Box3, each: &mut dyn FnMut(&Box3)) {
        let mut found: Vec<usize> =
            Self::cells_of(area).filter_map(|c| self.cells.get(&c)).flatten().copied().collect();
        found.sort_unstable();
        found.dedup();
        found.iter().map(|i| &self.all[*i]).filter(|b| b.overlaps(area)).for_each(each);
    }
}

/// From the corner with the smallest numbers.
pub fn solid(x: i32, y: i32, z: i32, wide: i32, high: i32, deep: i32) -> Box3 {
    Box3 { low: Pos::new(x, y, z), high: Pos::new(x + wide, y + high, z + deep) }
}

pub fn boxes(list: &[Box3]) -> Boxes {
    let mut b = Boxes::default();
    list.iter().for_each(|s| b.add(*s));
    b
}

/// Walls, stairs, floors and platforms on the hills.
pub fn town(hills: &Hills, many: u32, rng: &mut Rng) -> Boxes {
    let mut b = Boxes::default();
    for _ in 0..many {
        let (x, z) = (rng.below(hills.edge() as u64) as i32, rng.below(hills.edge() as u64) as i32);
        let y = hills.height(x, z) + rng.below(3000) as i32 - 700;
        let mut size = |least: i32, most: u64| least + rng.below(most) as i32;
        b.add(match x % 3 {
            0 => solid(x, y, z, size(100, 5000), size(2000, 3000), size(100, 700)),
            1 => solid(x, y, z, size(1000, 6000), size(50, 400), size(1000, 6000)),
            _ => solid(x, y, z, size(300, 2000), size(100, 900), size(300, 2000)),
        });
    }
    b
}
