//! Finds boxes by place.

use ff_api::{Box3, EntityId};
use std::collections::BTreeMap;

const CELL_MM: i32 = 8000;

/// Every box stands in each cell it reaches into. Only cells with boxes exist. A thing may
/// have several boxes.
#[derive(Clone, Default, Debug)]
pub struct Grid {
    /// By x, z and y, so that a column is one range.
    cells: BTreeMap<(i32, i32, i32), Vec<(EntityId, Box3)>>,
}

/// First and last cell between two sides. A flat area still lies in one cell.
fn span(low: i32, high: i32) -> (i32, i32) {
    (low.div_euclid(CELL_MM), high.saturating_sub(1).max(low).div_euclid(CELL_MM))
}

impl Grid {
    fn cells_of(solid: &Box3) -> impl Iterator<Item = (i32, i32, i32)> {
        let (x, y, z) =
            (span(solid.low.x, solid.high.x), span(solid.low.y, solid.high.y), span(solid.low.z, solid.high.z));
        (x.0..=x.1).flat_map(move |i| (z.0..=z.1).flat_map(move |k| (y.0..=y.1).map(move |j| (i, k, j))))
    }

    pub fn add(&mut self, entity: EntityId, solid: Box3) {
        for cell in Self::cells_of(&solid) {
            self.cells.entry(cell).or_default().push((entity, solid));
        }
    }

    pub fn remove(&mut self, entity: EntityId, solid: Box3) {
        for cell in Self::cells_of(&solid) {
            if let Some(list) = self.cells.get_mut(&cell) {
                list.retain(|(e, _)| *e != entity);
                if list.is_empty() {
                    self.cells.remove(&cell);
                }
            }
        }
    }

    /// Everything that overlaps `area`, once each with one of its boxes, in the order of the ids.
    pub fn overlapping(&self, area: &Box3) -> Vec<(EntityId, Box3)> {
        let mut found = Vec::new();
        let mut look = |list: &Vec<(EntityId, Box3)>| found.extend(list.iter().filter(|(_, b)| b.overlaps(area)));
        let (x, y, z) = (span(area.low.x, area.high.x), span(area.low.y, area.high.y), span(area.low.z, area.high.z));
        let wide = |s: (i32, i32)| i64::from(s.1) - i64::from(s.0) + 1;
        if wide(x) * wide(z) > self.cells.len() as i64 {
            // A huge area: going through what exists is quicker.
            self.cells.values().for_each(look);
        } else {
            for i in x.0..=x.1 {
                for k in z.0..=z.1 {
                    self.cells.range((i, k, y.0)..=(i, k, y.1)).for_each(|(_, list)| look(list));
                }
            }
        }
        found.sort_unstable_by_key(|(e, _)| *e);
        found.dedup_by_key(|(e, _)| *e);
        found
    }
}
