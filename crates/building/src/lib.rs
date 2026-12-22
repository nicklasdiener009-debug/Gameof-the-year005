//! Placement, collision of buildings, walls and their upkeep.
//!
//! Building happens in two halves: `plan_*` checks everything and says what it costs,
//! `commit` carries out a plan and can't fail. Between the two the world takes the
//! payment, so a wall is either paid and standing or neither.

mod grid;
mod line;
mod record;

use ff_api::{Box3, BuildKind, EntityId, Ground, PortRef, Refusal, SiteId, Solids, TeamId};
use ff_base::{Bad, Pos, Reader, Wire};
use ff_content::{Amounts, Content, Flow, Port, PortKind, Transport, TransportId, TransportKind};
use grid::Grid;
use record::Record;
use std::collections::{BTreeMap, BTreeSet};

/// A floor may hang this far above the land (starting value).
const MOST_ABOVE_MM: i64 = 3000;
/// The land may rise this far above a floor (starting value).
const MOST_UNDER_MM: i64 = 500;
/// Highest floor above the land.
const HIGHEST_MM: i64 = 200_000;
/// Nothing stands farther from the middle of the world, so that sums always fit.
const FARTHEST_MM: i32 = 200_000_000;
/// Most points between the two ports of a line.
const MOST_VIA: usize = 32;
/// For lines whose content names no longest length (shafts today; starting value).
const LONGEST_LINE_MM: u64 = 200_000;

/// Something built, as others may see it.
#[derive(Clone, PartialEq, Eq, Debug)]
pub enum Shape {
    Block {
        kind: BuildKind,
        pos: Pos,
        turn: u8,
    },
    /// Belt, lift or shaft: all its points, from the first port to the second.
    Line {
        kind: TransportId,
        from: PortRef,
        to: PortRef,
        points: Vec<Pos>,
    },
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Built {
    pub team: TeamId,
    pub site: SiteId,
    pub shape: Shape,
}

/// A checked wish. Valid only until the next change to the buildings.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Plan {
    pub cost: Amounts,
    pub built: Built,
    /// Length of a line in millimetres, 0 for blocks.
    pub length_mm: u32,
    /// The space a block takes. `commit` knows no content, so the plan brings it.
    solid: Option<Box3>,
}

#[derive(Clone)]
struct Standing {
    built: Built,
    solid: Option<Box3>,
}

#[derive(Clone)]
pub struct Building {
    all: BTreeMap<EntityId, Standing>,
    /// Computed from `all`: where the blocks are, and which lines hang on each.
    grid: Grid,
    lines: BTreeMap<EntityId, BTreeSet<EntityId>>,
}

/// Size, cost and ports of a block. Refused for what isn't one.
fn block<'a>(content: &'a Content, kind: &BuildKind) -> Result<(Pos, &'a Amounts, &'a [Port]), Refusal> {
    let unknown = Refusal::NoSuchThing {};
    match kind {
        BuildKind::Machine { id } => {
            content.machine(*id).map(|m| (m.size, &m.build_cost, m.ports.as_slice())).ok_or(unknown)
        }
        BuildKind::Structure { id } => {
            content.structure(*id).map(|s| (s.size, &s.build_cost, [].as_slice())).ok_or(unknown)
        }
        BuildKind::Vehicle { .. } => Err(Refusal::NotPossibleHere {}),
        BuildKind::Junction { id } => {
            use TransportKind::{Gearbox, Merger, Sorter, Splitter};
            let t = content.transport(*id).ok_or(unknown)?;
            match t.kind {
                Splitter | Merger | Sorter | Gearbox => Ok((t.size, &t.build_cost, t.ports.as_slice())),
                _ => Err(Refusal::NotPossibleHere {}),
            }
        }
    }
}

fn far(pos: Pos) -> bool {
    [pos.x, pos.y, pos.z].iter().any(|v| v.unsigned_abs() > FARTHEST_MM as u32)
}

/// Whether a line of this kind may join the two ports.
fn fits(kind: &Transport, from: &Port, to: &Port) -> Result<(), Refusal> {
    let good = match kind.kind {
        TransportKind::Belt | TransportKind::Lift => {
            let belts = from.kind == PortKind::Belt && to.kind == PortKind::Belt;
            belts && from.flow == Flow::Out && to.flow == Flow::In
        }
        // A shaft turns both ends, so its direction doesn't matter.
        TransportKind::Shaft => from.kind == PortKind::Shaft && to.kind == PortKind::Shaft,
        _ => return Err(Refusal::NotPossibleHere {}),
    };
    good.then_some(()).ok_or(Refusal::WrongPort {})
}

