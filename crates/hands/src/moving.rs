//! Picking up what stands and setting it down elsewhere. What hung on it from outside comes along:
//! its belts, pipes and shafts are led anew from the new place to what they went to before.

use crate::join::Free;
use crate::route::{route, End as Stop};
use crate::scene::body_of;
use crate::section::{End, Run, Section, Setting};
use crate::{Scene, What};
use ff_api::{Box3, EntityId, PortRef};
use ff_base::Pos;
use ff_content::{Content, TransportId, TransportKind};
use std::collections::BTreeSet;
use std::sync::Arc;

/// So far around a line's two ends a way is looked for.
const AROUND: i32 = 10_000;
/// A line touches what it hangs on only this close to the opening, as in `ff-building`.
const NEAR_PORT: u64 = 1500;
/// Half as wide and high as this is a line, and it is looked at in steps of this length.
const HALF_WIDTH: i32 = 500;
const HALF_HEIGHT: i32 = 200;
const STEP: u64 = 250;

/// Things that are being moved: what they are where they still stand.
#[derive(Clone, PartialEq, Eq, Debug, Default)]
pub struct Moving {
    /// What each part of the plan in hand was, by its number.
    pub from: Vec<EntityId>,
    /// All of that, and every line that hangs on it.
    pub gone: BTreeSet<EntityId>,
    hung: Vec<Hung>,
}

/// A line between a part that moves and something that stays.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
struct Hung {
    kind: TransportId,
    part: usize,
    port: u8,
    stays: PortRef,
    /// It begins at the part.
    begins: bool,
}

impl Moving {
    /// These things as a plan to hold, and what they were. `None` when nothing among them stands
    /// by itself.
    pub(crate) fn of(
        content: &Content,
        scene: &Scene,
        chosen: &[EntityId],
        setting: &dyn Fn(EntityId) -> Setting,
    ) -> Option<(Section, Self)> {
        let block = |e: &EntityId| matches!(scene.get(*e).map(|t| &t.what), Some(What::Block { .. }));
        let blocks: BTreeSet<EntityId> = chosen.iter().copied().filter(block).collect();
        // The order in which `Section::of` numbers them.
        let from: Vec<EntityId> = blocks.iter().copied().collect();
        let number = |p: &PortRef| from.binary_search(&p.entity).ok();
        let (mut all, mut gone, mut hung) = (blocks.clone(), blocks.clone(), vec![]);
        let near: BTreeSet<EntityId> =
            blocks.iter().filter_map(|e| scene.get(*e)).flat_map(|t| scene.near(&t.bounds)).collect();
        for line in near {
            let Some(What::Line { kind, from: a, to: b, .. }) = scene.get(line).map(|t| &t.what) else { continue };
            match (number(a), number(b)) {
                (None, None) => continue,
                (Some(_), Some(_)) => _ = all.insert(line),
                (Some(part), None) => {
                    hung.push(Hung { kind: *kind, part, port: a.port, stays: *b, begins: true });
                }
                (None, Some(part)) => {
                    hung.push(Hung { kind: *kind, part, port: b.port, stays: *a, begins: false });
                }
            }
            gone.insert(line);
        }
        let section = Section::of(scene, &all, setting)?.loose(content)?;
        Some((section, Self { from, gone, hung }))
    }

