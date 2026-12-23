//! Pipes: what hangs together is a main, and once a second each main shares out one liquid.
//!
//! A pipe itself holds nothing. Liquid is in the machines, which have room for at least two
//! runs and two seconds of work, and in tanks. All openings of a tank belong to one main,
//! those of a machine don't. A cross is a tank without room. So everything about a main follows from the pipes and from what
//! is inside machines and tanks, and nothing of it is saved.
//!
//! - A main carries what is in its tanks. If they are empty, it carries what the first machine
//!   has ready that somebody wants or a tank can keep. Anything else has to wait, so liquids
//!   never mix.
//! - By-products go first, then what comes out of the ground, then what is in tanks. What is
//!   left over fills the tanks. Where by-products flow into them, water from a spring fills
//!   them only to half, or the machines could not get rid of their waste and all would stop.
//!   Tanks that are fuller than that are used before the spring.
//! - Whoever lacks more gets more. Tanks on one main stand equally high.
//! - A pipe carries so much a second and no more: see `flow.rs`.

use crate::flow::{Stocks, Tree};
use crate::node::{Part, What};
use crate::site::{ports_of, Built, Site};
use crate::PipeView;
use ff_api::{EntityId, PortRef};
use ff_base::TICKS_PER_SECOND;
use ff_content::{Content, Flow, ItemId, PortKind};
use std::collections::BTreeMap;

/// All openings of a tank or a cross.
const WHOLE: u8 = u8::MAX;

#[derive(Clone, Copy, PartialEq, Eq)]
enum Role {
    Tank,
    In,
    /// Of `of` openings for liquids that go out, this is number `slot`.
    Out {
        slot: usize,
        of: usize,
    },
}

/// Pipes, machines and tanks that hang together.
#[derive(Clone, Default)]
pub struct Main {
    pipes: Vec<EntityId>,
    /// Openings of machines, and whole tanks. In rising order unless `stale`.
    spots: Vec<PortRef>,
    /// The lowest of them, also while `stale`.
    first: Option<PortRef>,
    /// Node and what it does here, in the order of `spots`.
    members: Vec<(u32, Role)>,
    /// The pipes between the members, by their places there.
    tree: Tree,
    stale: bool,
    /// The liquid in its tanks.
    stored: Option<ItemId>,
    /// What went through in the last second, for the eye only.
    pub moved: Option<(ItemId, u32)>,
}

/// Shares out `total` by weight, in whole numbers. What is left over goes to the first ones.
/// Nobody gets more than their weight as long as `total` is not above the sum.
pub(crate) fn split(total: u64, weights: &[u64]) -> Vec<u64> {
    let all = weights.iter().map(|w| u128::from(*w)).sum::<u128>().max(1);
    let share = |w: &u64| (u128::from(total) * u128::from(*w) / all) as u64;
    let mut parts: Vec<u64> = weights.iter().map(share).collect();
    let mut left = total - parts.iter().sum::<u64>();
    for (part, _) in parts.iter_mut().zip(weights).filter(|(_, w)| **w > 0) {
        if left == 0 {
            break;
        }
        *part += 1;
        left -= 1;
    }
    parts
}

fn lacks(p: &Part) -> u64 {
    p.limit.saturating_sub(p.have).into()
}

impl Site {
    fn spot(&self, port: PortRef) -> PortRef {
        let tank = self.node(port.entity).is_ok_and(|n| matches!(self.nodes[n].what, What::Tank(_)));
        PortRef { port: if tank { WHOLE } else { port.port }, ..port }
    }

    pub(crate) fn main_of(&self, port: PortRef) -> Option<&Main> {
        self.mains_at.get(&self.spot(port)).map(|k| &self.mains[*k])
    }

    /// The liquid in the tanks that hang together with this opening.
    pub(crate) fn stored(&self, port: PortRef) -> Option<ItemId> {
        match self.main_of(port) {
            Some(main) => main.stored,
            None => self.in_tank(self.node(port.entity).ok()?),
        }
    }

    fn in_tank(&self, n: u32) -> Option<ItemId> {
        match &self.nodes[n].what {
            What::Tank(t) if t.have > 0 => Some(t.item),
            _ => None,
        }
    }

