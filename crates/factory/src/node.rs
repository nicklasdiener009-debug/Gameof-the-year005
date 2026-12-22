//! What stands at the ends of belts, and what it does at a tick at which it is woken.

use crate::belt::Belt;
use crate::clock::{Clock, NEVER};
use crate::slab::Slab;
use crate::Flows;
use ff_api::{Deposit, EntityId};
use ff_base::TICKS_PER_SECOND;
use ff_content::{Content, Form, ItemId, MachineId, RecipeId, TransportId};
use std::collections::BTreeMap;

/// No belt or no network.
pub const NONE: u32 = u32::MAX;

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Machine(MachineId),
    Junction(TransportId),
}

impl Default for Kind {
    fn default() -> Self {
        Self::Machine(MachineId(0))
    }
}

#[derive(Clone, Default)]
pub struct Node {
    pub entity: EntityId,
    pub kind: Kind,
    /// Index of the power network, or `NONE`.
    pub net: u32,
    pub on: bool,
    /// The belt at each belt port, entrances and exits apart, in the order of the ports.
    pub ins: Vec<u32>,
    pub outs: Vec<u32>,
    /// The node at the other end of each shaft.
    pub links: Vec<u32>,
    /// Items from before the content changed that have no use here any more. They wait for
    /// a player and hinder nothing. Only machines that work and generators have them.
    pub parked: BTreeMap<ItemId, u32>,
    pub what: What,
}

#[derive(Clone, Default)]
pub enum What {
    /// Gearboxes, special machines, and free places in the list.
    #[default]
    Nothing,
    Works(Works),
    Engine(Engine),
    Store(Store),
    Tank(Tank),
    Junction(Junction),
}

/// One kind of item going into or out of a machine.
#[derive(Clone)]
pub struct Part {
    pub item: ItemId,
    /// Goes through pipes, not over belts.
    pub liquid: bool,
    /// Amount for one run.
    pub per: u32,
    pub have: u32,
    /// Inputs in the run being worked on. They are `per`, unless the content has changed
    /// since the run began.
    pub taken: u32,
    /// Most a player can put in, or that products pile up to.
    pub limit: u32,
}

impl Part {
    pub fn new(content: &Content, item: ItemId, per: u32) -> Self {
        let liquid = content.item(item).is_some_and(|i| i.form == Form::Liquid);
        let limit = stack(content, item).max(per.saturating_mul(2));
        Self { item, liquid, per, have: 0, taken: 0, limit }
    }
    /// Mains share out once a second, so a machine has room for two seconds of its work.
    pub fn lasting(mut self, ticks_per_run: u64) -> Self {
        if self.liquid {
            let runs = (2 * TICKS_PER_SECOND).div_ceil(ticks_per_run.max(1)) + 1;
            self.limit = self.limit.max(self.per.saturating_mul(u32::try_from(runs).unwrap_or(u32::MAX)));
        }
        self
    }
    /// Belts bring only enough for two runs.
    fn wanted(&self) -> bool {
        self.have < self.per.saturating_mul(2)
    }
}

