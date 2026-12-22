//! The rules of a factory once more, written as plainly as possible: every tick moves
//! every item, lets every machine work and asks everybody. Takes only changes that the
//! real factory has accepted.

use ff_api::*;
use ff_content::*;
use ff_factory::{Flows, State, View};
use std::collections::{BTreeMap, BTreeSet};

type Bag = BTreeMap<ItemId, u32>;

#[derive(Clone)]
struct Belt {
    from: PortRef,
    to: PortRef,
    travel: u32,
    gap: u32,
    /// First the one nearest to the end.
    items: Vec<(ItemId, u32)>,
}

#[derive(Clone, Default)]
struct Node {
    machine: Option<MachineId>,
    transport: Option<TransportId>,
    deposit: Option<Deposit>,
    recipe: Option<RecipeId>,
    on: bool,
    input: Bag,
    output: Bag,
    /// Work still to do on the run or the burning fuel.
    left: Option<i64>,
    burning: Option<ItemId>,
    blocked: bool,
    turn_in: usize,
    turn_out: usize,
    /// Percent of power, and whether anybody draws power; without a network `None`.
    net: Option<(u8, bool)>,
}

#[derive(Clone)]
pub struct Slow {
    content: Content,
    now: u64,
    nodes: BTreeMap<EntityId, Node>,
    belts: BTreeMap<EntityId, Belt>,
    shafts: BTreeMap<EntityId, (PortRef, PortRef)>,
    pub flows: BTreeMap<ItemId, Flows>,
}

fn count(bag: &Bag, item: ItemId) -> u32 {
    bag.get(&item).copied().unwrap_or(0)
}

fn less(bag: &mut Bag, item: ItemId, n: u32) {
    let left = count(bag, item).checked_sub(n).expect("took too much");
    bag.insert(item, left);
    bag.retain(|_, n| *n > 0);
}

fn more(bag: &mut Bag, item: ItemId, n: u32) {
    *bag.entry(item).or_default() += n;
}

impl Slow {
    pub fn new(content: &Content) -> Self {
        Self {
            content: content.clone(),
            now: 0,
            nodes: BTreeMap::new(),
            belts: BTreeMap::new(),
            shafts: BTreeMap::new(),
            flows: BTreeMap::new(),
        }
    }

    fn machine(&self, n: &Node) -> Option<&Machine> {
        n.machine.and_then(|m| self.content.machine(m))
    }
    fn stack(&self, item: ItemId) -> u32 {
        self.content.items[usize::from(item.0)].stack
    }
    fn flow(&mut self, item: ItemId) -> &mut Flows {
        self.flows.entry(item).or_default()
    }

    /// Inputs, outputs, work of a run, work of a tick at 100%, watts.
    fn job(&self, n: &Node) -> Option<(Amounts, Amounts, i64, i64, u32)> {
        let m = self.machine(n)?;
        if let Some(d) = n.deposit {
            let speed = i64::from(m.extract_per_min) * i64::from(d.purity_pct);
            return Some((vec![], vec![(d.item, 1)], 1200 * 100, speed, m.power_w));
        }
        let r = self.content.recipe(n.recipe?)?;
        Some((r.inputs.clone(), r.outputs.clone(), i64::from(r.ticks), 1, r.power_w.unwrap_or(m.power_w)))
    }

    fn belt_at(&self, port: PortRef) -> Option<EntityId> {
        self.belts.iter().find(|(_, b)| b.from == port || b.to == port).map(|(e, _)| *e)
    }
    /// The belt at every belt port of one direction.
    fn sides(&self, entity: EntityId, flow: Flow) -> Vec<Option<EntityId>> {
        let n = &self.nodes[&entity];
        let ports = match n.transport {
            Some(t) => &self.content.transport(t).unwrap().ports,
            None => &self.machine(n).unwrap().ports,
        };
        let belts = ports.iter().enumerate().filter(|(_, p)| p.kind == PortKind::Belt && p.flow == flow);
        belts.map(|(i, _)| self.belt_at(PortRef { entity, port: i as u8 })).collect()
    }
    fn arrived(&self, belt: Option<EntityId>) -> Option<ItemId> {
        let b = &self.belts[&belt?];
        b.items.first().filter(|(_, at)| *at == b.travel).map(|(i, _)| *i)
    }
    fn free(&self, belt: Option<EntityId>) -> bool {
        belt.is_some_and(|b| self.belts[&b].items.last().is_none_or(|(_, at)| *at >= self.belts[&b].gap))
    }
    fn pop(&mut self, belt: Option<EntityId>) {
        self.belts.get_mut(&belt.unwrap()).unwrap().items.remove(0);
    }
    fn push(&mut self, belt: Option<EntityId>, item: ItemId) {
        self.belts.get_mut(&belt.unwrap()).unwrap().items.push((item, 0));
    }

