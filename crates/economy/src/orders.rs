//! Trade contracts: at each bell the wharf posts one order to each team.
//! The caller supplies bell ticks, quotes and what the team can make, feeds
//! committed machine output, moves the goods and pays what `deliver` returns.

use ff_base::{wire_struct, Bad, Reader, Wire};
use ff_content::{Content, ItemId, MachineId};
use std::collections::{BTreeMap, BTreeSet};

wire_struct! {
    /// Numbers from the content.
    #[derive(Copy, Default)]
    pub struct Terms {
        /// Bells a completed good is not ordered again.
        pub cooldown: u32,
        pub max_rank: u32,
        pub wins_per_rank: u32,
        /// Share of an hour's normal output, in percent.
        pub base_load: u32,
        pub load_step: u32,
        /// Added to the price index of an order.
        pub bonus: u32,
        pub rank_bonus: u32,
        /// Every this many completions the reward is a drawing.
        pub plans_every: u32,
    }
}

/// A listed good this team is able to make now.
#[derive(Clone, Copy, Debug)]
pub struct Candidate {
    pub item: ItemId,
    pub family: MachineId,
    pub index: u32,
    pub last_load: u32,
    /// Normal output of one team in this bell.
    pub quota: u64,
    /// Coins for one piece at par.
    pub value: u32,
}

wire_struct! {
    pub struct Order {
        pub bell: u64,
        pub item: ItemId,
        pub quota: u64,
        pub value: u32,
        /// Price index plus bonus, fixed when posted.
        pub rate: u32,
        /// Ranks above the first, fixed when posted.
        pub rank: u32,
        pub need: u64,
        /// Due by the half bell.
        pub first: u64,
        pub accepted: bool,
        pub delivered: u64,
        /// Fresh machine output that may still be delivered in this half.
        pub ready: u64,
    }
}

wire_struct! {
    #[derive(Default)]
    pub struct Seat {
        pub order: Option<Order>,
        /// Completed orders, ever.
        pub wins: u32,
        /// Families a machine of this team has ever finished.
        pub families: BTreeSet<MachineId>,
        /// Good to the bell at which it was last completed.
        pub done: BTreeMap<ItemId, u64>,
        /// Half bells this seat has seen, plus one; 0 before the first.
        pub seen: u64,
    }
}

impl Terms {
    /// From the balance numbers `order_*`. None if one is missing.
    pub fn load(content: &Content) -> Option<Self> {
        let get = |key: &str| content.balance.get(key).and_then(|&v| u32::try_from(v).ok());
        Some(Self {
            cooldown: get("order_cooldown_bells")?,
            max_rank: get("order_max_rank")?,
            wins_per_rank: get("order_wins_per_rank")?,
            base_load: get("order_base_load_pct")?,
            load_step: get("order_load_step_pct")?,
            bonus: get("order_bonus_pct")?,
            rank_bonus: get("order_rank_bonus_pct")?,
            plans_every: get("order_plans_every")?,
        })
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Refused {
    NoOrder,
    TooLate,
    AlreadyAccepted,
    NotAccepted,
    /// More than the order still takes in this half.
    TooMany,
    /// More than the machines have made for it.
    NotFresh,
}

/// What happened to a seat's order as time passed.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Passed {
    Posted(ItemId),
    Missed(ItemId),
}

/// Paid once, with the last delivery.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Settled {
    pub item: ItemId,
    /// Coins in hundredths, before the hourly allowance.
    pub gross: u128,
    /// Completions including this one.
    pub wins: u32,
}

fn load_at(quota: u64, pct: u32, load: u32) -> u64 {
    let n = (u128::from(quota) * u128::from(pct) * u128::from(load)).div_ceil(10_000);
    u64::try_from(n).unwrap_or(u64::MAX).max(2)
}

impl Order {
    fn load(&self, terms: &Terms) -> u32 {
        terms.base_load.saturating_add(self.rank.saturating_mul(terms.load_step))
    }

