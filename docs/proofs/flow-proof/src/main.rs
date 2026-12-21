//! Throwaway proof, part two: liquids in pipes, power through shafts, and carts
//! between sites. Belts are the same as in sim-proof. It answers:
//!  1. Do liquids, power shortage and switches keep the event-driven factory equal
//!     to a slow reference that moves items and machine work every tick?
//!  2. Do far sites, computed in long stretches with carts and player actions in
//!     between, end in exactly the state of sites computed tick by tick together?
//!  3. What do pipes and power cost at world size, also when power is short?
use std::collections::{BTreeMap, VecDeque};
use std::time::Instant;

const NEVER: u64 = u64::MAX;
const SECOND: u64 = 20;
const TRAVEL: u64 = 1200; // a cart needs a minute, so sites can run a minute apart

struct Rng(u64);
impl Rng {
    fn below(&mut self, n: u64) -> u64 {
        self.0 = self.0.wrapping_add(0x9E3779B97F4A7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58476D1CE4E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D049BB133111EB);
        (z ^ (z >> 31)) % n
    }
}

/// Belt lengths are in ticks of travel; `gap` is the ticks between two items.
trait Belt: Clone + Send {
    fn new(travel: u64, gap: u64) -> Self;
    fn advance(&mut self);
    fn head_ready(&self) -> u64; // tick at which the front item can be taken
    fn tail_free(&self) -> u64; // tick at which an item can be put on; NEVER = needs a pop
    fn push(&mut self, t: u64);
    fn pop(&mut self, t: u64);
    fn positions(&self, t: u64) -> Vec<u64>;
}

/// Reference: moves every item every tick.
#[derive(Clone)]
struct Stepped { travel: u64, gap: u64, pos: VecDeque<u64> }
impl Belt for Stepped {
    fn new(travel: u64, gap: u64) -> Self { Self { travel, gap, pos: VecDeque::new() } }
    fn advance(&mut self) {
        let mut limit = self.travel;
        for p in self.pos.iter_mut() {
            *p = (*p + 1).min(limit);
            limit = p.saturating_sub(self.gap);
        }
    }
    fn head_ready(&self) -> u64 { if self.pos.front() == Some(&self.travel) { 0 } else { NEVER } }
    fn tail_free(&self) -> u64 { if self.pos.back().map_or(true, |p| *p >= self.gap) { 0 } else { NEVER } }
    fn push(&mut self, _: u64) { self.pos.push_back(0) }
    fn pop(&mut self, _: u64) { self.pos.pop_front(); }
    fn positions(&self, _: u64) -> Vec<u64> { self.pos.iter().copied().collect() }
}

/// Closed form: remembers when items entered and when the last one left.
#[derive(Clone)]
struct Timed { travel: u64, gap: u64, entered: VecDeque<u64>, last_pop: u64, popped: bool }
impl Belt for Timed {
    fn new(travel: u64, gap: u64) -> Self {
        Self { travel, gap, entered: VecDeque::new(), last_pop: 0, popped: false }
    }
    fn advance(&mut self) {}
    fn head_ready(&self) -> u64 {
        match self.entered.front() {
            None => NEVER,
            Some(e) => (e + self.travel).max(if self.popped { self.last_pop + self.gap } else { 0 }),
        }
    }
    fn tail_free(&self) -> u64 {
        let n = self.entered.len() as u64;
        match self.entered.back() {
            None => 0,
            Some(_) if n * self.gap > self.travel => {
                // The last item can only stand clear of the entrance after another pop,
                // unless it is still moving up behind the previous one.
                NEVER
            }
            Some(e) => {
                let moving = if self.popped { (self.last_pop + (n + 1) * self.gap).saturating_sub(self.travel) } else { 0 };
                (e + self.gap).max(moving)
            }
        }
    }
    fn push(&mut self, t: u64) { self.entered.push_back(t) }
    fn pop(&mut self, t: u64) { self.entered.pop_front(); self.last_pop = t; self.popped = true; }
    fn positions(&self, t: u64) -> Vec<u64> {
        self.entered.iter().enumerate().map(|(i, e)| {
            let i = i as u64;
            let mut p = (t - e).min(self.travel - i * self.gap);
            if self.popped { p = p.min((self.travel + t - self.last_pop).saturating_sub((i + 1) * self.gap)); }
            p
        }).collect()
    }
}