    pub fn tick(&mut self) {
        self.now += 1;
        for b in self.belts.values_mut() {
            let mut before: Option<u32> = None;
            for (_, at) in &mut b.items {
                let limit = before.map_or(b.travel, |p| p - b.gap);
                *at = (*at + 1).min(limit);
                before = Some(*at);
            }
        }
        let all: Vec<EntityId> = self.nodes.keys().copied().collect();
        for e in &all {
            let n = &self.nodes[e];
            let pace = match self.job(n) {
                _ if !n.on => 0,
                Some((.., speed, watts)) => speed * if watts == 0 { 100 } else { i64::from(n.net.map_or(0, |x| x.0)) },
                None => i64::from(n.burning.is_some() && n.net.is_some_and(|x| x.1)),
            };
            if let Some(left) = &mut self.nodes.get_mut(e).unwrap().left {
                *left -= pace;
            }
        }
        for e in &all {
            let mut n = self.nodes.remove(e).unwrap();
            self.nodes.insert(*e, n.clone());
            self.act(*e, &mut n);
            self.nodes.insert(*e, n);
        }
        for net in self.nets() {
            if u64::from(net.first().unwrap().0) % 20 == self.now % 20 {
                self.weigh(&net);
            }
        }
    }

    fn act(&mut self, e: EntityId, n: &mut Node) {
        let (ins, outs) = (self.sides(e, Flow::In), self.sides(e, Flow::Out));
        if n.transport.is_some() {
            let i = (0..ins.len()).map(|k| (n.turn_in + k) % ins.len()).find(|i| self.arrived(ins[*i]).is_some());
            let o = (0..outs.len()).map(|k| (n.turn_out + k) % outs.len()).find(|o| self.free(outs[*o]));
            if let (Some(i), Some(o)) = (i, o) {
                let item = self.arrived(ins[i]).unwrap();
                self.pop(ins[i]);
                self.push(outs[o], item);
                (n.turn_in, n.turn_out) = ((i + 1) % ins.len(), (o + 1) % outs.len());
            }
            return;
        }
        let m = self.machine(n).unwrap().clone();
        match m.kind {
            MachineKind::Storage => {
                for b in ins {
                    if let Some(item) = self.arrived(b).filter(|i| self.room(n, *i) > 0) {
                        self.pop(b);
                        more(&mut n.input, item, 1);
                    }
                }
                for b in outs {
                    if let Some(item) = n.input.keys().next().copied().filter(|_| self.free(b)) {
                        self.push(b, item);
                        less(&mut n.input, item, 1);
                    }
                }
            }
            MachineKind::Generator => {
                if n.left.is_some_and(|l| l <= 0) {
                    (n.left, n.burning) = (None, None);
                }
                let wanted = n.on && n.net.is_some_and(|x| x.1);
                if let Some(item) = n.input.keys().next().copied().filter(|_| wanted && n.burning.is_none()) {
                    less(&mut n.input, item, 1);
                    self.flow(item).burnt += 1;
                    n.burning = Some(item);
                    n.left = m.fuels.iter().find(|f| f.item == item).map(|f| i64::from(f.ticks));
                }
                for b in ins {
                    if let Some(item) = self.arrived(b) {
                        if m.fuels.iter().any(|f| f.item == item) && count(&n.input, item) < 2 {
                            self.pop(b);
                            more(&mut n.input, item, 1);
                        }
                    }
                }
            }
            MachineKind::Extractor | MachineKind::Crafter => {
                let Some((inputs, outputs, ticks, _, watts)) = self.job(n) else { return };
                let mut extra = 0;
                if let Some(left) = n.left.filter(|l| *l <= 0) {
                    extra = -left;
                    n.left = None;
                    n.blocked = true;
                }
                if n.blocked && outputs.iter().all(|(i, per)| count(&n.output, *i) + per <= self.stack(*i).max(2 * per))
                {
                    inputs.iter().for_each(|(i, per)| self.flow(*i).used += u64::from(*per));
                    for (i, per) in &outputs {
                        more(&mut n.output, *i, *per);
                        let f = self.flow(*i);
                        *if n.deposit.is_some() { &mut f.extracted } else { &mut f.made } += u64::from(*per);
                    }
                    n.blocked = false;
                }
                let ready = n.on && (watts == 0 || n.net.is_some());
                if ready && !n.blocked && n.left.is_none() && inputs.iter().all(|(i, per)| count(&n.input, *i) >= *per)
                {
                    inputs.iter().for_each(|(i, per)| less(&mut n.input, *i, *per));
                    n.left = Some(ticks * 100 - extra);
                }
                for b in ins {
                    if let Some(item) = self.arrived(b) {
                        if inputs.iter().any(|(i, per)| *i == item && count(&n.input, item) < 2 * per) {
                            self.pop(b);
                            more(&mut n.input, item, 1);
                        }
                    }
                }
                for (k, b) in outs.iter().enumerate() {
                    let mine = outputs.iter().enumerate().filter(|(i, _)| i % outs.len() == k).map(|(_, o)| o.0);
                    if let Some(item) = mine.into_iter().find(|i| count(&n.output, *i) > 0) {
                        if self.free(*b) {
                            self.push(*b, item);
                            less(&mut n.output, item, 1);
                        }
                    }
                }
            }
            MachineKind::Special | MachineKind::PowerStorage => {}
        }
    }