pub fn stack(content: &Content, item: ItemId) -> u32 {
    content.item(item).map_or(1, |i| i.stack.max(1))
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Job {
    Idle,
    Working,
    /// Finished, but there is no room for the products. The inputs still count as inside.
    Blocked,
}

/// Work that goes on by itself at `pace` per tick.
#[derive(Clone, Default)]
pub struct Run {
    /// Work left at tick `since`.
    left: u64,
    since: u64,
    pub pace: u64,
    pub done: u64,
}

impl Run {
    pub fn start(&mut self, now: u64, left: u64) {
        (self.left, self.since) = (left, now);
        self.done = if self.pace == 0 { NEVER } else { now + left.div_ceil(self.pace) };
    }
    /// Carries on at another pace. `running` says whether there is work at all.
    pub fn set_pace(&mut self, now: u64, pace: u64, running: bool) {
        let left = if running { self.left(now) } else { 0 };
        self.pace = pace;
        if running {
            self.start(now, left);
        }
    }
    pub fn left(&self, now: u64) -> u64 {
        self.left.saturating_sub(self.pace * (now - self.since))
    }
    fn overshoot(&self, now: u64) -> u64 {
        (self.pace * (now - self.since)).saturating_sub(self.left)
    }
}

/// A crafter with its recipe, or an extractor, which is a crafter without inputs.
#[derive(Clone)]
pub struct Works {
    pub recipe: Option<RecipeId>,
    pub deposit: Option<Deposit>,
    pub inputs: Vec<Part>,
    pub outputs: Vec<Part>,
    /// Work of one run; 0 when there is nothing to do. At full power a tick does 100
    /// times `speed`, which is never more than `work`.
    pub work: u64,
    pub speed: u64,
    pub watts: u32,
    pub job: Job,
    pub run: Run,
}

/// A generator.
#[derive(Clone)]
pub struct Engine {
    pub watts: u32,
    /// Runs on water or wind.
    pub free: bool,
    /// In rising order of items, with the ticks one of each burns.
    pub fuels: Vec<(Part, u32)>,
    /// Liquids that it uses as it burns, with the amount a minute. `per` is for the fuel
    /// that lasts longest.
    pub needs: Vec<(Part, u32)>,
    /// What is burning: place in `fuels`.
    pub burning: Option<u8>,
    pub run: Run,
}

/// A chest.
#[derive(Clone, Default)]
pub struct Store {
    pub slots: u16,
    /// In rising order, no zeros.
    pub items: Vec<(ItemId, u32)>,
}

/// A tank for one liquid at a time.
#[derive(Clone, Default)]
pub struct Tank {
    pub litres: u32,
    /// Says nothing while it is empty.
    pub item: ItemId,
    pub have: u32,
}

/// Moves one item per tick, from the entrances in turn to the exits in turn.
#[derive(Clone, Default)]
pub struct Junction {
    pub turn_in: u8,
    pub turn_out: u8,
}

/// Everything of a site that nodes touch besides themselves.
#[derive(Clone, Default)]
pub struct Floor {
    pub belts: Slab<Belt>,
    pub clock: Clock,
    pub flows: Vec<Flows>,
}

impl Floor {
    pub fn flow(&mut self, item: ItemId) -> &mut Flows {
        let i = usize::from(item.0);
        if i >= self.flows.len() {
            self.flows.resize(i + 1, Flows::default());
        }
        &mut self.flows[i]
    }

    fn is_ready(&self, belt: u32) -> bool {
        belt != NONE && self.belts[belt].ready() <= self.clock.now
    }
    fn is_free(&self, belt: u32) -> bool {
        belt != NONE && self.belts[belt].free() <= self.clock.now
    }
    fn take(&mut self, belt: u32) -> Option<ItemId> {
        let b = &mut self.belts[belt];
        let item = b.pop(self.clock.now);
        if std::mem::take(&mut b.waiting) {
            self.clock.call(b.from, b.free());
        }
        item
    }
    fn put(&mut self, belt: u32, item: ItemId) {
        let b = &mut self.belts[belt];
        let was_empty = b.first().is_none();
        b.push(item, self.clock.now);
        if was_empty {
            self.clock.call(b.to, b.ready());
        }
    }
    /// When there will be room on this belt. If only its other end can tell, that end
    /// wakes us.
    fn when_free(&mut self, belt: u32) -> u64 {
        if belt == NONE {
            return NEVER;
        }
        let b = &mut self.belts[belt];
        let at = b.free();
        b.waiting |= at == NEVER;
        at
    }
    fn when_ready(&self, belt: u32) -> u64 {
        if belt == NONE {
            NEVER
        } else {
            self.belts[belt].ready()
        }
    }

    /// Takes one item from every entrance whose first item `accept` stows away.
    fn collect(&mut self, ins: &[u32], mut accept: impl FnMut(ItemId) -> bool) {
        for &b in ins {
            if self.is_ready(b) {
                if let Some(item) = self.belts[b].first() {
                    if accept(item) {
                        self.take(b);
                    }
                }
            }
        }
    }
    fn next_arrival(&self, ins: &[u32], wants: impl Fn(ItemId) -> bool) -> u64 {
        let wanted = ins.iter().filter(|b| **b != NONE && self.belts[**b].first().is_some_and(&wants));
        wanted.map(|b| self.belts[*b].ready()).min().unwrap_or(NEVER)
    }
}

impl Node {
    /// Does everything it can at this tick and gives back when it could do more. Two nodes
    /// that act at the same tick can't notice each other: an item put on a belt can be
    /// taken a tick later at the earliest, and an item taken off makes room at the other
    /// end only after the others moved up. So the order of nodes doesn't matter.
    pub fn act(&mut self, content: &Content, floor: &mut Floor) -> u64 {
        match &mut self.what {
            // Pipes fill and empty tanks: see `pipes.rs`.
            What::Nothing | What::Tank(_) => NEVER,
            What::Works(w) => w.act(self.on && (w.watts == 0 || self.net != NONE), &self.ins, &self.outs, floor),
            What::Engine(e) => e.act(&self.ins, floor),
            What::Store(s) => s.act(content, &self.ins, &self.outs, floor),
            What::Junction(j) => j.act(&self.ins, &self.outs, floor),
        }
    }
}

impl Works {
    pub fn supplied(&self) -> bool {
        self.work > 0 && self.inputs.iter().all(|p| p.have >= p.per)
    }
    pub fn has_room(&self) -> bool {
        self.outputs.iter().all(|p| u64::from(p.have) + u64::from(p.per) <= u64::from(p.limit))
    }

    fn act(&mut self, may_start: bool, ins: &[u32], outs: &[u32], floor: &mut Floor) -> u64 {
        let now = floor.clock.now;
        // Work done beyond the end of a run counts for the next one if that starts now.
        let mut extra = 0;
        if self.job == Job::Working && self.run.done <= now {
            extra = self.run.overshoot(now);
            self.job = Job::Blocked;
        }
        if self.job == Job::Blocked && self.has_room() {
            for p in &mut self.inputs {
                let f = floor.flow(p.item);
                f.used = f.used.saturating_add(u64::from(std::mem::take(&mut p.taken)));
            }
            for p in &mut self.outputs {
                p.have += p.per;
                let f = floor.flow(p.item);
                let count = if self.recipe.is_some() { &mut f.made } else { &mut f.extracted };
                *count = count.saturating_add(u64::from(p.per));
            }
            self.job = Job::Idle;
        }
        if self.job == Job::Idle && may_start && self.supplied() {
            for p in &mut self.inputs {
                p.have -= p.per;
                p.taken = p.per;
            }
            self.run.start(now, self.work.saturating_sub(extra).max(1));
            self.job = Job::Working;
        }

        let inputs = &mut self.inputs;
        floor.collect(ins, |item| match inputs.iter_mut().find(|p| p.item == item) {
            Some(p) if p.wanted() => {
                p.have += 1;
                true
            }
            _ => false,
        });
        let mut next = NEVER;
        for (port, &belt) in outs.iter().enumerate() {
            let mut waiting = self.outputs.iter_mut().filter(|p| !p.liquid).skip(port).step_by(outs.len());
            let mut waiting = waiting.by_ref().filter(|p| p.have > 0);
            if let Some(p) = waiting.next() {
                if floor.is_free(belt) {
                    floor.put(belt, p.item);
                    p.have -= 1;
                    if p.have == 0 && waiting.next().is_none() {
                        continue;
                    }
                }
                next = next.min(floor.when_free(belt));
            }
        }

        next = next.min(floor.next_arrival(ins, |i| self.inputs.iter().any(|p| p.item == i && p.wanted())));
        next.min(match self.job {
            Job::Working => self.run.done,
            Job::Blocked if self.has_room() => now + 1,
            Job::Idle if may_start && self.supplied() => now + 1,
            _ => NEVER,
        })
    }
}

/// How much burning for so long takes, in whole litres.
pub fn needed(per_min: u32, ticks: u32) -> u32 {
    let all = u64::from(per_min) * u64::from(ticks);
    u32::try_from(all.div_ceil(60 * TICKS_PER_SECOND)).unwrap_or(u32::MAX)
}

impl Engine {
    /// Can it give power right now?
    pub fn fuelled(&self) -> bool {
        self.free || self.burning.is_some() || self.ready().is_some()
    }
    /// The first fuel that is there, with enough of everything else to burn all of it.
    fn ready(&self) -> Option<usize> {
        let enough = |ticks| self.needs.iter().all(|(p, per_min)| p.have >= needed(*per_min, ticks));
        self.fuels.iter().position(|(p, ticks)| p.have > 0 && enough(*ticks))
    }
    pub fn parts(&self) -> impl Iterator<Item = &Part> {
        self.fuels.iter().chain(&self.needs).map(|(p, _)| p)
    }
    pub fn parts_mut(&mut self) -> impl Iterator<Item = &mut Part> {
        self.fuels.iter_mut().chain(&mut self.needs).map(|(p, _)| p)
    }

    fn act(&mut self, ins: &[u32], floor: &mut Floor) -> u64 {
        let now = floor.clock.now;
        if self.burning.is_some() && self.run.done <= now {
            self.burning = None;
        }
        if self.burning.is_none() && self.run.pace > 0 {
            if let Some(i) = self.ready() {
                let (p, ticks) = &mut self.fuels[i];
                for (need, per_min) in &mut self.needs {
                    let n = needed(*per_min, *ticks);
                    need.have -= n;
                    let f = floor.flow(need.item);
                    f.used = f.used.saturating_add(n.into());
                }
                p.have -= 1;
                let f = floor.flow(p.item);
                f.burnt = f.burnt.saturating_add(1);
                self.run.start(now, u64::from(*ticks));
                self.burning = Some(i as u8);
            }
        }
        let fuels = &mut self.fuels;
        floor.collect(ins, |item| match fuels.iter_mut().find(|(p, _)| p.item == item) {
            Some((p, _)) if p.wanted() => {
                p.have += 1;
                true
            }
            _ => false,
        });
        let arrival = floor.next_arrival(ins, |i| self.fuels.iter().any(|(p, _)| p.item == i && p.wanted()));
        arrival.min(match self.burning {
            Some(_) => self.run.done,
            None if self.run.pace > 0 && self.fuelled() && !self.free => now + 1,
            None => NEVER,
        })
    }
}

impl Store {
    /// How many more of this item fit.
    pub fn room(&self, content: &Content, item: ItemId) -> u32 {
        let slots = |i: ItemId, n: u32| u64::from(n.div_ceil(stack(content, i)));
        let used: u64 = self.items.iter().filter(|(i, _)| *i != item).map(|(i, n)| slots(*i, *n)).sum();
        let most = u64::from(self.slots).saturating_sub(used) * u64::from(stack(content, item));
        most.min(u64::from(u32::MAX)).saturating_sub(u64::from(self.count(item))) as u32
    }
    fn count(&self, item: ItemId) -> u32 {
        self.items.binary_search_by_key(&item, |e| e.0).map_or(0, |i| self.items[i].1)
    }
    /// The caller has made sure that they fit.
    pub fn add(&mut self, item: ItemId, amount: u32) {
        match self.items.binary_search_by_key(&item, |e| e.0) {
            Ok(i) => self.items[i].1 = self.items[i].1.saturating_add(amount),
            Err(i) => self.items.insert(i, (item, amount)),
        }
    }

    fn act(&mut self, content: &Content, ins: &[u32], outs: &[u32], floor: &mut Floor) -> u64 {
        floor.collect(ins, |item| {
            let fits = self.room(content, item) > 0;
            if fits {
                self.add(item, 1);
            }
            fits
        });
        let mut next = NEVER;
        for &belt in outs {
            let Some((item, n)) = self.items.first_mut() else { break };
            if floor.is_free(belt) {
                floor.put(belt, *item);
                *n -= 1;
                if *n == 0 {
                    self.items.remove(0);
                }
            }
        }
        if !self.items.is_empty() {
            next = outs.iter().map(|b| floor.when_free(*b)).min().unwrap_or(NEVER);
        }
        next.min(floor.next_arrival(ins, |i| self.room(content, i) > 0))
    }
}

impl Junction {
    fn act(&mut self, ins: &[u32], outs: &[u32], floor: &mut Floor) -> u64 {
        let from = |turn: u8, k: usize| (0..k).map(move |i| (usize::from(turn) + i) % k);
        let input = from(self.turn_in, ins.len()).find(|i| floor.is_ready(ins[*i]));
        let output = from(self.turn_out, outs.len()).find(|o| floor.is_free(outs[*o]));
        if let (Some(i), Some(o)) = (input, output) {
            if let Some(item) = floor.take(ins[i]) {
                floor.put(outs[o], item);
                self.turn_in = ((i + 1) % ins.len()) as u8;
                self.turn_out = ((o + 1) % outs.len()) as u8;
            }
        }
        let ready = ins.iter().map(|b| floor.when_ready(*b)).min().unwrap_or(NEVER);
        if ready == NEVER {
            return NEVER;
        }
        let free = outs.iter().map(|b| floor.when_free(*b)).min().unwrap_or(NEVER);
        ready.max(free)
    }
}
