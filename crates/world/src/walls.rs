//! Walls use up what is in the wall store near them. The sums are `ff_raids::Walls`; this
//! finds which walls a store feeds, takes the goods out of it and counts them as used.

use crate::World;
use ff_api::{BuildKind, EntityId, SiteChange, SiteId, TeamId};
use ff_base::{Pos, TICKS_PER_SECOND};
use ff_building::{Built, Kind, Shape};
use ff_content::{Amounts, ItemId, Machine, MachineId, Structure, StructureId};
use ff_progress::Bonus;
use std::collections::BTreeMap;

/// How often the walls eat. They owe by the tick, so this changes nothing but the pace at
/// which goods leave the stores.
const MEAL: u64 = 10 * TICKS_PER_SECOND;

#[derive(Clone, Copy)]
struct Store {
    id: EntityId,
    site: SiteId,
    team: TeamId,
    pos: Pos,
    range_mm: u64,
}

fn level(from: Pos, to: Pos) -> u64 {
    Pos::new(from.x, 0, from.z).distance(Pos::new(to.x, 0, to.z))
}

/// Each wall is fed by one store only: the nearest of its team that reaches it.
fn feeder(stores: &[Store], team: TeamId, pos: Pos) -> Option<Store> {
    let reaches = |s: &&Store| s.team == team && level(s.pos, pos) <= s.range_mm;
    stores.iter().filter(reaches).min_by_key(|s| (level(s.pos, pos), s.id)).copied()
}

/// Stores of a team that stand closer than `near_mm` are one site, also over a chain.
/// Gives each store the number of its site.
fn sites(stores: &[Store], near_mm: u64) -> Vec<usize> {
    let mut site: Vec<usize> = (0..stores.len()).collect();
    for a in 0..stores.len() {
        for b in 0..a {
            let (x, y) = (stores[a], stores[b]);
            if x.team == y.team && site[a] != site[b] && level(x.pos, y.pos) < near_mm {
                let (old, new) = (site[a], site[b]);
                site.iter_mut().filter(|s| **s == old).for_each(|s| *s = new);
            }
        }
    }
    site
}

impl World {
    fn store(&self, id: EntityId, built: &Built) -> Option<Store> {
        let Shape::Block { kind: BuildKind::Machine { id: kind }, pos, .. } = built.shape else { return None };
        let range_mm = self.content.machine(kind)?.upkeep_range_mm.into();
        (range_mm > 0).then_some(Store { id, site: built.site, team: built.team, pos, range_mm })
    }

    fn wall_stores(&self) -> Vec<Store> {
        self.machines_with(|m| m.upkeep_range_mm > 0).filter_map(|(id, built)| self.store(id, built)).collect()
    }

    /// All machines of the kinds for which this holds, in order.
    fn machines_with(&self, which: fn(&Machine) -> bool) -> impl Iterator<Item = (EntityId, &Built)> {
        let kinds = self.content.machines.iter().zip(0..).filter(move |(m, _)| which(m));
        self.standing(kinds.map(|(_, n)| Kind::Machine(MachineId(n))))
    }

    fn structures_with(&self, which: fn(&Structure) -> bool) -> impl Iterator<Item = (EntityId, &Built)> {
        let kinds = self.content.structures.iter().zip(0..).filter(move |(s, _)| which(s));
        self.standing(kinds.map(|(_, n)| Kind::Structure(StructureId(n))))
    }

    /// All things of these kinds, in order.
    pub(crate) fn standing(&self, kinds: impl Iterator<Item = Kind>) -> impl Iterator<Item = (EntityId, &Built)> {
        self.building.of_kinds(kinds).into_iter().filter_map(|id| Some((id, self.building.get(id)?)))
    }

