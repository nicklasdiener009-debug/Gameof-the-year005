//! What the player knows of gear, docs/plan/GEAR.md: as the server told it last, whole. The screens and the engine read
//! it from `View::kit`; what a piece comes to they work out with `ff_content::Content::sum`.

use ff_api::{Cloth, EntityId, GearSign, Mix, Order, PlayerId, Stack, TeamId};
use ff_base::Pos;
use ff_protocol::{ArmSeen, CloudSeen, GearLook, GearNews, GearSight, PackHoundSeen, VatSeen};

/// Signs that nobody has taken are forgotten from so many on.
const MOST_SIGNS: usize = 100;

#[derive(Default)]
pub struct Kit {
    /// The tag of the piece that is on in each place.
    pub on: Vec<(u8, u16)>,
    /// The bits of `ff_content::WHILES` that are so.
    pub now: u32,
    /// Reactions that the own team has had, rising.
    pub found: Vec<u16>,
    pub under: Vec<(u8, u32, u64)>,
    pub winding: Option<(u16, u64)>,
    pub arm: ArmSeen,
    pub book: Vec<(u8, (String, Mix))>,
    pub vats: Vec<VatSeen>,
    pub hound: Option<(u16, Order, u64)>,
    pub pack: Vec<Stack>,
    pub looks: Vec<GearLook>,
    pub cloths: Vec<(TeamId, Cloth)>,
    pub dressed: Vec<EntityId>,
    pub clouds: Vec<CloudSeen>,
    pub hounds: Vec<PackHoundSeen>,
    /// What happened with gear since somebody last took them.
    pub signs: Vec<(PlayerId, Pos, GearSign)>,
}

impl Kit {
    pub(crate) fn hear(&mut self, news: GearNews) {
        match news {
            // the numbers for the fight go to `Fights::tune`
            GearNews::Kit { on, now, tuned: _ } => (self.on, self.now) = (on, now),
            GearNews::Found { reactions } => self.found = reactions,
            GearNews::Under { list } => self.under = list,
            GearNews::Winding { piece } => self.winding = piece,
            GearNews::Arm { arm } => self.arm = arm,
            GearNews::Recipes { book, vats } => (self.book, self.vats) = (book, vats),
            GearNews::Hound { hound, pack } => (self.hound, self.pack) = (hound, pack),
        }
    }

    pub(crate) fn see(&mut self, sight: GearSight) {
        match sight {
            GearSight::Looks { list } => self.looks = list,
            GearSight::Cloths { of, dressed } => (self.cloths, self.dressed) = (of, dressed),
            GearSight::Clouds { list } => self.clouds = list,
            GearSight::PackHounds { list } => self.hounds = list,
        }
    }

    pub(crate) fn sign(&mut self, by: PlayerId, pos: Pos, sign: GearSign) {
        if self.signs.len() < MOST_SIGNS {
            self.signs.push((by, pos, sign));
        }
    }
}
