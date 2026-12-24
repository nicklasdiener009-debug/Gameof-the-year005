use crate::lessons::Lessons;
use crate::{clocks, Done, TICKS_PER_DAY};
use ff_api::Refusal;
use ff_base::{Bad, Reader, Wire};
use ff_content::{
    Amounts, ClockId, Content, How, ItemId, MachineId, RecipeId, Stage, StageId, StructureId, TransportId, Unlock,
    UnlockId,
};
use std::collections::{BTreeMap, BTreeSet};

/// What a delivery percentage may be.
pub(crate) const PCT: std::ops::RangeInclusive<u16> = 1..=1000;

/// Pieces of each product.
pub(crate) type Counts = BTreeMap<ItemId, u32>;

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct TeamProgress {
    pub(crate) stage: StageId,
    /// The last delivery is made; there is no stage after this one.
    finished: bool,
    unlocked: BTreeSet<UnlockId>,
    /// Brought for unlocks that are not complete yet.
    paid: BTreeMap<UnlockId, Counts>,
    /// Brought for the big delivery of this stage.
    delivered: Counts,
    /// Holds for this stage.
    pub(crate) delivery_pct: u16,
    /// Holds from the next stage on.
    pub(crate) next_pct: u16,
    pub(crate) coins: u64,
    /// The market day the counts in `bought` belong to.
    pub(crate) day: u64,
    pub(crate) bought: Counts,
    pub(crate) lessons: Lessons,
    /// Brought for clocks: to mend one, or for another bonus.
    pub(crate) clock_paid: BTreeMap<ClockId, Counts>,
    /// Drawings to choose from, for each clock whose gift is still open.
    pub(crate) gifts: BTreeMap<ClockId, Vec<UnlockId>>,
    /// Follows from `unlocked`, so it is not saved.
    may: May,
}

/// Everything the unlocks of a team allow.
#[derive(Clone, PartialEq, Eq, Debug, Default)]
struct May {
    recipes: BTreeSet<RecipeId>,
    machines: BTreeSet<MachineId>,
    transports: BTreeSet<TransportId>,
    structures: BTreeSet<StructureId>,
}

impl May {
    fn add(&mut self, u: &Unlock) {
        self.recipes.extend(&u.recipes);
        self.machines.extend(&u.machines);
        self.transports.extend(&u.transports);
        self.structures.extend(&u.structures);
    }
}

/// The stage that follows the one with this order.
fn next_stage(content: &Content, order: u32) -> Option<StageId> {
    let later = content.stages.iter().enumerate().filter(|(_, s)| s.order > order);
    later.min_by_key(|(_, s)| s.order).map(|(i, _)| StageId(i as u16))
}

fn from_start(content: &Content) -> impl Iterator<Item = UnlockId> + '_ {
    let all = content.unlocks.iter().enumerate();
    all.filter(|(_, u)| u.how == How::Start).map(|(i, _)| UnlockId(i as u16))
}

/// The part of these goods that is still wanted. What is too much goes to `back`.
pub(crate) fn keep(goods: Counts, wanted: &Counts, back: &mut Counts) -> Counts {
    let mut kept = Counts::new();
    for (item, n) in goods {
        let stays = n.min(wanted.get(&item).copied().unwrap_or(0));
        for (to, n) in [(&mut kept, stays), (&mut *back, n - stays)] {
            if n > 0 {
                let sum = to.entry(item).or_default();
                *sum = sum.saturating_add(n);
            }
        }
    }
    kept
}

/// Like the map itself, but two items that became one in new content are added up.
pub(crate) fn read_counts(r: &mut Reader) -> Result<Counts, Bad> {
    let mut counts = Counts::new();
    for (item, n) in Vec::<(ItemId, u32)>::get(r)? {
        let sum = counts.entry(item).or_default();
        *sum = u32::checked_add(*sum, n).ok_or(Bad::Value)?;
    }
    Ok(counts)
}

/// The same for unlocks or clocks that became one.
fn read_paid<K: Wire + Ord>(r: &mut Reader) -> Result<BTreeMap<K, Counts>, Bad> {
    let mut paid = BTreeMap::<K, Counts>::new();
    for _ in 0..u64::get(r)? {
        let into = paid.entry(K::get(r)?).or_default();
        for (item, n) in read_counts(r)? {
            let sum = into.entry(item).or_default();
            *sum = sum.checked_add(n).ok_or(Bad::Value)?;
        }
    }
    Ok(paid)
}

