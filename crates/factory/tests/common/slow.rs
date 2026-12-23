//! The rules of a factory once more, written as plainly as possible: every tick moves
//! every item, lets every machine work and asks everybody. It also decides by itself which
//! changes are allowed.

use ff_api::*;
use ff_content::*;
use ff_factory::{Flows, Power, State, View};
use std::collections::{BTreeMap, BTreeSet};

type Bag = BTreeMap<ItemId, u32>;

#[derive(Clone)]
struct Belt {
    kind: TransportId,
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
    /// In percent.
    speed: u8,
    /// How many tiers have been bought, and whether the key part of the last one is in.
    tier: usize,
    part: bool,
    /// In the slots, and the runs since the last free one.
    parts: [Option<ItemId>; 6],
    runs: u32,
    /// Pieces of a fuel that have burnt since it last left this.
    burnt_since: BTreeMap<(ItemId, ItemId), u32>,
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
    /// For each exit: when it got its last item, what waits there, and what it lets through.
    served: Vec<i64>,
    held: Vec<Option<ItemId>>,
    post: bool,
    filters: Vec<Filter>,
    given: Vec<u8>,
    /// Percent of power, and whether anybody draws power; without a network `None`.
    net: Option<(u8, bool)>,
    team: TeamId,
    /// Seconds with too little power, and whether the pin is broken; the same in all of a
    /// network.
    strain: u32,
    broken: bool,
}

type Bags = BTreeMap<PortRef, u32>;

struct Tree {
    main: Vec<PortRef>,
    /// From the roots outwards.
    order: Vec<PortRef>,
    behind: BTreeMap<PortRef, Vec<(PortRef, u32)>>,
}

impl Tree {
    fn holds(&self, moving: &BTreeMap<PortRef, (u32, u32)>) -> bool {
        let mut over: BTreeMap<PortRef, i64> = BTreeMap::new();
        for p in self.order.iter().rev() {
            let (out, into) = moving.get(p).copied().unwrap_or_default();
            let mut sum = i64::from(out) - i64::from(into);
            for (b, rate) in self.behind.get(p).into_iter().flatten() {
                if over[b].unsigned_abs() > u64::from(*rate) {
                    return false;
                }
                sum += over[b];
            }
            over.insert(*p, sum);
        }
        true
    }

    /// From those who give to those who take through what is still free; takes away what
    /// went. `net` is what has gone towards the root from each spot.
    fn pass(&self, give: &mut Bags, take: &mut Bags, net: &mut BTreeMap<PortRef, i64>) {
        let of = |bags: &Bags, p: &PortRef| bags.get(p).copied().unwrap_or(0);
        let passes = |can: (u32, u32), rate: u32, used: i64| {
            let met = can.0.min(can.1);
            let free = |used: i64| (i64::from(rate) - used).max(0) as u32;
            ((can.0 - met).min(free(used)), (can.1 - met).min(free(-used)))
        };
        let used = |net: &BTreeMap<PortRef, i64>, p: &PortRef| net.get(p).copied().unwrap_or(0);
        let mut can: BTreeMap<PortRef, (u32, u32)> = BTreeMap::new();
        for p in self.order.iter().rev() {
            let mut sum = (of(give, p), of(take, p));
            for (b, rate) in self.behind.get(p).into_iter().flatten() {
                let up = passes(can[b], *rate, used(net, b));
                sum = (sum.0 + up.0, sum.1 + up.1);
            }
            can.insert(*p, sum);
        }
        let mut asked: BTreeMap<PortRef, (u32, u32)> = BTreeMap::new();
        let mut done: BTreeMap<PortRef, (u32, u32)> = BTreeMap::new();
        for p in &self.order {
            let from_root = asked.get(p).copied().unwrap_or_default();
            let met = can[p].0.min(can[p].1);
            let kids: Vec<_> = self
                .behind
                .get(p)
                .into_iter()
                .flatten()
                .map(|(b, rate)| (*b, passes(can[b], *rate, used(net, b))))
                .collect();
            *net.entry(*p).or_default() += i64::from(from_root.0) - i64::from(from_root.1);
            let shared = |total: u32, mine: u32, theirs: Vec<u32>| -> Vec<u32> {
                let list: Vec<_> = std::iter::once(mine).chain(theirs).map(|w| (EntityId(0), w)).collect();
                by_weight(total, &list).map(|s| s.1).collect()
            };
            let gives = shared(met + from_root.0, of(give, p), kids.iter().map(|k| k.1 .0).collect());
            let takes = shared(met + from_root.1, of(take, p), kids.iter().map(|k| k.1 .1).collect());
            done.insert(*p, (gives[0], takes[0]));
            for (i, kid) in kids.iter().enumerate() {
                asked.insert(kid.0, (gives[i + 1], takes[i + 1]));
            }
        }
        // A second entrance of a machine brings nothing of its own.
        for p in &self.main {
            let went = done.get(p).copied().unwrap_or_default();
            if let Some(n) = give.get_mut(p) {
                *n -= went.0;
            }
            if let Some(n) = take.get_mut(p) {
                *n -= went.1;
            }
        }
    }
}

#[derive(Clone)]
pub struct Slow {
    content: Content,
    now: u64,
    nodes: BTreeMap<EntityId, Node>,
    belts: BTreeMap<EntityId, Belt>,
    shafts: BTreeMap<EntityId, (PortRef, PortRef)>,
    pipes: BTreeMap<EntityId, (PortRef, PortRef)>,
    /// What each pipe carries in a second.
    rates: BTreeMap<EntityId, u32>,
    /// Ends of shafts that came or went since the last tick.
    touched: BTreeSet<EntityId>,
    online: BTreeSet<TeamId>,
    /// Of each crafter and extractor, for every tick since it has its recipe: did it work?
    worked: BTreeMap<EntityId, Vec<bool>>,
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

/// Ticks of a run at 250% in the best tier.
fn quickest(m: &Machine, ticks: i64, rate: i64) -> i64 {
    let best = m.tiers.iter().map(|t| i64::from(t.speed_pct)).max().unwrap_or(100).max(100);
    ticks * 10_000 / (rate * 250 * best)
}

/// The ports of a junction at which goods leave.
fn outs(t: &Transport) -> impl Iterator<Item = u8> + '_ {
    let ports = (0u8..).zip(&t.ports);
    ports.filter(|(_, p)| p.kind == PortKind::Belt && p.flow == Flow::Out).map(|(i, _)| i)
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
            rates: BTreeMap::new(),
            touched: BTreeSet::new(),
            online: BTreeSet::new(),
            worked: BTreeMap::new(),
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

