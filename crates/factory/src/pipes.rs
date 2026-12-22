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
//! - Every machine and tank pushes its liquid `pipe_push_cm` above its own opening, and a pump
//!   as high as its lift and its power allow. Who pushes highest decides what the main reaches.
//!   Who can't push as high as somebody that is still served has to wait: the weight of what
//!   is above shuts it out. So one pump never lifts what others bring in below it.
//! - Water runs downhill: tanks too low to push along are filled first.
//! - A pump takes from one main and gives to another. It is a wall between them.

use crate::node::{balance, Part, What};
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
    /// A pump whose entrance and exit are on the same main lifts nothing.
    Loop,
}

#[derive(Clone, Copy)]
struct Member {
    node: u32,
    role: Role,
    /// Its opening, or the lowest one of a tank, in millimetres.
    high: i32,
}

/// Pipes, machines and tanks that hang together.
#[derive(Clone, Default)]
pub struct Main {
    pipes: Vec<EntityId>,
    /// Openings of machines, and whole tanks. In rising order unless `stale`.
    spots: Vec<PortRef>,
    /// The lowest of them, also while `stale`.
    first: Option<PortRef>,
    /// In the order of `spots`.
    members: Vec<Member>,
    stale: bool,
    /// The liquid in its tanks.
    stored: Option<ItemId>,
    /// What went through in the last second, for the eye only.
    pub moved: Option<(ItemId, u32)>,
}

