//! Which machines hang together on shafts, and how fast their network lets them work.

use crate::node::{Job, What, NONE};
use crate::site::Site;
use ff_api::EntityId;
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
    /// Shafts have changed: `settle` weighs it before the next tick. Until then `pct` and
    /// `drawn` are out of date, and they decide nothing.
    pub stale: bool,
    /// Shafts are gone: it may have fallen apart, and some members may no longer exist.
    pub torn: bool,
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

    /// Joins the networks of two nodes that got a shaft between them. The smaller one moves
    /// into the larger one.
    pub(crate) fn link(&mut self, a: u32, b: u32) {
        self.nodes[a].links.push(b);
        self.nodes[b].links.push(a);
        let k = match (self.nodes[a].net, self.nodes[b].net) {
            (NONE, NONE) if a == b => return,
            (NONE, NONE) => {
                let k = self.nets.insert(Net { id: self.nodes[a].entity, ..Net::default() });
                self.enter(a, k);
                self.enter(b, k);
                k
            }
            (NONE, k) => {
                self.enter(a, k);
                k
            }
            (k, NONE) => {
                self.enter(b, k);
                k
            }
            (k, l) if k == l => k,
            (k, l) => {
                let k_is_larger = self.nets[k].members.len() >= self.nets[l].members.len();
                let (large, small) = if k_is_larger { (k, l) } else { (l, k) };
                let gone = self.nets.remove(small);
                for m in &gone.members {
                    // A torn network may still list nodes that are gone.
                    if self.nodes[*m].net == small {
                        self.nodes[*m].net = large;
                        self.nets[large].members.push(*m);
                    }
                }
                let net = &mut self.nets[large];
                net.id = net.id.min(gone.id);
                net.torn |= gone.torn;
                large
            }
        };
        self.nets[k].stale = true;
    }

    fn enter(&mut self, n: u32, k: u32) {
        self.nodes[n].net = k;
        let net = &mut self.nets[k];
        net.members.push(n);
        net.id = net.id.min(self.nodes[n].entity);
        // It may have waited for a network.
        self.floor.clock.call(n, self.floor.clock.now + 1);
    }

    /// A shaft between two nodes went away. What still hangs together is found by `settle`.
    pub(crate) fn unlink(&mut self, a: u32, b: u32) {
        for (from, to) in [(a, b), (b, a)] {
            let links = &mut self.nodes[from].links;
            if let Some(i) = links.iter().position(|n| *n == to) {
                links.swap_remove(i);
            }
        }
        let k = self.nodes[a].net;
        if k != NONE {
            (self.nets[k].stale, self.nets[k].torn) = (true, true);
        }
    }

    /// The first thing in every tick: finds torn networks anew and weighs all whose shafts
    /// have changed since the last tick. However many shafts change, each network is looked
    /// at once, and no tick ever sees force go through a shaft that is gone.
    pub(crate) fn settle(&mut self) {
        let stale: Vec<u32> = (0..self.nets.len()).filter(|k| self.nets[*k].stale).collect();
        for k in stale {
            let whole = if self.nets[k].torn { self.rebuild(k) } else { vec![k] };
            for k in whole {
                self.nets[k].stale = false;
                self.weigh(k);
                self.repace_net(k);
            }
        }
    }

    /// Takes a network apart and gives back those that its nodes make now.
    fn rebuild(&mut self, k: u32) -> Vec<u32> {
        let mut nodes = self.nets.remove(k).members;
        // Nodes that are gone don't count, and one that was gone for a while counts once.
        nodes.retain(|n| std::mem::replace(&mut self.nodes[*n].net, NONE) == k);
        let mut found = vec![];
        for start in nodes {
            if self.nodes[start].net != NONE {
                continue;
            }
            if self.nodes[start].links.iter().all(|n| *n == start) {
                self.repace(start);
                continue;
            }
            let k = self.nets.insert(Net::default());
            let mut members = vec![start];
            self.nodes[start].net = k;
            let mut i = 0;
            while i < members.len() {
                for l in 0..self.nodes[members[i]].links.len() {
                    let n = self.nodes[members[i]].links[l];
                    if self.nodes[n].net == NONE {
                        self.nodes[n].net = k;
                        members.push(n);
                    }
                }
                i += 1;
            }
            self.nets[k].id = members.iter().map(|n| self.nodes[*n].entity).min().unwrap_or_default();
            self.nets[k].members = members;
            found.push(k);
        }
        found
    }
}