    fn room(&self, n: &Node, item: ItemId) -> u32 {
        let full = n.input.iter().filter(|(i, _)| **i != item).map(|(i, c)| c.div_ceil(self.stack(*i))).sum::<u32>();
        (u32::from(self.machine(n).unwrap().slots) - full) * self.stack(item) - count(&n.input, item)
    }

    /// Every group of nodes joined by shafts.
    fn nets(&self) -> Vec<BTreeSet<EntityId>> {
        let mut nets: Vec<BTreeSet<EntityId>> = vec![];
        for (a, b) in self.shafts.values() {
            let mut joined = BTreeSet::from([a.entity, b.entity]);
            nets.retain(|n| {
                let apart = n.is_disjoint(&joined);
                if !apart {
                    joined.extend(n);
                }
                apart
            });
            nets.push(joined);
        }
        nets.retain(|n| n.len() > 1);
        nets
    }

    fn weigh(&mut self, net: &BTreeSet<EntityId>) {
        let (mut supply, mut demand) = (0u64, 0u64);
        for e in net {
            let n = &self.nodes[e];
            let Some(m) = self.machine(n).filter(|_| n.on) else { continue };
            if m.kind == MachineKind::Generator {
                let runs = m.source != Some(Source::Fuel) || n.burning.is_some() || !n.input.is_empty();
                supply += if runs { u64::from(m.generates_w) } else { 0 };
            } else if n.left.is_some() {
                demand += u64::from(self.job(n).unwrap().4);
            }
        }
        let pct = if supply == 0 {
            0
        } else if supply >= demand {
            100
        } else {
            supply * 100 / demand
        };
        for e in net {
            self.nodes.get_mut(e).unwrap().net = Some((if pct < 20 { 0 } else { pct as u8 }, demand > 0));
        }
    }

    fn reweigh_around(&mut self, ends: [EntityId; 2]) {
        for e in ends {
            self.nodes.get_mut(&e).unwrap().net = None;
        }
        for net in self.nets().iter().filter(|n| ends.iter().any(|e| n.contains(e))) {
            self.weigh(net);
        }
    }

    pub fn change(&mut self, change: &SiteChange) -> Vec<Stack> {
        let new = Node { on: true, ..Node::default() };
        let mut out = vec![];
        match change.clone() {
            SiteChange::AddMachine { entity, kind, deposit } => {
                self.nodes.insert(entity, Node { machine: Some(kind), deposit, ..new });
            }
            SiteChange::AddJunction { entity, kind } => {
                self.nodes.insert(entity, Node { transport: Some(kind), ..new });
            }
            SiteChange::AddBelt { entity, from, to, travel, gap, .. } => {
                self.belts.insert(entity, Belt { from, to, travel, gap, items: vec![] });
            }
            SiteChange::AddShaft { entity, a, b, .. } => {
                self.shafts.insert(entity, (a, b));
                self.reweigh_around([a.entity, b.entity]);
            }
            SiteChange::Remove { entity } => {
                out = self.contents(entity);
                self.nodes.remove(&entity);
                self.belts.remove(&entity);
                if let Some((a, b)) = self.shafts.remove(&entity) {
                    self.reweigh_around([a.entity, b.entity]);
                }
            }
            SiteChange::SetRecipe { entity, recipe } => {
                out = self.contents(entity);
                let n = self.nodes.get_mut(&entity).unwrap();
                *n = Node { machine: n.machine, recipe, on: n.on, net: n.net, ..Node::default() };
            }
            SiteChange::SetSwitch { entity, on } => self.nodes.get_mut(&entity).unwrap().on = on,
            SiteChange::Take { entity, item, amount } => {
                let n = self.nodes.get_mut(&entity).unwrap();
                let product = amount.min(count(&n.output, item));
                if product > 0 {
                    less(&mut n.output, item, product);
                }
                if amount > product {
                    less(&mut n.input, item, amount - product);
                }
                out = vec![Stack { item, amount }];
            }
            SiteChange::Put { entity, item, amount } => {
                more(&mut self.nodes.get_mut(&entity).unwrap().input, item, amount);
                self.flow(item).put += u64::from(amount);
            }
        }
        for s in &out {
            self.flow(s.item).taken += u64::from(s.amount);
        }
        out
    }

