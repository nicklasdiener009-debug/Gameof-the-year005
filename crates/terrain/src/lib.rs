//! Height map, ore places, sites. Read from a map pack; nothing here changes during play.

mod made_up;

use ff_api::{DepositId, Ground, SiteId};
use ff_base::{Bad, Pos, Reader, Wire};
use ff_content::{Content, ResourceId};

/// Distance between two known heights.
pub const CELL_MM: i32 = 2000;

const MAGIC: [u8; 4] = *b"FFMP";
const VERSION: u16 = 1;
/// Heights are stored in centimetres.
const STEP_MM: i32 = 10;
/// Land is at most this high or low.
const HIGHEST_MM: i32 = 1_000_000;
/// The south-west corner is at most this far from the middle of the world.
const FARTHEST_MM: i32 = 100_000_000;
/// Heights along one side: 20 km of land.
const MOST_POINTS: u32 = 10_001;
const MOST_SITES: usize = 1000;
const MOST_STARTS: usize = 1000;
const MOST_DEPOSITS: usize = u16::MAX as usize;

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct OrePlace {
    pub pos: Pos,
    pub resource: ResourceId,
    pub purity_pct: u16,
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Map {
    /// South-west corner, in x and z.
    corner: (i32, i32),
    /// How many heights are known from west to east, and from south to north.
    points: (u32, u32),
    /// In millimetres, row by row from the south.
    heights: Vec<i32>,
    /// The middle of each site. A place belongs to the nearest one.
    sites: Vec<(i32, i32)>,
    deposits: Vec<OrePlace>,
    /// Where teams start, in turn.
    starts: Vec<(i32, i32)>,
}

impl Map {
    /// A small made-up map for tests and first play: gentle hills, a steep hill, flat
    /// places, two sites, and every basic resource of the first stage near the start.
    pub fn test_map(content: &Content) -> Self {
        made_up::test_map(content)
    }

    /// A map pack (docs/plan/INTERFACES.md section 7) as bytes, with text ids inside.
    pub fn to_pack(&self, content: &Content) -> Vec<u8> {
        let mut out = MAGIC.to_vec();
        out.extend_from_slice(&VERSION.to_le_bytes());
        self.corner.put(&mut out);
        self.points.put(&mut out);
        // Neighbours are nearly equally high, so the difference takes a byte or two.
        let mut last = 0;
        for h in &self.heights {
            let cm = h / STEP_MM;
            (cm - last).put(&mut out);
            last = cm;
        }
        self.sites.put(&mut out);
        self.starts.put(&mut out);
        (self.deposits.len() as u64).put(&mut out);
        for d in &self.deposits {
            let id = content.resource(d.resource).map(|r| r.id.clone()).unwrap_or_default();
            (id, d.pos.x, d.pos.z, d.purity_pct).put(&mut out);
        }
        out
    }

    /// Checks everything. Memory stays within a small multiple of the size of `bytes`.
    pub fn from_pack(content: &Content, bytes: &[u8]) -> Result<Self, Bad> {
        let mut r = Reader::new(bytes);
        if r.array()? != MAGIC || u16::from_le_bytes(r.array()?) != VERSION {
            return Err(Bad::Value);
        }
        let corner = <(i32, i32)>::get(&mut r)?;
        let points = <(u32, u32)>::get(&mut r)?;
        let far = |v: i32| !(-FARTHEST_MM..=FARTHEST_MM).contains(&v);
        let few = |n: u32| !(2..=MOST_POINTS).contains(&n);
        if far(corner.0) || far(corner.1) || few(points.0) || few(points.1) {
            return Err(Bad::Value);
        }
        // Each height takes at least one byte, so a forged size can't reserve memory.
        let n = points.0 as usize * points.1 as usize;
        if n > r.left() {
            return Err(Bad::Short);
        }
        let mut heights = Vec::with_capacity(n);
        let mut cm = 0i32;
        for _ in 0..n {
            cm = cm.checked_add(i32::get(&mut r)?).ok_or(Bad::Value)?;
            if cm.unsigned_abs() > (HIGHEST_MM / STEP_MM) as u32 {
                return Err(Bad::Value);
            }
            heights.push(cm * STEP_MM);
        }
        let sites = Vec::get(&mut r)?;
        let starts = Vec::get(&mut r)?;
        let mut map = Self { corner, points, heights, sites, deposits: vec![], starts };
        let count = r.length()?;
        if map.sites.is_empty() || map.sites.len() > MOST_SITES {
            return Err(Bad::Value);
        }
        if map.starts.is_empty() || map.starts.len() > MOST_STARTS || count > MOST_DEPOSITS {
            return Err(Bad::Value);
        }
        if map.sites.iter().chain(&map.starts).any(|&(x, z)| !map.inside(x, z)) {
            return Err(Bad::Value);
        }
        for _ in 0..count {
            let (id, x, z, purity_pct) = <(String, i32, i32, u16)>::get(&mut r)?;
            let resource = content.find_resource(&id).ok_or(Bad::Value)?;
            let known = content.resource(resource).is_some_and(|r| r.purity_pct.contains(&purity_pct));
            if !known || !map.inside(x, z) {
                return Err(Bad::Value);
            }
            let pos = map.on_ground(x, z);
            map.deposits.push(OrePlace { pos, resource, purity_pct });
        }
        r.end()?;
        Ok(map)
    }

    pub fn sites(&self) -> u16 {
        self.sites.len() as u16
    }

    /// The site a place belongs to.
    pub fn site_at(&self, x: i32, z: i32) -> SiteId {
        let far = |&(sx, sz): &(i32, i32)| Pos::new(sx, 0, sz).distance2(Pos::new(x, 0, z));
        let near = (0u16..).zip(&self.sites).min_by_key(|(_, s)| far(s));
        SiteId(near.map_or(0, |(i, _)| i))
    }

    pub fn deposit(&self, id: DepositId) -> Option<&OrePlace> {
        self.deposits.get(usize::from(id.0))
    }

    pub fn deposits(&self) -> impl Iterator<Item = (DepositId, &OrePlace)> {
        (0u16..).map(DepositId).zip(&self.deposits)
    }

    /// Where new players of a team appear, on the ground. Teams beyond the number of
    /// start places share them.
    pub fn start(&self, team: ff_api::TeamId) -> Pos {
        let (x, z) = self.starts[usize::from(team.0) % self.starts.len()];
        self.on_ground(x, z)
    }

    /// The smallest and the largest place inside, with the heights left at 0.
    pub fn bounds(&self) -> (Pos, Pos) {
        let end = |from: i32, points: u32| from + (points as i32 - 1) * CELL_MM;
        let high = Pos::new(end(self.corner.0, self.points.0), 0, end(self.corner.1, self.points.1));
        (Pos::new(self.corner.0, 0, self.corner.1), high)
    }

    fn on_ground(&self, x: i32, z: i32) -> Pos {
        Pos::new(x, self.height(x, z), z)
    }
}

impl Ground for Map {
    /// Between the known heights it runs straight. Outside, the edge goes on.
    fn height(&self, x: i32, z: i32) -> i32 {
        // Cell and way into it, so that the last known height is still in a cell.
        let cell = |v: i32, corner: i32, points: u32| {
            let way = (i64::from(v) - i64::from(corner)).clamp(0, i64::from(points - 1) * i64::from(CELL_MM));
            let i = (way / i64::from(CELL_MM)).min(i64::from(points) - 2);
            (i as usize, way - i * i64::from(CELL_MM))
        };
        let (i, along) = cell(x, self.corner.0, self.points.0);
        let (k, up) = cell(z, self.corner.1, self.points.1);
        let at = |i: usize, k: usize| i64::from(self.heights[k * self.points.0 as usize + i]);
        let c = i64::from(CELL_MM);
        let south = at(i, k) * (c - along) + at(i + 1, k) * along;
        let north = at(i, k + 1) * (c - along) + at(i + 1, k + 1) * along;
        (south * (c - up) + north * up).div_euclid(c * c) as i32
    }

    fn inside(&self, x: i32, z: i32) -> bool {
        let (low, high) = self.bounds();
        (low.x..=high.x).contains(&x) && (low.z..=high.z).contains(&z)
    }
}
