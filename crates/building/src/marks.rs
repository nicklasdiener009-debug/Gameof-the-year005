//! Where a team has something standing, in squares of the map. The server shows them to the
//! team every few seconds, and walking all that stands for every team takes a tenth of a
//! second in a large factory. So they are counted as things come and go.

use crate::{Building, Shape};
use ff_api::TeamId;
use std::collections::BTreeMap;

/// The side of a square, in metres.
pub const MARK_M: i32 = 8;

/// How many blocks and points of lines each team has in each square.
#[derive(Clone, Default)]
pub(crate) struct Marks(BTreeMap<(TeamId, i16, i16), u32>);

fn squares(shape: &Shape) -> impl Iterator<Item = (i16, i16)> + '_ {
    let square = |v: i32| v.div_euclid(MARK_M * 1000) as i16;
    let (block, line) = match shape {
        Shape::Block { pos, .. } => (Some(pos), &[][..]),
        Shape::Line { points, .. } => (None, &points[..]),
    };
    block.into_iter().chain(line).map(move |p| (square(p.x), square(p.z)))
}

impl Marks {
    pub fn add(&mut self, team: TeamId, shape: &Shape) {
        for (x, z) in squares(shape) {
            *self.0.entry((team, x, z)).or_default() += 1;
        }
    }

    pub fn remove(&mut self, team: TeamId, shape: &Shape) {
        for (x, z) in squares(shape) {
            if let Some(count) = self.0.get_mut(&(team, x, z)) {
                *count -= 1;
                if *count == 0 {
                    self.0.remove(&(team, x, z));
                }
            }
        }
    }
}

impl Building {
    /// The squares of `MARK_M` metres with something of the team in them, in order.
    pub fn marks(&self, team: TeamId) -> impl Iterator<Item = (i16, i16)> + '_ {
        let all = self.marks.0.range((team, i16::MIN, i16::MIN)..=(team, i16::MAX, i16::MAX));
        all.map(|(&(_, x, z), _)| (x, z))
    }
}