    /// What a day of this structure costs by itself. Empty for what needs no upkeep.
    fn upkeep<'a>(&'a self, built: &'a Built) -> Option<(&'a Amounts, Pos)> {
        let Shape::Block { kind: BuildKind::Structure { id }, pos, .. } = built.shape else { return None };
        let upkeep = &self.content.structure(id)?.upkeep;
        (!upkeep.is_empty()).then_some((upkeep, pos))
    }

    /// The health that hunger left to a wall, and whether it is fed now.
    pub(crate) fn wall_now(&self, wall: EntityId, full: u32) -> (u32, bool) {
        let Some(built) = self.building.get(wall) else { return (full, false) };
        // What costs nothing is never hungry.
        let Some((_, pos)) = self.upkeep(built) else { return (full, true) };
        let store = feeder(&self.wall_stores(), built.team, pos).map(|s| s.id);
        let walls = &self.hours.walls;
        (walls.health(&self.hours.rules, store, full), store.is_some_and(|s| walls.is_fed(s)))
    }

    /// Once every second; the walls eat every `MEAL`.
    pub(crate) fn feed_walls(&mut self) {
        if !self.tick().is_multiple_of(MEAL) {
            return;
        }
        let stores = self.wall_stores();
        let mut per_day: BTreeMap<EntityId, BTreeMap<ItemId, u64>> = BTreeMap::new();
        // Without a store nobody has to look at thousands of walls.
        let walls = (!stores.is_empty()).then(|| self.structures_with(|s| !s.upkeep.is_empty()));
        for (_, built) in walls.into_iter().flatten() {
            let Some((upkeep, pos)) = self.upkeep(built) else { continue };
            let Some(store) = feeder(&stores, built.team, pos) else { continue };
            // In hundredths, so that what a clock saves on small amounts counts too.
            let pays = 100 - u64::from(self.clock_help(built.team, Bonus::LongWatch, pos).min(100));
            let sum = per_day.entry(store.id).or_default();
            for (item, n) in upkeep {
                let had = sum.entry(*item).or_default();
                *had = had.saturating_add(u64::from(*n) * pays);
            }
        }
        let points = self.key_part_points(&stores);
        for (store, points) in stores.iter().zip(points) {
            let whole = |n: u64| u32::try_from(n.div_ceil(100)).unwrap_or(u32::MAX);
            let costs: Amounts =
                per_day.remove(&store.id).unwrap_or_default().into_iter().map(|(item, n)| (item, whole(n))).collect();
            let members = self.players.all().filter(|(_, p)| p.team == store.team).count().clamp(1, 255) as u8;
            let pct = self.hours.rules.upkeep_pct(points, members);
            self.feed(*store, &costs, pct);
        }
        let building = &self.building;
        self.hours.walls.keep(&|id| building.get(id).is_some());
    }

    /// For each store: the points of the key parts within reach of a store of its site.
    fn key_part_points(&self, stores: &[Store]) -> Vec<u64> {
        if stores.is_empty() {
            return vec![];
        }
        let site = sites(stores, self.hours.rules.site_mm);
        let mut points = vec![0; stores.len()];
        for (id, built) in self.machines_with(|m| m.tiers.iter().any(|t| t.key_part.is_some())) {
            let Shape::Block { pos, .. } = built.shape else { continue };
            if self.factory.key_part(&self.content, id).is_none() {
                continue;
            }
            let Some(store) = feeder(stores, built.team, pos) else { continue };
            let Some(view) = self.factory.view(&self.content, id) else { continue };
            if view.key_part.is_none() || view.part_missing {
                continue;
            }
            if let Some(n) = stores.iter().position(|s| s.id == store.id) {
                points[site[n]] += self.hours.rules.points(view.shown_tier());
            }
        }
        site.iter().map(|s| points[*s]).collect()
    }

    fn feed(&mut self, store: Store, costs: &Amounts, pct: u64) {
        let held = self.factory.view(&self.content, store.id).map_or(vec![], |v| v.inside);
        let holds = |item| held.iter().filter(|s| s.item == item).map(|s| u64::from(s.amount)).sum::<u64>();
        let take = |item, amount| SiteChange::Take { entity: store.id, item, amount };
        let mut paid = Amounts::new();
        let hours = &mut self.hours;
        hours.walls.eat(&hours.rules, store.id, costs, pct, MEAL, |due| {
            let all = due.iter().all(|(item, n)| holds(*item) >= u64::from(*n));
            if all {
                paid = due.clone();
            }
            all
        });
        for (item, amount) in paid {
            self.change(store.site, take(item, amount));
            self.count(|b| &mut b.used, &[(item, amount)]);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn at(team: u16, x: i32, id: u64) -> Store {
        let (site, team, id) = (SiteId(0), TeamId(team), EntityId(id as _));
        Store { id, site, team, pos: Pos::new(x, 0, 0), range_mm: 60_000 }
    }

    #[test]
    fn a_wall_is_fed_by_the_nearest_store_of_its_team() {
        let stores = [at(0, 0, 1), at(0, 100_000, 2), at(1, 40_000, 3)];
        let who = |team, x| feeder(&stores, TeamId(team), Pos::new(x, 5000, 0)).map(|s| s.id.0);
        assert_eq!(who(0, 40_000), Some(1));
        assert_eq!(who(0, 60_000), Some(2));
        assert_eq!(who(1, 60_000), Some(3));
        assert_eq!(who(0, 200_000), None);
    }

    #[test]
    fn close_stores_are_one_site() {
        let stores = [at(0, 0, 1), at(0, 600_000, 2), at(0, 400_000, 3), at(0, 200_000, 4), at(1, 100, 5)];
        let site = sites(&stores, 250_000);
        assert!(site[..4].iter().all(|s| *s == site[0]), "a chain: {site:?}");
        assert_ne!(site[4], site[0]);
        assert_eq!(sites(&stores[..2], 250_000), [0, 1]);
    }
}
