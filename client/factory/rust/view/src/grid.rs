//! Cuts the factory into squares and decides how detailed each one is drawn.
//!
//! Small squares ([`CELL`]) carry the detail near the player. Beyond [`Ranges::far`], sixteen of
//! them are drawn as one large square ([`TILE`]), so distant land costs few draw calls.

use crate::layout::Layout;
use godot::builtin::{Aabb, Vector3};
use std::collections::BTreeMap;

pub const CELL: f32 = 64.0;
pub const TILE: f32 = 256.0;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Detail {
    Near,
    Middle,
    Far,
    Horizon,
}

/// Up to which distance in metres each level is used. Quality settings change these.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Ranges {
    pub near: f32,
    pub middle: f32,
    pub far: f32,
    /// Nothing is drawn beyond this.
    pub end: f32,
    /// Goods are real shapes up to here, and painted on the belt beyond.
    pub goods: f32,
    pub goods_detailed: f32,
}

impl Default for Ranges {
    fn default() -> Self {
        Self { near: 25.0, middle: 80.0, far: 200.0, end: 4000.0, goods: 80.0, goods_detailed: 20.0 }
    }
}

/// A level is left only this much further out than it is entered, so walking to and fro at an edge
/// doesn't rebuild squares all the time.
const SLACK: f32 = 1.12;

impl Ranges {
    pub fn detail(&self, distance: f32, now: Option<Detail>) -> Option<Detail> {
        let keep = |d: Detail| if now.is_some_and(|n| n <= d) { SLACK } else { 1.0 };
        [(self.near, Detail::Near), (self.middle, Detail::Middle), (self.far, Detail::Far), (self.end, Detail::Horizon)]
            .into_iter()
            .find(|&(range, d)| distance <= range * keep(d))
            .map(|(_, d)| d)
    }
}

/// One straight stretch of a belt.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Stretch {
    pub belt: u32,
    pub part: u16,
}

#[derive(Clone, Debug, Default)]
pub struct Members {
    pub bounds: Aabb,
    /// Sorted by kind.
    pub machines: Vec<u32>,
    pub stretches: Vec<Stretch>,
    pub rods: Vec<u32>,
    pub joints: Vec<u32>,
    pub legs: Vec<u32>,
    /// Belts that start here, with the box around the whole of them.
    pub belts: Vec<u32>,
    pub belt_bounds: Aabb,
}

impl Members {
    fn grow(&mut self, b: Aabb) {
        self.bounds = joined(self.bounds, b);
    }

    fn absorb(&mut self, o: &Members) {
        self.grow(o.bounds);
        self.machines.extend(&o.machines);
        self.stretches.extend(&o.stretches);
        self.rods.extend(&o.rods);
        self.joints.extend(&o.joints);
        self.legs.extend(&o.legs);
    }
}

/// Boxes that are still empty have size zero.
fn joined(a: Aabb, b: Aabb) -> Aabb {
    if a.size == Vector3::ZERO {
        b
    } else {
        a.merge(b)
    }
}

pub struct Tile {
    pub all: Members,
    /// Indices into [`Grid::cells`].
    pub cells: Vec<u32>,
}

pub struct Grid {
    pub cells: Vec<Members>,
    pub tiles: Vec<Tile>,
    /// `u32::MAX` for those that are gone.
    pub cell_of_machine: Vec<u32>,
    /// The squares that hold a stretch of the belt; most belts have one.
    pub cells_of_belt: Vec<Vec<u32>>,
    pub tile_of_cell: Vec<u32>,
}