    /// A larger team delivery share raises the order at once; a smaller one
    /// waits for the next. A closed first half stays as it was.
    pub fn grow(&mut self, terms: &Terms, pct: u32, second_half: bool) {
        // A filled order is paid; its terms stay as they are.
        if self.complete() {
            return;
        }
        let need = load_at(self.quota, pct, self.load(terms));
        if need > self.need {
            self.need = need;
            if !second_half {
                self.first = need.div_ceil(2);
            }
        }
    }

    /// What the order still takes in this half.
    pub fn open(&self, second_half: bool) -> u64 {
        let end = if second_half { self.need } else { self.first };
        end.saturating_sub(self.delivered)
    }

    pub fn complete(&self) -> bool {
        self.delivered >= self.need
    }

    /// Coins in hundredths the whole order pays, before the allowance.
    pub fn gross(&self) -> u128 {
        u128::from(self.need) * u128::from(self.value) * u128::from(self.rate)
    }
}

impl Seat {
    /// Chooses the order of bell `bell`. `stage` counts from 1, `pct` is the
    /// team's delivery share. Returns whether there is one.
    pub fn post(&mut self, terms: &Terms, bell: u64, stage: u32, pct: u32, candidates: &[Candidate]) -> bool {
        let cooled =
            |c: &&Candidate| self.done.get(&c.item).is_none_or(|&at| bell > at.saturating_add(terms.cooldown.into()));
        // Highest price, then a market that was short, the shorter the better.
        let rank = |c: &&Candidate| {
            let short = c.last_load < 100;
            (c.index, short, u32::MAX - c.last_load, u16::MAX - c.item.0)
        };
        let open = || candidates.iter().filter(cooled).filter(|c| c.quota > 0 && c.value > 0);
        let unseen = open().filter(|c| !self.families.contains(&c.family)).max_by_key(rank);
        let Some(c) = unseen.or_else(|| open().max_by_key(rank)) else {
            self.order = None;
            return false;
        };
        let level = stage.saturating_sub(1).saturating_add(self.wins / terms.wins_per_rank.max(1));
        let level = level.min(terms.max_rank);
        let need = load_at(c.quota, pct, terms.base_load.saturating_add(level.saturating_mul(terms.load_step)));
        self.order = Some(Order {
            bell,
            item: c.item,
            quota: c.quota,
            value: c.value,
            rate: c.index.saturating_add(terms.bonus).saturating_add(terms.rank_bonus.saturating_mul(level)),
            rank: level,
            need,
            first: need.div_ceil(2),
            accepted: false,
            delivered: 0,
            ready: 0,
        });
        true
    }

    /// Brings the seat to half bell `half` (two to a bell, from 0). `post` is
    /// asked for the order of each bell the seat newly reaches.
    pub fn advance(&mut self, half: u64, mut post: impl FnMut(&mut Self, u64) -> bool) -> Vec<Passed> {
        let mut passed = vec![];
        if self.seen > half {
            return passed;
        }
        let bell = half / 2;
        // A bell is new for a seat that never saw one, or saw an earlier one.
        let new_bell = self.seen == 0 || (self.seen - 1) / 2 < bell;
        self.seen = half + 1;
        if new_bell {
            passed.extend(self.close().map(Passed::Missed));
            if post(self, bell) {
                passed.extend(self.order.as_ref().map(|o| Passed::Posted(o.item)));
            }
        } else {
            passed.extend(self.midpoint().map(Passed::Missed));
        }
        passed
    }

    /// `early` is whether less than a quarter of the bell has passed.
    pub fn accept(&mut self, early: bool) -> Result<(), Refused> {
        let order = self.order.as_mut().ok_or(Refused::NoOrder)?;
        if order.accepted {
            return Err(Refused::AlreadyAccepted);
        }
        if !early {
            return Err(Refused::TooLate);
        }
        order.accepted = true;
        Ok(())
    }