#[derive(Clone, Copy, PartialEq, Debug)]
enum Job { Idle, Working, Blocked }

#[derive(Clone)]
struct Machine {
    ins: Vec<(u32, u32)>, have: Vec<u32>,
    out: Option<(u32, u32)>, made: u32,
    drinks: u64, tank: u64,  // millilitres for one cycle, and what is in the tank
    spills: u64, waste: u64, // the same for liquid output
    grid: u32, watts: u64, on: bool,
    work: u64, left: u64, since: u64, done: u64, // work is ticks x 100
    job: Job, cycles: u64,
}
impl Machine {
    fn supplied(&self) -> bool {
        self.on && self.tank >= self.drinks && self.ins.iter().zip(&self.have).all(|(i, h)| *h >= i.1)
    }
    fn batch(&self) -> u32 { self.out.map_or(1, |o| o.1) }
    fn has_room(&self) -> bool { self.made <= self.batch() && self.waste <= 2 * self.spills }
    fn finish_at(&self, pct: u64) -> u64 { if pct == 0 { NEVER } else { self.since + self.left.div_ceil(pct) } }
}

#[derive(Clone)]
enum Node {
    Machine(Machine),
    Splitter { input: u32, outs: Vec<u32>, turn: u32 },
    Merger { ins: Vec<u32>, out: u32, turn: u32 },
    Store { input: u32, count: u64, cap: u64 },
    Station { out: u32, stock: u64 }, // carts unload here
}

/// One connected shaft network.
#[derive(Clone)]
struct Grid { supply: u64, demand: u64, pct: u64, members: Vec<u32> }
/// One connected pipe network.
#[derive(Clone)]
struct Pipes { per_second: u64, stored: u64, cap: u64, givers: Vec<u32>, takers: Vec<u32> }

/// Everything that reaches a site from outside, with the tick at which it counts.
#[derive(Clone, Copy, Debug)]
enum Letter { Cart { station: u32, amount: u64 }, Switch { machine: u32 }, TakeAll { store: u32 }, Supply { grid: u32, watts: u64 } }

#[derive(Clone, Copy)]
struct Route { store: u32, to_site: usize, station: u32, every: u64, load: u64 }

const WHEEL: usize = 1024;

#[derive(Clone)]
struct Site<B> {
    now: u64,
    stepped: bool, // reference mode
    belts: Vec<B>, ends: Vec<(u32, u32)>, nodes: Vec<Node>,
    grids: Vec<Grid>, pipes: Vec<Pipes>, routes: Vec<Route>,
    inbox: BTreeMap<u64, Vec<Letter>>,
    outbox: Vec<(u64, usize, Letter)>,
    wake: Vec<u64>, wheel: Vec<Vec<u32>>, starved: Vec<bool>,
    events: u64, retimed: u64,
}

impl<B: Belt> Site<B> {
    fn schedule(&mut self, n: u32, at: u64) {
        let at = at.min(self.now + WHEEL as u64 - 1);
        if at < self.wake[n as usize] {
            self.wake[n as usize] = at;
            self.wheel[at as usize % WHEEL].push(n);
        }
    }
    fn take(&mut self, b: u32) {
        let t = self.now;
        self.belts[b as usize].pop(t);
        if std::mem::take(&mut self.starved[b as usize]) {
            let at = self.belts[b as usize].tail_free();
            self.schedule(self.ends[b as usize].0, at.max(t + 1));
        }
    }
    fn put(&mut self, b: u32) {
        let t = self.now;
        let was_empty = self.belts[b as usize].head_ready() == NEVER;
        self.belts[b as usize].push(t);
        if was_empty {
            let at = self.belts[b as usize].head_ready();
            self.schedule(self.ends[b as usize].1, at.max(t + 1));
        }
    }
    fn ready(&self, b: u32) -> bool { self.belts[b as usize].head_ready() <= self.now }
    fn free(&self, b: u32) -> bool { self.belts[b as usize].tail_free() <= self.now }
    fn when_free(&mut self, b: u32) -> u64 {
        let at = self.belts[b as usize].tail_free();
        if at == NEVER { self.starved[b as usize] = true; }
        at
    }

