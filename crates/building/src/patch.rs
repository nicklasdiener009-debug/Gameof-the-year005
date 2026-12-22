//! Finds what stands around a place, far beyond what a body reaches.

use ff_api::{Box3, EntityId};
use ff_base::Pos;
use std::collections::{BTreeMap, BTreeSet};

const PATCH_MM: i32 = 32_000;

/// A square piece of land with all that reaches into it.
#[derive(Clone, Debug)]
pub struct Patch {
    /// Everything here lies in it. It may be higher than needed, but never too small.
    pub space: Box3,
    pub things: BTreeSet<EntityId>,
}

impl Patch {
    /// From a place to its farthest corner, in millimetres.
    pub fn farthest(&self, from: Pos) -> u64 {
        let far = |v: i32, low: i32, high: i32| if v.abs_diff(low) > v.abs_diff(high) { low } else { high };
        let (low, high) = (self.space.low, self.space.high);
        from.distance(Pos::new(far(from.x, low.x, high.x), far(from.y, low.y, high.y), far(from.z, low.z, high.z)))
    }
}

/// By x and z. Only patches with something in them exist.
#[derive(Clone, Default, Debug)]
pub struct Patches(BTreeMap<(i32, i32), Patch>);

impl Patches {
    fn squares(space: &Box3) -> impl Iterator<Item = (i32, i32)> {
        let span = |low: i32, high: i32| low.div_euclid(PATCH_MM)..=high.div_euclid(PATCH_MM);
        let (x, z) = (span(space.low.x, space.high.x), span(space.low.z, space.high.z));
        x.flat_map(move |i| z.clone().map(move |k| (i, k)))
    }

    pub fn add(&mut self, entity: EntityId, space: &Box3) {
        for (i, k) in Self::squares(space) {
            let patch = self.0.entry((i, k)).or_insert_with(|| {
                let (x, z) = (i * PATCH_MM, k * PATCH_MM);
                let low = Pos::new(x, space.low.y, z);
                let high = Pos::new(x + PATCH_MM, space.high.y, z + PATCH_MM);
                Patch { space: Box3 { low, high }, things: BTreeSet::new() }
            });
            patch.space.low.y = patch.space.low.y.min(space.low.y);
            patch.space.high.y = patch.space.high.y.max(space.high.y);
            patch.things.insert(entity);
        }
    }

    pub fn remove(&mut self, entity: EntityId, space: &Box3) {
        for square in Self::squares(space) {
            if let Some(patch) = self.0.get_mut(&square) {
                patch.things.remove(&entity);
                if patch.things.is_empty() {
                    self.0.remove(&square);
                }
            }
        }
    }

    pub fn around(&self, middle: Pos, reach_mm: u64) -> impl Iterator<Item = &Patch> {
        let reach = i32::try_from(reach_mm).unwrap_or(i32::MAX);
        let square = |v: i32| v.div_euclid(PATCH_MM);
        let span = |v: i32| (square(v.saturating_sub(reach)), square(v.saturating_add(reach)));
        let (x, z) = (span(middle.x), span(middle.z));
        (x.0..=x.1).flat_map(move |i| self.0.range((i, z.0)..=(i, z.1))).map(|(_, patch)| patch)
    }
}