pub(crate) fn missing(wanted: impl Iterator<Item = (ItemId, u32)>, have: Option<&Counts>) -> Amounts {
    let left = wanted.map(|(i, n)| (i, n.saturating_sub(have.and_then(|h| h.get(&i)).copied().unwrap_or(0))));
    left.filter(|(_, n)| *n > 0).collect()
}

impl TeamProgress {
    pub(crate) fn new(content: &Content, delivery_pct: u16) -> Option<Self> {
        let first = content.stages.iter().enumerate().min_by_key(|(_, s)| s.order)?;
        let mut team = Self {
            stage: StageId(first.0 as u16),
            finished: false,
            unlocked: BTreeSet::new(),
            paid: BTreeMap::new(),
            delivered: Counts::new(),
            delivery_pct,
            next_pct: delivery_pct,
            coins: 0,
            day: 0,
            bought: Counts::new(),
            lessons: Lessons::default(),
            clock_paid: BTreeMap::new(),
            gifts: BTreeMap::new(),
            may: May::default(),
        };
        from_start(content).for_each(|u| team.grant(content, u));
        Some(team)
    }

    /// How many stages of the great delivery this team has completed, and the worth of what it
    /// brought to all of them. A completed stage counts in full, whatever share the team had
    /// to bring; the running one counts by how far the team is with its share.
    pub(crate) fn delivered_work(&self, content: &Content) -> (u8, u64) {
        let worth = |i: ItemId, n: u32| u64::from(content.item(i).map_or(0, |i| i.value)) * u64::from(n);
        let full = |s: &Stage| s.delivery.iter().map(|&(i, n)| worth(i, n)).sum::<u64>();
        let Some(now) = content.stage(self.stage) else { return (0, 0) };
        let past = content.stages.iter().filter(|s| s.order < now.order || self.finished && s.order == now.order);
        let (mut built, mut all) = (0u8, 0u64);
        for stage in past {
            built = built.saturating_add(1);
            all = all.saturating_add(full(stage));
        }
        if !self.finished {
            let wanted: u64 = self.share(now).map(|(i, n)| worth(i, n)).sum();
            let brought: u64 = self.delivered.iter().map(|(&i, &n)| worth(i, n)).sum();
            if wanted > 0 {
                let part = u128::from(full(now)) * u128::from(brought.min(wanted)) / u128::from(wanted);
                all = all.saturating_add(part as u64);
            }
        }
        (built, all)
    }

    /// Milestones paid and great deliveries made so far.
    pub fn steps_done(&self, content: &Content) -> u64 {
        let paid = self.unlocked.iter().filter(|u| content.unlock(**u).is_some_and(Unlock::is_bought)).count();
        let now = content.stage(self.stage).map_or(0, |s| s.order);
        let past = content.stages.iter().filter(|s| s.order < now || self.finished && s.order == now).count();
        (paid + past) as u64
    }

    /// Of all that `steps_done` counts, what is still to come.
    pub fn steps_left(&self, content: &Content) -> u64 {
        let all = content.unlocks.iter().filter(|u| u.is_bought()).count() + content.stages.len();
        (all as u64).saturating_sub(self.steps_done(content))
    }

    pub fn stage(&self) -> StageId {
        self.stage
    }
    pub fn finished(&self) -> bool {
        self.finished
    }
    /// The share of a full delivery this team makes, in percent: the most its size has been.
    pub fn delivery_pct(&self) -> u16 {
        self.delivery_pct
    }
    pub fn coins(&self) -> u64 {
        self.coins
    }
    pub fn unlocked(&self) -> &BTreeSet<UnlockId> {
        &self.unlocked
    }
    pub fn may_make(&self, recipe: RecipeId) -> bool {
        self.may.recipes.contains(&recipe)
    }
    pub fn may_build_machine(&self, machine: MachineId) -> bool {
        self.may.machines.contains(&machine)
    }
    pub fn may_build_transport(&self, transport: TransportId) -> bool {
        self.may.transports.contains(&transport)
    }
    pub fn may_build_structure(&self, structure: StructureId) -> bool {
        self.may.structures.contains(&structure)
    }