    pub(crate) fn pipe_view(&self, end: PortRef) -> PipeView {
        let main = self.main_of(end);
        let moved = main.and_then(|m| m.moved).filter(|m| m.1 > 0);
        PipeView {
            network: main.and_then(|m| m.first).map_or(end.entity, |s| s.entity),
            liquid: moved.map(|m| m.0).or(main.and_then(|m| m.stored)),
            litres: moved.map_or(0, |m| m.1),
        }
    }

    pub(crate) fn link_pipe(&mut self, pipe: EntityId, a: PortRef, b: PortRef) {
        let ends = [self.spot(a), self.spot(b)];
        let stored = self.stored(a).or(self.stored(b));
        let found = ends.map(|s| self.mains_at.get(&s).copied());
        let k = match found {
            [None, None] => self.mains.insert(Main::default()),
            [Some(k), None] | [None, Some(k)] => k,
            [Some(k), Some(l)] if k == l => k,
            [Some(k), Some(l)] => {
                let k_is_larger = self.mains[k].spots.len() >= self.mains[l].spots.len();
                let (large, small) = if k_is_larger { (k, l) } else { (l, k) };
                let gone = self.mains.remove(small);
                gone.spots.iter().for_each(|s| _ = self.mains_at.insert(*s, large));
                self.mains[large].spots.extend(gone.spots);
                self.mains[large].pipes.extend(gone.pipes);
                self.mains[large].first = self.mains[large].first.into_iter().chain(gone.first).min();
                large
            }
        };
        for spot in ends {
            if self.mains_at.insert(spot, k).is_none() {
                self.mains[k].spots.push(spot);
                self.mains[k].first = Some(self.mains[k].first.map_or(spot, |f| f.min(spot)));
            }
        }
        self.mains[k].pipes.push(pipe);
        self.mains[k].stale = true;
        self.mains[k].stored = stored;
    }

    /// The pipe is gone from `built` already. What still hangs together is found anew.
    pub(crate) fn unlink_pipe(&mut self, a: PortRef) {
        let Some(k) = self.mains_at.get(&self.spot(a)).copied() else { return };
        let old = self.mains.remove(k);
        old.spots.iter().for_each(|s| _ = self.mains_at.remove(s));
        for pipe in old.pipes {
            if let Some(Built::Pipe { from, to, .. }) = self.built.get(&pipe) {
                let (from, to) = (*from, *to);
                self.link_pipe(pipe, from, to);
            }
        }
    }

    fn members(&self, content: &Content, spots: &[PortRef], pipes: &[EntityId]) -> (Vec<(u32, Role)>, Tree) {
        let mut places: BTreeMap<PortRef, usize> = BTreeMap::new();
        let mut all: Vec<(u32, Role)> = Vec::with_capacity(spots.len());
        for spot in spots {
            let Ok(n) = self.node(spot.entity) else { continue };
            let ports = ports_of(content, self.nodes[n].kind);
            let outs = || (0u8..).zip(ports).filter(|(_, p)| p.kind == PortKind::Pipe && p.flow == Flow::Out);
            let role = match ports.get(usize::from(spot.port)) {
                _ if spot.port == WHOLE => Role::Tank,
                Some(p) if p.flow == Flow::Out => {
                    Role::Out { slot: outs().take_while(|(i, _)| *i < spot.port).count(), of: outs().count() }
                }
                _ => Role::In,
            };
            // Two entrances of one machine on the same main bring no more than one.
            // The openings of one machine follow each other in `spots`.
            let mine = all.iter().enumerate().rev().take_while(|m| m.1 .0 == n);
            let same = mine.filter(|_| role == Role::In).find(|m| m.1 .1 == Role::In).map(|m| m.0);
            let place = same.unwrap_or_else(|| {
                all.push((n, role));
                all.len() - 1
            });
            places.insert(*spot, place);
        }
        let ends = pipes.iter().filter_map(|pipe| match self.built.get(pipe) {
            Some(Built::Pipe { kind, from, to }) => {
                let a_second = content.transport(*kind).map_or(0, |t| u64::from(t.litres_per_min / 60));
                Some((*places.get(&self.spot(*from))?, *places.get(&self.spot(*to))?, a_second))
            }
            _ => None,
        });
        let tree = Tree::new(all.len(), &ends.collect::<Vec<_>>());
        (all, tree)
    }

