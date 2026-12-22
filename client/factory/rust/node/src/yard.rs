//! A stand-in for the simulation, just enough to see goods go round: belts that queue, and machines
//! that take goods, need time and give the product. The client core takes this over.

use ff_factory_view::goods::{Goods, OnBelt};
use ff_factory_view::inside::{Store, Work};
use ff_factory_view::layout::State;
use std::collections::VecDeque;

/// Metres between the middles of two goods in a queue.
const GAP: f32 = 0.45;
/// Seconds without work before a machine counts as standing still.
const PATIENCE: f32 = 0.6;

/// A machine and the number of its opening.
pub type Opening = (usize, usize);

pub struct Line {
    pub length: f32,
    pub speed: f32,
    pub good: u16,
    /// Metres between goods on a line that comes from nowhere.
    pub every: f32,
    pub moving: bool,
    pub from: Option<Opening>,
    pub to: Option<Opening>,
    /// The one nearest the end is in front.
    goods: VecDeque<OnBelt>,
    filled: bool,
}

impl Line {
    pub fn new(length: f32, speed: f32, good: u16, per_metre: f32) -> Self {
        let every = if per_metre > 0.0 { (1.0 / per_metre).max(GAP) } else { f32::INFINITY };
        let (moving, filled, from, to) = (true, false, None, None);
        Self { length, speed, good, every, moving, from, to, goods: VecDeque::new(), filled }
    }
}

pub struct Machine {
    /// How many goods one piece of work takes and gives at each opening; 1 where nothing is said.
    pub recipe: [Vec<u32>; 2],
    /// Openings without a belt take part with 0 goods.
    pub takes: Vec<Store>,
    pub gives: Vec<Store>,
    /// For one piece of work.
    pub seconds: f32,
    /// Set from outside, instead of what follows from its goods.
    pub forced: Option<State>,
    progress: Option<f32>,
    idle: f32,
}

impl Default for Machine {
    fn default() -> Self {
        let (takes, gives, recipe) = (vec![], vec![], [vec![], vec![]]);
        Self { recipe, takes, gives, seconds: 2.0, forced: None, progress: None, idle: 0.0 }
    }
}

impl Machine {
    /// Before the belts are joined to the openings again. What lies in the stores stays.
    pub fn part(&mut self, into: usize, out: usize) {
        self.takes.resize(into, Store::default());
        self.gives.resize(out, Store::default());
        self.takes.iter_mut().chain(&mut self.gives).for_each(|s| s.per_work = 0);
    }

    pub fn join_in(&mut self, n: usize, good: u16) {
        (self.takes[n].good, self.takes[n].per_work) = (good, self.recipe[0].get(n).copied().unwrap_or(1));
    }

    pub fn join_out(&mut self, n: usize, good: u16) {
        (self.gives[n].good, self.gives[n].per_work) = (good, self.recipe[1].get(n).copied().unwrap_or(1));
    }

    pub fn state(&self) -> State {
        let full = self.gives.iter().any(|g| g.per_work > 0 && g.count >= g.per_work * 2);
        match self.forced {
            Some(s) => s,
            None if self.idle < PATIENCE => State::Running,
            None if full => State::Blocked,
            None => State::Waiting,
        }
    }

    fn tick(&mut self, seconds: f32) {
        if self.forced.is_some() {
            return;
        }
        if let Some(p) = &mut self.progress {
            *p += seconds / self.seconds.max(0.1);
            if *p < 1.0 {
                return;
            }
            self.gives.iter_mut().for_each(|g| g.count += g.per_work);
            self.progress = None;
        }
        let used = self.takes.iter().any(|t| t.per_work > 0);
        let ready = self.takes.iter().all(|t| t.count >= t.per_work);
        let room = self.gives.iter().all(|g| g.per_work == 0 || g.count < g.per_work * 2);
        if used && ready && room {
            self.takes.iter_mut().for_each(|t| t.count -= t.per_work);
            self.progress = Some(0.0);
            self.idle = 0.0;
        } else {
            self.idle += seconds;
        }
    }
}

#[derive(Default)]
pub struct Yard {
    pub lines: Vec<Line>,
    pub machines: Vec<Machine>,
}

impl Yard {
    pub fn tick(&mut self, seconds: f32) {
        self.machines.iter_mut().for_each(|m| m.tick(seconds));
        for line in &mut self.lines {
            line.tick(&mut self.machines, seconds);
        }
    }
}