    /// A machine of this team finished `n` of an item of this family. Returns
    /// true when the output counts for the open order.
    pub fn made(&mut self, terms: &Terms, item: ItemId, family: Option<MachineId>, n: u64) -> bool {
        self.families.extend(family);
        let Some(order) = self.order.as_mut() else { return false };
        if order.item != item || !order.accepted || order.complete() {
            return false;
        }
        // No more than a team of four would have to bring.
        let most = load_at(order.quota, 100, order.load(terms)).max(order.need);
        order.ready = order.ready.saturating_add(n).min(most);
        true
    }

    /// Takes `n` goods for the order. The caller has checked that the team has
    /// them, and removes them only when this succeeds.
    pub fn deliver(&mut self, bell: u64, n: u64, second_half: bool) -> Result<Option<Settled>, Refused> {
        let order = self.order.as_mut().ok_or(Refused::NoOrder)?;
        if !order.accepted {
            return Err(Refused::NotAccepted);
        }
        if n == 0 || n > order.open(second_half) {
            return Err(Refused::TooMany);
        }
        if n > order.ready {
            return Err(Refused::NotFresh);
        }
        order.ready -= n;
        order.delivered += n;
        if !order.complete() {
            return Ok(None);
        }
        let (item, gross) = (order.item, order.gross());
        self.wins = self.wins.saturating_add(1);
        self.done.insert(item, bell);
        Ok(Some(Settled { item, gross, wins: self.wins }))
    }

    /// The half bell: a missed first half ends the order, and output made
    /// before now no longer counts. Returns the good of a failed order.
    pub fn midpoint(&mut self) -> Option<ItemId> {
        let order = self.order.as_mut()?;
        order.ready = 0;
        if !order.accepted || order.delivered >= order.first {
            return None;
        }
        self.order.take().map(|o| o.item)
    }

    /// The end of the bell. Returns the good of an accepted, unfinished order.
    pub fn close(&mut self) -> Option<ItemId> {
        self.order.take().filter(|o| o.accepted && !o.complete()).map(|o| o.item)
    }

    pub fn write(&self, out: &mut Vec<u8>) {
        self.put(out);
    }

