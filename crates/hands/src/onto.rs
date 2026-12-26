//! What a thing in hand does to things that stand already: a junction goes into the belt that is
//! looked at, a better belt goes over a whole line of them, and a machine taken as a sample
//! hands its settings on.

use crate::grip::Sight;
use crate::scene::body_of;
use crate::section::Setting;
use crate::{Choice, Ghost, Hit, Proposal, Scene, Tool, What};
use ff_api::{Box3, BuildKind, EntityId, Filter, PlayerCommand};
use ff_base::Pos;
use ff_content::{Content, Flow, Port, PortKind, TransportId, TransportKind};
use std::collections::BTreeSet;

/// So many belts one click lays anew.
pub const LONGEST_CHAIN: usize = 200;
/// So many machines one click sets, and how far apart they may stand in a row.
pub const MOST_SET: usize = 20;
const NEXT_IN_ROW: i32 = 6000;
/// The speed of a machine that nobody has set, in percent.
const FULL: u8 = 100;

/// Where a junction goes into the belt that is looked at, and how it is turned: `turn` if goods
/// can run straight through like that, or else the first turn in which they can. `None` when the
/// belt climbs there or the stretch is too short.
pub(crate) fn into_belt(
    content: &Content,
    scene: &Scene,
    hit: &Hit,
    kind: &BuildKind,
    turn: u8,
    snap: &dyn Fn(f64) -> i32,
) -> Option<(Pos, u8)> {
    let BuildKind::Junction { .. } = kind else { return None };
    let What::Line { kind: line, points, .. } = &scene.get(hit.entity?)?.what else { return None };
    if content.transport(*line)?.kind != TransportKind::Belt {
        return None;
    }
    let (size, ports) = body_of(content, kind)?;
    let at = crate::scene::mm(hit.point);
    let (a, b) = points.windows(2).map(|w| (w[0], w[1])).min_by_key(|(a, b)| beside(*a, *b, at))?;
    let way = Pos::new((b.x - a.x).signum(), (b.y - a.y).signum(), (b.z - a.z).signum());
    if way.y != 0 || (way.x == 0) == (way.z == 0) {
        return None;
    }
    let turns = (0..4).map(|n| (turn + n) % 4);
    let (turn, inlet) = turns.into_iter().find_map(|t| Some((t, straight(ports, way, t)?)))?;
    let long = if turn.is_multiple_of(2) == (way.x == 0) { size.z } else { size.x };
    let (start, end, seen) = if way.x != 0 {
        (a.x.min(b.x), a.x.max(b.x), hit.point[0])
    } else {
        (a.z.min(b.z), a.z.max(b.z), hit.point[2])
    };
    let (low, high) = (start + long / 2, end - long / 2);
    if low > high {
        return None;
    }
    let along = snap(seen).clamp(low, high);
    // Its opening lies on the belt; along the belt the middle of the junction counts.
    let floor = a.y - inlet.y;
    let pos = if way.x != 0 { Pos::new(along, floor, a.z - inlet.z) } else { Pos::new(a.x - inlet.x, floor, along) };
    Some((pos, turn))
}

/// How far `p` lies from a level or climbing stretch along an axis.
fn beside(a: Pos, b: Pos, p: Pos) -> u64 {
    let near = Pos::new(
        p.x.clamp(a.x.min(b.x), a.x.max(b.x)),
        p.y.clamp(a.y.min(b.y), a.y.max(b.y)),
        p.z.clamp(a.z.min(b.z), a.z.max(b.z)),
    );
    near.distance(p)
}

/// The entrance, turned, of a junction through which goods run straight on in the direction `way`.
fn straight(ports: &[Port], way: Pos, turn: u8) -> Option<Pos> {
    let side = |flow: Flow, out: Pos| {
        let belts = ports.iter().filter(move |p| p.kind == PortKind::Belt && p.flow == flow);
        belts.filter(move |p| p.out.quarter_turns(turn) == out).map(move |p| p.pos.quarter_turns(turn))
    };
    // Openings are given with their direction as a unit step.
    let across = |p: Pos| if way.x != 0 { (p.y, p.z) } else { (p.y, p.x) };
    let back = Pos::new(-way.x, 0, -way.z);
    side(Flow::In, back).find(|i| side(Flow::Out, way).any(|o| across(o) == across(*i)))
}

/// The line that is looked at, and all of the same kind that goods run on to or come from without
/// passing a machine or a chest. The nearest along the way come first.
pub(crate) fn chain(scene: &Scene, first: EntityId) -> Vec<EntityId> {
    let Some(What::Line { kind, .. }) = scene.get(first).map(|t| &t.what) else { return vec![] };
    let mut seen = BTreeSet::from([first]);
    let mut all = vec![first];
    let mut next = 0;
    while let Some(entity) = all.get(next).copied() {
        next += 1;
        let Some(What::Line { from, to, .. }) = scene.get(entity).map(|t| &t.what) else { continue };
        for end in [from.entity, to.entity] {
            let Some(junction) = scene.get(end) else { continue };
            if !matches!(junction.what, What::Block { kind: BuildKind::Junction { .. }, .. }) || !seen.insert(end) {
                continue;
            }
            for other in scene.near(&junction.bounds) {
                let Some(What::Line { kind: k, from, to, .. }) = scene.get(other).map(|t| &t.what) else { continue };
                let hangs = from.entity == end || to.entity == end;
                if hangs && k == kind && all.len() < LONGEST_CHAIN && seen.insert(other) {
                    all.push(other);
                }
            }
        }
    }
    all
}

