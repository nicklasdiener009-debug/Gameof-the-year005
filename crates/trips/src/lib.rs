//! The home side of a trip to another world, see "Trips" in docs/plan/INTERFACES.md.
//!
//! What a player takes along leaves the bag and waits here. Only when that is on disk does
//! the server ask the ledger to open the trip. When the ledger says that the trip has ended,
//! what comes home is added once, in a parcel, and the trip is forgotten in the same step.
//! A second message about it finds nothing any more. The host side is `ff-expeditions` for
//! a round, and the raid hour for another world.

use ff_api::{PlayerId, Refusal, TripId};
use ff_base::{wire_enum, wire_struct, Bad, Reader, Wire};
use ff_content::ItemId;
use std::collections::BTreeMap;

/// More than a world can count to. A forged save doesn't begin near the end of a number.
const MANY: u32 = 1 << 31;

/// Goods without slots. Never zero of one item.
pub type Goods = BTreeMap<ItemId, u64>;

wire_enum! {
    #[derive(Copy)]
    pub enum Stage {
        /// The ledger has not confirmed it yet. Until then the player waits at home.
        1 Departing {},
        /// The host may let the player in.
        2 Open {},
    }
}

wire_struct! {
    pub struct Away { pub trip: TripId, pub host: u64, pub goods: Goods, pub stage: Stage }
}

/// Everybody of this world who is on a trip, and what waits for them.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Trips {
    home: u64,
    epoch: u32,
    /// The last one given out in this epoch.
    counter: u32,
    /// At most one trip each: a body is in one world only.
    away: BTreeMap<PlayerId, Away>,
    parcels: BTreeMap<PlayerId, Goods>,
}

impl Trips {
    /// For checking a world save against the players and content it holds.
    pub fn identity(&self) -> (u64, u32) {
        (self.home, self.epoch)
    }

    pub fn travellers(&self) -> impl Iterator<Item = (PlayerId, &Away)> {
        self.away.iter().map(|(id, away)| (*id, away))
    }

    pub fn parcels(&self) -> impl Iterator<Item = (PlayerId, &Goods)> {
        self.parcels.iter().map(|(id, goods)| (*id, goods))
    }

    pub fn new(home: u64) -> Self {
        Self { home, epoch: 0, counter: 0, away: BTreeMap::new(), parcels: BTreeMap::new() }
    }

    /// The server has started, with an epoch that is higher than all before. It comes first:
    /// without it nobody can leave.
    pub fn start(&mut self, epoch: u32) {
        if epoch > self.epoch {
            (self.epoch, self.counter) = (epoch, 0);
        }
    }

    /// Sends a player off. `goods` have left the bag in the same step.
    pub fn depart(&mut self, player: PlayerId, host: u64, goods: Goods) -> Result<TripId, Refusal> {
        if self.away.contains_key(&player) {
            return Err(Refusal::Busy {});
        }
        if self.epoch == 0 || host == self.home || goods.values().any(|n| *n == 0) || self.counter >= MANY {
            return Err(Refusal::NotPossibleHere {});
        }
        self.counter += 1;
        let trip = TripId { home: self.home, epoch: self.epoch, counter: self.counter };
        self.away.insert(player, Away { trip, host, goods, stage: Stage::Departing {} });
        Ok(trip)
    }

    /// The trips that the ledger has to open. It may hear them more than once, but only when
    /// the step in which they began is on disk.
    pub fn to_open(&self) -> impl Iterator<Item = (PlayerId, &Away)> {
        self.away.iter().filter(|(_, a)| a.stage == Stage::Departing {}).map(|(p, a)| (*p, a))
    }

    /// Where a player is, if not at home.
    pub fn away(&self, player: PlayerId) -> Option<&Away> {
        self.away.get(&player)
    }

    fn who(&self, trip: TripId) -> Option<PlayerId> {
        self.away.iter().find(|(_, a)| a.trip == trip).map(|(p, _)| *p)
    }

