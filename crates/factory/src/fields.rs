//! Living fields: the ground of a bed remembers what grew in it.
//!
//! - Ground has three strengths, each 0 to 1000 and 500 when it is new. A crop draws from one and gives to another, so
//!   the same crop again and again starves, and crops that follow each other or stand side by side feed each other.
//! - Compost gives to all three, and so does a Stock Pen that stands beside the bed.
//! - Each bed keeps its own line of every crop. In strong ground a line learns to bear faster, in poor ground or a hard
//!   season to bear hardship. It can't be best at both, and beds side by side with the same crop learn from each other,
//!   faster with bees beside them.
//!
//! What a harvest does is written down (`owed`) and counts from the next field day on, for all beds of a site at once
//! and from how they stood before it. So the order of the beds doesn't matter, and between two field days a bed has one
//! pace. All numbers are balance data: `field_*` and, for each crop, `soil_<crop>_<strength>`.

use crate::node::{Kind, Node, What};
use crate::site::{Built, Site};
use ff_api::{EntityId, Refusal};
use ff_content::{Content, ItemId, RecipeId};
use std::collections::{BTreeMap, BTreeSet};

pub const STRENGTHS: [&str; 3] = ["leaf", "root", "bloom"];
pub const NEW: u16 = 500;
pub const MOST: u16 = 1000;
/// What a line can learn, in both traits together.
pub const MOST_LEARNT: u8 = 30;
/// Things that may stand beside one bed or pen: fewer than `SPREADS`, or its ground would swing to and fro.
pub const MOST_BESIDE: usize = 8;
/// Ground from here on teaches a line to bear, and up to here to endure.
const STRONG: u16 = 650;
const POOR: u16 = 350;
/// A season that leaves less than this of a crop's pace is a hard one, in percent.
const HARD: u32 = 70;
/// Of the way between two beds, or back to plain ground, one part of so many goes in a day.
const SPREADS: i32 = 10;
const RESTS: i32 = 20;
/// The same for a bed in which nothing grew.
const FALLOW: i32 = 10;

/// What one bed has made of a crop.
#[derive(Clone, Copy, Default, PartialEq, Eq, Debug)]
pub struct Line {
    /// Bears so many percent faster.
    pub bounty: u8,
    /// Loses less to a hard season: 2% of the loss for each.
    pub hardy: u8,
}

impl Line {
    fn all(self) -> u8 {
        self.bounty + self.hardy
    }

    fn learn(&mut self, bounty: bool, step: u8) {
        let (more, less) =
            if bounty { (&mut self.bounty, &mut self.hardy) } else { (&mut self.hardy, &mut self.bounty) };
        *more = (*more + step).min(MOST_LEARNT);
        *less = (*less).min(MOST_LEARNT - *more);
    }

    pub(crate) fn is_possible(self) -> bool {
        u16::from(self.bounty) + u16::from(self.hardy) <= MOST_LEARNT.into() && self != Self::default()
    }
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Bed {
    pub soil: [u16; 3],
    /// What the harvests since the last field day do to it.
    pub owed: [i32; 3],
    /// Bees have been at work beside it since then.
    pub bees: bool,
    /// What was harvested since then.
    pub grown: BTreeSet<ItemId>,
    pub lines: BTreeMap<ItemId, Line>,
}

impl Default for Bed {
    fn default() -> Self {
        Self { soil: [NEW; 3], owed: [0; 3], bees: false, grown: BTreeSet::new(), lines: BTreeMap::new() }
    }
}

/// What a player sees of a bed.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct BedView {
    pub soil: [u16; 3],
    /// How fast its crop grows now, in percent, with the season, the ground and the line.
    pub pace: u32,
    /// The strengths, by their place in `soil`, that its crop draws from and gives to.
    pub draws: Option<u8>,
    pub gives: Option<u8>,
    pub line: Line,
    /// Beds and pens beside it.
    pub beds: u8,
    pub pens: u8,
}

pub fn is_bed(content: &Content, kind: Kind) -> bool {
    is(content, kind, "seed_field")
}

fn is_pen(content: &Content, kind: Kind) -> bool {
    is(content, kind, "stock_pen")
}

fn is(content: &Content, kind: Kind, name: &str) -> bool {
    matches!(kind, Kind::Machine(id) if content.machine(id).is_some_and(|m| m.id == name))
}

/// Ticks between two field days, 0 where the ground never changes.
fn day_length(content: &Content) -> u64 {
    number(content, "field_day_seconds").map_or(0, |s| u64::from(s.unsigned_abs()) * 20)
}

fn number(content: &Content, name: &str) -> Option<i32> {
    content.balance.get(name).and_then(|v| i32::try_from(*v).ok())
}

/// The crop that a recipe of a bed brings in: what follows a calendar of its own.
fn crop(content: &Content, recipe: RecipeId) -> Option<ItemId> {
    let (item, _) = content.recipe(recipe)?.outputs.first()?;
    let id = &content.item(*item)?.id;
    content.balance.contains_key(&format!("grow_{id}_spring_pct")).then_some(*item)
}