    pub fn contents(&self, entity: EntityId) -> Vec<Stack> {
        let mut bag = Bag::new();
        if let Some(b) = self.belts.get(&entity) {
            b.items.iter().for_each(|(i, _)| more(&mut bag, *i, 1));
        }
        if let Some(n) = self.nodes.get(&entity) {
            n.input.iter().chain(&n.output).for_each(|(i, c)| more(&mut bag, *i, *c));
            if n.left.is_some() || n.blocked {
                self.job(n).iter().flat_map(|j| &j.0).for_each(|(i, per)| more(&mut bag, *i, *per));
            }
        }
        bag.into_iter().map(|(item, amount)| Stack { item, amount }).collect()
    }

    pub fn belt_items(&self, entity: EntityId) -> Vec<(ItemId, u32)> {
        self.belts.get(&entity).map_or(vec![], |b| b.items.clone())
    }

    pub fn entities(&self) -> Vec<EntityId> {
        self.nodes.keys().chain(self.belts.keys()).chain(self.shafts.keys()).copied().collect()
    }

    pub fn view(&self, entity: EntityId) -> Option<View> {
        let n = self.nodes.get(&entity)?;
        let mut bag = n.input.clone();
        n.output.iter().for_each(|(i, c)| more(&mut bag, *i, *c));
        let job = self.job(n);
        let all = match (&job, n.burning) {
            (Some(j), _) => j.2 * 100,
            (None, Some(item)) => {
                i64::from(self.machine(n).unwrap().fuels.iter().find(|f| f.item == item).unwrap().ticks)
            }
            _ => 1,
        };
        let progress = if n.blocked { Some(1000) } else { n.left.map(|l| ((all - l) * 1000 / all) as u16) };
        let watts = job.as_ref().map_or(self.machine(n).map_or(0, |m| m.power_w), |j| j.4);
        let power_pct = if watts == 0 { 100 } else { n.net.map_or(0, |x| x.0) };
        Some(View {
            recipe: n.recipe,
            on: n.on,
            inside: bag.into_iter().map(|(item, amount)| Stack { item, amount }).collect(),
            progress,
            power_pct,
            state: self.state(n, power_pct),
        })
    }

    fn state(&self, n: &Node, power_pct: u8) -> State {
        let Some(m) = self.machine(n) else { return State::Rests };
        let busy = n.left.is_some() || n.blocked;
        match m.kind {
            MachineKind::Crafter | MachineKind::Extractor => {
                if !n.on {
                    return State::SwitchedOff;
                }
                let Some((inputs, outputs, ..)) = self.job(n) else { return State::NoRecipe };
                let room = |(i, per): &(ItemId, u32)| count(&n.output, *i) + per <= self.stack(*i).max(2 * per);
                if n.blocked && !outputs.iter().all(room) {
                    State::OutputFull
                } else if power_pct == 0 {
                    State::NoPower
                } else if busy || inputs.iter().all(|(i, per)| count(&n.input, *i) >= *per) {
                    State::Runs
                } else {
                    State::WaitsForInput
                }
            }
            MachineKind::Generator if !n.on => State::SwitchedOff,
            MachineKind::Generator if m.fuels.is_empty() => State::Runs,
            MachineKind::Generator if !busy && n.input.is_empty() => State::WaitsForInput,
            MachineKind::Generator if n.net.is_some_and(|x| x.1) => State::Runs,
            _ => State::Rests,
        }
    }
}
