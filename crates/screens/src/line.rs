//! What a line that already stands makes, and where it falls short.

use crate::plan::{balance, carrier, plan, process, Flow, Goal, Limits, Process, Wish};
use crate::{Catalogue, Game, Open, PerMin, Setup, Standing};
use serde::Serialize;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Clone, Debug, Serialize)]
pub struct Check {
    /// `<recipe>@<machine>`, as in a plan.
    pub process: Process,
    /// Machines of this kind in the line, and what they are worth in plain machines at 100%.
    pub have: f64,
    pub worth: f64,
    /// Plain machines needed for the wanted amount.
    pub need: f64,
    /// Plain machines to add.
    pub add: f64,
    /// How much of the product this step could keep up with, if all others were fast enough.
    pub keeps_up_with: f64,
    /// Steps between this one and the product.
    pub rank: usize,
    /// How many of them stand still now, and why most of them do.
    pub idle: f64,
    pub why: String,
}

#[derive(Clone, Debug, Serialize)]
pub struct Narrow {
    /// `machines`, `belt` or `power`.
    pub kind: &'static str,
    /// The process or item.
    pub about: String,
    pub keeps_up_with: f64,
}

#[derive(Clone, Debug, Serialize)]
pub struct LineAnswer {
    pub id: String,
    pub name: String,
    pub product: String,
    /// What it makes at best with everything that stands there.
    pub makes: f64,
    pub wanted: f64,
    pub steps: Vec<Check>,
    /// As in a plan, for the wanted amount.
    pub flows: Vec<Flow>,
    /// What holds it back, the tightest first. Only what is below the wanted amount.
    pub narrow: Vec<Narrow>,
    /// Raw materials and force for the wanted amount.
    pub raw: Vec<PerMin>,
    pub power_need_kw: f64,
    pub power_have_kw: f64,
}

/// Looks at line `id` and compares it with `wanted` a minute; 0 = twice what it makes now.
pub fn line(all: &Catalogue, game: &Game, open: &Open, id: &str, wanted: f64) -> Option<LineAnswer> {
    let line = game.lines.iter().find(|l| l.id == id)?;
    let machines: Vec<&Standing> = game.machines.iter().filter(|m| line.machines.contains(&m.entity)).collect();

    // Machines with the same work and the same setting are one process with a limit.
    let mut list: Vec<Process> = Vec::new();
    let mut at_most = BTreeMap::new();
    let mut settings: Vec<(String, Setup)> = Vec::new();
    for m in &machines {
        let Some(p) = process(all, &m.work, &m.machine, &m.works_as(all)) else { continue };
        if p.kind == "power" {
            continue;
        }
        let key = (p.id.clone(), m.works_as(all));
        let n = settings.iter().position(|s| *s == key).unwrap_or_else(|| {
            settings.push(key);
            list.push(p);
            list.len() - 1
        });
        *at_most.entry(n).or_insert(0.0) += m.richness_pct / 100.0;
    }
    let brought: BTreeMap<String, f64> = line.brought.iter().map(|b| (b.item.clone(), b.per_min)).collect();
    let bring: BTreeSet<String> = brought.keys().cloned().collect();
    let limits = Limits { at_most: &at_most, force_kw: Some(line.power_kw), belts: &line.belts, brought: &brought };
    let most = |waste| balance(all, &list, &line.product, &Goal::Most, &bring, false, Some(&limits), waste);
    let makes = most(false).or_else(|| most(true)).map_or(0.0, |a| a.made);
    let wanted = if wanted > 0.0 { wanted } else { (makes * 2.0).max(1.0) };

    // The plan for one piece a minute, with the recipes the line uses, tells what each step costs.
    let mut wish = Wish { product: line.product.clone(), per_min: 1.0, bring, ..Wish::default() };
    wish.pins = list.iter().map(|p| (p.main.clone(), p.id.clone())).collect();
    let one = plan(all, open, &wish);

    let mut steps = Vec::new();
    let mut narrow = Vec::new();
    for s in &one.steps {
        let same: Vec<&&Standing> =
            machines.iter().filter(|m| format!("{}@{}", m.work, m.machine) == s.process.id).collect();
        let worth: f64 = list
            .iter()
            .enumerate()
            .filter(|(_, p)| p.id == s.process.id)
            .map(|(n, p)| at_most[&n] * p.speed_pct / s.process.speed_pct)
            .fold(0.0, |sum, x| sum + x);
        let need = s.exact * wanted;
        let keeps_up_with = worth / s.exact;
        let still: Vec<&str> = same.iter().map(|m| m.state.as_str()).filter(|s| *s != "working").collect();
        let count = |why: &str| still.iter().filter(|s| **s == why).count();
        let why = still.iter().copied().max_by_key(|s| count(s)).unwrap_or_default().to_owned();
        steps.push(Check {
            process: s.process.clone(),
            have: same.len() as f64,
            worth,
            need,
            add: (need - worth - 1e-4).ceil().max(0.0),
            keeps_up_with,
            rank: s.rank,
            idle: still.len() as f64,
            why,
        });
        narrow.push(Narrow { kind: "machines", about: s.process.id.clone(), keeps_up_with });
    }
    for f in &one.flows {
        if let Some(cap) = line.belts.get(&f.item) {
            narrow.push(Narrow { kind: "belt", about: f.item.clone(), keeps_up_with: cap / f.per_min });
        }
    }
    if one.power_kw > 0.0 {
        narrow.push(Narrow { kind: "power", about: String::new(), keeps_up_with: line.power_kw / one.power_kw });
    }
    narrow.retain(|n| n.keeps_up_with < wanted * (1.0 - 1e-6));
    narrow.sort_by(|a, b| a.keeps_up_with.total_cmp(&b.keeps_up_with));
    let mut flows = one.flows.clone();
    for f in &mut flows {
        f.per_min *= wanted;
        f.from.iter_mut().chain(&mut f.to).for_each(|e| e.per_min *= wanted);
        let solid = all.items.get(&f.item).is_none_or(|i| i.solid());
        (f.carrier, f.lanes) = carrier(all, open, solid, f.per_min);
    }
    let raw = one.raw.iter().map(|r| PerMin { item: r.item.clone(), per_min: r.per_min * wanted }).collect();
    Some(LineAnswer {
        id: line.id.clone(),
        name: line.name.clone(),
        product: line.product.clone(),
        makes,
        wanted,
        steps,
        flows,
        narrow,
        raw,
        power_need_kw: one.power_kw * wanted,
        power_have_kw: line.power_kw,
    })
}