fn line_cost(kind: &Transport, length_mm: u64) -> Amounts {
    let times = match kind.cost_per_mm {
        0 => 1,
        per => length_mm.div_ceil(u64::from(per)),
    };
    let times = u32::try_from(times).unwrap_or(u32::MAX);
    kind.build_cost.iter().map(|(item, n)| (*item, n.saturating_mul(times))).collect()
}

impl Building {
    pub fn new() -> Self {
        Self { all: BTreeMap::new(), grid: Grid::default(), lines: BTreeMap::new() }
    }

    /// `bodies` are the players, who must not be built in.
    pub fn plan_block(
        &self,
        content: &Content,
        ground: &dyn Ground,
        bodies: &[Box3],
        team: TeamId,
        site: SiteId,
        kind: &BuildKind,
        pos: Pos,
        turn: u8,
    ) -> Result<Plan, Refusal> {
        let (size, cost, _) = block(content, kind)?;
        if turn > 3 {
            return Err(Refusal::Invalid {});
        }
        if far(pos) || size.x <= 0 || size.y <= 0 || size.z <= 0 {
            return Err(Refusal::NotPossibleHere {});
        }
        let solid = Box3::standing(pos, size, turn);
        let (low, high) = (solid.low, solid.high);
        let places = [(pos.x, pos.z), (low.x, low.z), (low.x, high.z), (high.x, low.z), (high.x, high.z)];
        if places.iter().any(|&(x, z)| !ground.inside(x, z)) {
            return Err(Refusal::NotPossibleHere {});
        }
        let above = places.map(|(x, z)| i64::from(pos.y) - i64::from(ground.height(x, z)));
        if above[0] > HIGHEST_MM {
            return Err(Refusal::NotPossibleHere {});
        }
        if above.iter().any(|a| *a < -MOST_UNDER_MM) {
            return Err(Refusal::TooSteep {});
        }
        if above.iter().any(|a| *a > MOST_ABOVE_MM) && !self.on_a_block(&solid) {
            let hangs = above.iter().all(|a| *a > MOST_ABOVE_MM);
            return Err(if hangs { Refusal::NotPossibleHere {} } else { Refusal::TooSteep {} });
        }
        if bodies.iter().any(|b| b.overlaps(&solid)) || !self.grid.overlapping(&solid).is_empty() {
            return Err(Refusal::Blocked {});
        }
        let built = Built { team, site, shape: Shape::Block { kind: kind.clone(), pos, turn } };
        Ok(Plan { cost: cost.clone(), built, length_mm: 0, solid: Some(solid) })
    }

    /// True when some block ends exactly where this one begins.
    fn on_a_block(&self, solid: &Box3) -> bool {
        let mut under = *solid;
        under.high.y = solid.low.y;
        under.low.y = solid.low.y - 1;
        self.grid.overlapping(&under).iter().any(|(_, b)| b.high.y == solid.low.y)
    }