impl Line {
    /// For a line that is taken away.
    pub fn stop(&mut self) {
        self.goods.clear();
        (self.filled, self.moving, self.from, self.to) = (true, false, None, None);
    }

    fn tick(&mut self, machines: &mut [Machine], seconds: f32) {
        if !self.filled {
            self.filled = true;
            if self.from.is_none() && self.every.is_finite() {
                let count = (self.length / self.every) as usize;
                let at = |i| OnBelt { at: i as f32 * self.every, moved: 0.0, good: self.good };
                self.goods = (0..=count).rev().map(at).collect();
            }
        }
        if !self.moving {
            self.goods.iter_mut().for_each(|g| g.moved = 0.0);
            return;
        }
        let step = self.speed * seconds;
        // Whoever gets to the end leaves, if there is room for it.
        if self.goods.front().is_some_and(|g| g.at + step >= self.length) {
            let accepted = match self.to {
                Some((m, port)) => {
                    let store = &mut machines[m].takes[port];
                    let room = store.count < store.per_work * 2 + 1;
                    store.count += u32::from(room);
                    room
                }
                None => true,
            };
            if accepted {
                self.goods.pop_front();
            }
        }
        let mut limit = self.length;
        for g in &mut self.goods {
            let at = (g.at + step).min(limit).max(g.at);
            g.moved = at - g.at;
            g.at = at;
            limit = at - GAP;
        }
        let free = self.goods.back().map_or(f32::INFINITY, |g| g.at);
        if let Some((m, port)) = self.from {
            let store = &mut machines[m].gives[port];
            if store.count > 0 && free >= GAP {
                store.count -= 1;
                self.goods.push_back(OnBelt { at: 0.0, moved: 0.0, good: self.good });
            }
        } else if free.is_finite() && free >= self.every {
            let at = free - self.every;
            self.goods.push_back(OnBelt { at, moved: at, good: self.good });
        } else if self.goods.is_empty() && self.every.is_finite() {
            self.goods.push_back(OnBelt { at: 0.0, moved: 0.0, good: self.good });
        }
    }
}

impl Goods for Yard {
    fn on_belt(&self, belt: u32, out: &mut Vec<OnBelt>) {
        // Distances must not go down.
        out.extend(self.lines[belt as usize].goods.iter().rev());
    }

    fn in_machine(&self, machine: u32, out: &mut Work) -> bool {
        let m = &self.machines[machine as usize];
        out.busy = m.progress.is_some();
        out.progress = m.progress.unwrap_or(0.0);
        out.takes.extend(&m.takes);
        out.gives.extend(&m.gives);
        true
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// One belt in, one machine, one belt out.
    fn yard(out_moves: bool) -> Yard {
        let mut into = Line::new(5.0, 1.0, 0, 1.0);
        into.to = Some((0, 0));
        let mut out = Line::new(3.0, 1.0, 1, 0.0);
        out.from = Some((0, 0));
        out.moving = out_moves;
        let store = |good| Store { good, count: 0, per_work: 1 };
        let machine = Machine { takes: vec![store(0)], gives: vec![store(1)], seconds: 2.0, ..Default::default() };
        Yard { lines: vec![into, out], machines: vec![machine] }
    }

    #[test]
    fn a_slow_machine_makes_its_belt_queue() {
        let mut y = yard(true);
        (0..1200).for_each(|_| y.tick(0.05));
        assert_eq!(y.machines[0].state(), State::Running);
        let queue: Vec<f32> = y.lines[0].goods.iter().map(|g| g.at).collect();
        assert!(queue.windows(2).all(|w| w[0] - w[1] >= GAP - 1e-3), "{queue:?}");
        assert!(queue.len() > 8 && y.lines[1].goods.len() <= 2);
    }

    #[test]
    fn a_stopped_way_out_blocks_and_a_missing_input_waits() {
        let mut y = yard(false);
        (0..1200).for_each(|_| y.tick(0.05));
        assert_eq!((y.machines[0].state(), y.machines[0].gives[0].count), (State::Blocked, 2));
        let mut y = yard(true);
        y.lines[0].moving = false;
        (0..200).for_each(|_| y.tick(0.05));
        assert_eq!(y.machines[0].state(), State::Waiting);
    }

    #[test]
    fn goods_on_a_belt_never_jump() {
        let mut y = yard(true);
        for _ in 0..400 {
            y.tick(0.05);
            assert!(y.lines.iter().flat_map(|l| &l.goods).all(|g| (0.0..0.051).contains(&g.moved)));
        }
    }
}
