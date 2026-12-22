//! The rules of a factory once more, written as plainly as possible: every tick moves
//! every item, lets every machine work and asks everybody. It also decides by itself which
//! changes are allowed.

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
    /// Inputs in the run being worked on.
    taken: Bag,
    /// What a change of the content left without a use.
    parked: Bag,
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
    pipes: BTreeMap<EntityId, (PortRef, PortRef)>,
    /// Ends of shafts that came or went since the last tick.
    touched: BTreeSet<EntityId>,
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
    if n > 0 {
        *bag.entry(item).or_default() += n;
    }
}

/// What hangs together, by pairs that do.
fn joined<T: Ord + Copy>(pairs: impl Iterator<Item = [T; 2]>) -> Vec<BTreeSet<T>> {
    let mut groups: Vec<BTreeSet<T>> = vec![];
    for pair in pairs {
        let mut joined = BTreeSet::from(pair);
        groups.retain(|n| {
            let apart = n.is_disjoint(&joined);
            if !apart {
                joined.extend(n);
            }
            apart
        });
        groups.push(joined);
    }
    groups
}

/// Everybody's share by weight, rounded down; then one more for the first ones who have any
/// weight, until nothing is left.
fn by_weight(total: u32, list: &[(EntityId, u32)]) -> impl Iterator<Item = (EntityId, u32)> {
    let all: u64 = list.iter().map(|l| u64::from(l.1)).sum();
    let share = |w: u32| (u64::from(total) * u64::from(w)).checked_div(all).unwrap_or(0) as u32;
    let mut left = total - list.iter().map(|l| share(l.1)).sum::<u32>();
    let mut shares = vec![];
    for (e, w) in list {
        let extra = left.min(1).min(*w);
        left -= extra;
        shares.push((*e, share(*w) + extra));
    }
    shares.into_iter()
}

impl Slow {
    pub fn new(content: &Content) -> Self {
        Self {
            content: content.clone(),
            now: 0,
            nodes: BTreeMap::new(),
            belts: BTreeMap::new(),
            shafts: BTreeMap::new(),
            pipes: BTreeMap::new(),
            touched: BTreeSet::new(),
            flows: BTreeMap::new(),
        }
    }

    fn machine(&self, n: &Node) -> Option<&Machine> {
        n.machine.and_then(|m| self.content.machine(m))
    }
    fn stack(&self, item: ItemId) -> u32 {
        self.content.items[usize::from(item.0)].stack
    }
    /// So much of an item fits; `ticks` for a run that needs or makes `per`.
    fn limit(&self, (item, per): (ItemId, u32), ticks: i64) -> u32 {
        let runs = if self.solid(item) { 2 } else { 2.max(1 + 40u32.div_ceil(ticks.max(1) as u32)) };
        self.stack(item).max(runs * per)
    }
    fn flow(&mut self, item: ItemId) -> &mut Flows {
        self.flows.entry(item).or_default()
    }

