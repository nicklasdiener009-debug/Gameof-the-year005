//! Tells the lessons what a team does, and looks once a second which tasks are done by that.

use crate::World;
use ff_api::{BuildKind, EntityId, PlayerId, SiteId, TeamId};
use ff_base::TICKS_PER_SECOND;
use ff_building::Shape;
use ff_content::{Condition, ItemId, MachineId, MachineKind, RecipeId, TransportKind};
use ff_progress::{LessonLook, Work};
use std::collections::{BTreeMap, BTreeSet};

/// What a team has, as far as its open tasks ask for it: a large factory is a lot to go through.
struct Has {
    machines: Vec<(SiteId, EntityId, MachineId)>,
    /// In all bags and chests.
    items: BTreeMap<ItemId, u32>,
    /// From each thing to the next ones along belts, pipes and shafts, and if it is a shaft.
    ways: BTreeMap<EntityId, Vec<(EntityId, bool)>>,
}

impl World {
    pub(crate) fn learn_by_hand(&mut self, player: PlayerId, recipe: RecipeId) {
        if let Some(team) = self.players.get(player).map(|p| p.team) {
            // A player's team always has progress.
            let _ = self.progress.note(&self.content, team, Work::Hand { recipe, runs: 1 });
        }
    }

    /// After each tick of the factories.
    pub(crate) fn learn(&mut self) {
        for (site, (team, _)) in &self.sites.held {
            if self.progress.learns(&self.content, *team) {
                for (machine, recipe, runs) in self.factory.finished(*site) {
                    let _ = self.progress.note(&self.content, *team, Work::Machine { machine, recipe, runs });
                }
            }
        }
        // Teams take turns, so that no tick has all the work.
        let now = self.tick();
        let due = |t: &TeamId| (now + u64::from(t.0)).is_multiple_of(TICKS_PER_SECOND);
        let teams: Vec<TeamId> = self.progress.teams().filter(due).collect();
        for team in teams {
            if self.progress.learns(&self.content, team) {
                let asked: Vec<Condition> = self
                    .progress
                    .lessons(&self.content, team)
                    .flat_map(|lesson| self.open_conditions(&lesson).cloned().collect::<Vec<_>>())
                    .collect();
                let has = self.has(team, &asked);
                let mut progress = std::mem::take(&mut self.progress);
                // Each question once: some go through the whole factory, and they are asked twice.
                let known: Vec<bool> = asked.iter().map(|c| self.holds(&has, c)).collect();
                let holds = |c: &Condition| {
                    let at = asked.iter().position(|a| a == c);
                    at.map_or_else(|| self.holds(&has, c), |i| known[i])
                };
                // Ticked tasks are part of what the team is told about its progress.
                let _ = progress.look(&self.content, team, holds);
                let open: Vec<_> = progress.lessons(&self.content, team).collect();
                let truths: Vec<(_, Vec<bool>)> = open
                    .iter()
                    .map(|lesson| (lesson.unlock, self.open_conditions(lesson).map(holds).collect()))
                    .collect();
                self.progress = progress;
                for (unlock, truths) in truths {
                    self.seen_true.insert((team, unlock), truths);
                }
            }
        }
    }

    fn open_conditions(&self, lesson: &LessonLook) -> impl Iterator<Item = &Condition> {
        let tasks = self.content.unlock(lesson.unlock).map_or(&[][..], |u| &u.tasks);
        let done = lesson.done;
        tasks.iter().enumerate().filter(move |(i, _)| done & (1 << i) == 0).flat_map(|(_, t)| t)
    }

