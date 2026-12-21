//! Height map, ore places, sites. Read from a map pack; nothing here changes during play.

use ff_api::{DepositId, Ground, SiteId};
use ff_base::{Bad, Pos};
use ff_content::{Content, ResourceId};

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct OrePlace {
    pub pos: Pos,
    pub resource: ResourceId,
    pub purity_pct: u16,
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Map {}

impl Map {
    /// A small made-up map for tests and first play: gentle hills, a steep hill, flat
    /// places, two sites, and every basic resource of the first stage near the start.
    pub fn test_map(_content: &Content) -> Self {
        todo!()
    }

    /// A map pack (docs/plan/INTERFACES.md section 7) as bytes, with text ids inside.
    pub fn to_pack(&self, _content: &Content) -> Vec<u8> {
        todo!()
    }

    pub fn from_pack(_content: &Content, _bytes: &[u8]) -> Result<Self, Bad> {
        todo!()
    }

    pub fn sites(&self) -> u16 {
        todo!()
    }

    /// The site a place belongs to.
    pub fn site_at(&self, _x: i32, _z: i32) -> SiteId {
        todo!()
    }

    pub fn deposit(&self, _id: DepositId) -> Option<&OrePlace> {
        todo!()
    }

    pub fn deposits(&self) -> impl Iterator<Item = (DepositId, &OrePlace)> {
        std::iter::empty()
    }

    /// Where new players of a team appear, on the ground.
    pub fn start(&self, _team: ff_api::TeamId) -> Pos {
        todo!()
    }
}

impl Ground for Map {
    fn height(&self, _x: i32, _z: i32) -> i32 {
        todo!()
    }
    fn inside(&self, _x: i32, _z: i32) -> bool {
        todo!()
    }
}