    fn act_machine(&mut self, m: &mut Machine) -> u64 {
        let t = self.now;
        let pct = self.grids[m.grid as usize].pct;
        if m.job == Job::Working && if self.stepped { m.left == 0 } else { m.done <= t } {
            m.job = Job::Blocked; // finished; leaves again at once if there is room
            self.grids[m.grid as usize].demand -= m.watts;
        }
        if m.job == Job::Blocked && m.has_room() {
            m.made += m.batch();
            m.waste += m.spills;
            m.cycles += 1;
            m.job = Job::Idle;
        }
        if m.job == Job::Idle && m.supplied() {
            for (i, h) in m.ins.iter().zip(m.have.iter_mut()) { *h -= i.1; }
            m.tank -= m.drinks;
            (m.job, m.left, m.since) = (Job::Working, m.work, t);
            m.done = m.finish_at(pct);
            self.grids[m.grid as usize].demand += m.watts;
        }
        for (i, h) in m.ins.iter().zip(m.have.iter_mut()) {
            if *h < 2 * i.1 && self.ready(i.0) { self.take(i.0); *h += 1; }
        }
        if let Some((b, _)) = m.out {
            if m.made > 0 && self.free(b) { self.put(b); m.made -= 1; }
        }
        let mut next = match m.job {
            Job::Working => m.done,
            Job::Blocked => if m.has_room() { t + 1 } else { NEVER },
            Job::Idle => if m.supplied() { t + 1 } else { NEVER },
        };
        for (i, h) in m.ins.iter().zip(m.have.iter()) {
            if *h < 2 * i.1 { next = next.min(self.belts[i.0 as usize].head_ready()); }
        }
        if let Some((b, _)) = m.out { if m.made > 0 { next = next.min(self.when_free(b)); } }
        next
    }

    fn act(&mut self, n: u32) -> u64 {
        self.events += 1;
        let t = self.now;
        let mut node = std::mem::replace(&mut self.nodes[n as usize], Node::Station { out: 0, stock: 0 });
        let mut next = NEVER;
        match &mut node {
            Node::Machine(m) => next = self.act_machine(m),
            Node::Splitter { input, outs, turn } => {
                let k = outs.len() as u32;
                if self.ready(*input) {
                    if let Some(i) = (0..k).map(|i| (*turn + i) % k).find(|i| self.free(outs[*i as usize])) {
                        self.take(*input);
                        self.put(outs[i as usize]);
                        *turn = (i + 1) % k;
                    }
                }
                let ready = self.belts[*input as usize].head_ready();
                if ready != NEVER {
                    let mut room = NEVER;
                    for o in outs.iter() { room = room.min(self.when_free(*o)); }
                    if room != NEVER { next = ready.max(room); }
                }
            }
            Node::Merger { ins, out, turn } => {
                let k = ins.len() as u32;
                if self.free(*out) {
                    if let Some(i) = (0..k).map(|i| (*turn + i) % k).find(|i| self.ready(ins[*i as usize])) {
                        self.take(ins[i as usize]);
                        self.put(*out);
                        *turn = (i + 1) % k;
                    }
                }
                let ready = ins.iter().map(|b| self.belts[*b as usize].head_ready()).min().unwrap();
                if ready != NEVER {
                    let room = self.when_free(*out);
                    if room != NEVER { next = ready.max(room); }
                }
            }
            Node::Store { input, count, cap } => {
                if *count < *cap && self.ready(*input) { self.take(*input); *count += 1; }
                if *count < *cap { next = self.belts[*input as usize].head_ready(); }
            }
            Node::Station { out, stock } => {
                if *stock > 0 && self.free(*out) { self.put(*out); *stock -= 1; }
                if *stock > 0 { next = self.when_free(*out); }
            }
        }
        self.nodes[n as usize] = node;
        if next == NEVER { NEVER } else { next.max(t + 1) }
    }

