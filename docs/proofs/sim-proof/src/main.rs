//! Throwaway proof for the simulation plan. It answers, with measurements:
//!  1. Does a factory computed only at its events give exactly the state of one
//!     computed item by item, tick by tick?
//!  2. What does a tick cost at world size, near and far?
//!  3. Does skipping whole repeating cycles keep the exact state, and when does it help?
//!  4. How big is a snapshot?
//! All state is integers. Every connection takes at least one tick, so nodes
//! acting in the same tick can never see each other: order and threads don't matter.
use std::collections::{HashMap, VecDeque};
use std::time::Instant;

const NEVER: u64 = u64::MAX;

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

#[derive(Clone)]
enum Node {
    Machine { ins: Vec<(u32, u32)>, out: Option<(u32, u32)>, dur: u64, have: Vec<u32>, made: u32, done: u64, cycles: u64 },
    Splitter { input: u32, outs: Vec<u32>, turn: u32 },
    Merger { ins: Vec<u32>, out: u32, turn: u32 },
    Store { input: u32, count: u64, cap: u64 },
}

const WHEEL: usize = 1024;

#[derive(Clone)]
struct Site<B> {
    now: u64,
    belts: Vec<B>,
    ends: Vec<(u32, u32)>, // belt: from node, to node
    nodes: Vec<Node>,
    wake: Vec<u64>,
    wheel: Vec<Vec<u32>>,
    starved: Vec<bool>, // belt: its source waits for a pop
    events: u64,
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
            let src = self.ends[b as usize].0;
            let at = self.belts[b as usize].tail_free();
            self.schedule(src, at.max(t + 1));
        }
    }
    fn put(&mut self, b: u32) {
        let t = self.now;
        let was_empty = self.belts[b as usize].head_ready() == NEVER;
        self.belts[b as usize].push(t);
        if was_empty {
            let dst = self.ends[b as usize].1;
            let at = self.belts[b as usize].head_ready();
            self.schedule(dst, at.max(t + 1));
        }
    }
    fn ready(&self, b: u32) -> bool { self.belts[b as usize].head_ready() <= self.now }
    fn free(&self, b: u32) -> bool { self.belts[b as usize].tail_free() <= self.now }
    /// When this output could next accept, noting that we wait if it is unknown.
    fn when_free(&mut self, b: u32) -> u64 {
        let at = self.belts[b as usize].tail_free();
        if at == NEVER { self.starved[b as usize] = true; }
        at
    }

    /// Lets one node act at the current tick and returns when it wants to act again.
    fn act(&mut self, n: u32) -> u64 {
        self.events += 1;
        let t = self.now;
        let mut node = std::mem::replace(&mut self.nodes[n as usize], Node::Merger { ins: vec![], out: 0, turn: 0 });
        let mut next = NEVER;
        match &mut node {
            Node::Machine { ins, out, dur, have, made, done, cycles } => {
                let batch = out.map_or(1, |o| o.1);
                if *done <= t && *made <= batch {
                    *made += batch;
                    *done = NEVER;
                    *cycles += 1;
                }
                if *done == NEVER && ins.iter().zip(have.iter()).all(|(i, h)| *h >= i.1) {
                    for (i, h) in ins.iter().zip(have.iter_mut()) { *h -= i.1; }
                    *done = t + *dur;
                }
                for (i, h) in ins.iter().zip(have.iter_mut()) {
                    if *h < 2 * i.1 && self.ready(i.0) { self.take(i.0); *h += 1; }
                }
                if let Some((b, _)) = out {
                    if *made > 0 && self.free(*b) { self.put(*b); *made -= 1; }
                }
                // What could happen next?
                if *done != NEVER {
                    if *made <= batch { next = next.min(*done); }
                } else if ins.iter().zip(have.iter()).all(|(i, h)| *h >= i.1) { next = t + 1; }
                for (i, h) in ins.iter().zip(have.iter()) {
                    if *h < 2 * i.1 { next = next.min(self.belts[i.0 as usize].head_ready()); }
                }
                if let Some((b, _)) = out { if *made > 0 { next = next.min(self.when_free(*b)); } }
            }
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
        }
        self.nodes[n as usize] = node;
        if next == NEVER { NEVER } else { next.max(t + 1) }
    }

    /// Reference: every item moves and every node acts, every tick.
    fn step_all(&mut self) {
        self.now += 1;
        for b in self.belts.iter_mut() { b.advance(); }
        for n in 0..self.nodes.len() as u32 { self.act(n); }
        for w in self.wheel.iter_mut() { w.clear(); }
        self.wake.iter_mut().for_each(|w| *w = NEVER);
    }

    fn step_events(&mut self) {
        self.now += 1;
        let slot = self.now as usize % WHEEL;
        let mut due = std::mem::take(&mut self.wheel[slot]);
        for &n in &due {
            if self.wake[n as usize] != self.now { continue; }
            self.wake[n as usize] = NEVER;
            let next = self.act(n);
            if next != NEVER { self.schedule(n, next); }
        }
        due.clear();
        self.wheel[slot] = due; // nothing schedules into the current slot: delays are 1..WHEEL-1
    }
    fn run_to(&mut self, t: u64) { while self.now < t { self.step_events(); } }

    /// Complete visible state, independent of how it was computed.
    fn state(&self) -> Vec<u64> {
        let mut v = vec![self.now];
        for b in &self.belts { let p = b.positions(self.now); v.push(p.len() as u64); v.extend(p); }
        for n in &self.nodes { self.node_state(n, &mut v, true); }
        v
    }
    fn node_state(&self, n: &Node, v: &mut Vec<u64>, counters: bool) {
        match n {
            Node::Machine { have, made, done, cycles, .. } => {
                v.extend(have.iter().map(|h| *h as u64));
                v.push(*made as u64);
                v.push(if *done == NEVER { NEVER } else { done.saturating_sub(self.now) });
                if counters { v.push(*cycles); }
            }
            Node::Splitter { turn, .. } | Node::Merger { turn, .. } => v.push(*turn as u64),
            Node::Store { count, cap, .. } => v.push(if counters { *count } else { (count >= cap) as u64 }),
        }
    }
}

