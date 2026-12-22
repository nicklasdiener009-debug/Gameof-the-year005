//! How a world is written and read, and where every item went.

use crate::{LoadError, World};
use ff_animals::{Animals, Carts, Rules};
use ff_api::{BuildKind, Refusal, SiteChange, SiteId};
use ff_base::{wire_struct, Bad, Reader, Renumber, Section, Wire};
use ff_building::{Building, Shape};
use ff_content::{Content, ItemId};
use ff_players::Players;
use ff_progress::Progress;
use ff_terrain::Map;
use std::collections::BTreeMap;
use std::sync::Arc;

// Section numbers are in every save. One is never used again for something else.
/// Seed, epoch, step, next id, balance.
const CORE: u32 = 1;
/// The text ids behind all numbers of the content.
const NAMES: u32 = 2;
const PLAYERS: u32 = 3;
const PROGRESS: u32 = 4;
const BUILDING: u32 = 5;
/// One for each site, told apart by `instance`.
const SITE: u32 = 6;
const ANIMALS: u32 = 7;
/// Horse carts and their routes.
const CARTS: u32 = 8;
const VERSION: u16 = 1;

/// Longer than any world lives (74,000 years), and small enough to count on from it.
const LAST_STEP: u64 = 1 << 47;

wire_struct! {
    /// What became of one item outside the factories, since the world began.
    #[derive(Copy, Default)]
    pub struct Balance {
        /// From the ground, by hand.
        pub gathered: u64,
        pub crafted: u64,
        /// By crafting by hand.
        pub used: u64,
        /// On buildings.
        pub spent: u64,
        pub refunded: u64,
        /// For unlocks and stages.
        pub delivered: u64,
        pub sold: u64,
        pub bought: u64,
    }
}

/// Reads one section completely and checks that nothing follows.
fn read<T>(
    what: &str,
    bytes: &[u8],
    names: Option<&Renumber>,
    get: impl FnOnce(&mut Reader) -> Result<T, Bad>,
) -> Result<T, LoadError> {
    let mut r = names.map_or(Reader::new(bytes), |n| Reader::renumbered(bytes, n));
    let value = get(&mut r).and_then(|v| r.end().map(|()| v));
    value.map_err(|e| format!("{what}: {e}"))
}

impl World {
    /// The whole state. Events and changes that nobody has taken yet are not in it.
    pub fn sections(&self) -> Vec<Section> {
        let mut all = Vec::new();
        let mut add = |id, instance, write: &dyn Fn(&mut Vec<u8>)| {
            let mut bytes = Vec::new();
            write(&mut bytes);
            all.push(Section { id, instance, version: VERSION, bytes });
        };
        add(CORE, 0, &|out| {
            (self.seed, self.epoch, self.step, self.next_entity).put(out);
            self.balance.put(out);
        });
        add(NAMES, 0, &|out| self.content.names().put(out));
        add(PLAYERS, 0, &|out| self.players.write(out));
        add(PROGRESS, 0, &|out| self.progress.write(out));
        add(BUILDING, 0, &|out| self.building.write(out));
        add(ANIMALS, 0, &|out| self.animals.write(out));
        add(CARTS, 0, &|out| self.carts.write(out));
        for site in 0..self.map.sites() {
            add(SITE, site.into(), &|out| self.factory.write_site(SiteId(site), out));
        }
        all
    }

    /// Reads what `sections` gave, also when the content has changed in between. Bytes may
    /// come from a damaged file: they are checked and never cause a panic.
    pub fn from_sections(content: Arc<Content>, map: Arc<Map>, sections: &[Section]) -> Result<Self, LoadError> {
        let mut parts = BTreeMap::new();
        for s in sections {
            if s.version != VERSION {
                return Err(format!("section {}/{} has the unknown version {}", s.id, s.instance, s.version));
            }
            if parts.insert((s.id, s.instance), s.bytes.as_slice()).is_some() {
                return Err(format!("section {}/{} is there twice", s.id, s.instance));
            }
        }
        let mut part =
            |id: u32, instance: u32| parts.remove(&(id, instance)).ok_or(format!("section {id}/{instance} is missing"));

        let old: BTreeMap<u8, Vec<String>> = read("names", part(NAMES, 0)?, None, Wire::get)?;
        let table = (old != content.names()).then(|| content.renumber(&old));
        let names = table.as_ref();
        let ((seed, epoch, step, next_entity), balance) =
            read::<((u64, u32, u64, u32), BTreeMap<ItemId, Balance>)>("core", part(CORE, 0)?, names, Wire::get)?;
        let mut world = Self { epoch, step, next_entity, balance, ..Self::new(content, map, seed)? };
        if step > LAST_STEP || world.balance.keys().any(|i| world.content.item(*i).is_none()) {
            return Err("core: a number is out of range".into());
        }
        let c = Arc::clone(&world.content);
        world.players = read("players", part(PLAYERS, 0)?, names, |r| Players::read(&c, r))?;
        // The reader already gives today's numbers, so progress needs no table of its own.
        let now = world.tick();
        world.progress = read("progress", part(PROGRESS, 0)?, names, |r| Progress::read(&c, now, r))?;
        world.building = read("building", part(BUILDING, 0)?, names, |r| Building::read(&c, r))?;
        let rules = Rules::new(&c)?;
        world.animals = read("animals", part(ANIMALS, 0)?, names, |r| Animals::read(rules, &c, next_entity, r))?;
        world.carts = read("carts", part(CARTS, 0)?, names, |r| Carts::read(&c, next_entity, now, r))?;
        for site in 0..world.map.sites() {
            let bytes = part(SITE, site.into())?;
            read("site", bytes, names, |r| world.factory.read_site(&c, SiteId(site), r))?;
        }
        if let Some((id, instance)) = parts.keys().next() {
            return Err(format!("section {id}/{instance} is unknown"));
        }
        world.fits_together()?;
        Ok(world)
    }