    fn machine(&mut self, n: u32) -> &mut Machine {
        match &mut self.nodes[n as usize] { Node::Machine(m) => m, _ => unreachable!() }
    }

    /// Once a second: share the power. Only a changed percentage costs work.
    fn share_power(&mut self, g: usize) {
        let grid = &self.grids[g];
        let mut pct = if grid.supply >= grid.demand { 100 } else { grid.supply * 100 / grid.demand };
        if pct < 20 { pct = 0; }
        let before = grid.pct;
        if pct == before { return; }
        self.grids[g].pct = pct;
        if self.stepped { return; }
        let members = std::mem::take(&mut self.grids[g].members);
        let now = self.now;
        for &n in &members {
            let m = self.machine(n);
            if m.job != Job::Working { continue; }
            m.left -= before * (now - m.since);
            m.since = now;
            m.done = m.finish_at(pct);
            let done = m.done;
            self.retimed += 1;
            if done != NEVER { self.schedule(n, done); }
        }
        self.grids[g].members = members;
    }

    /// Once a second: liquid goes into the pipes and is shared by need.
    fn share_liquid(&mut self, p: usize) {
        let mut pipes = std::mem::replace(&mut self.pipes[p], Pipes { per_second: 0, stored: 0, cap: 0, givers: vec![], takers: vec![] });
        let t = self.now;
        for &n in &pipes.givers {
            let m = self.machine(n);
            let moved = m.waste.min(pipes.cap - pipes.stored);
            if moved == 0 { continue; }
            m.waste -= moved;
            pipes.stored += moved;
            if m.job == Job::Blocked && m.has_room() { self.schedule(n, t + 1); }
        }
        // By-products go first: the water intake only fills up to half, so that a
        // by-product always finds room while anybody drinks.
        if pipes.stored < pipes.cap / 2 { pipes.stored = (pipes.stored + pipes.per_second).min(pipes.cap / 2); }
        let want = |m: &Machine| (m.drinks * 4).saturating_sub(m.tank);
        let total: u64 = pipes.takers.iter().map(|&n| want(self.machine(n))).sum();
        if total > 0 && pipes.stored > 0 {
            let have = pipes.stored.min(total);
            let given: u64 = pipes.takers.iter().map(|&n| have * want(self.machine(n)) / total).sum();
            let mut rest = have - given;
            for &n in &pipes.takers {
                let m = self.machine(n);
                let share = have * want(m) / total;
                let extra = rest.min(want(m) - share);
                rest -= extra;
                m.tank += share + extra;
                if share + extra > 0 && m.job == Job::Idle && m.supplied() { self.schedule(n, t + 1); }
            }
            pipes.stored -= have;
        }
        self.pipes[p] = pipes;
    }

    fn receive(&mut self, letter: Letter) {
        let t = self.now;
        match letter {
            Letter::Cart { station, amount } => {
                if let Node::Station { stock, .. } = &mut self.nodes[station as usize] { *stock += amount; }
                self.schedule(station, t + 1);
            }
            Letter::Switch { machine } => { let m = self.machine(machine); m.on = !m.on; self.schedule(machine, t + 1); }
            Letter::TakeAll { store } => {
                if let Node::Store { count, .. } = &mut self.nodes[store as usize] { *count = 0; }
                self.schedule(store, t + 1);
            }
            Letter::Supply { grid, watts } => self.grids[grid as usize].supply = watts,
        }
    }

    /// The part of a tick after all nodes acted. Its results count from the next tick.
    fn end_tick(&mut self) {
        let t = self.now;
        let phase = (t % SECOND) as usize;
        for g in (phase..self.grids.len()).step_by(SECOND as usize) { self.share_power(g); }
        for p in (phase..self.pipes.len()).step_by(SECOND as usize) { self.share_liquid(p); }
        for r in 0..self.routes.len() {
            let r = self.routes[r];
            if t % r.every != 0 { continue; }
            if let Node::Store { count, .. } = &mut self.nodes[r.store as usize] {
                let amount = r.load.min(*count);
                *count -= amount;
                if amount > 0 {
                    self.outbox.push((t + TRAVEL, r.to_site, Letter::Cart { station: r.station, amount }));
                    self.schedule(r.store, t + 1);
                }
            }
        }
        if self.inbox.first_key_value().is_some_and(|(at, _)| *at <= t) {
            for l in self.inbox.remove(&t).expect("a letter was late") { self.receive(l); }
        }
    }

