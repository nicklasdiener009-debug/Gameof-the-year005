//! What stands of a kind, and whether two kinds of machines are joined by belts, pipes or
//! shafts. Both are asked all the time in factories with thousands of machines, so neither
//! goes through all that stands.

use crate::{Building, Shape};
use ff_api::{BuildKind, EntityId, TeamId};
use ff_content::{Content, MachineId, MachineKind, StructureId, TransportKind};
use std::collections::BTreeSet;

/// What can be looked up by its kind.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Debug)]
pub enum Kind {
    Machine(MachineId),
    Structure(StructureId),
}

impl Kind {
    pub(crate) fn of(shape: &Shape) -> Option<Self> {
        match shape {
            Shape::Block { kind: BuildKind::Machine { id }, .. } => Some(Kind::Machine(*id)),
            Shape::Block { kind: BuildKind::Structure { id }, .. } => Some(Kind::Structure(*id)),
            Shape::Block { .. } | Shape::Line { .. } => None,
        }
    }
}

/// A search from one of the two ends. It starts at each machine of some kinds.
struct Search<S> {
    starts: S,
    open: Vec<EntityId>,
    seen: BTreeSet<EntityId>,
    /// Along the lines, or against them.
    ahead: bool,
}

impl Building {
    /// What a team has of this kind, in order.
    pub fn of_team(&self, team: TeamId, kind: Kind) -> impl ExactSizeIterator<Item = EntityId> + '_ {
        static NONE: BTreeSet<EntityId> = BTreeSet::new();
        self.kinds.get(&(kind, team)).unwrap_or(&NONE).iter().copied()
    }

    /// What all teams have of these kinds, in order.
    pub fn of_kinds(&self, kinds: impl Iterator<Item = Kind>) -> BTreeSet<EntityId> {
        let all = kinds.flat_map(|k| self.kinds.range((k, TeamId(0))..=(k, TeamId(u16::MAX))));
        all.flat_map(|(_, things)| things).copied().collect()
    }

    /// Whether goods or force get from a machine of this kind to one of the others. The way may
    /// lead through junctions and chests. Through another machine only the force of a shaft goes
    /// on. A shaft turns both of its ends.
    pub fn leads(&self, content: &Content, team: TeamId, from: MachineId, to: &[MachineId]) -> bool {
        [false, true].into_iter().any(|force| self.gets_there(content, team, force, from, to))
    }

    /// Searches from both ends in turns: when the shorter search is through, so is the question.
    /// Mostly that is a new machine, on which nothing hangs yet, beside a large factory.
    fn gets_there(&self, content: &Content, team: TeamId, force: bool, from: MachineId, to: &[MachineId]) -> bool {
        let goals = to.iter().flat_map(|kind| self.of_team(team, Kind::Machine(*kind)));
        let mut there = Search {
            starts: self.of_team(team, Kind::Machine(from)),
            open: vec![],
            seen: BTreeSet::new(),
            ahead: true,
        };
        let mut back = Search { starts: goals, open: vec![], seen: BTreeSet::new(), ahead: false };
        let is = |kinds: &[MachineId], e| self.machine(e).is_some_and(|m| kinds.contains(&m));
        loop {
            if let Some(found) = self.look(content, force, &mut there, |e| is(to, e)) {
                return found;
            }
            if let Some(found) = self.look(content, force, &mut back, |e| is(&[from], e)) {
                return found;
            }
        }
    }

    /// Goes on from one more thing. Tells when it has found one of the other end, or when
    /// nothing is left.
    fn look<S: Iterator<Item = EntityId>>(
        &self,
        content: &Content,
        force: bool,
        search: &mut Search<S>,
        found: impl Fn(EntityId) -> bool,
    ) -> Option<bool> {
        let Some(at) = search.open.pop().or_else(|| search.starts.next()) else { return Some(false) };
        for line in self.lines.get(&at).into_iter().flatten() {
            let Some(Shape::Line { kind, from, to, .. }) = self.get(*line).map(|b| &b.shape) else { continue };
            if force != content.transport(*kind).is_some_and(|t| t.kind == TransportKind::Shaft) {
                continue;
            }
            let (near, far) = if search.ahead { (from.entity, to.entity) } else { (to.entity, from.entity) };
            let next = match (near == at, force) {
                (true, _) => far,
                (false, true) => near,
                (false, false) => continue,
            };
            if found(next) {
                return Some(true);
            }
            let stops = |m| content.machine(m).is_none_or(|m| m.kind != MachineKind::Storage);
            if (force || !self.machine(next).is_some_and(stops)) && search.seen.insert(next) {
                search.open.push(next);
            }
        }
        None
    }

    fn machine(&self, entity: EntityId) -> Option<MachineId> {
        match Kind::of(&self.get(entity)?.shape) {
            Some(Kind::Machine(id)) => Some(id),
            _ => None,
        }
    }
}