    /// The last thing in every tick: each main has one tick in every second.
    pub(crate) fn share_out(&mut self, content: &Content) {
        let phase = self.floor.clock.now % TICKS_PER_SECOND;
        let mut due = vec![];
        for k in 0..self.mains.len() {
            if self.mains[k].stale {
                let mut spots = std::mem::take(&mut self.mains[k].spots);
                spots.sort_unstable();
                (self.mains[k].members, self.mains[k].tree) = self.members(content, &spots, &self.mains[k].pipes);
                (self.mains[k].spots, self.mains[k].stale) = (spots, false);
            }
            if let Some(first) = &self.mains[k].first {
                if u64::from(first.entity.0) % TICKS_PER_SECOND == phase {
                    due.push((*first, k));
                }
            }
        }
        // Two mains can lead into one machine.
        due.sort_unstable();
        for (_, k) in due {
            let members = std::mem::take(&mut self.mains[k].members);
            let tree = std::mem::take(&mut self.mains[k].tree);
            self.mains[k].moved = self.share_one(&members, &tree);
            self.mains[k].tree = tree;
            self.mains[k].stored = members.iter().find_map(|m| self.in_tank(m.0));
            self.mains[k].members = members;
        }
    }

    /// What this machine makes for this opening.
    fn made(&mut self, n: u32, slot: usize, of: usize) -> impl Iterator<Item = &mut Part> {
        let outputs = match &mut self.nodes[n].what {
            What::Works(w) => w.outputs.as_mut_slice(),
            _ => &mut [],
        };
        outputs.iter_mut().filter(|p| p.liquid).skip(slot).step_by(of.max(1))
    }

    fn used(&mut self, n: u32, item: ItemId) -> Option<&mut Part> {
        match &mut self.nodes[n].what {
            What::Works(w) => w.inputs.iter_mut().find(|p| p.item == item),
            What::Engine(e) => e.parts_mut().find(|p| p.item == item),
            _ => None,
        }
    }

    fn carries(&mut self, members: &[(u32, Role)]) -> Option<ItemId> {
        if let Some(stored) = members.iter().find_map(|m| self.in_tank(m.0)) {
            return Some(stored);
        }
        let any_tank = members.iter().any(|m| matches!(&self.nodes[m.0].what, What::Tank(t) if t.litres > 0));
        // Asked once for each liquid: thousands may make what nobody needs.
        let mut useless: Vec<ItemId> = vec![];
        for (n, role) in members {
            let Role::Out { slot, of } = role else { continue };
            let ready = self.made(*n, *slot, *of).filter(|p| p.have > 0 && !useless.contains(&p.item));
            let ready: Vec<ItemId> = ready.map(|p| p.item).collect();
            for item in ready {
                let mut takers = members.iter().filter(|m| m.1 == Role::In);
                if any_tank || takers.any(|m| self.used(m.0, item).is_some_and(|p| lacks(p) > 0)) {
                    return Some(item);
                }
                useless.push(item);
            }
        }
        None
    }