    fn step(&mut self) {
        self.now += 1;
        if self.stepped {
            for b in self.belts.iter_mut() { b.advance(); }
            for n in self.nodes.iter_mut() {
                if let Node::Machine(m) = n {
                    if m.job == Job::Working { m.left = m.left.saturating_sub(self.grids[m.grid as usize].pct); }
                }
            }
            for n in 0..self.nodes.len() as u32 { self.act(n); }
            for w in self.wheel.iter_mut() { w.clear(); }
            self.wake.iter_mut().for_each(|w| *w = NEVER);
        } else {
            let slot = self.now as usize % WHEEL;
            let mut due = std::mem::take(&mut self.wheel[slot]);
            for &n in &due {
                if self.wake[n as usize] != self.now { continue; }
                self.wake[n as usize] = NEVER;
                let next = self.act(n);
                if next != NEVER { self.schedule(n, next); }
            }
            due.clear();
            self.wheel[slot] = due;
        }
        self.end_tick();
    }

    fn state(&self) -> Vec<u64> {
        let mut v = vec![self.now];
        for b in &self.belts { let p = b.positions(self.now); v.push(p.len() as u64); v.extend(p); }
        for g in &self.grids { v.extend([g.supply, g.demand, g.pct]); }
        for p in &self.pipes { v.push(p.stored); }
        for n in &self.nodes {
            match n {
                Node::Machine(m) => {
                    v.extend(m.have.iter().map(|h| *h as u64));
                    let left = match m.job {
                        Job::Working if self.stepped => m.left,
                        Job::Working => m.left - self.grids[m.grid as usize].pct * (self.now - m.since),
                        _ => 0,
                    };
                    v.extend([m.made as u64, m.tank, m.waste, m.on as u64, m.job as u64, left, m.cycles]);
                }
                Node::Splitter { turn, .. } | Node::Merger { turn, .. } => v.push(*turn as u64),
                Node::Store { count, .. } => v.push(*count),
                Node::Station { stock, .. } => v.push(*stock),
            }
        }
        for (at, l) in &self.inbox { v.push(*at); v.push(l.len() as u64); }
        v
    }
}

fn deliver<B>(sites: &mut [Site<B>]) {
    for i in 0..sites.len() {
        for (at, to, l) in std::mem::take(&mut sites[i].outbox) { sites[to].inbox.entry(at).or_default().push(l); }
    }
}

/// Runs all sites to `end`. Each site runs alone for up to `window(rng)` ticks, then carts
/// change hands. A window may never be longer than the shortest trip.
fn run<B: Belt>(sites: &mut [Site<B>], end: u64, threads: usize, mut window: impl FnMut() -> u64) {
    while sites[0].now < end {
        let until = (sites[0].now + window().min(TRAVEL)).min(end);
        if threads == 1 {
            for s in sites.iter_mut() { while s.now < until { s.step(); } }
        } else {
            let size = sites.len().div_ceil(threads);
            std::thread::scope(|sc| for part in sites.chunks_mut(size) {
                sc.spawn(move || for s in part { while s.now < until { s.step(); } });
            });
        }
        deliver(sites);
    }
}