impl Grid {
    pub fn new(layout: &Layout) -> Self {
        let mut map: BTreeMap<(i32, i32), Members> = BTreeMap::new();
        let key = |p: Vector3| ((p.x / CELL).floor() as i32, (p.z / CELL).floor() as i32);
        for (i, m) in layout.machines.iter().enumerate() {
            if layout.gone_machines.contains(&(i as u32)) {
                continue;
            }
            let size = layout.kinds[m.kind as usize].size;
            // Any turn fits in this box. Smoke rises above the roof.
            let side = size.x.hypot(size.z);
            let c = map.entry(key(m.at)).or_default();
            c.machines.push(i as u32);
            c.grow(Aabb::new(m.at - Vector3::new(side / 2.0, 0.0, side / 2.0), Vector3::new(side, size.y * 1.6, side)));
        }
        for b in (0..layout.belts.len() as u32).filter(|b| !layout.gone_belts.contains(b)) {
            let path = layout.path(b);
            let mut whole = Aabb::default();
            for (part, ends) in path.windows(2).enumerate() {
                let bounds = around(ends[0], ends[1], 1.0);
                whole = joined(whole, bounds);
                let c = map.entry(key((ends[0] + ends[1]) / 2.0)).or_default();
                c.stretches.push(Stretch { belt: b, part: part as u16 });
                c.grow(bounds);
            }
            let c = map.entry(key(path[0])).or_default();
            c.belts.push(b);
            c.belt_bounds = joined(c.belt_bounds, whole);
        }
        for (i, r) in layout.rods.iter().enumerate() {
            let c = map.entry(key((r.from + r.to) / 2.0)).or_default();
            c.rods.push(i as u32);
            c.grow(around(r.from, r.to, 0.4));
        }
        for (i, &at) in layout.joints.iter().enumerate() {
            let c = map.entry(key(at)).or_default();
            c.joints.push(i as u32);
            c.grow(around(at, at, 1.0));
        }
        for (i, l) in layout.legs.iter().enumerate() {
            let c = map.entry(key(l.foot)).or_default();
            c.legs.push(i as u32);
            c.grow(around(l.foot, l.foot + Vector3::UP * l.height, 1.0));
        }

        let mut tiles: BTreeMap<(i32, i32), Tile> = BTreeMap::new();
        let mut cells = Vec::with_capacity(map.len());
        let mut keys = Vec::with_capacity(map.len());
        let per_tile = (TILE / CELL) as i32;
        for ((x, z), mut c) in map {
            c.machines.sort_by_key(|&m| layout.machines[m as usize].kind);
            c.rods.sort_by_key(|&r| layout.rods[r as usize].kind as u8);
            let k = (x.div_euclid(per_tile), z.div_euclid(per_tile));
            let t = tiles.entry(k).or_insert_with(|| Tile { all: Members::default(), cells: vec![] });
            t.all.absorb(&c);
            t.cells.push(cells.len() as u32);
            keys.push(k);
            cells.push(c);
        }
        let number: BTreeMap<_, _> = tiles.keys().enumerate().map(|(i, &k)| (k, i as u32)).collect();
        let tile_of_cell = keys.iter().map(|k| number[k]).collect();
        let mut cell_of_machine = vec![u32::MAX; layout.machines.len()];
        let mut cells_of_belt = vec![Vec::new(); layout.belts.len()];
        for (i, c) in cells.iter().enumerate() {
            c.machines.iter().for_each(|&m| cell_of_machine[m as usize] = i as u32);
            for s in &c.stretches {
                let of: &mut Vec<u32> = &mut cells_of_belt[s.belt as usize];
                if of.last() != Some(&(i as u32)) {
                    of.push(i as u32);
                }
            }
        }
        let mut tiles: Vec<Tile> = tiles.into_values().collect();
        for t in &mut tiles {
            t.all.machines.sort_by_key(|&m| layout.machines[m as usize].kind);
            t.all.rods.sort_by_key(|&r| layout.rods[r as usize].kind as u8);
        }
        Self { cells, tiles, cell_of_machine, cells_of_belt, tile_of_cell }
    }
}

/// The level of every machine and stretch of one small square. The square alone would be too coarse:
/// one step into it would draw all its machines in full detail.
#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Levels {
    pub machines: Vec<Detail>,
    pub stretches: Vec<Detail>,
}

impl Levels {
    pub fn all_far(members: &Members) -> Self {
        Self {
            machines: vec![Detail::Far; members.machines.len()],
            stretches: vec![Detail::Far; members.stretches.len()],
        }
    }

    pub fn is_far(&self) -> bool {
        self.machines.iter().chain(&self.stretches).all(|&d| d == Detail::Far)
    }

    pub fn new(layout: &Layout, members: &Members, ranges: &Ranges, eye: Vector3, now: Option<&Levels>) -> Self {
        if distance(&members.bounds, eye) > ranges.middle * SLACK {
            return Self::all_far(members);
        }
        let level = |far: f32, now: Option<Detail>| ranges.detail(far, now).unwrap_or(Detail::Far).min(Detail::Far);
        let machine = |(i, &m): (usize, &u32)| {
            let m = &layout.machines[m as usize];
            let half = layout.kinds[m.kind as usize].size / 2.0;
            // Good enough for any turn: a ball around the machine that touches its nearer sides.
            let far = (m.at + Vector3::UP * half.y - eye).length() - half.x.min(half.z);
            level(far, now.map(|n| n.machines[i]))
        };
        let stretch = |(i, s): (usize, &Stretch)| {
            let p = layout.path(s.belt);
            let (a, b) = (p[s.part as usize], p[s.part as usize + 1]);
            let along = b - a;
            let nearest = a + along * ((eye - a).dot(along) / along.length_squared().max(1e-6)).clamp(0.0, 1.0);
            level((nearest - eye).length(), now.map(|n| n.stretches[i]))
        };
        Self {
            machines: members.machines.iter().enumerate().map(machine).collect(),
            stretches: members.stretches.iter().enumerate().map(stretch).collect(),
        }
    }
}

fn around(a: Vector3, b: Vector3, margin: f32) -> Aabb {
    let low = a.coord_min(b) - Vector3::splat(margin);
    Aabb::new(low, a.coord_max(b) + Vector3::splat(margin) - low)
}