/// Shares out `total` by weight, in whole numbers. What is left over goes to the first ones.
/// Nobody gets more than their weight as long as `total` is not above the sum.
fn split(total: u64, weights: &[u64]) -> Vec<u64> {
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

    fn members(&self, content: &Content, spots: &[PortRef], pipes: &[EntityId]) -> Vec<Member> {
        let mut heights: BTreeMap<PortRef, i32> = BTreeMap::new();
        for pipe in pipes {
            if let Some(Built::Pipe { from, to, heights: (a, b), .. }) = self.built.get(pipe) {
                for (port, high) in [(*from, *a), (*to, *b)] {
                    heights.entry(self.spot(port)).and_modify(|h| *h = high.min(*h)).or_insert(high);
                }
            }
        }
        let mut all: Vec<Member> = Vec::with_capacity(spots.len());
        for spot in spots {
            let Ok(node) = self.node(spot.entity) else { continue };
            let ports = ports_of(content, self.nodes[node].kind);
            let outs = || (0u8..).zip(ports).filter(|(_, p)| p.kind == PortKind::Pipe && p.flow == Flow::Out);
            let role = match ports.get(usize::from(spot.port)) {
                _ if spot.port == WHOLE => Role::Tank,
                Some(p) if p.flow == Flow::Out => {
                    Role::Out { slot: outs().take_while(|(i, _)| *i < spot.port).count(), of: outs().count() }
                }
                _ => Role::In,
            };
            // Two entrances of one machine on the same main bring no more than one.
            if role == Role::In && all.iter().rev().take_while(|m| m.node == node).any(|m| m.role == Role::In) {
                continue;
            }
            if let (What::Pump(_), Some(last)) = (&self.nodes[node].what, all.last_mut()) {
                if last.node == node {
                    last.role = Role::Loop;
                    continue;
                }
            }
            all.push(Member { node, role, high: heights.get(spot).copied().unwrap_or(0) });
        }
        all
    }

    /// The last thing in every tick: each main has one tick in every second.
    pub(crate) fn share_out(&mut self, content: &Content) {
        let phase = self.floor.clock.now % TICKS_PER_SECOND;
        let mut due = vec![];
        for k in 0..self.mains.len() {
            if self.mains[k].stale {
                let mut spots = std::mem::take(&mut self.mains[k].spots);
                spots.sort_unstable();
                self.mains[k].members = self.members(content, &spots, &self.mains[k].pipes);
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
        let push = balance(content, "pipe_push_cm").and_then(|cm| i32::try_from(cm).ok()?.checked_mul(10));
        for (_, k) in due {
            let members = std::mem::take(&mut self.mains[k].members);
            self.mains[k].moved = self.share_one(&members, push);
            self.mains[k].stored = members.iter().find_map(|m| self.in_tank(m.node));
            self.mains[k].members = members;
        }
    }

    /// What this machine makes for this opening.
    fn made(&mut self, n: u32, slot: usize, of: usize) -> impl Iterator<Item = &mut Part> {
        let outputs = match &mut self.nodes[n].what {
            What::Works(w) => w.outputs.as_mut_slice(),
            What::Pump(p) => std::slice::from_mut(&mut p.part),
            _ => &mut [],
        };
        outputs.iter_mut().filter(|p| p.liquid).skip(slot).step_by(of.max(1))
    }

    fn used(&mut self, n: u32, item: ItemId) -> Option<&mut Part> {
        match &mut self.nodes[n].what {
            What::Works(w) => w.inputs.iter_mut().find(|p| p.item == item),
            What::Engine(e) => e.parts_mut().find(|p| p.item == item),
            What::Pump(p) => (p.part.have == 0 || p.part.item == item).then_some(&mut p.part),
            _ => None,
        }
    }

    /// Up to which height this one brings what it gives. `push` is that of machines and tanks;
    /// without that rule height doesn't matter.
    fn reach(&self, m: &Member, push: Option<i32>) -> i32 {
        let Some(push) = push else { return i32::MAX };
        let push = match &self.nodes[m.node].what {
            What::Pump(p) => (u64::from(p.lift_mm) * u64::from(self.force(m.node)) / 100) as i32,
            _ => push,
        };
        m.high.saturating_add(push)
    }

    fn carries(&mut self, members: &[Member], push: Option<i32>) -> Option<ItemId> {
        if let Some(stored) = members.iter().find_map(|m| self.in_tank(m.node)) {
            return Some(stored);
        }
        let has_room = |m: &&Member| matches!(&self.nodes[m.node].what, What::Tank(t) if t.litres > 0);
        let lowest_tank = members.iter().filter(has_room).map(|m| m.high).min();
        // Asked once for each liquid and height: thousands may make what nobody needs.
        let mut useless: Vec<(ItemId, i32)> = vec![];
        for m in members {
            let Role::Out { slot, of } = m.role else { continue };
            let reach = self.reach(m, push);
            let known = |item| useless.iter().any(|u| u.0 == item && u.1 >= reach);
            let ready = self.made(m.node, slot, of).filter(|p| p.have > 0 && !known(p.item));
            let ready: Vec<ItemId> = ready.map(|p| p.item).collect();
            for item in ready {
                let mut takers = members.iter().filter(|m| m.role == Role::In && m.high <= reach);
                if lowest_tank.is_some_and(|high| high <= reach)
                    || takers.any(|m| self.used(m.node, item).is_some_and(|p| lacks(p) > 0))
                {
                    return Some(item);
                }
                useless.retain(|u| u.0 != item);
                useless.push((item, reach));
            }
        }
        None
    }

    fn share_one(&mut self, members: &[Member], push: Option<i32>) -> Option<(ItemId, u32)> {
        for m in members.iter().filter(|m| m.role != Role::In) {
            if let What::Pump(p) = &mut self.nodes[m.node].what {
                p.busy = false;
            }
        }
        let item = self.carries(members, push)?;

        // What everybody has or lacks, each in the order of `members`.
        let (mut wants, mut waste, mut fresh, mut tanks, mut room) = (vec![], vec![], vec![], vec![], vec![]);
        let mut brings_waste = vec![];
        for m in members {
            let (mut want, mut by_product, mut dug, mut level, mut size) = (0, 0, 0, 0, 0);
            let mut is_waste = false;
            match m.role {
                Role::Loop => {}
                Role::Tank => {
                    if let What::Tank(t) = &self.nodes[m.node].what {
                        (level, size) = (t.have.into(), t.litres.into());
                    }
                }
                Role::In => want = self.used(m.node, item).map_or(0, |p| lacks(p)),
                Role::Out { slot, of } => {
                    let (from_ground, most) = match &self.nodes[m.node].what {
                        What::Works(w) => (w.deposit.is_some(), u64::MAX),
                        What::Pump(p) => (!p.waste, p.most.into()),
                        _ => (false, u64::MAX),
                    };
                    let mut have = 0;
                    for p in self.made(m.node, slot, of).filter(|p| p.item == item) {
                        have += u64::from(p.have);
                        is_waste = !from_ground;
                    }
                    *(if from_ground { &mut dug } else { &mut by_product }) = have.min(most);
                }
            }
            wants.push(want);
            waste.push(by_product);
            fresh.push(dug);
            tanks.push(level);
            room.push(size);
            brings_waste.push(is_waste);
        }

        // How high the main reaches now, and the highest that it has to push to.
        let reach: Vec<i32> = members.iter().map(|m| self.reach(m, push)).collect();
        let gives = |i: &usize| waste[*i] + fresh[*i] + tanks[*i] > 0;
        let highest = (0..members.len()).filter(gives).map(|i| reach[i]).max()?;
        for (i, _) in members.iter().enumerate().filter(|(_, m)| m.high > highest) {
            // A tank up there is empty, or it would push itself.
            (wants[i], room[i]) = (0, 0);
        }
        let served = |i: &usize| wants[*i] + room[*i] > 0;
        let top = (0..members.len()).filter(served).map(|i| members[i].high).max()?;
        // Tanks that can't push that high only take. Their levels stay out of `tanks`.
        let mut low = vec![0; members.len()];
        let (mut low_level, mut low_size) = (0, 0);
        for i in (0..members.len()).filter(|i| reach[*i] < top) {
            (waste[i], fresh[i], brings_waste[i]) = (0, 0, false);
            (low_level, low_size) = (low_level + tanks[i], low_size + room[i]);
            low[i] = room[i] - tanks[i];
            (tanks[i], room[i]) = (0, 0);
        }

        let has_waste = brings_waste.contains(&true);
        let sum = |list: &[u64]| list.iter().sum::<u64>();
        let (want, level, size) = (sum(&wants), sum(&tanks), sum(&room));
        let (all_waste, all_fresh) = (sum(&waste), sum(&fresh));

        let part = |size: u64| if has_waste { size / 2 } else { size };
        let most = part(size);
        let first = all_waste.min(want);
        let spare = level.saturating_sub(most).min(want - first);
        let second = all_fresh.min(want - first - spare);
        let third = spare + (level - spare).min(want - first - spare - second);
        let level = level - third;

        let low_waste = (all_waste - first).min(low_size - low_level);
        let low_room = part(low_size).saturating_sub(low_level + low_waste);
        let low_fresh = (all_fresh - second).min(low_room);
        let poured = level.min(low_room - low_fresh);
        let level = level - poured;

        let kept_waste = (all_waste - first - low_waste).min(size.saturating_sub(level));
        let level = level + kept_waste;
        let kept_fresh = (all_fresh - second - low_fresh).min(most.saturating_sub(level));
        let level = level + kept_fresh;

        let next = self.floor.clock.now + 1;
        let given = split(first + second + third, &wants);
        let down = split(low_waste + low_fresh + poured, &low);
        let waste = split(first + low_waste + kept_waste, &waste);
        let fresh = split(second + low_fresh + kept_fresh, &fresh);
        let levels = split(level, &room);
        for (i, m) in members.iter().enumerate() {
            let moved = match m.role {
                Role::Loop => 0,
                Role::Tank => {
                    if let What::Tank(t) = &mut self.nodes[m.node].what {
                        let was = if reach[i] < top { t.have } else { 0 };
                        (t.item, t.have) = (item, was + (levels[i] + down[i]) as u32);
                    }
                    0
                }
                Role::In => {
                    if let Some(p) = self.used(m.node, item) {
                        p.have += given[i] as u32;
                    }
                    if let What::Pump(p) = &mut self.nodes[m.node].what {
                        if given[i] > 0 {
                            (p.part.item, p.waste) = (item, has_waste);
                        }
                    }
                    given[i]
                }
                Role::Out { slot, of } => {
                    let mut left = waste[i] + fresh[i];
                    for p in self.made(m.node, slot, of).filter(|p| p.item == item) {
                        let some = left.min(p.have.into());
                        p.have -= some as u32;
                        left -= some;
                    }
                    if let What::Pump(p) = &mut self.nodes[m.node].what {
                        p.busy = waste[i] + fresh[i] > 0;
                    }
                    waste[i] + fresh[i]
                }
            };
            if moved > 0 {
                self.floor.clock.call(m.node, next);
            }
        }
        let moved = first + second + third + low_waste + low_fresh + poured + kept_waste + kept_fresh;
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