    /// Ports must fit the kind of line and each other; both ends in one site. Whether a
    /// port is still free is the factory's business.
    pub fn plan_line(
        &self,
        content: &Content,
        ground: &dyn Ground,
        team: TeamId,
        kind: TransportId,
        from: PortRef,
        to: PortRef,
        via: &[Pos],
    ) -> Result<Plan, Refusal> {
        if from == to || via.len() > MOST_VIA {
            return Err(Refusal::Invalid {});
        }
        let transport = content.transport(kind).ok_or(Refusal::NoSuchThing {})?;
        let ends = (self.get(from.entity), self.get(to.entity));
        let (Some(a), Some(b)) = ends else { return Err(Refusal::NoSuchThing {}) };
        if a.team != team || b.team != team {
            return Err(Refusal::NotYours {});
        }
        if a.site != b.site {
            return Err(Refusal::AcrossSites {});
        }
        let ports = (self.port(content, from), self.port(content, to));
        let (Some(first), Some(last)) = ports else { return Err(Refusal::WrongPort {}) };
        fits(transport, &first, &last)?;
        if via.iter().any(|p| far(*p) || !ground.inside(p.x, p.z)) {
            return Err(Refusal::NotPossibleHere {});
        }

        let mut points = Vec::with_capacity(via.len() + 2);
        points.push(first.pos);
        points.extend_from_slice(via);
        points.push(last.pos);
        if points.windows(2).any(|p| p[0] == p[1]) {
            return Err(Refusal::Invalid {});
        }
        let length = line::length(&points);
        let longest = match transport.max_length_mm {
            0 => LONGEST_LINE_MM,
            mm => u64::from(mm).min(LONGEST_LINE_MM),
        };
        if length > longest {
            return Err(Refusal::TooLong {});
        }
        let run = |p: &[Pos]| line::run_and_rise(p[0], p[1]).0;
        let steep = match transport.kind {
            // Goods must come out higher or lower by at least what they went sideways.
            TransportKind::Lift => {
                u64::from(first.pos.y.abs_diff(last.pos.y)) < points.windows(2).map(run).sum::<u64>()
            }
            _ if transport.max_slope_pct == 0 => false,
            _ => points.windows(2).any(|p| {
                let (run, rise) = line::run_and_rise(p[0], p[1]);
                rise * 100 > run * u64::from(transport.max_slope_pct)
            }),
        };
        if steep {
            return Err(Refusal::TooSteep {});
        }
        for (place, space) in points.windows(2).flat_map(|p| line::pieces(p[0], p[1])) {
            if !ground.inside(place.x, place.z) {
                return Err(Refusal::NotPossibleHere {});
            }
            let under = i64::from(ground.height(place.x, place.z)) - i64::from(place.y);
            let own = |e: EntityId| e == from.entity || e == to.entity;
            if under > MOST_UNDER_MM || self.grid.overlapping(&space).iter().any(|(e, _)| !own(*e)) {
                return Err(Refusal::Blocked {});
            }
        }
        Ok(Plan {
            cost: line_cost(transport, length),
            built: Built { team, site: a.site, shape: Shape::Line { kind, from, to, points } },
            length_mm: length as u32,
            solid: None,
        })
    }

    pub fn commit(&mut self, entity: EntityId, plan: Plan) {
        self.insert(entity, Standing { built: plan.built, solid: plan.solid });
    }

    /// Puts up something that a server has checked and built, for clients that show it.
    /// False for what today's content doesn't know.
    pub fn show(&mut self, content: &Content, entity: EntityId, built: Built) -> bool {
        let solid = match &built.shape {
            Shape::Block { kind, pos, turn } => match block(content, kind) {
                Ok((size, ..)) if !far(*pos) => Some(Box3::standing(*pos, size, *turn)),
                _ => return false,
            },
            Shape::Line { kind, points, .. } => {
                if content.transport(*kind).is_none() || points.len() < 2 {
                    return false;
                }
                None
            }
        };
        self.insert(entity, Standing { built, solid });
        true
    }

    fn insert(&mut self, entity: EntityId, new: Standing) {
        // The world never gives an id twice. If it did, the old thing goes entirely.
        self.take_out(entity);
        if let Some(solid) = new.solid {
            self.grid.add(entity, solid);
        }
        if let Shape::Line { from, to, .. } = &new.built.shape {
            for end in [from, to] {
                self.lines.entry(end.entity).or_default().insert(entity);
            }
        }
        self.all.insert(entity, new);
    }

    fn take_out(&mut self, entity: EntityId) -> Option<Standing> {
        let old = self.all.remove(&entity)?;
        if let Some(solid) = old.solid {
            self.grid.remove(entity, solid);
        }
        if let Shape::Line { from, to, .. } = &old.built.shape {
            for end in [from.entity, to.entity] {
                if let Some(hanging) = self.lines.get_mut(&end) {
                    hanging.remove(&entity);
                    if hanging.is_empty() {
                        self.lines.remove(&end);
                    }
                }
            }
        }
        Some(old)
    }

    /// What goes when `entity` goes: itself first, then the lines that hang on it.
    /// Empty when there is no such thing.
    pub fn removal(&self, entity: EntityId) -> Vec<EntityId> {
        if !self.all.contains_key(&entity) {
            return vec![];
        }
        std::iter::once(entity).chain(self.lines.get(&entity).into_iter().flatten().copied()).collect()
    }

    /// Takes out one thing and says what it once cost.
    pub fn remove(&mut self, content: &Content, entity: EntityId) -> Option<Amounts> {
        let old = self.take_out(entity)?;
        Some(match &old.built.shape {
            Shape::Block { kind, .. } => block(content, kind).map(|(_, cost, _)| cost.clone()).unwrap_or_default(),
            Shape::Line { kind, points, .. } => {
                content.transport(*kind).map(|t| line_cost(t, line::length(points))).unwrap_or_default()
            }
        })
    }

