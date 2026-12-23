//! Which machines hang together on shafts, and how fast their network lets them work.

use crate::node::{balance, Job, Node, What, NONE};
use crate::site::Site;
use crate::Power;
use ff_api::EntityId;
use ff_base::TICKS_PER_SECOND;
use ff_content::Content;
use std::collections::BTreeSet;

/// The safety pin of a network. When it breaks, everything stands still until a player puts
/// it back.
#[derive(Clone, Copy, Default, PartialEq, Eq, Debug)]
pub struct Pin {
    /// Seconds in a row with too little power.
    pub strain: u32,
    pub broken: bool,
}

/// Machines and gearboxes joined by shafts.
#[derive(Clone, Default)]
pub struct Net {
    /// Its smallest entity. Decides the tick of each second at which it is weighed.
    pub id: EntityId,
    pub members: Vec<u32>,
    pub pct: u8,
    /// Somebody draws power, so generators burn fuel.
    pub drawn: bool,
    /// While it is stale the nodes hold this, each for itself: they may be in different
    /// networks when it is settled.
    pub pin: Pin,
    /// Shafts have changed: `settle` weighs it before the next tick. Until then `pct` and
    /// `drawn` are out of date, and they decide nothing.
    pub stale: bool,
    /// Shafts are gone: it may have fallen apart, and some members may no longer exist.
    pub torn: bool,
}

impl Site {
    /// Once a second for each network: compares what is drawn with what is supplied.
    pub(crate) fn weigh_due(&mut self, content: &Content) {
        let phase = self.floor.clock.now % TICKS_PER_SECOND;
        for k in 0..self.nets.len() {
            let net = &self.nets[k];
            if u64::from(net.id.0) % TICKS_PER_SECOND == phase && !net.members.is_empty() && self.weigh(content, k, 1) {
                self.repace_net(k);
            }
        }
    }