struct Build { rng: Rng, belts: Vec<(u64, u64)>, ends: Vec<(u32, u32)>, nodes: Vec<Node>, grids: Vec<Grid>, pipes: Vec<Pipes> }
impl Build {
    fn node(&mut self, n: Node) -> u32 { self.nodes.push(n); self.nodes.len() as u32 - 1 }
    fn belt(&mut self, gap: u64) -> u32 {
        let travel = gap + 10 + self.rng.below(200);
        self.belts.push((travel, gap));
        self.ends.push((0, 0));
        self.belts.len() as u32 - 1
    }
    fn machine(&mut self, ins: &[(u32, u32)], out: (u32, u32), ticks: u64, drinks: u64, spills: u64) {
        let grid = self.grids.len() as u32 - 1;
        let watts = 1000 + 500 * self.rng.below(10);
        let n = self.node(Node::Machine(Machine {
            ins: ins.to_vec(), have: vec![0; ins.len()], out: Some(out), made: 0, drinks, tank: 0, spills, waste: 0,
            grid, watts, on: true, work: ticks * 100, left: 0, since: 0, done: NEVER, job: Job::Idle, cycles: 0,
        }));
        for (b, _) in ins { self.ends[*b as usize].1 = n; }
        self.ends[out.0 as usize].0 = n;
        let last = self.grids.last_mut().unwrap();
        last.members.push(n);
        last.supply += watts;
        let pipes = self.pipes.last_mut().unwrap();
        if drinks > 0 { pipes.takers.push(n); }
        if spills > 0 { pipes.givers.push(n); }
    }
    fn split(&mut self, input: u32, outs: &[u32]) {
        let n = self.node(Node::Splitter { input, outs: outs.to_vec(), turn: 0 });
        self.ends[input as usize].1 = n;
        for b in outs { self.ends[*b as usize].0 = n; }
    }
    fn merge(&mut self, ins: &[u32], out: u32) {
        let n = self.node(Node::Merger { ins: ins.to_vec(), out, turn: 0 });
        for b in ins { self.ends[*b as usize].1 = n; }
        self.ends[out as usize].0 = n;
    }
}

/// `modules` lines of 9 machines. Every 20 lines share one shaft network, every 5
/// one pipe network. The last machine of each line also needs a part that arrives by
/// cart or, with `busy`, only what the line makes itself, so that nearly all keep running.
/// `power` is the supply in percent of what all machines together would use.
fn build<B: Belt>(seed: u64, index: usize, count: usize, modules: u32, busy: bool, power: u64, stepped: bool) -> Site<B> {
    let mut b = Build { rng: Rng(seed * 1000 + index as u64), belts: vec![], ends: vec![], nodes: vec![], grids: vec![], pipes: vec![] };
    let durations = [40, 60, 80, 100, 120, 160, 200, 240];
    let mut routes = vec![];
    for line in 0..modules {
        if line % 20 == 0 { b.grids.push(Grid { supply: 0, demand: 0, pct: 100, members: vec![] }); }
        if line % 5 == 0 {
            let per_second = if busy { 60_000 } else { 2_000 + b.rng.below(12_000) };
            b.pipes.push(Pipes { per_second, stored: 0, cap: 100_000, givers: vec![], takers: vec![] });
        }
        let pick = |b: &mut Build| if busy { 40 } else { durations[b.rng.below(8) as usize] };
        let ore: Vec<u32> = (0..3).map(|_| { let o = b.belt(20); b.machine(&[], (o, 1), 40, 0, 0); o }).collect();
        let main = b.belt(10);
        b.merge(&ore, main);
        let feeds: Vec<u32> = (0..3).map(|_| b.belt(10)).collect();
        b.split(main, &feeds);
        let plates: Vec<u32> = feeds.iter().map(|f| {
            let p = b.belt(20);
            let (d, drinks) = (pick(&mut b), 500 + b.rng.below(1500));
            let n = if busy { 1 } else { 1 + b.rng.below(3) as u32 };
            b.machine(&[(*f, n)], (p, 1), d, drinks, 0);
            p
        }).collect();
        let bus = b.belt(10);
        b.merge(&plates, bus);
        let parts: Vec<u32> = (0..3).map(|_| b.belt(20)).collect();
        b.split(bus, &parts);
        let mut last: Vec<(u32, u32)> = (0..2).map(|i| {
            let s = b.belt(20);
            let (d, spills) = (pick(&mut b), 100 + b.rng.below(400));
            b.machine(&[(parts[i], 1)], (s, 1), d, 0, spills);
            (s, 1)
        }).collect();
        last.push((parts[2], 1));
        if !busy {
            let c = b.belt(20);
            let station = b.node(Node::Station { out: c, stock: 0 });
            b.ends[c as usize].0 = station;
            last.push((c, 1));
        }
        let done = b.belt(20);
        let d = pick(&mut b);
        b.machine(&last, (done, 2), d, 0, 0);
        let store = b.node(Node::Store { input: done, count: if busy { 0 } else { 60 }, cap: 400 + if busy { 1 << 40 } else { 0 } });
        b.ends[done as usize].1 = store;
        // Every line has the same number of nodes, so the matching station elsewhere has the same number.
        if !busy {
            routes.push(Route { store, to_site: (index + 1) % count, station: store - 2, every: 700 + 100 * (line as u64 % 5), load: 30 });
        }
    }
    for g in b.grids.iter_mut() { g.supply = g.supply * power / 100; }
    let (n, k) = (b.nodes.len(), b.belts.len());
    let mut site = Site {
        now: 0, stepped, belts: b.belts.iter().map(|(t, g)| B::new(*t, *g)).collect(), ends: b.ends, nodes: b.nodes,
        grids: b.grids, pipes: b.pipes, routes, inbox: BTreeMap::new(), outbox: vec![],
        wake: vec![NEVER; n], wheel: vec![vec![]; WHEEL], starved: vec![false; k], events: 0, retimed: 0,
    };
    for i in 0..n as u32 { site.schedule(i, 1); }
    site
}