    fn share_one(&mut self, members: &[(u32, Role)], tree: &Tree) -> Option<(ItemId, u32)> {
        let item = self.carries(members)?;

        // What everybody has or lacks, each in the order of `members`.
        let (mut wants, mut waste, mut fresh, mut tanks, mut room) = (vec![], vec![], vec![], vec![], vec![]);
        let mut has_waste = false;
        for (n, role) in members {
            let (mut want, mut by_product, mut dug, mut level, mut size) = (0, 0, 0, 0, 0);
            match role {
                Role::Tank => {
                    if let What::Tank(t) = &self.nodes[*n].what {
                        (level, size) = (t.have.into(), t.litres.into());
                    }
                }
                Role::In => want = self.used(*n, item).map_or(0, |p| lacks(p)),
                Role::Out { slot, of } => {
                    let from_ground = matches!(&self.nodes[*n].what, What::Works(w) if w.deposit.is_some());
                    let mut have = 0;
                    for p in self.made(*n, *slot, *of).filter(|p| p.item == item) {
                        have += u64::from(p.have);
                        has_waste |= !from_ground;
                    }
                    *(if from_ground { &mut dug } else { &mut by_product }) = have;
                }
            }
            wants.push(want);
            waste.push(by_product);
            fresh.push(dug);
            tanks.push(level);
            room.push(size);
        }
        let sum = |list: &[u64]| list.iter().sum::<u64>();
        let (want, level, size) = (sum(&wants), sum(&tanks), sum(&room));
        let (all_waste, all_fresh) = (sum(&waste), sum(&fresh));

        let most = if has_waste { size / 2 } else { size };
        let first = all_waste.min(want);
        let spare = level.saturating_sub(most).min(want - first);
        let second = all_fresh.min(want - first - spare);
        let third = spare + (level - spare).min(want - first - spare - second);
        let level = level - third;
        let kept_waste = (all_waste - first).min(size.saturating_sub(level));
        let level = level + kept_waste;
        let kept_fresh = (all_fresh - second).min(most.saturating_sub(level));
        let level = level + kept_fresh;

        let next = self.floor.clock.now + 1;
        let all = [waste.clone(), fresh.clone()];
        let given = split(first + second + third, &wants);
        let waste = split(first + kept_waste, &waste);
        let fresh = split(second + kept_fresh, &fresh);
        let levels = split(level, &room);

        // What goes out of and into each, as far as that fits through the pipes.
        let mut out: Vec<u64> = (0..members.len()).map(|i| waste[i] + fresh[i]).collect();
        let mut into = given.clone();
        for (i, (_, role)) in members.iter().enumerate() {
            if *role == Role::Tank {
                out[i] = tanks[i].saturating_sub(levels[i]);
                into[i] = levels[i].saturating_sub(tanks[i]);
            }
        }
        let mut moved = first + second + third + kept_waste + kept_fresh;
        let (given, waste, fresh, levels) = if tree.holds(&out, &into) {
            (given, waste, fresh, levels)
        } else {
            let have = Stocks { want: &wants, waste: &all[0], fresh: &all[1], level: &tanks, room: &room };
            let fits = tree.squeeze(&have, most);
            moved = sum(&fits.0).max(sum(&fits.1) + sum(&fits.2));
            fits
        };

        for (i, (n, role)) in members.iter().enumerate() {
            let moved = match role {
                Role::Tank => {
                    if let What::Tank(t) = &mut self.nodes[*n].what {
                        (t.item, t.have) = (item, levels[i] as u32);
                    }
                    0
                }
                Role::In => {
                    if let Some(p) = self.used(*n, item) {
                        p.have += given[i] as u32;
                    }
                    given[i]
                }
                Role::Out { slot, of } => {
                    let mut left = waste[i] + fresh[i];
                    for p in self.made(*n, *slot, *of).filter(|p| p.item == item) {
                        let some = left.min(p.have.into());
                        p.have -= some as u32;
                        left -= some;
                    }
                    waste[i] + fresh[i]
                }
            };
            if moved > 0 {
                self.floor.clock.call(*n, next);
            }
        }
        Some((item, u32::try_from(moved).unwrap_or(u32::MAX)))
    }
}

#[cfg(test)]
mod tests {
    use super::split;

    #[test]
    fn nothing_gets_lost_in_sharing() {
        for total in 0..200u64 {
            for weights in [vec![1, 1, 1], vec![0, 7, 0, 100, 93], vec![200], vec![67, 66, 67], vec![0, 0, 1000]] {
                let parts = split(total.min(weights.iter().sum()), &weights);
                assert_eq!(parts.iter().sum::<u64>(), total.min(weights.iter().sum()));
                assert!(parts.iter().zip(&weights).all(|(p, w)| p <= w), "{total} by {weights:?}: {parts:?}");
            }
        }
        assert_eq!(split(0, &[0, 0]), [0, 0]);
        assert_eq!(split(10, &[u64::from(u32::MAX), u64::from(u32::MAX)]), [5, 5]);
    }
}