    /// Inputs, outputs, ticks of a run, what a tick counts for at 100%, watts at this speed.
    fn job(&self, n: &Node) -> Option<(Amounts, Amounts, i64, i64, u32)> {
        let m = self.machine(n)?;
        if let Some(d) = n.deposit {
            // Whole pieces of one tick at 250% and of the best tier, rounded up.
            let rate = i64::from(m.extract_per_min) * i64::from(d.purity_pct);
            let best = m.tiers.iter().map(|t| i64::from(t.speed_pct)).max().unwrap_or(100).max(100);
            let pieces = ((rate * 250 * best + 1_199_999_999) / 1_200_000_000).max(1);
            return Some((
                vec![],
                vec![(d.item, pieces as u32)],
                pieces * 1200 * 100,
                rate,
                self.watts(n, m, m.power_w),
            ));
        }
        let r = self.content.recipe(n.recipe?)?;
        let watts = self.watts(n, m, r.power_w.unwrap_or(m.power_w));
        Some((r.inputs.clone(), r.outputs.clone(), i64::from(r.ticks), 1, watts))
    }

    /// Speed and power of its tier. The key part of the last tier may be missing.
    fn percent(&self, n: &Node) -> (u32, u32) {
        let Some(m) = self.machine(n) else { return (100, 100) };
        let mut counts =
            m.tiers[..n.tier].iter().enumerate().filter(|(i, t)| i + 1 < n.tier || n.part || t.key_part.is_none());
        let (mut speed, mut power) = counts.next_back().map_or((100, 100), |(_, t)| (t.speed_pct, t.power_pct));
        for part in self.working_parts(n) {
            speed = (speed * part.speed_pct / 100).max(1);
            power = (power * part.power_pct).div_ceil(100);
        }
        (speed, power)
    }

    /// The parts that don't sleep.
    fn working_parts(&self, n: &Node) -> Vec<&SlotPart> {
        let Some(m) = self.machine(n) else { return vec![] };
        let missing = n.tier > 0 && !n.part && m.tiers.get(n.tier - 1).is_some_and(|t| t.key_part.is_some());
        let tier = n.tier.min(m.tiers.len()) - usize::from(missing);
        let inside = n.parts.iter().flatten().filter_map(|i| self.content.part(*i));
        let awake = |p: &&SlotPart| p.fits.iter().any(|f| Some(f.0) == n.machine && usize::from(f.1) <= tier);
        inside.filter(awake).collect()
    }

    fn free_every(&self, n: &Node) -> u32 {
        let each = self.working_parts(n).into_iter().map(|p| u32::from(p.free_run_every));
        each.filter(|e| *e > 0).min().unwrap_or(0)
    }

    /// What a new grade or new parts make of the setting and of the count of runs.
    fn refit(&mut self, entity: EntityId) {
        let mut n = self.nodes[&entity].clone();
        if let Some(most) = self.fastest(&n) {
            n.speed = n.speed.min(most);
        }
        let every = self.free_every(&n);
        n.runs = if every == 0 { 0 } else { n.runs.min(every - 1) };
        let has_inputs = n.recipe.and_then(|r| self.content.recipe(r)).is_some_and(|r| !r.inputs.is_empty());
        if every == 0 && n.deposit.is_none() && has_inputs && n.taken.is_empty() {
            (n.left, n.blocked) = (None, false);
        }
        self.nodes.insert(entity, n);
    }

    /// The line through the two points of the curve around this speed.
    fn watts(&self, n: &Node, m: &Machine, plain: u32) -> u32 {
        let speed = n.speed;
        let watts = (plain * self.percent(n).1).div_ceil(100);
        let points: Vec<(i64, i64)> = m.speed_curve.iter().map(|(x, y)| (i64::from(*x), i64::from(*y))).collect();
        let x = i64::from(speed);
        let Some(&(x1, y1)) = points.iter().find(|p| p.0 >= x) else { return watts };
        let (x0, y0) = points.iter().copied().rfind(|p| p.0 < x).unwrap_or((0, 0));
        let top = i64::from(watts) * (y0 * (x1 - x) + y1 * (x - x0));
        let bottom = 100 * (x1 - x0);
        ((top + bottom - 1) / bottom) as u32
    }