/// What one harvest of a crop does to the ground.
fn ground(content: &Content, crop: ItemId) -> [i32; 3] {
    let Some(item) = content.item(crop) else { return [0; 3] };
    STRENGTHS.map(|s| number(content, &format!("soil_{}_{s}", item.id)).unwrap_or(0).clamp(-1000, 1000))
}

fn share(of: u32, pct: u32) -> u32 {
    (u64::from(of) * u64::from(pct)).div_ceil(100).min(u32::MAX.into()) as u32
}

/// How fast the crop of a recipe grows in a bed at this tick, in percent.
pub fn pace(content: &Content, recipe: RecipeId, bed: &Bed, now: u64) -> u32 {
    let Some(crop) = crop(content, recipe) else { return 100 };
    let mut pct = calendar(content, crop, now);
    let line = bed.lines.get(&crop).copied().unwrap_or_default();
    if pct < 100 {
        pct += (100 - pct) * u32::from(line.hardy) * 2 / 100;
    }
    if let Some(drawn) = ground(content, crop).iter().position(|g| *g < 0) {
        let at = |name, or: u32| number(content, name).map_or(or, |v| v.clamp(1, 1000) as u32);
        let (poor, rich) = (at("field_poor_pct", 100), at("field_rich_pct", 100));
        pct = share(pct, poor + rich.saturating_sub(poor) * u32::from(bed.soil[drawn]) / u32::from(MOST));
    }
    share(pct, 100 + u32::from(line.bounty)).max(1)
}

fn calendar(content: &Content, crop: ItemId, now: u64) -> u32 {
    let id = content.item(crop).map_or("", |i| &i.id);
    let key = format!("grow_{id}_{}_pct", content.season(now).id());
    content.balance.get(&key).map_or(100, |v| (*v).clamp(1, 1000) as u32)
}

impl Site {
    /// A run has ended in a bed or in a pen beside one.
    pub(crate) fn harvested(&mut self, content: &Content, n: u32, recipe: RecipeId) {
        if day_length(content) == 0 {
            return;
        }
        if self.nodes[n].bed.is_some() {
            let Some(crop) = crop(content, recipe) else { return };
            let mut does = ground(content, crop);
            let compost = content.recipe(recipe).into_iter().flat_map(|r| &r.inputs);
            let compost = compost.filter(|(i, _)| content.item(*i).is_some_and(|i| i.id == "compost")).map(|(_, n)| *n);
            let given = compost.sum::<u32>().min(1000) as i32 * number(content, "field_compost").unwrap_or(0);
            does.iter_mut().for_each(|d| *d += given);
            if let Some(bed) = &mut self.nodes[n].bed {
                bed.owe(does);
                bed.grown.insert(crop);
            }
        } else if !self.nodes[n].beside.is_empty() && is_pen(content, self.nodes[n].kind) {
            let Some(product) = content.recipe(recipe).and_then(|r| content.item(r.outputs.first()?.0)) else { return };
            let dung = number(content, &format!("dung_{}", product.id)).unwrap_or(0);
            let bees = content.balance.contains_key(&format!("bees_{}", product.id));
            for i in 0..self.nodes[n].beside.len() {
                let Ok(at) = self.node(self.nodes[n].beside[i]) else { continue };
                if let Some(bed) = &mut self.nodes[at].bed {
                    bed.owe([dung; 3]);
                    bed.bees |= bees;
                }
            }
        }
    }

    /// Before the tick with which a field day begins, all beds change together.
    pub(crate) fn field_day(&mut self, content: &Content) {
        let next = self.floor.clock.now + 1;
        let long = day_length(content);
        if long == 0 || !next.is_multiple_of(long) {
            return;
        }
        let node = |b: &Built| if let Built::Node(n) = b { Some(*n) } else { None };
        let beds = self.built.values().filter_map(node).filter(|n| self.nodes[*n].bed.is_some());
        let new: Vec<(u32, Bed)> = beds.map(|n| (n, self.next_day(content, &self.nodes[n], next))).collect();
        for (n, bed) in new {
            // Ground at rest, as in a farm nobody uses.
            if self.nodes[n].bed.as_deref() == Some(&bed) {
                continue;
            }
            self.nodes[n].bed = Some(Box::new(bed));
            self.nodes[n].fit(content, next);
            self.repace(n);
            self.floor.clock.call(n, next);
        }
    }

