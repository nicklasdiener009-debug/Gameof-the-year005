//! The bytes of a site. They hold only what decides the future, by entity and with times
//! counted from now, so equal sites have equal bytes however they came to be.

use crate::belt::LAST_TICK;
use crate::node::{Job, Kind, Node, Part, What, NONE};
use crate::site::{Built, Plan, Site};
use crate::Flows;
use ff_api::{Deposit, EntityId, PortRef, SiteChange};
use ff_base::{Bad, Reader, Wire};
use ff_content::{Content, ItemId, MachineId, MachineKind, RecipeId, TransportId};
use std::collections::BTreeMap;

/// Maps have a `get` of their own.
fn read<T: Wire>(r: &mut Reader) -> Result<T, Bad> {
    T::get(r)
}

fn have<'a>(parts: impl Iterator<Item = &'a Part>) -> BTreeMap<ItemId, u32> {
    parts.filter(|p| p.have > 0).map(|p| (p.item, p.have)).collect()
}

/// Amounts by item. None is 0, and none is for an item that has no place here.
fn read_have<'a>(r: &mut Reader, parts: impl Iterator<Item = &'a mut Part>) -> Result<(), Bad> {
    let mut amounts = read::<BTreeMap<ItemId, u32>>(r)?;
    for p in parts {
        if let Some(n) = amounts.remove(&p.item) {
            if n == 0 {
                return Err(Bad::Value);
            }
            p.have = n;
        }
    }
    check(amounts.is_empty())
}

fn check(ok: bool) -> Result<(), Bad> {
    if ok {
        Ok(())
    } else {
        Err(Bad::Value)
    }
}

/// Entities are written in rising order, so there is only one way to write them.
fn rising(last: &mut Option<EntityId>, entity: EntityId) -> Result<(), Bad> {
    check(*last < Some(entity))?;
    *last = Some(entity);
    Ok(())
}

/// Work left, at most `all`: it may have become less since the bytes were written, when
/// they come from a save made with other content.
fn read_left(r: &mut Reader, all: u64) -> Result<u64, Bad> {
    let left = u64::get(r)?;
    check(left > 0)?;
    Ok(left.min(all))
}

impl Site {
    pub fn write(&self, out: &mut Vec<u8>) {
        let now = self.floor.clock.now;
        now.put(out);
        let count = |f: fn(&Built) -> bool| self.built.values().filter(|b| f(b)).count() as u64;

        count(|b| matches!(b, Built::Node(_))).put(out);
        for (entity, b) in &self.built {
            if let Built::Node(n) = b {
                entity.put(out);
                self.write_node(&self.nodes[*n], out);
            }
        }
        count(|b| matches!(b, Built::Belt { .. })).put(out);
        for (entity, b) in &self.built {
            if let Built::Belt { at, kind, from, to } = b {
                let belt = &self.floor.belts[*at];
                (*entity, *kind).put(out);
                (*from, *to, belt.travel, belt.gap).put(out);
                (belt.items(now).count() as u64).put(out);
                // How far each item is behind the furthest place it could be at.
                let mut limit = belt.travel;
                for (item, travelled) in belt.items(now) {
                    (item, limit - travelled).put(out);
                    limit = travelled.saturating_sub(belt.gap);
                }
            }
        }
        count(|b| matches!(b, Built::Shaft { .. })).put(out);
        for (entity, b) in &self.built {
            if let Built::Shaft { kind, a, b } = b {
                (*entity, *kind, *a, *b).put(out);
            }
        }
        let nets = (0..self.nets.len()).map(|k| &self.nets[k]).filter(|n| !n.members.is_empty());
        nets.map(|n| (n.id, (n.pct, n.drawn))).collect::<BTreeMap<_, _>>().put(out);
        self.flows().map(|(i, f)| (i, FlowBytes(f.clone()))).collect::<BTreeMap<_, _>>().put(out);
    }

    fn write_node(&self, node: &Node, out: &mut Vec<u8>) {
        let now = self.floor.clock.now;
        match node.kind {
            Kind::Machine(id) => (false, id).put(out),
            Kind::Junction(id) => (true, id).put(out),
        }
        match &node.what {
            What::Nothing => {}
            What::Works(w) => {
                match w.deposit {
                    Some(d) => d.put(out),
                    None => w.recipe.put(out),
                }
                node.on.put(out);
                have(w.inputs.iter()).put(out);
                have(w.outputs.iter()).put(out);
                match w.job {
                    Job::Idle => 0u8.put(out),
                    Job::Working => (1u8, w.run.left(now)).put(out),
                    Job::Blocked => 2u8.put(out),
                }
            }
            What::Engine(e) => {
                node.on.put(out);
                have(e.fuels.iter().map(|f| &f.0)).put(out);
                let burning = e.burning.and_then(|i| e.fuels.get(usize::from(i)));
                burning.map(|(p, _)| (p.item, e.run.left(now))).put(out);
            }
            What::Store(s) => s.items.iter().copied().collect::<BTreeMap<_, _>>().put(out),
            What::Junction(j) => (j.turn_in, j.turn_out).put(out),
        }
    }

    pub fn flows(&self) -> impl Iterator<Item = (ItemId, &Flows)> {
        let all = self.floor.flows.iter().enumerate();
        all.filter(|(_, f)| **f != Flows::default()).map(|(i, f)| (ItemId(i as u16), f))
    }