    /// Inputs, outputs, work of a run, work of a tick at 100%, watts.
    fn job(&self, n: &Node) -> Option<(Amounts, Amounts, i64, i64, u32)> {
        let m = self.machine(n)?;
        if let Some(d) = n.deposit {
            let speed = i64::from(m.extract_per_min) * i64::from(d.purity_pct);
            // Fast ones bring up several in one run.
            let per = (speed as u32).div_ceil(1200 * 100).max(1);
            return Some((vec![], vec![(d.item, per)], i64::from(per) * 1200 * 100, speed, m.power_w));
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
        self.reweigh_touched();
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
        let mut mains = joined(self.pipes.values().map(|(a, b)| [self.spot(*a), self.spot(*b)]));
        mains.sort();
        for main in mains {
            if u64::from(main.first().unwrap().entity.0) % 20 == self.now % 20 {
                self.share_out(&main);
            }
        }
    }

    fn is_tank(&self, n: &Node) -> bool {
        self.machine(n).is_some_and(|m| m.kind == MachineKind::Storage && m.slots == 0 && m.tank_l > 0)
    }

    fn is_cross(&self, n: &Node) -> bool {
        n.transport.is_some_and(|t| self.content.transport(t).unwrap().kind == TransportKind::PipeCross)
    }

    /// All openings of a tank are one, and those of a cross.
    fn spot(&self, p: PortRef) -> PortRef {
        let n = &self.nodes[&p.entity];
        PortRef { port: if self.is_tank(n) || self.is_cross(n) { 0 } else { p.port }, ..p }
    }

    /// The liquid that comes out of this opening.
    fn comes_out(&self, p: PortRef) -> Option<ItemId> {
        let n = &self.nodes[&p.entity];
        let ports = &self.machine(n)?.ports;
        let outs = (0..ports.len()).filter(|i| ports[*i].kind == PortKind::Pipe && ports[*i].flow == Flow::Out);
        let mine = outs.clone().position(|i| i == usize::from(p.port))?;
        let mut liquids = self.job(n)?.1.into_iter().filter(|(i, _)| !self.solid(*i));
        assert!(liquids.clone().count() <= outs.count(), "this test knows one liquid per opening");
        liquids.nth(mine).map(|l| l.0)
    }

    /// The liquid in the tanks that hang together with this opening.
    fn stored(&self, p: PortRef) -> Option<ItemId> {
        let spot = self.spot(p);
        let mains = joined(self.pipes.values().map(|(a, b)| [self.spot(*a), self.spot(*b)]));
        let main = mains.into_iter().find(|m| m.contains(&spot)).unwrap_or(BTreeSet::from([spot]));
        let found = self.in_tanks(&main).next();
        found.map(|(item, _)| item)
    }

    fn in_tanks<'a>(&'a self, main: &'a BTreeSet<PortRef>) -> impl Iterator<Item = (ItemId, u32)> + 'a {
        let tanks = main.iter().map(|p| &self.nodes[&p.entity]).filter(|n| self.is_tank(n));
        tanks.flat_map(|n| n.input.iter().map(|(i, c)| (*i, *c)))
    }

    /// What goes with one piece of this fuel.
    fn with_fuel(m: &Machine, f: &Fuel) -> Amounts {
        m.needs.iter().map(|(i, per_min)| (*i, (per_min * f.ticks).div_ceil(1200))).collect()
    }

    /// The fuel that a generator can burn next.
    fn next_fuel<'a>(m: &'a Machine, n: &Node) -> Option<&'a Fuel> {
        let enough = |f: &&Fuel| Self::with_fuel(m, f).iter().all(|a| count(&n.input, a.0) >= a.1);
        m.fuels.iter().filter(|f| count(&n.input, f.item) > 0).filter(enough).min_by_key(|f| f.item)
    }

    /// Room for this liquid.
    fn lacks(&self, e: EntityId, item: ItemId) -> u32 {
        let n = &self.nodes[&e];
        let m = self.machine(n).unwrap();
        let limit = match m.kind {
            MachineKind::Generator => {
                let need = || {
                    let most = m.fuels.iter().flat_map(|f| Self::with_fuel(m, f)).filter(|a| a.0 == item).max()?;
                    Some(self.limit(most, m.fuels.iter().map(|f| i64::from(f.ticks)).min()?))
                };
                let fuel = m.fuels.iter().find(|f| f.item == item);
                fuel.map(|f| self.limit((item, 1), i64::from(f.ticks))).or_else(need)
            }
            _ => self.job(n).and_then(|j| j.0.iter().find(|i| i.0 == item).map(|i| self.limit(*i, j.2))),
        };
        limit.unwrap_or(0).saturating_sub(count(&n.input, item))
    }

    /// One second of everything that hangs together.
    fn share_out(&mut self, main: &BTreeSet<PortRef>) {
        let stored = self.in_tanks(main).next().map(|t| t.0);
        // With empty tanks: the first liquid that is there and can go somewhere.
        let useful = |p: &PortRef| {
            let item = self.comes_out(*p).filter(|i| count(&self.nodes[&p.entity].output, *i) > 0)?;
            let goes = |q: &PortRef| {
                let n = &self.nodes[&q.entity];
                let Some(m) = self.machine(n) else { return false };
                let port = m.ports[usize::from(q.port)];
                self.is_tank(n) || (port.flow == Flow::In && self.lacks(q.entity, item) > 0)
            };
            main.iter().any(goes).then_some(item)
        };
        let Some(item) = stored.or_else(|| main.iter().find_map(useful)) else { return };
        let (mut takers, mut waste, mut wells, mut tanks) = (vec![], vec![], vec![], vec![]);
        for p in main {
            let n = &self.nodes[&p.entity];
            // A cross holds nothing.
            let Some(m) = self.machine(n) else { continue };
            if self.is_tank(n) {
                tanks.push((p.entity, m.tank_l));
            } else if m.ports[usize::from(p.port)].flow == Flow::In {
                if takers.last().is_none_or(|t: &(EntityId, u32)| t.0 != p.entity) {
                    takers.push((p.entity, self.lacks(p.entity, item)));
                }
            } else if self.comes_out(*p) == Some(item) {
                if n.deposit.is_some() { &mut wells } else { &mut waste }.push((p.entity, count(&n.output, item)));
            }
        }
        let sum = |list: &[(EntityId, u32)]| list.iter().map(|l| l.1).sum::<u32>();
        let all_in_tanks: u32 = self.in_tanks(main).map(|t| t.1).sum();
        let room = |up_to: u32, level: u32| up_to.saturating_sub(level);

        // Takers get waste first, then what tanks have too much of, then from wells, then from
        // tanks. The rest goes into tanks.
        let up_to = if waste.is_empty() { sum(&tanks) } else { sum(&tanks) / 2 };
        let mut thirst = sum(&takers);
        let mut drink = |there: u32| {
            let n = there.min(thirst);
            thirst -= n;
            n
        };
        let used_waste = drink(sum(&waste));
        let too_much = drink(room(all_in_tanks, up_to));
        let used_wells = drink(sum(&wells));
        let used_tanks = too_much + drink(all_in_tanks - too_much);
        let mut level = all_in_tanks - used_tanks;
        let more_waste = (sum(&waste) - used_waste).min(room(sum(&tanks), level));
        level += more_waste;
        let more_wells = (sum(&wells) - used_wells).min(room(up_to, level));
        level += more_wells;

        for (e, n) in by_weight(used_waste + used_wells + used_tanks, &takers) {
            more(&mut self.nodes.get_mut(&e).unwrap().input, item, n);
        }
        for (e, n) in by_weight(used_waste + more_waste, &waste).chain(by_weight(used_wells + more_wells, &wells)) {
            less(&mut self.nodes.get_mut(&e).unwrap().output, item, n);
        }
        for (e, n) in by_weight(level, &tanks) {
            self.nodes.get_mut(&e).unwrap().input = [(item, n)].into_iter().filter(|i| i.1 > 0).collect();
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
                if let Some(fuel) = Self::next_fuel(&m, n).filter(|_| wanted && n.burning.is_none()) {
                    less(&mut n.input, fuel.item, 1);
                    self.flow(fuel.item).burnt += 1;
                    for (item, amount) in Self::with_fuel(&m, fuel) {
                        less(&mut n.input, item, amount);
                        self.flow(item).used += u64::from(amount);
                    }
                    n.burning = Some(fuel.item);
                    n.left = Some(i64::from(fuel.ticks));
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
                let Some((inputs, outputs, ticks, speed, watts)) = self.job(n) else { return };
                let mut extra = 0;
                if let Some(left) = n.left.filter(|l| *l <= 0) {
                    extra = -left;
                    n.left = None;
                    n.blocked = true;
                }
                if n.blocked && outputs.iter().all(|o| count(&n.output, o.0) + o.1 <= self.limit(*o, ticks / speed)) {
                    std::mem::take(&mut n.taken).iter().for_each(|(i, c)| self.flow(*i).used += u64::from(*c));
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
                    n.taken = inputs.iter().copied().collect();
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
                    let solids = outputs.iter().filter(|o| self.solid(o.0));
                    let mine = solids.enumerate().filter(|(i, _)| i % outs.len() == k).map(|(_, o)| o.0);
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
        if self.is_tank(n) {
            return 0;
        }
        let full = n.input.iter().filter(|(i, _)| **i != item).map(|(i, c)| c.div_ceil(self.stack(*i))).sum::<u32>();
        (u32::from(self.machine(n).unwrap().slots) - full) * self.stack(item) - count(&n.input, item)
    }

    /// Every group of nodes joined by shafts.
    fn nets(&self) -> Vec<BTreeSet<EntityId>> {
        let mut nets = joined(self.shafts.values().map(|(a, b)| [a.entity, b.entity]));
        nets.retain(|n| n.len() > 1);
        nets
    }

    fn weigh(&mut self, net: &BTreeSet<EntityId>) {
        let (mut supply, mut demand) = (0u64, 0u64);
        for e in net {
            let n = &self.nodes[e];
            let Some(m) = self.machine(n).filter(|_| n.on) else { continue };
            if m.kind == MachineKind::Generator {
                let runs = m.source != Some(Source::Fuel) || n.burning.is_some() || Self::next_fuel(m, n).is_some();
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

    fn reweigh_touched(&mut self) {
        let ends = std::mem::take(&mut self.touched);
        for e in &ends {
            if let Some(n) = self.nodes.get_mut(e) {
                n.net = None;
            }
        }
        for net in self.nets().iter().filter(|n| !n.is_disjoint(&ends)) {
            self.weigh(net);
        }
    }

    fn solid(&self, item: ItemId) -> bool {
        self.content.item(item).is_some_and(|i| i.form == Form::Solid)
    }

    fn gas(&self, item: ItemId) -> bool {
        self.content.item(item).is_none_or(|i| i.form == Form::Gas)
    }

    /// Can a new line of this kind end here?
    fn is_open(&self, port: PortRef, kind: PortKind, flow: Option<Flow>) -> bool {
        let Some(n) = self.nodes.get(&port.entity) else { return false };
        let ports = match n.transport {
            Some(t) => &self.content.transport(t).unwrap().ports,
            None => &self.machine(n).unwrap().ports,
        };
        let right =
            ports.get(usize::from(port.port)).is_some_and(|p| p.kind == kind && flow.is_none_or(|f| p.flow.fits(f)));
        let mut lines = self.shafts.values().chain(self.pipes.values());
        right && self.belt_at(port).is_none() && !lines.any(|(a, b)| *a == port || *b == port)
    }

    /// Is this change allowed right now?
    pub fn allows(&self, change: &SiteChange) -> bool {
        let c = &self.content;
        let new = |e: &EntityId| !self.entities().contains(e);
        match change {
            SiteChange::AddMachine { entity, kind, deposit } => {
                let Some(m) = c.machine(*kind) else { return false };
                let place = match deposit {
                    None => m.kind != MachineKind::Extractor,
                    Some(d) => {
                        m.kind == MachineKind::Extractor
                            && (1..=1000).contains(&d.purity_pct)
                            && !self.gas(d.item)
                            && m.extracts.iter().any(|r| c.resource(*r).unwrap().item == d.item)
                    }
                };
                let needs =
                    m.needs.is_empty() || m.kind == MachineKind::Generator && m.needs.iter().all(|a| !self.solid(a.0));
                new(entity) && place && needs && m.fuels.iter().all(|f| f.leaves.is_empty())
            }
            SiteChange::AddJunction { entity, kind } => {
                use TransportKind::*;
                let known = |t: &Transport| matches!(t.kind, Splitter | Merger | Gearbox | PipeCross) && !t.priority;
                new(entity) && c.transport(*kind).is_some_and(known)
            }
            SiteChange::AddBelt { entity, kind, from, to, travel, gap } => {
                let is_belt = |t: &Transport| matches!(t.kind, TransportKind::Belt | TransportKind::Lift);
                new(entity)
                    && c.transport(*kind).is_some_and(|t| is_belt(t) && t.gap_ticks == *gap)
                    && (*gap..=100_000).contains(travel)
                    && self.is_open(*from, PortKind::Belt, Some(Flow::Out))
                    && self.is_open(*to, PortKind::Belt, Some(Flow::In))
            }
            SiteChange::AddShaft { entity, kind, a, b } => {
                new(entity)
                    && c.transport(*kind).is_some_and(|t| t.kind == TransportKind::Shaft)
                    && a != b
                    && [a, b].iter().all(|p| self.is_open(**p, PortKind::Shaft, None))
            }
            SiteChange::AddPipe { entity, kind, from, to } => {
                new(entity)
                    && c.transport(*kind).is_some_and(|t| t.kind == TransportKind::Pipe)
                    && self.is_open(*from, PortKind::Pipe, Some(Flow::Out))
                    && self.is_open(*to, PortKind::Pipe, Some(Flow::In))
                    && from != to
                    && self.stored(*from).zip(self.stored(*to)).is_none_or(|(a, b)| a == b)
            }
            SiteChange::Remove { entity } => {
                let belts = self.belts.values().map(|b| (b.from, b.to));
                let mut lines = belts.chain(self.shafts.values().chain(self.pipes.values()).copied());
                !new(entity) && !lines.any(|(a, b)| a.entity == *entity || b.entity == *entity)
            }
            SiteChange::SetRecipe { entity, recipe } => {
                let Some(n) = self.nodes.get(entity) else { return false };
                let crafter = self.machine(n).is_some_and(|m| m.kind == MachineKind::Crafter && m.needs.is_empty());
                let fits = |r: &Recipe| {
                    r.machines.contains(&n.machine.unwrap())
                        && r.inputs.iter().chain(&r.outputs).all(|(i, _)| !self.gas(*i))
                };
                crafter && recipe.is_none_or(|r| c.recipe(r).is_some_and(fits))
            }
            SiteChange::SetSwitch { entity, .. } => {
                use MachineKind::*;
                let kind = self.nodes.get(entity).and_then(|n| self.machine(n)).map(|m| m.kind);
                matches!(kind, Some(Extractor | Crafter | Generator))
            }
            SiteChange::Take { entity, item, amount } => {
                let Some(n) = self.nodes.get(entity) else { return false };
                let have: u32 = [&n.parked, &n.output, &n.input].iter().map(|b| count(b, *item)).sum();
                self.solid(*item) && (1..=have).contains(amount)
            }
            SiteChange::Put { entity, item, amount } => {
                let Some(n) = self.nodes.get(entity) else { return false };
                let Some(m) = self.machine(n).filter(|_| self.solid(*item)) else { return false };
                let per = match m.kind {
                    MachineKind::Storage => return (1..=self.room(n, *item)).contains(amount),
                    MachineKind::Generator => m.fuels.iter().find(|f| f.item == *item).map(|_| 1),
                    _ => self.job(n).and_then(|j| j.0.iter().find(|i| i.0 == *item).map(|i| i.1)),
                };
                let limit = per.map_or(0, |per| self.stack(*item).max(2 * per));
                (1..=limit.saturating_sub(count(&n.input, *item))).contains(amount)
            }
        }
    }

    /// The content changes under a running factory. Belts stay as they were built.
    pub fn new_content(&mut self, content: &Content) {
        self.content = content.clone();
        for (e, mut n) in self.nodes.clone() {
            let Some(m) = self.machine(&n) else { continue };
            if m.kind == MachineKind::Generator {
                let time = |i: ItemId| m.fuels.iter().find(|f| f.item == i).map(|f| i64::from(f.ticks));
                n.burning = n.burning.filter(|i| time(*i).is_some());
                n.left = n.burning.and_then(time).zip(n.left).map(|(all, left)| left.min(all));
                let needed = |i: ItemId| time(i).is_some() || m.needs.iter().any(|a| a.0 == i);
                let (keep, park): (Bag, Bag) = n.input.iter().partition(|(i, _)| needed(**i));
                n.input = keep;
                self.park(&mut n.parked, park);
            }
            if let Some(r) = n.recipe {
                let r = content.recipe(r).unwrap();
                let known = |bag: &Bag, list: &Amounts| bag.keys().all(|i| list.iter().any(|a| a.0 == *i));
                if r.machines.contains(&n.machine.unwrap())
                    && known(&n.input, &r.inputs)
                    && known(&n.taken, &r.inputs)
                    && known(&n.output, &r.outputs)
                {
                    n.left = n.left.map(|l| l.min(i64::from(r.ticks) * 100));
                } else {
                    let mut parked = n.parked.clone();
                    [n.input, n.taken, n.output].into_iter().for_each(|bag| self.park(&mut parked, bag));
                    n = Node { machine: n.machine, on: n.on, net: n.net, parked, ..Node::default() };
                }
            }
            self.nodes.insert(e, n);
        }
    }

    /// Nobody could take liquids out, so they are lost.
    fn park(&mut self, parked: &mut Bag, bag: Bag) {
        for (i, c) in bag {
            if self.solid(i) {
                more(parked, i, c);
            } else {
                self.flow(i).used += u64::from(c);
            }
        }
    }

    /// How many pieces are parked, and how many runs go on with other amounts than now.
    pub fn leftovers(&self) -> (u64, u64) {
        let parked = self.nodes.values().flat_map(|n| n.parked.values()).map(|c| u64::from(*c)).sum();
        let old = |n: &&Node| !n.taken.is_empty() && self.job(n).is_some_and(|j| n.taken != j.0.into_iter().collect());
        (parked, self.nodes.values().filter(old).count() as u64)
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
                self.touched.extend([a.entity, b.entity]);
            }
            SiteChange::AddPipe { entity, from, to, .. } => {
                self.pipes.insert(entity, (from, to));
            }
            SiteChange::Remove { entity } => {
                out = self.empty(entity);
                self.pipes.remove(&entity);
                self.nodes.remove(&entity);
                self.belts.remove(&entity);
                if let Some((a, b)) = self.shafts.remove(&entity) {
                    self.touched.extend([a.entity, b.entity]);
                }
            }
            SiteChange::SetRecipe { entity, recipe } => {
                out = self.empty(entity);
                let n = self.nodes.get_mut(&entity).unwrap();
                *n = Node { machine: n.machine, recipe, on: n.on, net: n.net, ..Node::default() };
            }
            SiteChange::SetSwitch { entity, on } => {
                self.nodes.get_mut(&entity).unwrap().on = on;
                self.touched.insert(entity);
            }
            SiteChange::Take { entity, item, amount } => {
                let n = self.nodes.get_mut(&entity).unwrap();
                let mut left = amount;
                for bag in [&mut n.parked, &mut n.output, &mut n.input] {
                    let here = left.min(count(bag, item));
                    if here > 0 {
                        less(bag, item, here);
                    }
                    left -= here;
                }
                assert_eq!(left, 0);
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

    /// What a player gets out of it. Liquids are lost.
    fn empty(&mut self, entity: EntityId) -> Vec<Stack> {
        for s in self.everything(entity).into_iter().filter(|s| !self.solid(s.item)).collect::<Vec<_>>() {
            self.flow(s.item).used += u64::from(s.amount);
        }
        self.contents(entity)
    }

    pub fn contents(&self, entity: EntityId) -> Vec<Stack> {
        self.everything(entity).into_iter().filter(|s| self.solid(s.item)).collect()
    }

    fn everything(&self, entity: EntityId) -> Vec<Stack> {
        let mut bag = Bag::new();
        if let Some(b) = self.belts.get(&entity) {
            b.items.iter().for_each(|(i, _)| more(&mut bag, *i, 1));
        }
        if let Some(n) = self.nodes.get(&entity) {
            let all = n.input.iter().chain(&n.output).chain(&n.parked).chain(&n.taken);
            all.for_each(|(i, c)| more(&mut bag, *i, *c));
        }
        bag.into_iter().map(|(item, amount)| Stack { item, amount }).collect()
    }

    pub fn belt_items(&self, entity: EntityId) -> Vec<(ItemId, u32)> {
        self.belts.get(&entity).map_or(vec![], |b| b.items.clone())
    }

    pub fn entities(&self) -> Vec<EntityId> {
        let lines = self.shafts.keys().chain(self.pipes.keys());
        self.nodes.keys().chain(self.belts.keys()).chain(lines).copied().collect()
    }

    /// Is this an engine that needs more than its fuel?
    pub fn needs_more(&self, entity: EntityId) -> bool {
        self.nodes.get(&entity).and_then(|n| self.machine(n)).is_some_and(|m| !m.needs.is_empty())
    }

    pub fn view(&self, entity: EntityId) -> Option<View> {
        let n = self.nodes.get(&entity)?;
        let mut bag = n.input.clone();
        n.output.iter().chain(&n.parked).for_each(|(i, c)| more(&mut bag, *i, *c));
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
                let Some((inputs, outputs, ticks, speed, _)) = self.job(n) else { return State::NoRecipe };
                let room = |o: &(ItemId, u32)| count(&n.output, o.0) + o.1 <= self.limit(*o, ticks / speed);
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
            MachineKind::Generator if !busy && Self::next_fuel(m, n).is_none() => State::WaitsForInput,
            MachineKind::Generator if n.net.is_some_and(|x| x.1) => State::Runs,
            _ => State::Rests,
        }
    }
}