    pub fn read(r: &mut Reader) -> Result<Self, Bad> {
        let seat = Self::get(r)?;
        let bad = seat.order.as_ref().is_some_and(|o| o.delivered > o.need || o.first > o.need || o.need < 2);
        if bad {
            return Err(Bad::Value);
        }
        Ok(seat)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const TERMS: Terms = Terms {
        cooldown: 2,
        max_rank: 2,
        wins_per_rank: 3,
        base_load: 50,
        load_step: 25,
        bonus: 30,
        rank_bonus: 10,
        plans_every: 3,
    };

    fn good(item: u16, family: u16, index: u32) -> Candidate {
        Candidate { item: ItemId(item), family: MachineId(family), index, last_load: 100, quota: 200, value: 39 }
    }

    #[test]
    fn a_new_line_comes_first_and_a_done_good_waits() {
        let mut seat = Seat::default();
        let list = [good(1, 1, 90), good(2, 2, 140)];
        seat.made(&TERMS, ItemId(2), Some(MachineId(2)), 1);
        assert!(seat.post(&TERMS, 0, 1, 100, &list));
        assert_eq!(seat.order.as_ref().unwrap().item, ItemId(1));
        seat.made(&TERMS, ItemId(1), Some(MachineId(1)), 1);
        assert!(seat.post(&TERMS, 1, 1, 100, &list));
        assert_eq!(seat.order.as_ref().unwrap().item, ItemId(2));
        seat.done.insert(ItemId(2), 1);
        for (bell, item) in [(2, 1), (3, 1), (4, 2)] {
            seat.post(&TERMS, bell, 1, 100, &list);
            assert_eq!(seat.order.as_ref().unwrap().item, ItemId(item), "bell {bell}");
        }
        assert!(!seat.post(&TERMS, 5, 1, 100, &[]));
    }

    #[test]
    fn two_halves_of_fresh_output() {
        let mut seat = Seat::default();
        seat.post(&TERMS, 0, 2, 100, &[good(1, 1, 110)]);
        let order = seat.order.clone().unwrap();
        assert_eq!((order.need, order.first, order.rate), (150, 75, 150));
        assert_eq!(order.gross(), 877_500);
        assert!(!seat.made(&TERMS, ItemId(1), Some(MachineId(1)), 100), "not before it is taken");
        assert_eq!(seat.deliver(0, 1, false), Err(Refused::NotAccepted));
        assert_eq!(seat.accept(false), Err(Refused::TooLate));
        seat.accept(true).unwrap();
        assert_eq!(seat.deliver(0, 1, false), Err(Refused::NotFresh));
        assert!(seat.made(&TERMS, ItemId(1), Some(MachineId(1)), 1000));
        assert_eq!(seat.deliver(0, 76, false), Err(Refused::TooMany));
        assert_eq!(seat.deliver(0, 75, false), Ok(None));
        assert_eq!(seat.midpoint(), None);
        assert_eq!(seat.deliver(0, 75, true), Err(Refused::NotFresh), "old output is forgotten");
        seat.made(&TERMS, ItemId(1), Some(MachineId(1)), 75);
        let done = seat.deliver(0, 75, true).unwrap().unwrap();
        assert_eq!((done.gross, done.wins), (877_500, 1));
        assert_eq!(seat.deliver(0, 1, true), Err(Refused::TooMany));
        let mut order = seat.order.clone().unwrap();
        order.grow(&TERMS, 200, true);
        assert_eq!((order.need, order.complete()), (150, true), "a paid order stays paid");
        assert_eq!(seat.close(), None);
    }

    #[test]
    fn growth_and_a_missed_half() {
        let mut seat = Seat::default();
        seat.post(&TERMS, 0, 1, 30, &[good(1, 1, 100)]);
        assert_eq!(seat.order.as_ref().unwrap().need, 30);
        seat.accept(true).unwrap();
        seat.made(&TERMS, ItemId(1), None, 15);
        seat.deliver(0, 15, false).unwrap();
        assert_eq!(seat.midpoint(), None);
        let order = seat.order.as_mut().unwrap();
        order.grow(&TERMS, 100, true);
        order.grow(&TERMS, 30, true);
        assert_eq!((order.first, order.open(true)), (15, 85));
        assert_eq!(seat.close(), Some(ItemId(1)));

        seat.post(&TERMS, 1, 1, 100, &[good(1, 1, 100)]);
        seat.accept(true).unwrap();
        assert_eq!(seat.midpoint(), Some(ItemId(1)));
        assert_eq!(seat.order, None);
    }

    #[test]
    fn time_passes_by_half_bells() {
        let mut seat = Seat::default();
        let post = |s: &mut Seat, bell| s.post(&TERMS, bell, 1, 100, &[good(1, 1, 100)]);
        assert_eq!(seat.advance(0, post), [Passed::Posted(ItemId(1))]);
        assert_eq!(seat.advance(0, post), []);
        seat.accept(true).unwrap();
        assert_eq!(seat.advance(1, post), [Passed::Missed(ItemId(1))]);
        assert_eq!(seat.advance(2, post), [Passed::Posted(ItemId(1))]);
    }

    #[test]
    fn saved_and_read_back() {
        let mut seat = Seat::default();
        seat.post(&TERMS, 3, 1, 55, &[good(4, 2, 100)]);
        seat.accept(true).unwrap();
        seat.made(&TERMS, ItemId(4), Some(MachineId(2)), 9);
        let mut bytes = Vec::new();
        seat.write(&mut bytes);
        let mut r = Reader::new(&bytes);
        assert_eq!(Seat::read(&mut r), Ok(seat));
        assert!(r.end().is_ok());
    }
}