    /// The ledger has opened it. False when nothing changed.
    pub fn opened(&mut self, trip: TripId) -> bool {
        let Some(player) = self.who(trip) else { return false };
        let away = self.away.get_mut(&player).expect("just found");
        let new = away.stage == Stage::Departing {};
        away.stage = Stage::Open {};
        new
    }

    /// The ledger will never open it, because the host is lost or the request can't be. Not
    /// for a ledger that doesn't answer: then the trip may be open without us knowing.
    pub fn never_opened(&mut self, trip: TripId) -> Option<PlayerId> {
        let player = self.who(trip)?;
        let away = &self.away[&player];
        if away.stage != (Stage::Departing {}) {
            return None;
        }
        let goods = away.goods.clone();
        self.ended(trip, goods)
    }

    /// The ledger says it has ended, and what comes home. Returns who is back. `None` when
    /// this was heard before: then nothing is added again.
    pub fn ended(&mut self, trip: TripId, home: Goods) -> Option<PlayerId> {
        let player = self.who(trip)?;
        self.away.remove(&player);
        self.put(player, home);
        Some(player)
    }

    fn put(&mut self, player: PlayerId, goods: Goods) {
        let parcel = self.parcels.entry(player).or_default();
        for (item, n) in goods.into_iter().filter(|(_, n)| *n > 0) {
            let there = parcel.entry(item).or_default();
            *there = there.saturating_add(n);
        }
        if parcel.is_empty() {
            self.parcels.remove(&player);
        }
    }

    /// What waits for a player until there is room for it.
    pub fn parcel(&self, player: PlayerId) -> Option<&Goods> {
        self.parcels.get(&player)
    }

    /// Empties a parcel as far as there is room. `take` says how many of an item it took.
    pub fn collect(&mut self, player: PlayerId, mut take: impl FnMut(ItemId, u64) -> u64) {
        let Some(parcel) = self.parcels.get_mut(&player) else { return };
        parcel.retain(|item, n| {
            *n = n.saturating_sub(take(*item, *n));
            *n > 0
        });
        if parcel.is_empty() {
            self.parcels.remove(&player);
        }
    }

    /// Everything that belongs to players of this world and isn't in it, for the count that
    /// proves that nothing is copied or lost.
    pub fn count(&self, item: ItemId) -> u64 {
        let away = self.away.values().map(|a| &a.goods);
        away.chain(self.parcels.values()).filter_map(|g| g.get(&item)).fold(0, |sum, n| sum.saturating_add(*n))
    }

    pub fn write(&self, out: &mut Vec<u8>) {
        self.home.put(out);
        self.epoch.put(out);
        self.counter.put(out);
        self.away.put(out);
        self.parcels.put(out);
    }

    /// A save may be forged or damaged, so it is refused when it can't have come from here.
    pub fn read(r: &mut Reader<'_>) -> Result<Self, Bad> {
        let own = Self {
            home: Wire::get(r)?,
            epoch: Wire::get(r)?,
            counter: Wire::get(r)?,
            away: Wire::get(r)?,
            parcels: Wire::get(r)?,
        };
        let sound = |g: &Goods| g.values().all(|n| *n > 0);
        let mut trips: Vec<TripId> = own.away.values().map(|a| a.trip).collect();
        trips.sort_unstable();
        let once = trips.windows(2).all(|two| two[0] != two[1]);
        let known = |t: &TripId| {
            let given_out = t.epoch < own.epoch || t.counter <= own.counter;
            t.home == own.home && (1..=own.epoch).contains(&t.epoch) && (1..=MANY).contains(&t.counter) && given_out
        };
        let fine = once
            && own.counter.max(own.epoch) <= MANY
            && trips.iter().all(known)
            && own.away.values().all(|a| a.host != own.home && sound(&a.goods))
            && own.parcels.values().all(|g| !g.is_empty() && sound(g));
        if fine {
            Ok(own)
        } else {
            Err(Bad::Value)
        }
    }
}

#[cfg(test)]
mod tests;