    /// The big delivery of this stage: product, pieces in all, pieces still missing.
    pub fn delivery(&self, content: &Content) -> Vec<(ItemId, u32, u32)> {
        let Some(stage) = content.stage(self.stage).filter(|_| !self.finished) else { return vec![] };
        let brought = |item| self.delivered.get(&item).copied().unwrap_or(0);
        self.share(stage).map(|(item, all)| (item, all, all.saturating_sub(brought(item)))).collect()
    }
    /// Unlocks for which a part has been brought, with what is still missing.
    pub fn begun(&self, content: &Content) -> Vec<(UnlockId, Amounts)> {
        let left =
            |(u, have): (&UnlockId, &Counts)| Some((*u, missing(content.unlock(*u)?.cost.iter().copied(), Some(have))));
        self.paid.iter().filter_map(left).collect()
    }

    /// How far the content's stage is behind or ahead: true when the team has reached it.
    pub fn reached(&self, content: &Content, stage: StageId) -> bool {
        let order = |s| content.stage(s).map(|s| s.order);
        order(stage).is_some_and(|o| order(self.stage).is_some_and(|mine| o <= mine))
    }

    /// Refused when the team has it already, or can't get it yet.
    pub(crate) fn may_get(&self, content: &Content, unlock: UnlockId) -> Result<(), Refusal> {
        let u = content.unlock(unlock).ok_or(Refusal::NoSuchThing {})?;
        if self.unlocked.contains(&unlock) {
            return Err(Refusal::Invalid {});
        }
        if !self.reached(content, u.stage) || u.needs.iter().any(|n| !self.unlocked.contains(n)) {
            return Err(Refusal::NotUnlocked {});
        }
        Ok(())
    }

    pub(crate) fn grant(&mut self, content: &Content, unlock: UnlockId) {
        self.paid.remove(&unlock);
        self.unlocked.insert(unlock);
        if let Some(u) = content.unlock(unlock) {
            self.may.add(u);
        }
        self.lessons.begin(content, unlock);
        self.renew_gifts(content);
    }

    /// Pays goods out in coins, at what the market gives for them.
    pub(crate) fn pay_out(&mut self, content: &Content, goods: &Counts) {
        for (item, n) in goods {
            let value = content.item(*item).map_or(0, |i| i.value);
            self.coins = self.coins.saturating_add(u64::from(value) * u64::from(*n));
        }
    }

    /// The team mended this clock and may keep one drawing.
    pub(crate) fn gift(&mut self, content: &Content, clock: ClockId) {
        self.gifts.insert(clock, vec![]);
        self.renew_gifts(content);
    }

    /// Takes away what the team has meanwhile. New ones are drawn when nothing is left.
    pub(crate) fn renew_gifts(&mut self, content: &Content) {
        let mut gifts = std::mem::take(&mut self.gifts);
        for (clock, drawings) in &mut gifts {
            drawings.sort_unstable();
            drawings.dedup();
            drawings.retain(|u| clocks::is_drawing(content, *u) && self.may_get(content, *u).is_ok());
            if drawings.is_empty() {
                *drawings = clocks::draw(content, *clock, |u| self.may_get(content, u).is_ok());
            }
        }
        self.gifts = gifts;
    }

    fn enter(&mut self, content: &Content, stage: StageId) {
        self.stage = stage;
        self.delivered.clear();
        self.delivery_pct = self.next_pct;
        self.renew_gifts(content);
    }