/// Player actions at random ticks: switches, emptied stores, more or less power.
fn add_actions<B>(sites: &mut [Site<B>], seed: u64, end: u64, count: u64) {
    let mut rng = Rng(seed);
    for _ in 0..count {
        let i = rng.below(sites.len() as u64) as usize;
        let s = &mut sites[i];
        let at = 1 + rng.below(end - 1);
        let n = rng.below(s.nodes.len() as u64) as u32;
        let g = rng.below(s.grids.len() as u64) as u32;
        let full: u64 = s.grids[g as usize].members.iter().map(|m| if let Node::Machine(m) = &s.nodes[*m as usize] { m.watts } else { 0 }).sum();
        let letter = match &s.nodes[n as usize] {
            Node::Machine(_) if rng.below(2) == 0 => Letter::Switch { machine: n },
            Node::Store { .. } => Letter::TakeAll { store: n },
            _ => Letter::Supply { grid: g, watts: full * rng.below(130) / 100 },
        };
        s.inbox.entry(at).or_default().push(letter);
    }
}

fn made<B>(sites: &[Site<B>]) -> u64 {
    sites.iter().flat_map(|s| &s.nodes).map(|n| if let Node::Machine(m) = n { m.cycles } else { 0 }).sum()
}

fn main() {
    println!("== 1. liquids, power and switches against the slow reference, every tick");
    for (seed, power) in [(1, 100), (2, 70), (3, 45), (4, 30)] {
        let end = 20_000;
        let mut slow: Vec<Site<Stepped>> = (0..3).map(|i| build(seed, i, 3, 10, false, power, true)).collect();
        let mut fast: Vec<Site<Timed>> = (0..3).map(|i| build(seed, i, 3, 10, false, power, false)).collect();
        add_actions(&mut slow, seed, end, 300);
        add_actions(&mut fast, seed, end, 300);
        let mut lowest = 100;
        for t in 1..=end {
            run(&mut slow, t, 1, || 1);
            run(&mut fast, t, 1, || 1);
            lowest = lowest.min(fast.iter().flat_map(|s| &s.grids).map(|g| g.pct).min().unwrap());
            for (a, b) in slow.iter().zip(&fast) { assert_eq!(a.state(), b.state(), "seed {seed}, tick {t}"); }
        }
        println!("seed {seed}: equal at each of {end} ticks, power {power}%, 300 actions, slowest network {lowest}%, {} cycles made", made(&fast));
    }

    println!("== 2. far sites in long stretches against all sites tick by tick");
    let mut stretches = 0;
    for seed in 10..30u64 {
        let end = 72_000; // one game hour
        let start: Vec<Site<Timed>> = {
            let mut s: Vec<_> = (0..5).map(|i| build(seed, i, 5, 12, false, 60 + 3 * (seed - 10), false)).collect();
            add_actions(&mut s, seed, end, 400);
            s
        };
        let (mut near, mut far) = (start.clone(), start);
        run(&mut near, end, 1, || 1);
        let mut rng = Rng(seed ^ 99);
        run(&mut far, end, 1 + (seed % 4) as usize, || { stretches += 1; 1 + rng.below(TRAVEL) });
        for (a, b) in near.iter().zip(&far) { assert_eq!(hash(&a.state()), hash(&b.state()), "seed {seed}"); }
        assert!(made(&near) > 0);
    }
    println!("20 worlds of 5 sites, one game hour each, carts between sites, 400 actions each, {stretches} stretches of random length up to a minute, 1 to 4 threads: all equal");

    println!("== 3. cost at world size, 1 thread");
    for (what, busy, power) in [("enough power", true, 100), ("power short, 70%", true, 70), ("power of every network changes every second", true, 69), ("bottlenecks and carts", false, 100)] {
        let mut sites: Vec<Site<Timed>> = (0..20).map(|i| build(1, i, 20, 223, busy, power, false)).collect();
        let machines: u64 = sites.iter().flat_map(|s| &s.grids).map(|g| g.members.len() as u64).sum();
        run(&mut sites, 36_000, 4, || TRAVEL);
        let work = |s: &[Site<Timed>]| -> u64 {
            s.iter().flat_map(|s| &s.nodes).map(|n| if let Node::Machine(m) = n { m.cycles * m.work / 100 } else { 0 }).sum()
        };
        let (w0, r0) = (work(&sites), sites.iter().map(|s| s.retimed).sum::<u64>());
        let (mut worst, start) = (0.0f64, Instant::now());
        for i in 0..2400u64 {
            if power == 69 && i % SECOND == 0 {
                for g in sites.iter_mut().flat_map(|s| s.grids.iter_mut()) {
                    g.supply = if i / SECOND % 2 == 0 { g.supply * 5 / 4 } else { g.supply * 4 / 5 };
                }
            }
            let t = Instant::now();
            let to = sites[0].now + 1;
            run(&mut sites, to, 1, || 1);
            worst = worst.max(t.elapsed().as_secs_f64() * 1e3);
        }
        let near = start.elapsed().as_secs_f64() * 1e3 / 2400.0;
        let share = 100 * (work(&sites) - w0) / (2400 * machines);
        let retimed = (sites.iter().map(|s| s.retimed).sum::<u64>() - r0) / 120;
        // The two sharing steps alone.
        let mut copy = sites.clone();
        let t = Instant::now();
        for s in copy.iter_mut() { for g in 0..s.grids.len() { s.share_power(g); } }
        let power_ms = t.elapsed().as_secs_f64() * 1e3 / SECOND as f64;
        let t = Instant::now();
        for s in copy.iter_mut() { for p in 0..s.pipes.len() { s.share_liquid(p); } }
        let pipe_ms = t.elapsed().as_secs_f64() * 1e3 / SECOND as f64;
        let start = Instant::now();
        let to = sites[0].now + 2400;
        run(&mut sites, to, 1, || TRAVEL);
        let far = start.elapsed().as_secs_f64() * 1e3 / 2400.0;
        println!("{what}: {machines} machines work {share}% of the time, {} pipe and {} shaft networks",
                 sites.iter().map(|s| s.pipes.len()).sum::<usize>(), sites.iter().map(|s| s.grids.len()).sum::<usize>());
        println!("   {near:.2} ms per tick (worst {worst:.2}); of that pipes about {pipe_ms:.3}, sharing power about {power_ms:.3}; {retimed} machines retimed a second; a minute at a time {far:.2} ms");
    }
}

fn hash(v: &[u64]) -> u128 {
    let (mut a, mut b) = (0xcbf29ce484222325u64, 0x9E3779B97F4A7C15u64);
    for x in v {
        a = (a ^ x).wrapping_mul(0x100000001b3).rotate_left(23);
        b = (b.rotate_left(29) ^ x).wrapping_mul(0xBF58476D1CE4E5B9);
    }
    (a as u128) << 64 | b as u128
}
