//! The four seasons of the year, the same everywhere in a world and known in advance.
//!
//! A season follows from the factory tick alone (20 a second), so nothing of it is sent or saved:
//! server, mirrors and screens all work it out for themselves. It changes how fast fields grow and
//! how much force water wheels and windmills give. The numbers are balance data; without
//! `season_minutes` there are no seasons and it stays spring.

use crate::{Content, ItemId};

/// Factory ticks.
const TICKS_PER_MINUTE: u64 = 20 * 60;

#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub enum Season {
    #[default]
    Spring,
    Summer,
    Autumn,
    Winter,
}

impl Season {
    pub const ALL: [Season; 4] = [Season::Spring, Season::Summer, Season::Autumn, Season::Winter];

    pub fn id(self) -> &'static str {
        match self {
            Season::Spring => "spring",
            Season::Summer => "summer",
            Season::Autumn => "autumn",
            Season::Winter => "winter",
        }
    }

    pub fn next(self) -> Season {
        Season::ALL[(self as usize + 1) % 4]
    }
}

/// What a season changes.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Yield {
    /// What grows on a field.
    Field,
    /// The force of a water wheel.
    Water,
    /// The force of a windmill.
    Wind,
}

impl Yield {
    pub fn id(self) -> &'static str {
        match self {
            Yield::Field => "field",
            Yield::Water => "water",
            Yield::Wind => "wind",
        }
    }
}

impl Content {
    /// How long one season is, in factory ticks. `None` without seasons.
    pub fn season_ticks(&self) -> Option<u64> {
        let minutes = u64::try_from(*self.balance.get("season_minutes")?).ok()?;
        (minutes > 0).then(|| minutes.saturating_mul(TICKS_PER_MINUTE))
    }

    pub fn season(&self, tick: u64) -> Season {
        self.season_ticks().map_or(Season::Spring, |long| Season::ALL[(tick / long % 4) as usize])
    }

    /// Factory ticks until the next season begins.
    pub fn season_left(&self, tick: u64) -> Option<u64> {
        self.season_ticks().map(|long| long - tick % long)
    }

    /// In percent of the usual. 100 where no number is given.
    pub fn season_pct(&self, season: Season, of: Yield) -> u32 {
        let name = format!("season_{}_{}_pct", season.id(), of.id());
        self.balance.get(&name).and_then(|n| u32::try_from(*n).ok()).map_or(100, |n| n.clamp(1, 1000))
    }

    /// Does this item grow on a field?
    pub fn grows(&self, item: ItemId) -> bool {
        self.resources.iter().any(|r| r.item == item && r.id.ends_with("_field"))
    }
}