    /// The highest speed of a machine that has a speed at all.
    fn fastest(&self, n: &Node) -> Option<u8> {
        let m = self.machine(n)?;
        let works = matches!(m.kind, MachineKind::Crafter | MachineKind::Extractor) && !m.speed_curve.is_empty();
        let parts = self.working_parts(n).into_iter().map(|p| p.max_setting_pct).filter(|p| *p > 0).min();
        // The last three slots hold speed parts.
        let number = |name: &str| self.content.balance[name] as u32;
        let springs = n.parts[3..].iter().flatten().count() as u32;
        let top = m.speed_curve.last().map_or(0, |p| p.0).min(number("speed_pct_most")).min(250);
        let without = (number("speed_pct_without_parts") + number("speed_pct_per_part") * springs).min(top).max(1);
        works.then(|| parts.map_or(without, |p| without.min(p)) as u8)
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
            let job = self.job(n);
            let pace = match &job {
                _ if !n.on => 0,
                Some((.., rate, watts)) => {
                    let gain = i64::from(self.percent(n).0);
                    rate * gain
                        * i64::from(n.speed)
                        * if *watts == 0 { 100 } else { i64::from(n.net.map_or(0, |x| x.0)) }
                }
                None if n.burning.is_some() && n.net.is_some_and(|x| x.1) => i64::from(self.percent(n).1),
                None => 0,
            };
            if job.is_some() {
                self.worked.entry(*e).or_default().push(n.left.is_some() && pace > 0);
            }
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
                self.weigh(&net, 1);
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
    fn next_fuel<'a>(&self, m: &'a Machine, n: &Node) -> Option<&'a Fuel> {
        let enough = |f: &&Fuel| Self::with_fuel(m, f).iter().all(|a| count(&n.input, a.0) >= a.1);
        let room = |f: &&Fuel| {
            f.leaves.iter().all(|l| {
                let due = n.burnt_since.get(&(f.item, l.item)).copied().unwrap_or(0) + 1 >= l.per_fuel;
                !due || count(&n.output, l.item) + l.amount <= self.stack(l.item).max(l.amount * 2)
            })
        };
        m.fuels.iter().filter(|f| count(&n.input, f.item) > 0).filter(enough).filter(room).min_by_key(|f| f.item)
    }

    /// Room for this liquid.
    fn lacks(&self, e: EntityId, item: ItemId) -> u32 {
        let n = &self.nodes[&e];
        let m = self.machine(n).unwrap();
        let hungriest = m.tiers.iter().map(|t| i64::from(t.power_pct)).max().unwrap_or(100).max(100);
        let limit = match m.kind {
            MachineKind::Generator => {
                // Room for two seconds of the hungriest tier, or a stack.
                let room = |(item, per): (ItemId, u32), ticks: u32| {
                    let runs = 2.max(1 + (40 * hungriest as u32).div_ceil(ticks * 100));
                    let runs = if self.solid(item) { 2 } else { runs };
                    self.stack(item).max(runs * per)
                };
                let need = || {
                    let most = m.fuels.iter().flat_map(|f| Self::with_fuel(m, f)).filter(|a| a.0 == item).max()?;
                    Some(room(most, m.fuels.iter().map(|f| f.ticks).min()?))
                };
                let fuel = m.fuels.iter().find(|f| f.item == item);
                fuel.map(|f| room((item, 1), f.ticks)).or_else(need)
            }
            _ => self
                .job(n)
                .and_then(|j| j.0.iter().find(|i| i.0 == item).map(|i| self.limit(*i, quickest(m, j.2, j.3)))),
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

        let takers_get: Vec<_> = by_weight(used_waste + used_wells + used_tanks, &takers).collect();
        let givers: Vec<_> =
            by_weight(used_waste + more_waste, &waste).chain(by_weight(used_wells + more_wells, &wells)).collect();
        let levels: Vec<_> = by_weight(level, &tanks).collect();

        // What goes out of and into each, by the spot where its pipes are.
        let place = |e: EntityId, flow: Option<Flow>| {
            let fits = |p: &&PortRef| {
                let n = &self.nodes[&p.entity];
                let way = |f: Flow| self.machine(n).is_some_and(|m| m.ports[usize::from(p.port)].flow == f);
                p.entity == e && flow.is_none_or(way)
            };
            *main.iter().find(fits).unwrap()
        };
        let out_of = |e: EntityId| *main.iter().find(|p| p.entity == e && self.comes_out(**p) == Some(item)).unwrap();
        let before = |e: EntityId| count(&self.nodes[&e].input, item);
        let mut moving: BTreeMap<PortRef, (u32, u32)> = BTreeMap::new();
        for (e, n) in &takers_get {
            moving.entry(place(*e, Some(Flow::In))).or_default().1 += n;
        }
        for (e, n) in &givers {
            moving.entry(out_of(*e)).or_default().0 += n;
        }
        for (e, n) in &levels {
            let spot = moving.entry(place(*e, None)).or_default();
            *spot = (before(*e).saturating_sub(*n), n.saturating_sub(before(*e)));
        }

        // When the pipes can't take all that: one kind after the other through what is free.
        let tree = self.tree(main);
        if !tree.holds(&moving) {
            let by = |list: &[(EntityId, u32)], at: &dyn Fn(EntityId) -> PortRef| -> Bags {
                list.iter().map(|(e, n)| (at(*e), *n)).collect()
            };
            let mut want = by(&takers, &|e| place(e, Some(Flow::In)));
            let had = [by(&waste, &out_of), by(&wells, &out_of)];
            let [mut used, mut dug] = had.clone();
            let room = by(&tanks, &|e| place(e, None));
            let mut level: Bags = tanks.iter().map(|(e, _)| (place(*e, None), before(*e))).collect();
            let spread = |total: u32| -> Bags { by_weight(total, &tanks).map(|(e, n)| (place(e, None), n)).collect() };
            let part = spread(up_to);
            let over = |a: &Bags, b: &Bags| -> Bags {
                a.iter().map(|(p, n)| (*p, n.saturating_sub(b.get(p).copied().unwrap_or(0)))).collect()
            };
            let mut net = BTreeMap::new();

            tree.pass(&mut used, &mut want, &mut net);
            let mut too_full = over(&level, &part);
            let was = too_full.clone();
            tree.pass(&mut too_full, &mut want, &mut net);
            level = over(&level, &over(&was, &too_full));
            tree.pass(&mut dug, &mut want, &mut net);
            tree.pass(&mut level, &mut want, &mut net);
            for (from, up_to) in [(&mut used, &room), (&mut dug, &part)] {
                let mut space = over(up_to, &level);
                let was = space.clone();
                tree.pass(from, &mut space, &mut net);
                for (p, n) in over(&was, &space) {
                    *level.get_mut(&p).unwrap() += n;
                }
            }
            let even = spread(level.values().sum());
            let (mut high, mut low) = (over(&level, &even), over(&even, &level));
            let was = (high.clone(), low.clone());
            tree.pass(&mut high, &mut low, &mut net);
            for (p, n) in over(&was.0, &high) {
                *level.get_mut(&p).unwrap() -= n;
            }
            for (p, n) in over(&was.1, &low) {
                *level.get_mut(&p).unwrap() += n;
            }

            moving.clear();
            for (e, lacked) in &takers {
                let spot = place(*e, Some(Flow::In));
                moving.entry(spot).or_default().1 = lacked - want[&spot];
            }
            for (list, had, left) in [(&waste, &had[0], &used), (&wells, &had[1], &dug)] {
                for (e, _) in list.iter() {
                    let spot = out_of(*e);
                    moving.entry(spot).or_default().0 = had[&spot] - left[&spot];
                }
            }
            for (p, n) in &level {
                let had = before(p.entity);
                moving.insert(*p, (had.saturating_sub(*n), n.saturating_sub(had)));
            }
        }

        let moving = |p: &PortRef| moving.get(p).copied().unwrap_or_default();
        let into: Vec<_> = takers.iter().map(|(e, _)| (*e, moving(&place(*e, Some(Flow::In))).1)).collect();
        let mine = |e: EntityId| main.iter().filter(move |p| p.entity == e);
        let out: Vec<_> = givers
            .iter()
            .map(|(e, _)| (*e, mine(*e).filter(|p| self.comes_out(**p) == Some(item)).map(|p| moving(p).0).sum()))
            .collect();
        let levels: Vec<_> = levels
            .iter()
            .map(|(e, _)| {
                let (out, into) = moving(&place(*e, None));
                (*e, count(&self.nodes[e].input, item) + into - out)
            })
            .collect();

        for (e, n) in into {
            more(&mut self.nodes.get_mut(&e).unwrap().input, item, n);
        }
        for (e, n) in out {
            less(&mut self.nodes.get_mut(&e).unwrap().output, item, n);
        }
        for (e, n) in levels {
            self.nodes.get_mut(&e).unwrap().input = [(item, n)].into_iter().filter(|i| i.1 > 0).collect();
        }
    }

    /// The pipes of a main as a tree: the widest first, rooted where the most of them meet.
    fn tree(&self, main: &BTreeSet<PortRef>) -> Tree {
        // Entrances of one machine are one spot.
        let way_in = |p: &PortRef| {
            let n = &self.nodes[&p.entity];
            !self.is_tank(n) && self.machine(n).is_some_and(|m| m.ports[usize::from(p.port)].flow == Flow::In)
        };
        let one = |p: PortRef| {
            if way_in(&p) {
                *main.iter().find(|q| q.entity == p.entity && way_in(q)).unwrap()
            } else {
                p
            }
        };
        let mut pipes: BTreeMap<(PortRef, PortRef), u32> = BTreeMap::new();
        for (pipe, (a, b)) in &self.pipes {
            let (a, b) = (self.spot(*a), self.spot(*b));
            if main.contains(&a) && one(a) != one(b) {
                *pipes.entry((one(a).min(one(b)), one(a).max(one(b)))).or_default() += self.rates[pipe];
            }
        }
        let mut pipes: Vec<_> = pipes.into_iter().collect();
        pipes.sort_by_key(|(ends, rate)| (u32::MAX - rate, *ends));
        let mut next: BTreeMap<PortRef, BTreeMap<PortRef, u32>> =
            main.iter().map(|p| (one(*p), BTreeMap::new())).collect();
        let mut used = vec![];
        for ((a, b), rate) in pipes {
            let apart = joined(used.iter().copied()).iter().all(|g| !(g.contains(&a) && g.contains(&b)));
            if apart {
                used.push([a, b]);
                next.get_mut(&a).unwrap().insert(b, rate);
                next.get_mut(&b).unwrap().insert(a, rate);
            }
        }
        let mut roots: Vec<PortRef> = next.keys().copied().collect();
        roots.sort_by_key(|p| usize::MAX - next[p].len());
        let mut tree = Tree { main: main.iter().copied().collect(), order: vec![], behind: BTreeMap::new() };
        for root in roots {
            if tree.order.contains(&root) {
                continue;
            }
            let mut at = tree.order.len();
            tree.order.push(root);
            while at < tree.order.len() {
                for (to, rate) in &next[&tree.order[at]] {
                    if !tree.order.contains(to) {
                        tree.order.push(*to);
                        tree.behind.entry(tree.order[at]).or_default().push((*to, *rate));
                    }
                }
                at += 1;
            }
        }
        tree
    }

    fn act(&mut self, e: EntityId, n: &mut Node) {
        let (ins, outs) = (self.sides(e, Flow::In), self.sides(e, Flow::Out));
        if n.transport.is_some() {
            // Everything goes through the places at the exits: before and after one item comes in.
            self.let_out(n, &outs);
            let first = n.transport.and_then(|t| self.content.transport(t)).is_some_and(|t| t.priority);
            let from = if first { 0 } else { n.turn_in };
            for i in (from..ins.len()).chain(0..from) {
                let Some(item) = self.arrived(ins[i]) else { continue };
                let open: Vec<usize> = (0..outs.len())
                    .filter(|o| outs[*o].is_some() && n.held[*o].is_none() && (!n.post || self.free(outs[*o])))
                    .collect();
                let gap = self.belts[&ins[i].unwrap()].gap;
                let soon: Vec<usize> = open.iter().copied().filter(|o| self.free_within(outs[*o], gap)).collect();
                if let Some(o) = Self::exit(n, item, &open, &soon) {
                    self.pop(ins[i]);
                    if n.filters.iter().any(|f| matches!(f, Filter::Share { .. })) {
                        n.given.resize(outs.len(), 0);
                        if n.given[o] >= Self::share(n, o) {
                            n.given = vec![0; outs.len()];
                        }
                        n.given[o] += 1;
                    }
                    n.held[o] = Some(item);
                    n.served[o] = self.now as i64;
                    n.turn_in = if first { 0 } else { (i + 1) % ins.len() };
                    break;
                }
            }
            self.let_out(n, &outs);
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
                let wanted = n.on && n.net.is_some_and(|x| x.1);
                let mut left = n.left.unwrap_or(0);
                while left <= 0 {
                    (n.left, n.burning) = (None, None);
                    let Some(fuel) = self.next_fuel(&m, n).filter(|_| wanted) else { break };
                    less(&mut n.input, fuel.item, 1);
                    self.flow(fuel.item).burnt += 1;
                    for l in &fuel.leaves {
                        let since = n.burnt_since.entry((fuel.item, l.item)).or_default();
                        *since += 1;
                        if *since >= l.per_fuel {
                            *since = 0;
                            more(&mut n.output, l.item, l.amount);
                            self.flow(l.item).made += u64::from(l.amount);
                        }
                    }
                    for (item, amount) in Self::with_fuel(&m, fuel) {
                        less(&mut n.input, item, amount);
                        self.flow(item).used += u64::from(amount);
                    }
                    left += i64::from(fuel.ticks) * 100;
                    (n.left, n.burning) = (Some(left), Some(fuel.item));
                }
                for b in ins {
                    if let Some(item) = self.arrived(b) {
                        if m.fuels.iter().any(|f| f.item == item) && count(&n.input, item) < 2 {
                            self.pop(b);
                            more(&mut n.input, item, 1);
                        }
                    }
                }
                for b in outs {
                    if let Some(item) = n.output.keys().next().copied().filter(|_| self.free(b)) {
                        self.push(b, item);
                        less(&mut n.output, item, 1);
                    }
                }
            }
            MachineKind::Extractor | MachineKind::Crafter => {
                let Some((inputs, outputs, ticks, rate, watts)) = self.job(n) else { return };
                let mut extra = 0;
                if let Some(left) = n.left.filter(|l| *l <= 0) {
                    extra = -left;
                    n.left = None;
                    n.blocked = true;
                }
                if n.blocked
                    && outputs.iter().all(|o| count(&n.output, o.0) + o.1 <= self.limit(*o, quickest(&m, ticks, rate)))
                {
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
                    let every = self.free_every(n);
                    let free = every > 0 && n.runs + 1 >= every;
                    n.runs = if free || every == 0 { 0 } else { n.runs + 1 };
                    n.taken = if free { Bag::new() } else { inputs.iter().copied().collect() };
                    n.taken.iter().for_each(|(i, per)| less(&mut n.input, *i, *per));
                    n.left = Some((ticks * 1_000_000 - extra).max(1));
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

    fn let_out(&mut self, n: &mut Node, outs: &[Option<EntityId>]) {
        for (held, belt) in n.held.iter_mut().zip(outs) {
            if self.free(*belt) {
                held.take().into_iter().for_each(|item| self.push(*belt, item));
            }
        }
    }

    fn free_within(&self, belt: Option<EntityId>, ticks: u32) -> bool {
        let b = &self.belts[&belt.unwrap()];
        b.items.last().is_none_or(|(_, at)| at + ticks >= b.gap)
    }

    /// Of the open exits the one that this item goes to. An exit that would soon have
    /// nothing goes first.
    fn exit(n: &Node, item: ItemId, open: &[usize], soon: &[usize]) -> Option<usize> {
        let longest = |lets: &dyn Fn(usize) -> bool| {
            open.iter().copied().filter(|o| lets(*o)).min_by_key(|o| (!soon.contains(o), n.served[*o]))
        };
        if n.filters.is_empty() {
            return longest(&|_| true);
        }
        if n.filters.iter().any(|f| matches!(f, Filter::Share { .. })) {
            let done = |o: usize| n.given.get(o).copied().unwrap_or(0) >= Self::share(n, o);
            return longest(&|o| !done(o)).or_else(|| longest(&|_| true));
        }
        let names = |o: usize| matches!(&n.filters[o], Filter::Items { items } if items.contains(&item));
        let named = (0..n.filters.len()).any(names);
        longest(&|o| match n.filters[o] {
            Filter::Items { .. } => names(o),
            Filter::Unnamed {} => !named,
            _ => n.filters[o] == Filter::Anything {},
        })
        .or(longest(&|o| n.filters[o] == Filter::Overflow {}))
    }

    fn share(n: &Node, exit: usize) -> u8 {
        match n.filters.get(exit) {
            Some(Filter::Share { parts }) => *parts,
            _ => 1,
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

    fn has_fuel(&self, n: &Node, m: &Machine) -> bool {
        m.source != Some(Source::Fuel) || n.burning.is_some() || self.next_fuel(m, n).is_some()
    }

    fn weigh(&mut self, net: &BTreeSet<EntityId>, seconds: u32) {
        let (mut supply, mut demand) = (0u64, 0u64);
        for e in net {
            let n = &self.nodes[e];
            let Some(m) = self.machine(n).filter(|_| n.on) else { continue };
            if m.kind == MachineKind::Generator {
                supply +=
                    if self.has_fuel(n, m) { u64::from((m.generates_w * self.percent(n).0).div_ceil(100)) } else { 0 };
            } else if n.left.is_some() {
                demand += u64::from(self.job(n).unwrap().4);
            }
        }
        // What was apart a moment ago shares the worst of it.
        let broken = net.iter().any(|e| self.nodes[e].broken);
        let strain = net.iter().map(|e| self.nodes[e].strain).max().unwrap();
        let watched = net.iter().all(|e| self.online.contains(&self.nodes[e].team));
        let share = if supply == 0 { 0 } else { (supply * 100 / demand.max(1)).min(100) };
        let (pct, strain, broken) = if broken {
            (0, 0, true)
        } else if supply == 0 || supply >= demand {
            (share, 0, false)
        } else if !watched {
            (share.max(1), 0, false)
        } else if share < 20 || strain + seconds > 15 {
            (0, 0, true)
        } else {
            (share, strain + seconds, false)
        };
        for e in net {
            let n = self.nodes.get_mut(e).unwrap();
            n.net = Some((pct as u8, demand > 0 && !broken));
            (n.strain, n.broken) = (strain, broken);
        }
    }

    fn joined(&self, entity: EntityId) -> Option<BTreeSet<EntityId>> {
        self.nets().into_iter().find(|n| n.contains(&entity))
    }

    fn reweigh_touched(&mut self) {
        let ends = std::mem::take(&mut self.touched);
        for e in &ends {
            if let Some(n) = self.nodes.get_mut(e) {
                n.net = None;
            }
        }
        for net in self.nets().iter().filter(|n| !n.is_disjoint(&ends)) {
            self.weigh(net, 0);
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
            SiteChange::AddMachine { entity, kind, deposit, .. } => {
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
                new(entity) && place && needs && {
                    let out = m.ports.iter().any(|p| p.kind == PortKind::Belt && p.flow == Flow::Out);
                    let burnt = |i: ItemId| m.fuels.iter().any(|f| f.item == i) || m.needs.iter().any(|a| a.0 == i);
                    m.fuels.iter().flat_map(|f| &f.leaves).all(|l| out && self.solid(l.item) && !burnt(l.item))
                }
            }
            SiteChange::AddJunction { entity, kind, .. } => {
                use TransportKind::*;
                let known = |t: &Transport| matches!(t.kind, Splitter | Merger | Sorter | Post | Gearbox | PipeCross);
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
            SiteChange::Relay { entity, new: id, kind, travel, gap } => {
                new(id)
                    && self.belts.get(entity).is_some_and(|b| {
                        let t = c.transport(*kind);
                        let old = c.transport(b.kind).unwrap().kind;
                        t.is_some_and(|t| t.kind == old && t.gap_ticks == *gap)
                            && (*gap..=100_000).contains(travel)
                            && (b.items.len().saturating_sub(1) as u64) * u64::from(*gap) <= u64::from(*travel)
                    })
            }
            SiteChange::AddShaft { entity, kind, a, b } => {
                new(entity)
                    && c.transport(*kind).is_some_and(|t| t.kind == TransportKind::Shaft)
                    && a != b
                    && [a, b].iter().all(|p| self.is_open(**p, PortKind::Shaft, None))
                    && self.nodes[&a.entity].team == self.nodes[&b.entity].team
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
            SiteChange::SetSpeed { entity, speed } => {
                let most = self.nodes.get(entity).and_then(|n| self.fastest(n));
                most.is_some_and(|most| (1..=most).contains(speed))
            }
            SiteChange::Split { entity, junction, kind, inlet, outlet, first, second, travel_first, travel_second } => {
                let (Some(b), Some(t)) = (self.belts.get(entity), c.transport(*kind)) else { return false };
                let port = |i: u8, flow| {
                    t.ports.get(usize::from(i)).is_some_and(|p| p.kind == PortKind::Belt && p.flow == flow)
                };
                use TransportKind::*;
                matches!(t.kind, Splitter | Merger | Sorter | Post)
                    && new(junction)
                    && new(first)
                    && new(second)
                    && junction != first
                    && junction != second
                    && first != second
                    && [travel_first, travel_second].iter().all(|x| (b.gap..=100_000).contains(x))
                    && port(*inlet, Flow::In)
                    && port(*outlet, Flow::Out)
            }
            SiteChange::Refit { entity, kind } => {
                let Some(n) = self.nodes.get(entity) else { return false };
                let (Some(m), Some(new), Some(d)) = (self.machine(n), c.machine(*kind), n.deposit) else {
                    return false;
                };
                let sides = |m: &Machine| m.ports.iter().map(|p| (p.kind, p.flow)).collect::<Vec<_>>();
                n.machine != Some(*kind)
                    && new.kind == MachineKind::Extractor
                    && sides(m) == sides(new)
                    && new.extracts.iter().any(|r| c.resource(*r).unwrap().item == d.item)
            }
            SiteChange::Upgrade { entity } => {
                let Some(n) = self.nodes.get(entity) else { return false };
                let Some(m) = self.machine(n) else { return false };
                n.tier < m.tiers.len() && (n.tier == 0 || n.part || m.tiers[n.tier - 1].key_part.is_none())
            }
            SiteChange::KeyPart { entity, inside } => {
                let Some(n) = self.nodes.get(entity) else { return false };
                let Some(m) = self.machine(n) else { return false };
                n.tier > 0 && m.tiers[n.tier - 1].key_part.is_some() && n.part != *inside
            }
            SiteChange::SetPart { entity, slot, item } => {
                let Some(n) = self.nodes.get(entity) else { return false };
                let Some(m) = self.machine(n) else { return false };
                let slot = usize::from(*slot);
                if !matches!(m.kind, MachineKind::Extractor | MachineKind::Crafter)
                    || slot > 5
                    || n.parts[slot] == *item
                {
                    return false;
                }
                let missing = n.tier > 0 && !n.part && m.tiers[n.tier - 1].key_part.is_some();
                let tier = n.tier - usize::from(missing);
                item.is_none_or(|i| {
                    c.part(i).is_some_and(|p| {
                        usize::from(p.slot) == slot.min(3)
                            && p.fits.iter().any(|f| Some(f.0) == n.machine && usize::from(f.1) <= tier)
                    })
                })
            }
            SiteChange::ResetPin { entity } => {
                let Some(n) = self.nodes.get(entity) else { return false };
                let here = n.transport.is_some() || self.machine(n).unwrap().kind == MachineKind::Generator;
                here && self.joined(*entity).is_some_and(|net| net.iter().any(|e| self.nodes[e].broken))
            }
            SiteChange::Online { team, online } => self.online.contains(team) != *online,
            SiteChange::SetFilter { entity, port, filter } => {
                let Some(t) = self.nodes.get(entity).and_then(|n| c.transport(n.transport?)) else { return false };
                let exit = t.ports.get(usize::from(*port)).is_some_and(|p| p.flow == Flow::Out);
                let fits = match filter {
                    Filter::Share { parts } => {
                        return t.kind == TransportKind::Splitter && exit && (1..=8).contains(parts)
                    }
                    Filter::Anything {} if t.kind == TransportKind::Splitter => return exit,
                    Filter::Items { items } => {
                        let known = |i: &ItemId| c.item(*i).is_some_and(|i| i.form == Form::Solid);
                        !items.is_empty() && items.len() <= t.rules_per_exit as usize && items.iter().all(known)
                    }
                    _ => true,
                };
                t.kind == TransportKind::Sorter && exit && fits
            }
            SiteChange::Take { entity, item, amount } => {
                let Some(n) = self.nodes.get(entity) else { return false };
                let have: u32 = [&n.parked, &n.output, &n.input].iter().map(|b| count(b, *item)).sum();
                let have = have + n.held.iter().filter(|h| **h == Some(*item)).count() as u32;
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
        self.worked.clear();
        for (e, mut n) in self.nodes.clone() {
            n.speed = n.speed.min(self.fastest(&n).unwrap_or(100));
            let Some(m) = self.machine(&n) else { continue };
            if n.tier > m.tiers.len() {
                (n.tier, n.part) = (m.tiers.len(), true);
            }
            n.part &= n.tier > 0 && m.tiers[n.tier - 1].key_part.is_some();
            if m.kind == MachineKind::Generator {
                let time = |i: ItemId| m.fuels.iter().find(|f| f.item == i).map(|f| i64::from(f.ticks) * 100);
                n.burning = n.burning.filter(|i| time(*i).is_some());
                n.left = n.burning.and_then(time).zip(n.left).map(|(all, left)| left.min(all));
                let needed = |i: ItemId| time(i).is_some() || m.needs.iter().any(|a| a.0 == i);
                let (keep, park): (Bag, Bag) = n.input.iter().partition(|(i, _)| needed(**i));
                n.input = keep;
                self.park(&mut n.parked, park);
            }
            if n.deposit.is_some() {
                // Other tiers, other pieces of a run.
                let all = self.job(&n).unwrap().2 * 1_000_000;
                n.left = n.left.map(|l| l.min(all));
            }
            if let Some(r) = n.recipe {
                let r = content.recipe(r).unwrap();
                let known = |bag: &Bag, list: &Amounts| bag.keys().all(|i| list.iter().any(|a| a.0 == *i));
                if r.machines.contains(&n.machine.unwrap())
                    && known(&n.input, &r.inputs)
                    && known(&n.taken, &r.inputs)
                    && known(&n.output, &r.outputs)
                {
                    n.left = n.left.map(|l| l.min(i64::from(r.ticks) * 1_000_000));
                } else {
                    let mut parked = n.parked.clone();
                    [n.input, n.taken, n.output].into_iter().for_each(|bag| self.park(&mut parked, bag));
                    n = Node {
                        machine: n.machine,
                        on: n.on,
                        speed: n.speed,
                        tier: n.tier,
                        part: n.part,
                        parts: n.parts,
                        runs: n.runs,
                        burnt_since: n.burnt_since,
                        net: n.net,
                        team: n.team,
                        strain: n.strain,
                        broken: n.broken,
                        parked,
                        ..Node::default()
                    };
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
        let new = Node { on: true, speed: 100, ..Node::default() };
        let mut out = vec![];
        match change.clone() {
            SiteChange::AddMachine { entity, kind, deposit, team } => {
                self.nodes.insert(entity, Node { machine: Some(kind), deposit, team, ..new });
            }
            SiteChange::AddJunction { entity, kind, team } => {
                let t = self.content.transport(kind).unwrap();
                let exits = if t.kind == TransportKind::Gearbox { 0 } else { outs(t).count() };
                let filters = if t.kind == TransportKind::Sorter { exits } else { 0 };
                let junction = Node {
                    // At first the exits come in order.
                    served: (0..exits as i64).map(|o| o - 100).collect(),
                    held: vec![None; exits],
                    post: t.kind == TransportKind::Post,
                    filters: vec![Filter::Anything {}; filters],
                    ..new
                };
                self.nodes.insert(entity, Node { transport: Some(kind), team, ..junction });
            }
            SiteChange::AddBelt { entity, kind, from, to, travel, gap } => {
                self.belts.insert(entity, Belt { kind, from, to, travel, gap, items: vec![] });
            }
            SiteChange::AddShaft { entity, a, b, .. } => {
                self.shafts.insert(entity, (a, b));
                self.touched.extend([a.entity, b.entity]);
            }
            SiteChange::AddPipe { entity, kind, from, to, .. } => {
                self.pipes.insert(entity, (from, to));
                self.rates.insert(entity, self.content.transport(kind).unwrap().litres_per_min / 60);
            }
            SiteChange::Relay { entity, new, kind, travel, gap } => {
                let mut b = self.belts.remove(&entity).unwrap();
                let mut most = travel;
                let count = b.items.len();
                for (n, item) in b.items.iter_mut().enumerate() {
                    let scaled = u64::from(item.1) * u64::from(travel) / u64::from(b.travel);
                    let least = (count - 1 - n) as u32 * gap;
                    // Nothing has travelled for longer than the world is old.
                    item.1 = (scaled as u32).max(least).min(most).min(self.now as u32);
                    most = item.1.saturating_sub(gap);
                }
                (b.kind, b.travel, b.gap) = (kind, travel, gap);
                self.belts.insert(new, b);
            }
            SiteChange::Remove { entity } => {
                out = self.empty(entity);
                self.pipes.remove(&entity);
                self.nodes.remove(&entity);
                self.belts.remove(&entity);
                if let Some((a, b)) = self.shafts.remove(&entity) {
                    self.touched.extend([a.entity, b.entity]);
                    for e in [a.entity, b.entity] {
                        if self.joined(e).is_none() {
                            let n = self.nodes.get_mut(&e).unwrap();
                            (n.strain, n.broken) = (0, false);
                        }
                    }
                }
            }
            SiteChange::SetRecipe { entity, recipe } => {
                self.worked.remove(&entity);
                out = self.empty(entity);
                let n = self.nodes.get_mut(&entity).unwrap();
                *n = Node {
                    recipe,
                    runs: 0,
                    input: Bag::new(),
                    output: Bag::new(),
                    taken: Bag::new(),
                    parked: Bag::new(),
                    left: None,
                    blocked: false,
                    ..n.clone()
                };
            }
            SiteChange::SetSwitch { entity, on } => {
                self.nodes.get_mut(&entity).unwrap().on = on;
                self.touched.insert(entity);
            }
            SiteChange::SetSpeed { entity, speed } => self.nodes.get_mut(&entity).unwrap().speed = speed,
            SiteChange::Split { entity, junction, kind, inlet, outlet, first, second, travel_first, travel_second } => {
                let old = self.belts.remove(&entity).unwrap();
                let team = self.nodes[&old.from.entity].team;
                self.change(&SiteChange::AddJunction { entity: junction, kind, team });
                let cut = old.travel.saturating_sub(travel_second);
                let (ahead, behind): (Vec<_>, Vec<_>) = old.items.iter().copied().partition(|i| i.1 >= cut);
                let ahead: Vec<_> = ahead.into_iter().map(|(i, p)| (i, p - cut)).collect();
                for (id, from, to, travel, goods) in [
                    (second, PortRef { entity: junction, port: outlet }, old.to, travel_second, ahead),
                    (first, old.from, PortRef { entity: junction, port: inlet }, travel_first, behind),
                ] {
                    let mut most = Some(travel);
                    let mut items = vec![];
                    for (item, p) in goods {
                        match most {
                            Some(room) => {
                                let p = p.min(room).min(self.now as u32);
                                items.push((item, p));
                                most = p.checked_sub(old.gap);
                            }
                            None => out.push(Stack { item, amount: 1 }),
                        }
                    }
                    self.belts.insert(id, Belt { kind: old.kind, from, to, travel, gap: old.gap, items });
                }
            }
            SiteChange::Refit { entity, kind } => {
                self.worked.remove(&entity);
                let mut n = self.nodes[&entity].clone();
                (n.machine, n.tier, n.part, n.runs, n.left, n.blocked) = (Some(kind), 0, false, 0, None, false);
                for (slot, item) in n.parts.iter_mut().enumerate() {
                    let stays = item.and_then(|i| self.content.part(i)).is_some_and(|p| {
                        usize::from(p.slot) == slot.min(3) && p.fits.iter().any(|f| f.0 == kind && f.1 == 0)
                    });
                    if !stays {
                        *item = None;
                    }
                }
                let (_, outputs, ticks, _, _) = self.job(&n).unwrap();
                for (item, have) in std::mem::take(&mut n.output) {
                    let per = outputs.iter().find(|o| o.0 == item).unwrap().1;
                    let kept = have.min(self.limit((item, per), ticks));
                    n.output.insert(item, kept);
                    if have > kept {
                        out.push(Stack { item, amount: have - kept });
                    }
                }
                self.nodes.insert(entity, n);
                self.refit(entity);
            }
            SiteChange::Upgrade { entity } => {
                let mut n = self.nodes[&entity].clone();
                (n.tier, n.part) = (n.tier + 1, false);
                self.nodes.insert(entity, n);
                self.refit(entity);
            }
            SiteChange::KeyPart { entity, inside } => {
                self.nodes.get_mut(&entity).unwrap().part = inside;
                self.refit(entity);
            }
            SiteChange::SetPart { entity, slot, item } => {
                let n = self.nodes.get_mut(&entity).unwrap();
                (n.parts[usize::from(slot)], n.runs) = (item, 0);
                self.refit(entity);
            }
            SiteChange::ResetPin { entity } => {
                for e in self.joined(entity).unwrap() {
                    let n = self.nodes.get_mut(&e).unwrap();
                    (n.strain, n.broken) = (0, false);
                }
                self.touched.insert(entity);
            }
            SiteChange::SetFilter { entity, port, filter } => {
                let n = self.nodes.get_mut(&entity).unwrap();
                let t = self.content.transport(n.transport.unwrap()).unwrap();
                n.filters.resize(outs(t).count(), Filter::Anything {});
                n.filters[outs(t).position(|p| p == port).unwrap()] = filter;
                n.given.clear();
                if t.kind == TransportKind::Splitter && n.filters.iter().all(|f| *f == Filter::Anything {}) {
                    n.filters.clear();
                }
            }
            SiteChange::Online { team, online: true } => drop(self.online.insert(team)),
            SiteChange::Online { team, online: false } => drop(self.online.remove(&team)),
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
                for held in n.held.iter_mut().filter(|h| **h == Some(item)).take(left as usize) {
                    *held = None;
                    left -= 1;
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
            n.held.iter().flatten().for_each(|i| more(&mut bag, *i, 1));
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
        n.held.iter().flatten().for_each(|i| more(&mut bag, *i, 1));
        let transport = n.transport.and_then(|t| self.content.transport(t));
        let job = self.job(n);
        let all = match (&job, n.burning) {
            (Some(j), _) => j.2 * 1_000_000,
            (None, Some(item)) => {
                i64::from(self.machine(n).unwrap().fuels.iter().find(|f| f.item == item).unwrap().ticks) * 100
            }
            _ => 1,
        };
        let progress = if n.blocked { Some(1000) } else { n.left.map(|l| ((all - l) * 1000 / all) as u16) };
        let watts = job.as_ref().map_or(self.machine(n).map_or(0, |m| self.watts(n, m, m.power_w)), |j| j.4);
        let power_pct = if watts == 0 { 100 } else { n.net.map_or(0, |x| x.0) };
        let last = self.machine(n).and_then(|m| m.tiers.get(n.tier.checked_sub(1)?));
        let (state, about) = match self.stuck(entity, n) {
            Some(item) => (State::NoExit, Some(item)),
            None => self.state(n, power_pct),
        };
        Some(View {
            tier: n.tier as u8,
            tiers: self.machine(n).map_or(0, |m| m.tiers.len() as u8),
            key_part: last.and_then(|t| t.key_part),
            part_missing: !n.part && last.is_some_and(|t| t.key_part.is_some()),
            recipe: n.recipe,
            on: n.on,
            inside: bag.into_iter().map(|(item, amount)| Stack { item, amount }).collect(),
            progress,
            power_pct,
            speed: n.speed,
            parts: n.parts,
            fastest: self.fastest(n),
            watts,
            state,
            about,
            filters: transport.map_or(vec![], |t| outs(t).zip(n.filters.iter().cloned()).collect()),
            most_items: transport.map_or(0, |t| t.rules_per_exit),
        })
    }

    /// How much of the last minute it has worked, with what has begun of the next 10 seconds.
    pub fn worked(&self, entity: EntityId) -> Option<u8> {
        // A machine that a new content left without its work has no share of it any more.
        self.job(self.nodes.get(&entity)?)?;
        let all = self.worked.get(&entity)?;
        let recent = &all[all.len().saturating_sub(1200 + self.now as usize % 200)..];
        Some((recent.iter().filter(|w| **w).count() * 100 / recent.len()) as u8)
    }

    pub fn power(&self, entity: EntityId) -> Option<Power> {
        let mut sum = Power::default();
        for e in self.joined(entity)? {
            let (n, watts) = (&self.nodes[&e], u64::from(self.view(e).unwrap().watts));
            let Some(m) = self.machine(n) else { continue };
            match m.kind {
                MachineKind::Crafter | MachineKind::Extractor => {
                    sum.most += watts;
                    sum.demand += if n.on && n.left.is_some() { watts } else { 0 };
                }
                MachineKind::Generator if n.on && self.has_fuel(n, m) => {
                    sum.supply += u64::from((m.generates_w * self.percent(n).0).div_ceil(100));
                }
                _ => {}
            }
        }
        Some(sum)
    }

    /// Nothing but another filter or another belt helps.
    fn stuck(&self, entity: EntityId, n: &Node) -> Option<ItemId> {
        if n.filters.is_empty() {
            return None;
        }
        let outs = self.sides(entity, Flow::Out);
        let open: Vec<usize> = (0..outs.len()).filter(|o| outs[*o].is_some()).collect();
        let first = self.sides(entity, Flow::In).into_iter().filter_map(|b| self.arrived(b));
        first.into_iter().find(|item| Self::exit(n, *item, &open, &[]).is_none())
    }

    /// What it does, and the product it is about.
    fn state(&self, n: &Node, power_pct: u8) -> (State, Option<ItemId>) {
        let rests = if n.broken { State::PinBroken } else { State::Rests };
        let Some(m) = self.machine(n) else { return (rests, None) };
        let busy = n.left.is_some() || n.blocked;
        let plain = match m.kind {
            MachineKind::Crafter | MachineKind::Extractor => {
                if !n.on {
                    return (State::SwitchedOff, None);
                }
                let Some((inputs, outputs, ticks, rate, watts)) = self.job(n) else { return (State::NoRecipe, None) };
                let full = |o: &&(ItemId, u32)| count(&n.output, o.0) + o.1 > self.limit(**o, quickest(m, ticks, rate));
                let full = outputs.iter().find(full).filter(|_| n.blocked);
                let lacks = inputs.iter().find(|(i, per)| count(&n.input, *i) < *per).filter(|_| !busy);
                if let Some(o) = full {
                    return (State::OutputFull, Some(o.0));
                } else if n.broken && watts > 0 {
                    State::PinBroken
                } else if watts > 0 && n.net.is_none() {
                    State::NotConnected
                } else if power_pct == 0 {
                    State::NoPower
                } else if let Some(i) = lacks {
                    return (State::WaitsForInput, Some(i.0));
                } else if power_pct < 100 {
                    State::Slowed
                } else {
                    State::Runs
                }
            }
            MachineKind::Generator if !n.on => State::SwitchedOff,
            MachineKind::Generator if n.broken => State::PinBroken,
            MachineKind::Generator if m.fuels.is_empty() => State::Runs,
            MachineKind::Generator if !busy && !m.fuels.iter().any(|f| count(&n.input, f.item) > 0) => State::NoFuel,
            MachineKind::Generator if !busy && self.next_fuel(m, n).is_none() => State::WaitsForInput,
            MachineKind::Generator if n.net.is_some_and(|x| x.1) => State::Runs,
            _ => rests,
        };
        (plain, None)
    }
}