    /// The lines to what stays, for the parts where they would stand now. One that finds no way
    /// is left out.
    fn lines(&self, content: &Content, scene: &Scene, there: &Section, free: Free) -> Vec<Run> {
        if self.hung.is_empty() {
            return vec![];
        }
        let ends: Vec<(Hung, Stop, Stop)> = self.hung.iter().filter_map(|h| ends(content, scene, there, h)).collect();
        // What stands around, without what goes and with what comes.
        let Some(mut area) = there.bounds(content) else { return vec![] };
        for (_, a, b) in &ends {
            for p in [a.pos, b.pos] {
                area.low = Pos::new(area.low.x.min(p.x), area.low.y.min(p.y), area.low.z.min(p.z));
                area.high = Pos::new(area.high.x.max(p.x), area.high.y.max(p.y), area.high.z.max(p.z));
            }
        }
        area.low = area.low.plus(Pos::new(-AROUND, 0, -AROUND));
        area.high = area.high.plus(Pos::new(AROUND, 0, AROUND));
        let mut then = Scene::default();
        for entity in scene.near(&area).into_iter().filter(|e| !self.gone.contains(e)) {
            if let Some(What::Block { kind, pos, turn }) = scene.get(entity).map(|t| &t.what) {
                then.add(content, entity, What::Block { kind: kind.clone(), pos: *pos, turn: *turn });
            }
        }
        for (part, was) in there.parts.iter().zip(&self.from) {
            let what = What::Block { kind: part.kind.clone(), pos: part.pos, turn: part.turn };
            then.add(content, *was, what);
        }
        let spaces: Vec<Option<Box3>> = (0..there.parts.len()).map(|i| there.space(content, i)).collect();
        let line = |(h, from, to): (Hung, Stop, Stop)| {
            let lift = content.transport(h.kind)?.kind == TransportKind::Lift;
            let way = route(&then, from, &[], to, lift);
            let stays = [(!h.begins).then_some(h.stays.entity), h.begins.then_some(h.stays.entity)];
            let port = if h.begins { from.pos } else { to.pos };
            let good = way.clean
                && way.points.len() > 1
                && !runs_into(&way.points, &spaces, h.part, port)
                && free(h.kind, &way.points, stays);
            let part = End::Part(h.part, h.port);
            let (a, b) = if h.begins { (part, End::Thing(h.stays)) } else { (End::Thing(h.stays), part) };
            good.then_some(Run { kind: h.kind, from: a, to: b, points: way.points, was: None })
        };
        ends.into_iter().filter_map(line).collect()
    }
}

/// Where such a line would begin and end now.
fn ends(content: &Content, scene: &Scene, there: &Section, h: &Hung) -> Option<(Hung, Stop, Stop)> {
    let part = there.parts.get(h.part)?;
    let port = body_of(content, &part.kind)?.1.get(usize::from(h.port))?;
    let turned = |p: Pos| p.quarter_turns(part.turn);
    let mine = Stop { pos: part.pos.plus(turned(port.pos)), out: Some(turned(port.out)) };
    let other = scene.get(h.stays.entity)?.ports.get(usize::from(h.stays.port))?;
    let other = Stop { pos: other.pos, out: Some(other.out) };
    Some(if h.begins { (*h, mine, other) } else { (*h, other, mine) })
}

/// Whether a line leads through one of these spaces, other than at the opening it hangs on.
fn runs_into(points: &[Pos], spaces: &[Option<Box3>], own: usize, port: Pos) -> bool {
    let hits = |p: Pos| {
        let half = Pos::new(HALF_WIDTH, HALF_HEIGHT, HALF_WIDTH);
        let around = Box3 { low: Pos::new(p.x - half.x, p.y - half.y, p.z - half.z), high: p.plus(half) };
        let there = |(i, s): (usize, &Option<Box3>)| {
            s.is_some_and(|s| s.overlaps(&around)) && !(i == own && port.within(p, NEAR_PORT))
        };
        spaces.iter().enumerate().any(there)
    };
    points.windows(2).any(|w| {
        let steps = (w[0].distance(w[1]) / STEP + 1) as i64;
        let between = |a: i32, b: i32, i: i64| a + (i64::from(b - a) * i / steps) as i32;
        let at = |i| Pos::new(between(w[0].x, w[1].x, i), between(w[0].y, w[1].y, i), between(w[0].z, w[1].z, i));
        (0..=steps).any(|i| hits(at(i)))
    })
}

/// The lines of the last frame. Finding a way takes long, so it is only done where the plan has
/// moved or a line is no longer free.
#[derive(Default)]
pub(crate) struct Led {
    place: Option<(Pos, u8)>,
    runs: Vec<Run>,
}

impl Led {
    pub(crate) fn to(
        &mut self,
        moving: &Arc<Moving>,
        content: &Content,
        scene: &Scene,
        there: &Section,
        place: (Pos, u8),
        free: Free,
    ) -> Vec<Run> {
        let stays = |e: End| if let End::Thing(port) = e { Some(port.entity) } else { None };
        let still = |r: &Run| free(r.kind, &r.points, [stays(r.from), stays(r.to)]);
        if self.place != Some(place) || !self.runs.iter().all(still) {
            *self = Self { place: Some(place), runs: moving.lines(content, scene, there, free) };
        }
        self.runs.clone()
    }
}
