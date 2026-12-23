use crate::Rules;
use ff_api::EntityId;
use ff_base::{Bad, Reader, Wire, TICKS_PER_SECOND};
use ff_content::{Amounts, ItemId};
use std::collections::BTreeMap;

/// One piece a day at 100 percent, in the unit the debts are counted in.
const PIECE: u64 = 100 * 24 * 60 * 60 * TICKS_PER_SECOND;

#[derive(Clone, PartialEq, Eq, Debug, Default)]
struct Store {
    /// What the walls ate and nobody paid yet, in parts of a piece.
    owed: BTreeMap<ItemId, u64>,
    fed: bool,
    /// Ticks of hunger that are not made good again.
    hungry: u64,
}

/// The wall stores and the state of the walls around them.
#[derive(Clone, PartialEq, Eq, Debug, Default)]
pub struct Walls {
    stores: BTreeMap<EntityId, Store>,
}

impl Walls {
    pub fn new() -> Self {
        Self::default()
    }

    /// The walls of one store eat for `ticks`, at most an hour at a time. `per_day` is what
    /// the walls in its range cost by themselves and `pct` comes from `Rules::upkeep_pct`,
    /// with all key parts of the site: stores closer together than `Rules::site_mm` are one
    /// site. `pay` takes the goods out of the store, all of them or none.
    pub fn eat(
        &mut self,
        rules: &Rules,
        store: EntityId,
        per_day: &Amounts,
        pct: u64,
        ticks: u64,
        pay: impl FnOnce(&Amounts) -> bool,
    ) {
        // Walls around a new store grow strong while they are fed. If they started strong,
        // building the store anew would cure walls that were neglected.
        let new = || Store { hungry: rules.hunger, ..Store::default() };
        let s = self.stores.entry(store).or_insert_with(new);
        // What is no longer part of the walls is no longer owed.
        s.owed.retain(|item, _| per_day.iter().any(|(i, n)| i == item && *n > 0));
        for (item, amount) in per_day.iter().filter(|(_, n)| *n > 0) {
            // The first piece is due at once, so an empty store never feeds anything.
            let owed = s.owed.entry(*item).or_insert(PIECE);
            // Debts of a hungry wall don't grow, or refilling the store would never help.
            if *owed < PIECE {
                *owed = owed.saturating_add(u64::from(*amount).saturating_mul(pct).saturating_mul(ticks));
            }
        }
        let due: Amounts = s
            .owed
            .iter()
            .filter(|(_, o)| **o >= PIECE)
            .map(|(i, o)| (*i, (*o / PIECE).min(u32::MAX.into()) as u32))
            .collect();
        if s.owed.is_empty() {
            s.fed = false;
        } else if !due.is_empty() {
            s.fed = pay(&due);
            if s.fed {
                for (item, n) in &due {
                    s.owed.entry(*item).and_modify(|o| *o -= u64::from(*n) * PIECE);
                }
            }
        }
        s.hungry =
            if s.fed { s.hungry.saturating_sub(ticks) } else { s.hungry.saturating_add(ticks).min(rules.hunger) };
    }

    pub fn is_fed(&self, store: EntityId) -> bool {
        self.stores.get(&store).is_some_and(|s| s.fed)
    }

    /// What hunger left of a wall's `full` health. A wall without a store counts as worn out.
    pub fn health(&self, rules: &Rules, store: Option<EntityId>, full: u32) -> u32 {
        let hungry = store.and_then(|s| self.stores.get(&s)).map_or(rules.hunger, |s| s.hungry.min(rules.hunger));
        (u128::from(full) * u128::from(rules.hunger - hungry) / u128::from(rules.hunger)) as u32
    }

    /// Forgets the stores that are not there any more.
    pub fn keep(&mut self, there: &dyn Fn(EntityId) -> bool) {
        self.stores.retain(|id, _| there(*id));
    }

    /// The store was taken down.
    pub fn remove(&mut self, store: EntityId) {
        self.stores.remove(&store);
    }

    pub fn write(&self, out: &mut Vec<u8>) {
        (self.stores.len() as u32).put(out);
        for (id, s) in &self.stores {
            id.put(out);
            s.owed.iter().map(|(i, n)| (*i, *n)).collect::<Vec<_>>().put(out);
            s.fed.put(out);
            s.hungry.put(out);
        }
    }

    pub fn read(r: &mut Reader) -> Result<Self, Bad> {
        let mut stores = BTreeMap::new();
        for _ in 0..u32::get(r)? {
            let id = EntityId::get(r)?;
            if stores.last_key_value().is_some_and(|(last, _)| *last >= id) {
                return Err(Bad::Value);
            }
            // Two items of an old save can be one in newer content.
            let mut owed = BTreeMap::new();
            for (item, amount) in Vec::<(ItemId, u64)>::get(r)? {
                let sum: &mut u64 = owed.entry(item).or_default();
                *sum = sum.saturating_add(amount);
            }
            stores.insert(id, Store { owed, fed: Wire::get(r)?, hungry: Wire::get(r)? });
        }
        Ok(Self { stores })
    }
}