    pub fn get(&self, entity: EntityId) -> Option<&Built> {
        self.all.get(&entity).map(|s| &s.built)
    }

    pub fn all(&self) -> impl Iterator<Item = (EntityId, &Built)> {
        self.all.iter().map(|(e, s)| (*e, &s.built))
    }

    /// The space something takes; `None` for lines, which nobody bumps into.
    pub fn solid(&self, entity: EntityId) -> Option<Box3> {
        self.all.get(&entity)?.solid
    }

    /// A port with its place in the world and the direction it looks.
    pub fn port(&self, content: &Content, port: PortRef) -> Option<Port> {
        let Shape::Block { kind, pos, turn } = &self.get(port.entity)?.shape else { return None };
        let mut found = *block(content, kind).ok()?.2.get(usize::from(port.port))?;
        found.pos = pos.plus(found.pos.quarter_turns(*turn));
        found.out = found.out.quarter_turns(*turn);
        Some(found)
    }

    /// From a place to the nearest part of something built, in millimetres.
    pub fn distance(&self, _content: &Content, entity: EntityId, from: Pos) -> Option<u64> {
        let standing = self.all.get(&entity)?;
        match &standing.built.shape {
            Shape::Block { .. } => standing.solid.map(|b| b.distance(from)),
            Shape::Line { points, .. } => line::distance(points, from),
        }
    }

    pub fn write(&self, out: &mut Vec<u8>) {
        (self.all.len() as u64).put(out);
        for (entity, Standing { built, .. }) in &self.all {
            entity.put(out);
            let (team, site) = (built.team, built.site);
            let record = match &built.shape {
                Shape::Block { kind, pos, turn } => {
                    Record::Block { team, site, kind: kind.clone(), pos: *pos, turn: *turn }
                }
                Shape::Line { kind, from, to, points } => {
                    let via = points[1..points.len() - 1].to_vec();
                    Record::Line { team, site, kind: *kind, from: *from, to: *to, via }
                }
            };
            record.put(out);
        }
    }

    /// Bytes may come from a damaged file: they are checked and never cause a panic.
    ///
    /// Sizes and ports come from today's content. When a newer version made a machine
    /// larger, an old save may therefore hold blocks that overlap or lines that are too
    /// long: they stay, because refusing them would lose the world.
    pub fn read(content: &Content, r: &mut Reader) -> Result<Self, Bad> {
        let records: BTreeMap<EntityId, Record> = Wire::get(r)?;
        let mut new = Self::new();
        // Blocks first: lines need their ports.
        for (entity, record) in &records {
            let Record::Block { team, site, kind, pos, turn } = record else { continue };
            let (size, ..) = block(content, kind).map_err(|_| Bad::Value)?;
            if far(*pos) || *turn > 3 {
                return Err(Bad::Value);
            }
            let shape = Shape::Block { kind: kind.clone(), pos: *pos, turn: *turn };
            let solid = Some(Box3::standing(*pos, size, *turn));
            new.insert(*entity, Standing { built: Built { team: *team, site: *site, shape }, solid });
        }
        for (entity, record) in records {
            let Record::Line { team, site, kind, from, to, via } = record else { continue };
            let transport = content.transport(kind).ok_or(Bad::Value)?;
            let (Some(first), Some(last)) = (new.port(content, from), new.port(content, to)) else {
                return Err(Bad::Value);
            };
            fits(transport, &first, &last).map_err(|_| Bad::Value)?;
            let home = |p: PortRef| new.get(p.entity).is_some_and(|b| b.team == team && b.site == site);
            if from == to || !home(from) || !home(to) || via.len() > MOST_VIA || via.iter().any(|p| far(*p)) {
                return Err(Bad::Value);
            }
            let points = [vec![first.pos], via, vec![last.pos]].concat();
            let shape = Shape::Line { kind, from, to, points };
            new.insert(entity, Standing { built: Built { team, site, shape }, solid: None });
        }
        Ok(new)
    }
}

impl Default for Building {
    fn default() -> Self {
        Self::new()
    }
}

impl Solids for Building {
    fn solids(&self, area: &Box3, each: &mut dyn FnMut(&Box3)) {
        self.grid.overlapping(area).iter().for_each(|(_, b)| each(b));
    }
}