    /// Builds the site anew with the same checks that a player's changes go through.
    pub fn read(content: &Content, r: &mut Reader) -> Result<Self, Bad> {
        let mut site = Site::default();
        let now = u64::get(r)?;
        check(now <= LAST_TICK / 2)?;
        site.floor.clock.now = now;

        let mut last = None;
        for _ in 0..r.length()? {
            let entity = EntityId::get(r)?;
            rising(&mut last, entity)?;
            site.read_node(content, entity, r)?;
        }
        let mut last = None;
        for _ in 0..r.length()? {
            let (entity, kind) = <(EntityId, TransportId)>::get(r)?;
            rising(&mut last, entity)?;
            let (from, to, travel, gap) = <(PortRef, PortRef, u32, u32)>::get(r)?;
            site.build(content, &SiteChange::AddBelt { entity, kind, from, to, travel, gap })?;
            let Some(Built::Belt { at, .. }) = site.built.get(&entity) else { return Err(Bad::Value) };
            let belt = &mut site.floor.belts[*at];
            let mut limit = Some(travel);
            for _ in 0..r.length()? {
                let (item, behind) = <(ItemId, u32)>::get(r)?;
                check(content.item(item).is_some())?;
                let travelled = limit.and_then(|l| l.checked_sub(behind)).ok_or(Bad::Value)?;
                check(belt.restore(item, travelled, now))?;
                limit = travelled.checked_sub(gap);
            }
        }
        let mut last = None;
        for _ in 0..r.length()? {
            let (entity, kind, a, b) = <(EntityId, TransportId, PortRef, PortRef)>::get(r)?;
            rising(&mut last, entity)?;
            match site.plan(content, &SiteChange::AddShaft { entity, kind, a, b }) {
                Ok(Plan::Shaft { entity, kind, ends }) => site.add_shaft(entity, kind, ends),
                _ => return Err(Bad::Value),
            }
        }

        // Which networks there are follows from the shafts.
        let mut nets = read::<BTreeMap<EntityId, (u8, bool)>>(r)?;
        for n in 0..site.nodes.len() {
            if site.nodes[n].net == NONE {
                if let Some(k) = site.join(n) {
                    let net = &mut site.nets[k];
                    let (pct, drawn) = nets.remove(&net.id).ok_or(Bad::Value)?;
                    check(pct == 0 || (20..=100).contains(&pct))?;
                    (net.pct, net.drawn) = (pct, drawn);
                }
            }
        }
        check(nets.is_empty())?;
        for n in 0..site.nodes.len() {
            site.repace(n);
            site.floor.clock.call(n, now + 1);
        }

        for (item, FlowBytes(f)) in read::<BTreeMap<ItemId, FlowBytes>>(r)? {
            check(content.item(item).is_some() && f != Flows::default())?;
            *site.floor.flow(item) = f;
        }
        Ok(site)
    }

    fn build(&mut self, content: &Content, change: &SiteChange) -> Result<(), Bad> {
        let plan = self.plan(content, change).map_err(|_| Bad::Value)?;
        self.apply(plan);
        Ok(())
    }

    fn read_node(&mut self, content: &Content, entity: EntityId, r: &mut Reader) -> Result<(), Bad> {
        let now = self.floor.clock.now;
        if bool::get(r)? {
            let kind = TransportId::get(r)?;
            self.build(content, &SiteChange::AddJunction { entity, kind })?;
        } else {
            let kind = MachineId::get(r)?;
            let does = content.machine(kind).map(|m| m.kind);
            let deposit = if does == Some(MachineKind::Extractor) { Some(Deposit::get(r)?) } else { None };
            self.build(content, &SiteChange::AddMachine { entity, kind, deposit })?;
            if does == Some(MachineKind::Crafter) {
                let recipe = Option::<RecipeId>::get(r)?;
                self.build(content, &SiteChange::SetRecipe { entity, recipe })?;
            }
        }
        let Some(Built::Node(n)) = self.built.get(&entity) else { return Err(Bad::Value) };
        let node = &mut self.nodes[*n];
        match &mut node.what {
            What::Nothing => {}
            What::Works(w) => {
                node.on = bool::get(r)?;
                read_have(r, w.inputs.iter_mut())?;
                read_have(r, w.outputs.iter_mut())?;
                w.job = match r.byte()? {
                    0 => Job::Idle,
                    1 => Job::Working,
                    2 => Job::Blocked,
                    _ => return Err(Bad::Value),
                };
                check(w.job == Job::Idle || w.work > 0)?;
                if w.job == Job::Working {
                    w.run.start(now, read_left(r, w.work)?);
                }
            }
            What::Engine(e) => {
                node.on = bool::get(r)?;
                read_have(r, e.fuels.iter_mut().map(|f| &mut f.0))?;
                if let Some(item) = Option::<ItemId>::get(r)? {
                    let i = e.fuels.iter().position(|(p, _)| p.item == item).ok_or(Bad::Value)?;
                    e.burning = Some(i as u8);
                    e.run.start(now, read_left(r, u64::from(e.fuels[i].1))?);
                }
            }
            What::Store(s) => {
                for (item, n) in read::<BTreeMap<ItemId, u32>>(r)? {
                    check(n > 0 && content.item(item).is_some_and(|i| i.stack > 0))?;
                    s.add(item, n);
                }
            }
            What::Junction(j) => {
                (j.turn_in, j.turn_out) = Wire::get(r)?;
                check(usize::from(j.turn_in) < node.ins.len().max(1))?;
                check(usize::from(j.turn_out) < node.outs.len().max(1))?;
            }
        }
        Ok(())
    }
}

struct FlowBytes(Flows);

impl Wire for FlowBytes {
    fn put(&self, out: &mut Vec<u8>) {
        let f = &self.0;
        [f.extracted, f.made, f.used, f.burnt, f.put, f.taken].iter().for_each(|n| n.put(out));
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        let mut next = || u64::get(r);
        Ok(Self(Flows {
            extracted: next()?,
            made: next()?,
            used: next()?,
            burnt: next()?,
            put: next()?,
            taken: next()?,
        }))
    }
}