/// The one looked at, and those of its kind beside it, each at most a few steps from the next.
pub(crate) fn row(scene: &Scene, first: EntityId) -> Vec<EntityId> {
    let Some(What::Block { kind, .. }) = scene.get(first).map(|t| &t.what) else { return vec![] };
    let mut all = vec![first];
    let mut next = 0;
    while let Some(thing) = all.get(next).and_then(|e| scene.get(*e)) {
        next += 1;
        let (low, high) = (thing.bounds.low, thing.bounds.high);
        let around = Box3 {
            low: Pos::new(low.x - NEXT_IN_ROW, low.y, low.z - NEXT_IN_ROW),
            high: Pos::new(high.x + NEXT_IN_ROW, high.y, high.z + NEXT_IN_ROW),
        };
        for other in scene.near(&around) {
            let same = scene.get(other).is_some_and(|t| {
                matches!(&t.what, What::Block { kind: k, .. } if k == kind) && t.bounds.overlaps(&around)
            });
            if same && all.len() < MOST_SET && !all.contains(&other) {
                all.push(other);
            }
        }
    }
    all
}

/// The wishes that set one thing like the sample.
fn wishes(entity: EntityId, like: &Setting, now: &Setting) -> Vec<PlayerCommand> {
    let mut all = vec![];
    if like.recipe.is_some() && like.recipe != now.recipe {
        all.push(PlayerCommand::SetRecipe { entity, recipe: like.recipe });
    }
    // Faster than usual needs parts, which a sample doesn't bring.
    let speed = |s: &Setting| s.speed.unwrap_or(FULL);
    let want = speed(like).min(FULL);
    if want != speed(now) && (like.recipe.is_some() || like.speed.is_some()) {
        all.push(PlayerCommand::SetSpeed { entity, speed: want });
    }
    let of =
        |s: &Setting, port: u8| s.filters.iter().find(|f| f.0 == port).map_or(Filter::Anything {}, |f| f.1.clone());
    let rules = if like.filters.is_empty() { &[][..] } else { &now.filters };
    let ports: BTreeSet<u8> = like.filters.iter().chain(rules).map(|f| f.0).collect();
    for port in ports {
        let filter = of(like, port);
        if filter != of(now, port) {
            all.push(PlayerCommand::SetFilter { entity, port, filter });
        }
    }
    all
}

impl Tool {
    /// With a sample in hand, pointed at another of its kind that is set differently: a click sets
    /// it the same way, and with `many` the whole row.
    pub(crate) fn hand_on(&self, sight: &Sight, many: bool) -> Option<Proposal> {
        let Some(Choice::Block(kind)) = self.choice() else { return None };
        if self.like == Setting::default() || !self.is_loose() {
            return None;
        }
        let first = sight.look.hit?.entity?;
        if !matches!(&sight.scene.get(first)?.what, What::Block { kind: k, .. } if k == kind) {
            return None;
        }
        let all = if many { row(sight.scene, first) } else { vec![first] };
        let set = |e: &EntityId| Some((*e, wishes(*e, &self.like, &(sight.setting)(*e)))).filter(|w| !w.1.is_empty());
        let (entities, commands): (Vec<_>, Vec<_>) = all.iter().filter_map(set).unzip();
        let ghost = Ghost::Mark { entities, area: None };
        Some(Proposal::new(ghost, commands.into_iter().flatten().collect())).filter(Proposal::ready)
    }
}

/// A belt or lift in hand, pointed at one of another kind: a click lays it anew where it stands,
/// and with `many` the whole line that it is a part of.
pub(crate) fn swap(
    content: &Content,
    scene: &Scene,
    entity: EntityId,
    kind: TransportId,
    many: bool,
) -> Option<Proposal> {
    let What::Line { kind: was, points, .. } = &scene.get(entity)?.what else { return None };
    let new = content.transport(kind)?.kind;
    let fits = matches!(new, TransportKind::Belt | TransportKind::Lift) && content.transport(*was)?.kind == new;
    if !fits || *was == kind {
        return None;
    }
    let all = if many { chain(scene, entity) } else { vec![entity] };
    let commands = all.iter().map(|e| PlayerCommand::Replace { entity: *e, kind }).collect();
    let ghost = if all.len() > 1 {
        Ghost::Mark { entities: all, area: None }
    } else {
        Ghost::Line { kind, points: points.clone(), from: None, to: None }
    };
    Some(Proposal::new(ghost, commands))
}

/// The same for every slower one that begins and ends in an area. Faster ones stay as they are.
pub(crate) fn swap_all(content: &Content, scene: &Scene, [a, b]: [Pos; 2], kind: TransportId) -> Proposal {
    let low = Pos::new(a.x.min(b.x), i32::MIN, a.z.min(b.z));
    let high = Pos::new(a.x.max(b.x), i32::MAX, a.z.max(b.z));
    let inside = |p: &Pos| (low.x..=high.x).contains(&p.x) && (low.z..=high.z).contains(&p.z);
    let slower = |was: TransportId| {
        let (Some(new), Some(old)) = (content.transport(kind), content.transport(was)) else { return false };
        matches!(new.kind, TransportKind::Belt | TransportKind::Lift)
            && old.kind == new.kind
            && old.gap_ticks > new.gap_ticks
    };
    let goes = |e: &EntityId| match scene.get(*e).map(|t| &t.what) {
        Some(What::Line { kind, points, .. }) => {
            slower(*kind) && points.first().is_some_and(inside) && points.last().is_some_and(inside)
        }
        _ => false,
    };
    let entities: Vec<EntityId> =
        scene.near(&Box3 { low, high }).into_iter().filter(goes).take(LONGEST_CHAIN).collect();
    let commands = entities.iter().map(|e| PlayerCommand::Replace { entity: *e, kind }).collect();
    Proposal::new(Ghost::Mark { entities, area: Some([a, b]) }, commands)
}