    /// The lessons a team has begun, for showing them. `have` is 1 for everything else that was
    /// true when it was last looked at.
    pub fn lessons(&self, team: TeamId) -> impl Iterator<Item = LessonLook> + '_ {
        self.progress.lessons(&self.content, team).map(move |mut lesson| {
            // A task that was done since then has taken its conditions away.
            let truths = self.seen_true.get(&(team, lesson.unlock)).filter(|t| t.len() == lesson.have.len());
            for (have, truth) in lesson.have.iter_mut().zip(truths.into_iter().flatten()) {
                *have = (*have).max(u32::from(*truth));
            }
            lesson
        })
    }

    fn has(&self, team: TeamId, asked: &[Condition]) -> Has {
        let mut has = Has { machines: vec![], items: BTreeMap::new(), ways: BTreeMap::new() };
        let items = asked.iter().any(|c| matches!(c, Condition::Hold { .. }));
        let ways = asked.iter().any(|c| matches!(c, Condition::Join { .. }));
        let kinds: BTreeSet<MachineId> = asked
            .iter()
            .filter_map(|c| match c {
                Condition::Build { machine, .. } | Condition::Feed { machine, .. } => Some(*machine),
                Condition::Join { from, .. } => Some(*from),
                _ => None,
            })
            .collect();
        if !items && kinds.is_empty() {
            return has;
        }
        let mut add = |item: ItemId, amount: u32| {
            let sum: &mut u32 = has.items.entry(item).or_default();
            *sum = sum.saturating_add(amount);
        };
        for (_, player) in self.players.all().filter(|(_, p)| p.team == team) {
            player.bag.slots().iter().flatten().for_each(|s| add(s.item, s.amount));
        }
        let held = self.sites.held.values().filter(|h| h.0 == team).flat_map(|h| &h.1);
        for (entity, built) in held.filter_map(|e| Some((*e, self.building.get(*e)?))) {
            match &built.shape {
                Shape::Block { kind: BuildKind::Machine { id }, .. } => {
                    if kinds.contains(id) {
                        has.machines.push((built.site, entity, *id));
                    }
                    if items && self.is_chest(*id) {
                        self.factory.each_inside(&self.content, built.site, entity, &mut add);
                    }
                }
                Shape::Line { kind, from, to, .. } if ways => {
                    let shaft = self.content.transport(*kind).is_some_and(|t| t.kind == TransportKind::Shaft);
                    has.ways.entry(from.entity).or_default().push((to.entity, shaft));
                    // A shaft turns both of its ends.
                    if shaft {
                        has.ways.entry(to.entity).or_default().push((from.entity, shaft));
                    }
                }
                Shape::Block { .. } | Shape::Line { .. } => {}
            }
        }
        has
    }

    fn is_chest(&self, machine: MachineId) -> bool {
        self.content.machine(machine).is_some_and(|m| m.kind == MachineKind::Storage)
    }

    /// Is it true now? Of what is counted since the lesson began the progress knows itself.
    fn holds(&self, has: &Has, condition: &Condition) -> bool {
        let of = |kind: MachineId| has.machines.iter().filter(move |(.., id)| *id == kind).map(|(s, e, _)| (*s, *e));
        match condition {
            Condition::Hold { item, amount } => has.items.get(item).is_some_and(|n| n >= amount),
            Condition::Build { machine, amount } => of(*machine).count() as u64 >= u64::from(*amount),
            Condition::Feed { machine, item } => of(*machine).any(|(site, entity)| {
                let mut found = false;
                self.factory.each_inside(&self.content, site, entity, |i, _| found |= i == *item);
                found
            }),
            Condition::Join { from, to } => self.leads(has, of(*from).map(|(_, e)| (e, true, true)).collect(), to),
            Condition::Make { .. } | Condition::ByHand { .. } | Condition::Run { .. } => false,
        }
    }

    /// Whether one of `open` is joined to a machine of one of these kinds. The way may lead
    /// through junctions and chests. Through another machine only the force of a shaft goes on.
    /// Each entry of `open` says whether goods and force get as far as that.
    fn leads(&self, has: &Has, mut open: Vec<(EntityId, bool, bool)>, to: &[MachineId]) -> bool {
        let mut seen: BTreeSet<(EntityId, bool, bool)> = open.iter().copied().collect();
        while let Some((from, goods, force)) = open.pop() {
            for (next, shaft) in has.ways.get(&from).into_iter().flatten() {
                if !(if *shaft { force } else { goods }) {
                    continue;
                }
                let machine = match self.building.get(*next).map(|b| &b.shape) {
                    Some(Shape::Block { kind: BuildKind::Machine { id }, .. }) => Some(*id),
                    _ => None,
                };
                if machine.is_some_and(|m| to.contains(&m)) {
                    return true;
                }
                let on = (*next, !shaft && machine.is_none_or(|m| self.is_chest(m)), *shaft);
                if (on.1 || on.2) && seen.insert(on) {
                    open.push(on);
                }
            }
        }
        false
    }
}