impl Site<Timed> {
    /// State without absolute times and running totals: equal means it repeats from here.
    fn shape(&self) -> Vec<u64> {
        let mut v = vec![];
        for b in &self.belts { let p = b.positions(self.now); v.push(p.len() as u64); v.extend(p); }
        for n in &self.nodes { self.node_state(n, &mut v, false); }
        v
    }
    fn totals(&self) -> Vec<u64> {
        self.nodes.iter().map(|n| match n {
            Node::Machine { cycles, .. } => *cycles,
            Node::Store { count, .. } => *count,
            _ => 0,
        }).collect()
    }
    /// Runs to `end`, skipping whole cycles once the shape repeats. Returns ticks skipped.
    fn run_skipping(&mut self, end: u64, every: u64) -> u64 {
        let mut seen: HashMap<u128, (u64, Vec<u64>)> = HashMap::new();
        let mut skipped = 0;
        while self.now + every <= end {
            self.run_to(self.now + every);
            let shape = self.shape();
            if let Some((then, before)) = seen.get(&hash(&shape)) {
                let period = self.now - then;
                let gain: Vec<u64> = self.totals().iter().zip(before).map(|(a, b)| a - b).collect();
                let mut k = (end - self.now) / period;
                for (n, g) in self.nodes.iter().zip(&gain) {
                    if let Node::Store { count, cap, .. } = n {
                        if *g > 0 { k = k.min(((cap - count) / g).saturating_sub(1)); }
                    }
                }
                if k > 0 {
                    self.shift(k * period, k, &gain);
                    skipped += k * period;
                    seen.clear();
                    continue;
                }
            }
            seen.insert(hash(&shape), (self.now, self.totals()));
        }
        self.run_to(end);
        skipped
    }
    fn shift(&mut self, by: u64, k: u64, gain: &[u64]) {
        self.now += by;
        for b in self.belts.iter_mut() {
            b.entered.iter_mut().for_each(|e| *e += by);
            b.last_pop += by;
        }
        for (n, g) in self.nodes.iter_mut().zip(gain) {
            match n {
                Node::Machine { done, cycles, .. } => { if *done != NEVER { *done += by; } *cycles += k * g; }
                Node::Store { count, .. } => *count += k * g,
                _ => {}
            }
        }
        for w in self.wheel.iter_mut() { w.clear(); }
        let old = std::mem::replace(&mut self.wake, vec![NEVER; self.nodes.len()]);
        for (n, w) in old.into_iter().enumerate() { if w != NEVER { self.schedule(n as u32, w + by); } }
    }
    /// Compact bytes: enough to rebuild the site, given its layout.
    fn snapshot(&self) -> Vec<u8> {
        let mut out = vec![];
        let mut put = |mut x: u64| loop {
            let b = (x & 127) as u8; x >>= 7;
            if x == 0 { out.push(b); break } else { out.push(b | 128) }
        };
        for b in &self.belts {
            put(b.entered.len() as u64);
            put((self.now - b.last_pop).min(b.travel + b.gap));
            let mut prev = self.now;
            for e in b.entered.iter().rev() { put(prev - e); prev = *e; }
        }
        let mut v = vec![];
        for n in &self.nodes { self.node_state(n, &mut v, true); }
        for x in v { put(if x == NEVER { 0 } else { x + 1 }); }
        out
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

struct Build { rng: Rng, belts: Vec<(u64, u64)>, ends: Vec<(u32, u32)>, nodes: Vec<Node> }
impl Build {
    fn node(&mut self, n: Node) -> u32 { self.nodes.push(n); self.nodes.len() as u32 - 1 }
    fn belt(&mut self, gap: u64) -> u32 {
        let travel = gap + 10 + self.rng.below(200);
        self.belts.push((travel, gap));
        self.ends.push((0, 0));
        self.belts.len() as u32 - 1
    }
    fn machine(&mut self, ins: &[(u32, u32)], out: Option<(u32, u32)>, dur: u64) {
        let n = Node::Machine { ins: ins.to_vec(), out, dur, have: vec![0; ins.len()], made: 0, done: NEVER, cycles: 0 };
        let n = self.node(n);
        for (b, _) in ins { self.ends[*b as usize].1 = n; }
        if let Some((b, _)) = out { self.ends[b as usize].0 = n; }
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

/// A site of `modules` production lines of 9 machines each, some starved, some
/// backed up. With `busy` every machine is fast enough, so nearly all keep running. With `linked` each line also feeds the next, so the site is one network.
fn build<B: Belt>(seed: u64, modules: u32, linked: bool, store_cap: u64, busy: bool) -> Site<B> {
    let mut b = Build { rng: Rng(seed), belts: vec![], ends: vec![], nodes: vec![] };
    let durations = [40, 60, 80, 100, 120, 160, 200, 240];
    let mut carry: Option<u32> = None;
    for _ in 0..modules {
        let ore: Vec<u32> = (0..3).map(|_| {
            let o = b.belt(20);
            let d = if busy { 40 } else { [20, 40][b.rng.below(2) as usize] };
            b.machine(&[], Some((o, 1)), d);
            o
        }).collect();
        let main = b.belt(10);
        b.merge(&ore, main);
        let feeds: Vec<u32> = (0..3).map(|_| b.belt(10)).collect();
        b.split(main, &feeds);
        let plates: Vec<u32> = feeds.iter().map(|f| {
            let p = b.belt(20);
            let (mut d, mut n) = (durations[b.rng.below(8) as usize], 1 + b.rng.below(3) as u32);
            let mut made = 1 + b.rng.below(2) as u32;
            if busy { (d, n, made) = (40, 1, 1); }
            b.machine(&[(*f, n)], Some((p, made)), d);
            p
        }).collect();
        let bus = b.belt(10);
        b.merge(&plates, bus);
        let parts: Vec<u32> = (0..3).map(|_| b.belt(20)).collect();
        b.split(bus, &parts);
        let sub: Vec<u32> = (0..2).map(|i| {
            let s = b.belt(20);
            let (mut d, mut n) = (durations[b.rng.below(8) as usize], 1 + b.rng.below(4) as u32);
            if busy { (d, n) = (40, 1); }
            b.machine(&[(parts[i], n)], Some((s, 1)), d);
            s
        }).collect();
        let mut ins = if busy { vec![(sub[0], 1), (sub[1], 1), (parts[2], 1)] } else { vec![(sub[0], 1), (sub[1], 2), (parts[2], 3)] };
        if let Some(c) = carry.take() { ins.push((c, 1)); }
        let done = b.belt(20);
        let d = if busy { 40 } else { durations[b.rng.below(8) as usize] };
        b.machine(&ins, Some((done, 2)), d);
        let end = if linked {
            let (keep, pass) = (b.belt(20), b.belt(20));
            b.split(done, &[keep, pass]);
            carry = Some(pass);
            keep
        } else { done };
        let s = b.node(Node::Store { input: end, count: 0, cap: store_cap });
        b.ends[end as usize].1 = s;
    }
    if let Some(c) = carry {
        let s = b.node(Node::Store { input: c, count: 0, cap: store_cap });
        b.ends[c as usize].1 = s;
    }
    let (n, k) = (b.nodes.len(), b.belts.len());
    let mut site = Site {
        now: 0, belts: b.belts.iter().map(|(t, g)| B::new(*t, *g)).collect(), ends: b.ends, nodes: b.nodes,
        wake: vec![NEVER; n], wheel: vec![vec![]; WHEEL], starved: vec![false; k], events: 0,
    };
    for i in 0..n as u32 { site.schedule(i, 1); }
    site
}

fn main() {
    println!("== 1. exact match, item by item, against the slow reference");
    for (seed, linked, cap, busy) in [(1, true, NEVER, false), (2, false, NEVER, false), (3, true, 40, false), (4, false, 25, false), (5, true, 300, false), (6, true, NEVER, true)] {
        let mut slow = build::<Stepped>(seed, 12, linked, cap, busy);
        let mut fast = build::<Timed>(seed, 12, linked, cap, busy);
        for t in 1..=30_000u64 {
            slow.step_all();
            fast.step_events();
            if t < 3000 || t % 97 == 0 { assert_eq!(slow.state(), fast.state(), "seed {seed} differs at tick {t}"); }
        }
        println!("seed {seed}: 30000 ticks equal, {} machines, linked {linked}, busy {busy}, stores {}", 12 * 9, if cap == NEVER { "endless".into() } else { format!("full at {cap}") });
    }

    for busy in [false, true] {
    println!("== 2. cost of a full world, {}", if busy { "nearly everything running" } else { "with bottlenecks" });
    let modules = 223;
    let mut sites: Vec<Site<Timed>> = (0..20).map(|s| build(s, modules, true, NEVER, busy)).collect();
    let machines: usize = sites.iter().flat_map(|s| &s.nodes).filter(|n| matches!(n, Node::Machine { .. })).count();
    let belts: usize = sites.iter().map(|s| s.belts.len()).sum();
    let warm = 120_000; // long enough for goods to pass through the whole chain of lines
    sites.iter_mut().for_each(|s| s.run_to(warm));
    let items: usize = sites.iter().flat_map(|s| &s.belts).map(|b| b.entered.len()).sum();
    println!("{machines} machines, {belts} belt runs, {items} items on belts, after 100 game minutes");
    let work = |sites: &[Site<Timed>]| -> u64 {
        sites.iter().flat_map(|s| &s.nodes).map(|n| if let Node::Machine { cycles, dur, .. } = n { cycles * dur } else { 0 }).sum()
    };
    let work0 = work(&sites);
    let ev0: u64 = sites.iter().map(|s| s.events).sum();
    let mut worst = 0.0f64;
    let start = Instant::now();
    for _ in 0..2400 {
        let t = Instant::now();
        for s in sites.iter_mut() { s.step_events(); }
        worst = worst.max(t.elapsed().as_secs_f64() * 1e3);
    }
    let each = start.elapsed().as_secs_f64() * 1e3 / 2400.0;
    let ev: u64 = sites.iter().map(|s| s.events).sum::<u64>() - ev0;
    println!("machines work {}% of the time", 100 * (work(&sites) - work0) / (2400 * machines as u64));
    println!("every site every tick, 1 thread:   {each:.3} ms per tick (worst {worst:.2}), {} events per tick", ev / 2400);
    let start = Instant::now();
    for _ in 0..120 { for s in sites.iter_mut() { s.run_to(s.now + 20); } }
    println!("site by site, 1 second at a time:  {:.3} ms per tick", start.elapsed().as_secs_f64() * 1e3 / 2400.0);
    let start = Instant::now();
    for s in sites.iter_mut() { s.run_to(s.now + 2400); }
    println!("site by site in one go, 1 thread:  {:.3} ms per tick", start.elapsed().as_secs_f64() * 1e3 / 2400.0);
    let mut copy = sites.clone();
    let start = Instant::now();
    std::thread::scope(|sc| for part in sites.chunks_mut(5) {
        sc.spawn(move || for s in part { s.run_to(s.now + 2400); });
    });
    println!("site by site in one go, 4 threads: {:.3} ms per tick", start.elapsed().as_secs_f64() * 1e3 / 2400.0);
    for s in copy.iter_mut().rev() { s.run_to(s.now + 2400); }
    assert!(sites.iter().zip(&copy).all(|(a, b)| a.state() == b.state()));
    println!("4 threads and 1 thread in reverse order end in the same state");
    let mut slow = build::<Stepped>(0, modules, true, NEVER, busy);
    for _ in 0..3000 { slow.step_all(); }
    let start = Instant::now();
    for _ in 0..200 { slow.step_all(); }
    println!("slow reference, 1 site x 20:       {:.1} ms per tick", start.elapsed().as_secs_f64() * 1e3 / 200.0 * 20.0);

    let raw: Vec<u8> = sites.iter().flat_map(|s| s.snapshot()).collect();
    std::fs::write("target/world.bin", &raw).unwrap();
    std::fs::write("target/site.bin", sites[0].snapshot()).unwrap();
    println!("moving state: world {} kB, one site {} kB, before compression", raw.len() / 1000, sites[0].snapshot().len() / 1000);
    }
    println!("== 3. skipping whole cycles, 10 game hours");
    for (what, modules, linked, cap) in [("one line", 1, false, NEVER), ("one line, store fills", 1, false, 2000),
                                         ("5 linked lines", 5, true, NEVER), ("223 linked lines", 223, true, NEVER)] {
        let end = 720_000;
        let runs = if modules > 100 { 1 } else { 10 };
        let (mut plain, mut quick, mut skipped, mut found) = (0.0, 0.0, 0, 0);
        for seed in 0..runs {
            let mut a = build::<Timed>(100 + seed, modules, linked, cap, false);
            let mut b = a.clone();
            let t = Instant::now(); a.run_to(end); plain += t.elapsed().as_secs_f64();
            let t = Instant::now(); let s = b.run_skipping(end, 1200); quick += t.elapsed().as_secs_f64();
            assert_eq!(a.state(), b.state(), "{what}, seed {seed}");
            skipped += s; found += (s > 0) as u32;
        }
        println!("{what}: same state in {runs} of {runs}; cycle found in {found}, {:.0}% of time skipped, {:.0} ms -> {:.0} ms",
                 100.0 * skipped as f64 / (end * runs) as f64, plain * 1e3 / runs as f64, quick * 1e3 / runs as f64);
    }

}