pub fn distance(b: &Aabb, p: Vector3) -> f32 {
    (p - p.coord_max(b.position).coord_min(b.end())).length()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::layout::*;
    use godot::builtin::Color;

    fn layout() -> Layout {
        let mut l = Layout {
            kinds: vec![Kind {
                id: "a".into(),
                size: Vector3::new(6.0, 5.0, 8.0),
                roof: Roof::Slate,
                chimneys: 1,
                turns: 1.0,
            }],
            goods: vec![Good { shape: 0, colour: Color::WHITE }],
            ..Default::default()
        };
        for i in 0..500 {
            let at = Vector3::new((i % 25) as f32 * 11.0 - 130.0, 0.0, (i / 25) as f32 * 13.0 - 90.0);
            l.machines.push(Machine { kind: 0, at, turn: 0.0 });
            l.add_belt(&[at, at + Vector3::new(45.0, 0.0, 0.0), at + Vector3::new(45.0, 9.0, 0.0)], 2.0, 0);
            l.rods.push(Rod { kind: RodKind::Shaft, from: at, to: at + Vector3::new(4.0, 0.0, 0.0) });
            l.joints.push(at);
        }
        l
    }

    #[test]
    fn what_is_gone_is_in_no_square() {
        let mut l = Layout::default();
        l.kinds.push(crate::layout::Kind {
            id: "a".into(),
            size: Vector3::ONE,
            roof: crate::layout::Roof::Slate,
            chimneys: 0,
            turns: 1.0,
        });
        for i in 0..3 {
            l.machines.push(crate::layout::Machine { kind: 0, at: Vector3::RIGHT * 100.0 * i as f32, turn: 0.0 });
            l.add_belt(&[Vector3::ZERO, Vector3::RIGHT * 9.0], 1.0, 0);
        }
        l.gone_machines.insert(1);
        l.gone_belts.insert(0);
        let g = Grid::new(&l);
        assert_eq!(g.cell_of_machine[1], u32::MAX);
        assert_eq!(g.cells.iter().map(|c| c.machines.len()).sum::<usize>(), 2);
        assert_eq!(g.cells.iter().map(|c| c.belts.len()).sum::<usize>(), 2);
        assert!(g.cells_of_belt[0].is_empty());
    }

    #[test]
    fn everything_is_in_exactly_one_small_and_one_large_square() {
        let l = layout();
        let g = Grid::new(&l);
        for groups in [g.cells.iter().collect::<Vec<_>>(), g.tiles.iter().map(|t| &t.all).collect()] {
            let mut machines: Vec<u32> = groups.iter().flat_map(|c| c.machines.clone()).collect();
            machines.sort();
            assert_eq!(machines, (0..500).collect::<Vec<_>>());
            assert_eq!(groups.iter().map(|c| c.stretches.len()).sum::<usize>(), 1000);
            assert_eq!(groups.iter().map(|c| c.rods.len()).sum::<usize>(), 500);
            assert_eq!(groups.iter().map(|c| c.joints.len()).sum::<usize>(), 500);
        }
        assert_eq!(g.cells.iter().map(|c| c.belts.len()).sum::<usize>(), 500);
    }

    #[test]
    fn bounds_hold_what_is_inside() {
        let l = layout();
        let g = Grid::new(&l);
        for c in &g.cells {
            for &m in &c.machines {
                assert!(c.bounds.contains_point(l.machines[m as usize].at + Vector3::new(3.0, 4.9, 3.9)));
            }
            for s in &c.stretches {
                let p = l.path(s.belt);
                assert!(c.bounds.contains_point(p[s.part as usize]) && c.bounds.contains_point(p[s.part as usize + 1]));
            }
            for &b in &c.belts {
                assert!(l.path(b).iter().all(|&p| c.belt_bounds.contains_point(p)));
            }
        }
    }

    #[test]
    fn only_what_is_really_near_gets_full_detail() {
        let l = layout();
        let g = Grid::new(&l);
        let r = Ranges::default();
        let eye = Vector3::new(5.0, 2.0, 3.0);
        for c in &g.cells {
            let levels = Levels::new(&l, c, &r, eye, None);
            for (&m, &d) in c.machines.iter().zip(&levels.machines) {
                let far = (l.machines[m as usize].at - eye).length();
                assert!(d != Detail::Near || far < 25.0 + 6.0, "{far}");
                assert!(d == Detail::Near || far > 20.0, "{far}");
            }
            assert_eq!(Levels::new(&l, c, &r, eye, Some(&levels)), levels);
        }
    }

    #[test]
    fn a_level_is_kept_a_little_longer_than_it_is_entered() {
        let r = Ranges::default();
        assert_eq!(r.detail(24.0, None), Some(Detail::Near));
        assert_eq!(r.detail(26.0, None), Some(Detail::Middle));
        assert_eq!(r.detail(26.0, Some(Detail::Near)), Some(Detail::Near));
        assert_eq!(r.detail(29.0, Some(Detail::Near)), Some(Detail::Middle));
        assert_eq!(r.detail(24.0, Some(Detail::Middle)), Some(Detail::Near));
        assert_eq!(r.detail(1e6, None), None);
    }
}
