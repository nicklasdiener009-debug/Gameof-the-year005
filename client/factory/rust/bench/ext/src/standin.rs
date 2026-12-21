//! Stands in for the simulation: goods run evenly, or queue when the belt is blocked.

use ff_factory_view::goods::{Goods, OnBelt};
use ff_factory_view::layout::{BeltState, Layout, State};
use ff_factory_view::view::{FactoryView, TICK};

pub struct StandIn {
    lengths: Vec<f32>,
    speeds: Vec<f32>,
    goods: Vec<u16>,
    density: Vec<f32>,
    moving: Vec<bool>,
    gap: f32,
    machines: Vec<State>,
    belts_of_machine: Vec<Vec<u32>>,
    random: u64,
    now: f64,
    switches: f64,
}

impl StandIn {
    pub fn new(layout: &Layout, density: Vec<f32>, belts_of_machine: Vec<Vec<u32>>, gap: f32) -> Self {
        let lengths =
            (0..layout.belts.len() as u32).map(|b| layout.path(b).windows(2).map(|p| (p[1] - p[0]).length()).sum());
        Self {
            lengths: lengths.collect(),
            speeds: layout.belts.iter().map(|b| b.speed).collect(),
            goods: layout.belts.iter().map(|b| b.good).collect(),
            moving: vec![true; density.len()],
            density,
            gap,
            machines: vec![State::Running; belts_of_machine.len()],
            belts_of_machine,
            random: 1,
            now: 0.0,
            switches: 0.0,
        }
    }

    /// All goods on all belts while everything runs.
    pub fn count(&self) -> usize {
        self.lengths.iter().zip(&self.density).map(|(l, d)| (l * d) as usize).sum()
    }

    fn next(&mut self) -> u64 {
        // xorshift: the same factory in every run.
        self.random ^= self.random << 13;
        self.random ^= self.random >> 7;
        self.random ^= self.random << 17;
        self.random
    }

    fn state_of(&self, belt: u32) -> BeltState {
        let b = belt as usize;
        let goods_per_metre = if self.moving[b] { self.density[b] } else { 1.0 / self.gap };
        BeltState { moving: self.moving[b], goods_per_metre }
    }

    fn switch(&mut self, view: &mut FactoryView, machine: u32, state: State) {
        view.set_machine(machine, state);
        self.machines[machine as usize] = state;
        for i in 0..self.belts_of_machine[machine as usize].len() {
            let b = self.belts_of_machine[machine as usize][i];
            self.moving[b as usize] = state == State::Running;
            view.set_belt(b, self.state_of(b));
        }
    }

    /// Three of four machines run, the rest waits, is blocked or has no power.
    pub fn begin(&mut self, view: &mut FactoryView) {
        for b in 0..self.lengths.len() as u32 {
            view.set_belt(b, self.state_of(b));
        }
        for m in 0..self.machines.len() as u32 {
            let state = self.any_state();
            self.switch(view, m, state);
        }
    }

    fn any_state(&mut self) -> State {
        match self.next() % 16 {
            0..12 => State::Running,
            12..14 => State::Waiting,
            14 => State::Blocked,
            _ => State::NoPower,
        }
    }

    /// Each machine changes about once a minute.
    pub fn tick(&mut self, view: &mut FactoryView, now: f64) {
        self.now = now;
        self.switches += self.machines.len() as f64 * TICK / 60.0;
        while self.switches >= 1.0 && !self.machines.is_empty() {
            self.switches -= 1.0;
            let machine = (self.next() % self.machines.len() as u64) as u32;
            let state = self.any_state();
            self.switch(view, machine, state);
        }
    }
}

impl Goods for StandIn {
    fn on_belt(&self, belt: u32, out: &mut Vec<OnBelt>) {
        let b = belt as usize;
        let (length, good) = (self.lengths[b], self.goods[b]);
        if !self.moving[b] {
            let count = (length / self.gap) as usize;
            out.extend((0..count).map(|i| OnBelt { at: (i as f32 + 0.5) * self.gap, moved: 0.0, good }));
            return;
        }
        if self.density[b] <= 0.0 {
            return;
        }
        let gap = 1.0 / self.density[b];
        let moved = (self.speeds[b] as f64 * TICK) as f32;
        let mut at = (self.now * self.speeds[b] as f64 + b as f64 * 0.37).rem_euclid(gap as f64) as f32;
        while at < length {
            out.push(OnBelt { at, moved, good });
            at += gap;
        }
    }
}
