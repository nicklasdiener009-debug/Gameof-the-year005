//! Which machines hang together on shafts, and how fast their network lets them work.

use crate::node::{Job, What, NONE};
use crate::site::{Built, Site};
use ff_api::{EntityId, PortRef};
use ff_base::TICKS_PER_SECOND;

/// Below this many percent everything on the network stands still.
const LEAST_PCT: u64 = 20;

/// Machines and gearboxes joined by shafts.
#[derive(Clone, Default)]
pub struct Net {
    /// Its smallest entity. Decides the tick of each second at which it is weighed.
    pub id: EntityId,
    pub members: Vec<u32>,
    pub pct: u8,
    /// Somebody draws power, so generators burn fuel.
    pub drawn: bool,
}

impl Site {
    /// Once a second for each network: compares what is drawn with what is supplied.
    pub(crate) fn weigh_due(&mut self) {
        let phase = self.floor.clock.now % TICKS_PER_SECOND;
        for k in 0..self.nets.len() {
            let net = &self.nets[k];
            if u64::from(net.id.0) % TICKS_PER_SECOND == phase && !net.members.is_empty() && self.weigh(k) {
                self.repace_net(k);
            }
        }
    }

    /// Gives back whether anything changed.
    fn weigh(&mut self, k: u32) -> bool {
        let (mut supply, mut demand) = (0u64, 0u64);
        for &n in &self.nets[k].members {
            let node = &self.nodes[n];
            match &node.what {
                What::Works(w) if node.on && w.job == Job::Working => demand += u64::from(w.watts),
                What::Engine(e) if node.on && e.fuelled() => supply += u64::from(e.watts),
                _ => {}
            }
        }
        let pct = match (supply, demand) {
            (0, _) => 0,
            (s, d) if s >= d => 100,
            (s, d) => Some(s * 100 / d).filter(|p| *p >= LEAST_PCT).unwrap_or(0),
        };
        let new = (pct as u8, demand > 0);
        let net = &mut self.nets[k];
        let changed = (net.pct, net.drawn) != new;
        (net.pct, net.drawn) = new;
        changed
    }

    pub(crate) fn repace_net(&mut self, k: u32) {
        let members = std::mem::take(&mut self.nets[k].members);
        members.iter().for_each(|n| self.repace(*n));
        self.nets[k].members = members;
    }

    /// Lets a machine go on at the pace that its switch and its network now allow.
    pub(crate) fn repace(&mut self, n: u32) {
        let node = &mut self.nodes[n];
        let (pct, drawn) =
            if node.net == NONE { (0, false) } else { (self.nets[node.net].pct, self.nets[node.net].drawn) };
        let now = self.floor.clock.now;
        match &mut node.what {
            What::Works(w) => {
                let pct = if w.watts == 0 { 100 } else { u64::from(pct) };
                let pace = if node.on { pct * w.speed } else { 0 };
                if pace != w.run.pace {
                    let running = w.job == Job::Working;
                    w.run.set_pace(now, pace, running);
                    if running {
                        self.floor.clock.call(n, w.run.done);
                    }
                }
            }
            What::Engine(e) => {
                let pace = u64::from(node.on && drawn && !e.free);
                if pace != e.run.pace {
                    e.run.set_pace(now, pace, e.burning.is_some());
                    self.floor.clock.call(n, now + 1);
                }
            }
            _ => {}
        }
    }

    /// After a shaft between two nodes came or went: finds their networks anew and weighs
    /// them at once, so that power never flows through a shaft that is gone.
    pub(crate) fn rejoin(&mut self, ends: [u32; 2]) {
        for n in ends {
            let k = self.nodes[n].net;
            if k != NONE {
                for m in self.nets.remove(k).members {
                    self.nodes[m].net = NONE;
                }
            }
        }
        for n in ends {
            if self.nodes[n].net != NONE {
                continue;
            }
            if let Some(k) = self.join(n) {
                self.weigh(k);
                self.repace_net(k);
            } else {
                self.repace(n);
            }
        }
        let now = self.floor.clock.now;
        for n in ends {
            match self.nodes[n].net {
                NONE => self.floor.clock.call(n, now + 1),
                k => self.nets[k].members.iter().for_each(|m| self.floor.clock.call(*m, now + 1)),
            }
        }
    }

    /// Makes one network of everything that `start` hangs together with; `None` if that
    /// is nothing.
    pub(crate) fn join(&mut self, start: u32) -> Option<u32> {
        let mut members = vec![start];
        let k = self.nets.insert(Net::default());
        self.nodes[start].net = k;
        let mut i = 0;
        while i < members.len() {
            let entity = self.nodes[members[i]].entity;
            i += 1;
            for line in self.ports.range(PortRef { entity, port: 0 }..=PortRef { entity, port: u8::MAX }) {
                let Some(Built::Shaft { a, b, .. }) = self.built.get(line.1) else { continue };
                for end in [a, b] {
                    if let Some(Built::Node(n)) = self.built.get(&end.entity) {
                        let node = &mut self.nodes[*n];
                        if node.net == NONE {
                            node.net = k;
                            members.push(*n);
                        }
                    }
                }
            }
        }
        if members.len() == 1 {
            self.nets.remove(k);
            self.nodes[start].net = NONE;
            return None;
        }
        self.nets[k].id = members.iter().map(|n| self.nodes[*n].entity).min().unwrap_or_default();
        self.nets[k].members = members;
        Some(k)
    }
}