    /// The parts are good each by itself. Here is what they expect of each other.
    fn fits_together(&self) -> Result<(), LoadError> {
        if self.players.all().any(|(_, p)| self.progress.team(p.team).is_none()) {
            return Err("players: a player's team has no progress".into());
        }
        for (entity, mount) in self.animals.all() {
            let rider = mount.rider.map(|p| self.players.get(p));
            // Their place may be another one in a forged save, but only until the next step.
            let good = rider.is_none_or(|p| p.is_some_and(|p| p.team == mount.team));
            if !good || self.building.get(entity).is_some() || self.progress.team(mount.team).is_none() {
                return Err(format!("horse or cart {}: it doesn't fit to the rest", entity.0));
            }
        }
        let free = |id| self.building.get(id).is_none() && self.animals.get(id).is_none();
        for (id, route) in self.carts.routes() {
            let yards = route.stops.iter().all(|s| self.is_yard(s.yard, route.team));
            if !yards || !free(id) || self.progress.team(route.team).is_none() {
                return Err(format!("route {}: it doesn't fit to the rest", id.0));
            }
        }
        if let Some((id, _)) = self.carts.all().find(|(id, _)| !free(*id) || self.carts.route(*id).is_some()) {
            return Err(format!("cart {}: its number is taken", id.0));
        }
        for (entity, built) in self.building.all() {
            if entity.0 >= self.next_entity {
                return Err(format!("building {}: its number has not been given out yet", entity.0));
            }
            let expected = match built.shape {
                Shape::Block { kind: BuildKind::Structure { .. }, .. } => Err(Refusal::NoSuchThing {}),
                _ if self.building.removal(entity).len() > 1 => Err(Refusal::PortTaken {}),
                _ => Ok(()),
            };
            if self.factory.check(&self.content, built.site, &SiteChange::Remove { entity }) != expected {
                return Err(format!("building {}: the factory doesn't agree", entity.0));
            }
        }
        Ok(())
    }

    /// Proof that no item appears or vanishes: every item of which there is more or less
    /// in bags, hands and factories than came in and went out. Empty when all is well.
    /// After loading a save made with other content it can differ, because runs that were
    /// going on then count with today's recipes.
    pub fn imbalance(&self) -> Vec<(ItemId, i128)> {
        let mut sum = BTreeMap::<ItemId, i128>::new();
        let mut add = |item, there: u64, came: &[u64], went: &[u64]| {
            let all = |list: &[u64]| list.iter().map(|n| i128::from(*n)).sum::<i128>();
            *sum.entry(item).or_default() += i128::from(there) + all(went) - all(came);
        };
        let bags = self.players.all().flat_map(|(_, p)| p.bag.slots().iter().flatten().copied());
        for s in bags.chain(self.players.items_in_work(&self.content)) {
            add(s.item, s.amount.into(), &[], &[]);
        }
        self.animals.inside().into_iter().for_each(|(item, n)| add(item, n, &[], &[]));
        self.carts.inside().into_iter().for_each(|(item, n)| add(item, n, &[], &[]));
        self.factory.inside().into_iter().for_each(|(item, n)| add(item, n, &[], &[]));
        for (item, f) in self.factory.flows() {
            add(*item, 0, &[f.extracted, f.made], &[f.used, f.burnt]);
        }
        for (item, b) in &self.balance {
            let came = [b.gathered, b.crafted, b.refunded, b.bought];
            add(*item, 0, &came, &[b.used, b.spent, b.delivered, b.sold]);
        }
        sum.into_iter().filter(|(_, n)| *n != 0).collect()
    }

    /// What became of each item outside the factories.
    pub fn balance(&self) -> &BTreeMap<ItemId, Balance> {
        &self.balance
    }
}