    /// This team's part of the big delivery, rounded up.
    fn share<'a>(&self, stage: &'a Stage) -> impl Iterator<Item = (ItemId, u32)> + 'a {
        let pct = u64::from(self.delivery_pct);
        stage.delivery.iter().map(move |&(i, n)| (i, (u64::from(n) * pct).div_ceil(100).min(u32::MAX.into()) as u32))
    }

    pub(crate) fn unlock_wants(&self, content: &Content, unlock: UnlockId) -> Result<Amounts, Refusal> {
        self.may_get(content, unlock)?;
        let u = content.unlock(unlock).ok_or(Refusal::NoSuchThing {})?;
        if !u.is_bought() {
            return Err(Refusal::NotPossibleHere {});
        }
        Ok(missing(u.cost.iter().copied(), self.paid.get(&unlock)))
    }

    pub(crate) fn stage_wants(&self, content: &Content) -> Result<Amounts, Refusal> {
        if self.finished {
            return Err(Refusal::Invalid {});
        }
        let stage = content.stage(self.stage).ok_or(Refusal::NoSuchThing {})?;
        Ok(missing(self.share(stage), Some(&self.delivered)))
    }

    pub(crate) fn paid(&mut self) -> &mut BTreeMap<UnlockId, Counts> {
        &mut self.paid
    }
    pub(crate) fn delivered(&mut self) -> &mut Counts {
        &mut self.delivered
    }

    /// The big delivery is complete.
    pub(crate) fn next(&mut self, content: &Content) -> Done {
        let order = content.stage(self.stage).map_or(0, |s| s.order);
        match next_stage(content, order) {
            Some(next) => {
                self.enter(content, next);
                Done::StageReached(next)
            }
            None => {
                self.delivered.clear();
                self.finished = true;
                Done::Finished
            }
        }
    }

    /// Fits what was read to the content as it is now, see `Progress::read`.
    pub(crate) fn settle(&mut self, content: &Content, now: u64) -> Result<(), Bad> {
        let order = content.stage(self.stage).ok_or(Bad::Value)?.order;
        if !PCT.contains(&self.delivery_pct) || !PCT.contains(&self.next_pct) {
            return Err(Bad::Value);
        }
        // Without what is there from the start a team could be stuck for ever.
        self.unlocked.extend(from_start(content));
        if self.finished {
            if let Some(next) = next_stage(content, order) {
                self.finished = false;
                self.enter(content, next);
            }
        }

        self.may = May::default();
        for u in &self.unlocked {
            self.may.add(content.unlock(*u).ok_or(Bad::Value)?);
        }

        let mut back = Counts::new();
        for (u, counts) in std::mem::take(&mut self.paid) {
            let unlock = content.unlock(u).ok_or(Bad::Value)?;
            let open = unlock.is_bought() && !self.unlocked.contains(&u);
            let wanted = if open { unlock.cost.iter().copied().collect() } else { Counts::new() };
            let kept = keep(counts, &wanted, &mut back);
            if !kept.is_empty() {
                self.paid.insert(u, kept);
            }
        }
        let stage = content.stage(self.stage).ok_or(Bad::Value)?;
        let wanted = if self.finished { Counts::new() } else { self.share(stage).collect() };
        self.delivered = keep(std::mem::take(&mut self.delivered), &wanted, &mut back);
        if back.keys().any(|i| content.item(*i).is_none()) {
            return Err(Bad::Value);
        }
        self.pay_out(content, &back);
        self.lessons.settle(content, &self.unlocked);

        // A day that is still to come would keep today's counts from starting again.
        self.day = self.day.min(now / TICKS_PER_DAY);
        self.bought.retain(|_, n| *n > 0);
        match self.bought.keys().all(|i| content.item(*i).is_some()) {
            true => Ok(()),
            false => Err(Bad::Value),
        }
    }

    /// Puts something in that doesn't exist, for tests of damaged saves.
    #[cfg(test)]
    pub(crate) fn damage(&mut self, unlock: UnlockId, item: ItemId, which: u8) {
        match which {
            0 => drop(self.unlocked.insert(unlock)),
            1 => drop(self.paid.insert(unlock, [(item, 1)].into())),
            _ => drop(self.delivered.insert(item, 1)),
        }
    }

    // Not `Wire`: what is read is only right after `settle`.
    pub(crate) fn write(&self, out: &mut Vec<u8>) {
        self.stage.put(out);
        self.finished.put(out);
        self.unlocked.put(out);
        self.paid.put(out);
        self.delivered.put(out);
        self.delivery_pct.put(out);
        self.next_pct.put(out);
        self.coins.put(out);
        self.day.put(out);
        self.bought.put(out);
        self.lessons.write(out);
        self.clock_paid.put(out);
        self.gifts.put(out);
    }
    pub(crate) fn read(r: &mut Reader) -> Result<Self, Bad> {
        Ok(Self {
            stage: Wire::get(r)?,
            finished: Wire::get(r)?,
            unlocked: Vec::get(r)?.into_iter().collect(),
            paid: read_paid(r)?,
            delivered: read_counts(r)?,
            delivery_pct: Wire::get(r)?,
            next_pct: Wire::get(r)?,
            coins: Wire::get(r)?,
            day: Wire::get(r)?,
            bought: read_counts(r)?,
            lessons: Lessons::read(r)?,
            clock_paid: read_paid(r)?,
            gifts: Vec::get(r)?.into_iter().collect(),
            may: May::default(),
        })
    }
}