    fn next_day(&self, content: &Content, node: &Node, now: u64) -> Bed {
        let Some(old) = &node.bed else { return Bed::default() };
        let beside: Vec<&Bed> =
            node.beside.iter().filter_map(|e| self.nodes[self.node(*e).ok()?].bed.as_deref()).collect();
        let mut new = Bed { lines: old.lines.clone(), ..Bed::default() };
        let rests = if old.grown.is_empty() { FALLOW } else { RESTS };
        for i in 0..3 {
            let was = old.settled(i);
            let spread: i32 = beside.iter().map(|b| (b.settled(i) - was) / SPREADS).sum();
            let rest = (i32::from(NEW) - was) / rests;
            new.soil[i] = (was + spread + rest).clamp(0, MOST.into()) as u16;
        }
        let step = 1 + u8::from(old.bees);
        for crop in &old.grown {
            let mut line = old.lines.get(crop).copied().unwrap_or_default();
            // The best line beside it, by what it had before today.
            let best = beside.iter().filter_map(|b| b.lines.get(crop)).max_by_key(|l| (l.all(), l.bounty));
            let better = best.filter(|b| b.all() > line.all()).copied();
            if let Some(drawn) = ground(content, *crop).iter().position(|g| *g < 0) {
                let soil = old.soil[drawn];
                if soil <= POOR || calendar(content, *crop, now - 1) < HARD {
                    line.learn(false, step);
                } else if soil >= STRONG {
                    line.learn(true, step);
                }
            }
            if let Some(better) = better {
                line.learn(better.bounty >= better.hardy, step);
            }
            if line != Line::default() {
                new.lines.insert(*crop, line);
            }
        }
        new
    }

    /// Would `beside` put these together? Gives back their nodes.
    pub(crate) fn may_stand_beside(
        &self,
        content: &Content,
        entity: EntityId,
        others: &[EntityId],
    ) -> Result<(), Refusal> {
        let n = &self.nodes[self.node(entity)?];
        let field = |n: &Node| is_bed(content, n.kind) || is_pen(content, n.kind);
        if !field(n) {
            return Err(Refusal::NotPossibleHere {});
        }
        let distinct: BTreeSet<_> = others.iter().collect();
        if others.is_empty() || distinct.len() != others.len() || n.beside.len() + others.len() > MOST_BESIDE {
            return Err(Refusal::Invalid {});
        }
        for other in others {
            let o = &self.nodes[self.node(*other)?];
            if *other == entity || n.beside.contains(other) || o.beside.len() >= MOST_BESIDE {
                return Err(Refusal::Invalid {});
            }
            if !field(o) || n.bed.is_none() && o.bed.is_none() {
                return Err(Refusal::NotPossibleHere {});
            }
            if o.team != n.team {
                return Err(Refusal::NotYours {});
            }
        }
        Ok(())
    }

    pub(crate) fn stand_beside(&mut self, entity: EntityId, others: &[EntityId]) {
        for other in others {
            for (a, b) in [(entity, *other), (*other, entity)] {
                if let Ok(n) = self.node(a) {
                    let list = &mut self.nodes[n].beside;
                    if let Err(at) = list.binary_search(&b) {
                        list.insert(at, b);
                    }
                }
            }
        }
    }

    /// What is taken down no longer stands beside anything.
    pub(crate) fn leave_beside(&mut self, entity: EntityId, beside: &[EntityId]) {
        for other in beside {
            if let Ok(n) = self.node(*other) {
                self.nodes[n].beside.retain(|e| *e != entity);
            }
        }
    }

    pub(crate) fn bed_view(&self, content: &Content, node: &Node) -> Option<BedView> {
        let bed = node.bed.as_ref()?;
        let recipe = if let What::Works(w) = &node.what { w.recipe } else { None };
        let crop = recipe.and_then(|r| crop(content, r));
        let does = crop.map_or([0; 3], |c| ground(content, c));
        let place = |f: fn(&i32) -> bool| does.iter().position(f).map(|i| i as u8);
        let beds = node.beside.iter().filter(|e| self.node(**e).is_ok_and(|n| self.nodes[n].bed.is_some())).count();
        Some(BedView {
            soil: bed.soil,
            pace: recipe.map_or(100, |r| pace(content, r, bed, self.floor.clock.now)),
            draws: place(|g| *g < 0),
            gives: place(|g| *g > 0),
            line: crop.and_then(|c| bed.lines.get(&c)).copied().unwrap_or_default(),
            beds: beds as u8,
            pens: (node.beside.len() - beds) as u8,
        })
    }
}

impl Bed {
    fn owe(&mut self, does: [i32; 3]) {
        for (o, d) in self.owed.iter_mut().zip(does) {
            *o = o.saturating_add(d).clamp(-MOST_OWED, MOST_OWED);
        }
    }

    /// With what its harvests did.
    fn settled(&self, i: usize) -> i32 {
        (i32::from(self.soil[i]) + self.owed[i]).clamp(0, MOST.into())
    }

    pub(crate) fn is_possible(&self) -> bool {
        self.soil.iter().all(|s| *s <= MOST)
            && self.owed.iter().all(|o| (-MOST_OWED..=MOST_OWED).contains(o))
            && self.lines.values().all(|l| l.is_possible())
    }
}

const MOST_OWED: i32 = 10_000;
