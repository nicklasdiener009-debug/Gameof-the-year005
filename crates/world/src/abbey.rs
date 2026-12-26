//! Reaching for a chest or a heap: walls and spots belong to the pack.
use crate::{commands::HAND_REACH_MM, World};
use ff_api::{Box3, Refusal, Solids};
use ff_base::Pos;
use ff_terrain::Spot;

impl World {
    pub fn guard_spots(&self) -> impl Iterator<Item = &Spot> {
        self.map.blocks().spots.iter().filter(|s| self.expedition.is_some() && s.kind == "guard")
    }

    /// Can a hand get from where somebody stands to a thing there?
    pub(crate) fn reaches(&self, pos: Pos, at: Pos) -> Result<(), Refusal> {
        if at.distance(pos) > HAND_REACH_MM {
            return Err(Refusal::TooFar {});
        }
        // Keep the whole reach clear of walls, including those between adjacent rooms.
        let reach = Box3 {
            low: Pos::new(pos.x.min(at.x), pos.y.min(at.y) + 1, pos.z.min(at.z)),
            high: Pos::new(
                pos.x.max(at.x) + 1,
                pos.y.max(at.y) + ff_players::body(pos).high.y - pos.y,
                pos.z.max(at.z) + 1,
            ),
        };
        let mut blocked = false;
        self.cleared().solids(&reach, &mut |b| blocked |= reach.overlaps(b));
        if blocked {
            return Err(Refusal::Blocked {});
        }
        Ok(())
    }
}