    fn sum<'a>(&self, members: impl Iterator<Item = &'a u32>) -> Power {
        let mut sum = Power::default();
        for &n in members {
            let node = &self.nodes[n];
            match &node.what {
                What::Works(w) => {
                    sum.most += u64::from(w.draw);
                    if node.on && w.job == Job::Working {
                        sum.demand += u64::from(w.draw);
                    }
                }
                What::Engine(e) if node.on && e.fuelled() => sum.supply += u64::from(e.watts),
                What::Store(s) if s.draw > 0 => {
                    sum.most += u64::from(s.draw);
                    if node.on {
                        sum.demand += u64::from(s.draw);
                    }
                }
                _ => {}
            }
        }
        sum
    }

    /// Whether a store that works by force has all of it. A plain one always has.
    pub(crate) fn powered(&self, entity: EntityId) -> bool {
        let Ok(n) = self.node(entity) else { return false };
        match &self.nodes[n].what {
            What::Store(s) if s.draw > 0 => {
                let net = self.nodes[n].net;
                net != NONE && self.nets[net].pct == 100 && self.nets[net].drawn
            }
            _ => true,
        }
    }

    pub(crate) fn power(&self, entity: EntityId) -> Option<Power> {
        let n = self.node(entity).ok()?;
        match self.nodes[n].net {
            NONE => None,
            // Its list can be out of date.
            k if self.nets[k].stale => Some(self.sum(self.joined(n).iter())),
            k => Some(self.sum(self.nets[k].members.iter())),
        }
    }

    /// Gives back whether anything changed for its machines. `seconds` have passed since the
    /// last time.
    fn weigh(&mut self, content: &Content, k: u32, seconds: u32) -> bool {
        let Power { supply, demand, .. } = self.sum(self.nets[k].members.iter());
        let mut pin = self.nets[k].pin;
        let mut pct = 0;
        if !pin.broken {
            // Without any supply nothing turns, so nothing strains.
            if supply == 0 || supply >= demand {
                pin.strain = 0;
                pct = if supply == 0 { 0 } else { 100 };
            } else {
                pct = supply * 100 / demand;
                let team = self.nets[k].members.first().map(|n| self.nodes[*n].team);
                if team.is_some_and(|t| self.online.contains(&t)) {
                    pin.strain = pin.strain.saturating_add(seconds);
                    let far_too_little = balance(content, "pin_breaks_below_pct").is_some_and(|p| pct < u64::from(p));
                    let too_long = balance(content, "pin_breaks_after_seconds").is_some_and(|s| pin.strain > s);
                    pin.broken = far_too_little || too_long;
                } else {
                    pin.strain = 0;
                }
                pct = pct.max(1);
            }
        }
        if pin.broken {
            (pin.strain, pct) = (0, 0);
        }
        let new = (pct as u8, demand > 0 && !pin.broken);
        let net = &mut self.nets[k];
        let changed = (net.pct, net.drawn) != new;
        (net.pct, net.drawn) = new;
        net.pin = pin;
        changed
    }

    /// Before the shafts of a network change, or when a switch has: weighed before the next tick.
    pub(crate) fn touch(&mut self, k: u32) {
        let net = &mut self.nets[k];
        if !std::mem::replace(&mut net.stale, true) && net.pin != Pin::default() {
            net.members.iter().for_each(|n| self.nodes[*n].pin = net.pin);
        }
    }

    /// Of the network of a node.
    pub(crate) fn pin(&self, node: &Node) -> Pin {
        match node.net {
            NONE => Pin::default(),
            k if self.nets[k].stale => node.pin,
            k => self.nets[k].pin,
        }
    }

    pub(crate) fn pin_is_broken(&self, n: u32) -> bool {
        match self.nodes[n].net {
            NONE => false,
            k if self.nets[k].stale => self.joined(n).iter().any(|n| self.nodes[*n].pin.broken),
            k => self.nets[k].pin.broken,
        }
    }

    /// The next tick weighs the network, so with a load that is still too high it can break
    /// again at once.
    pub(crate) fn reset_pin(&mut self, n: u32) {
        let k = self.nodes[n].net;
        if k != NONE {
            self.touch(k);
            self.joined(n).into_iter().for_each(|n| self.nodes[n].pin = Pin::default());
        }
    }

    /// All nodes that hang together with this one, also before the network is settled.
    fn joined(&self, n: u32) -> BTreeSet<u32> {
        let mut found = BTreeSet::from([n]);
        let mut open = vec![n];
        while let Some(n) = open.pop() {
            open.extend(self.nodes[n].links.iter().filter(|l| found.insert(**l)));
        }
        found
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
                let pace = if node.on { pct * u64::from(w.speed) * u64::from(w.gain) * w.rate } else { 0 };
                if pace != w.run.pace {
                    let running = w.job == Job::Working;
                    w.run.set_pace(now, pace, running);
                    if running {
                        self.floor.clock.call(n, w.run.done);
                    }
                    w.note(now);
                }
            }
            What::Engine(e) => {
                let pace = if node.on && drawn && !e.free { u64::from(e.burns) } else { 0 };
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
        for k in [self.nodes[a].net, self.nodes[b].net] {
            if k != NONE {
                self.touch(k);
            }
        }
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
        let k = self.nodes[a].net;
        if k != NONE {
            self.touch(k);
            self.nets[k].torn = true;
        }
        for (from, to) in [(a, b), (b, a)] {
            let links = &mut self.nodes[from].links;
            if let Some(i) = links.iter().position(|n| *n == to) {
                links.swap_remove(i);
            }
            // Alone it has no network, and so no pin.
            if links.iter().all(|n| *n == from) {
                self.nodes[from].pin = Pin::default();
            }
        }
    }

    /// The first thing in every tick: finds torn networks anew and weighs all whose shafts
    /// have changed since the last tick. However many shafts change, each network is looked
    /// at once, and no tick ever sees force go through a shaft that is gone.
    pub(crate) fn settle(&mut self, content: &Content) {
        let stale: Vec<u32> = (0..self.nets.len()).filter(|k| self.nets[*k].stale).collect();
        for k in stale {
            let whole = if self.nets[k].torn { self.rebuild(k) } else { vec![k] };
            for k in whole {
                let mut pin = Pin::default();
                for n in &self.nets[k].members {
                    let one = std::mem::take(&mut self.nodes[*n].pin);
                    pin = Pin { strain: pin.strain.max(one.strain), broken: pin.broken || one.broken };
                }
                (self.nets[k].stale, self.nets[k].pin) = (false, pin);
                self.weigh(content, k, 0);
                self.repace_net(k);
            }
        }
    }

    /// Takes a network apart and gives back those that its nodes make now.
    fn rebuild(&mut self, k: u32) -> Vec<u32> {
        let mut nodes = self.nets.remove(k).members;
        // Nodes that are gone don't count, and one that was gone for a while counts once. The
        // place of one may belong to a new node, which can be in another network.
        nodes.retain(|n| {
            let net = &mut self.nodes[*n].net;
            let here = *net == k;
            if here {
                *net = NONE;
            }
            here
        });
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
