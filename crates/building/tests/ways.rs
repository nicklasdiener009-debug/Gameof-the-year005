//! Whether two kinds of machines are joined, against a search through all that stands.

use ff_api::{BuildKind, EntityId, Ground, PortRef, SiteId, TeamId};
use ff_base::{Pos, Rng};
use ff_building::{Building, Kind, Shape};
use ff_content::{Content, MachineId, MachineKind, TransportKind};
use std::collections::BTreeSet;
use std::path::Path;

struct Flat;
impl Ground for Flat {
    fn height(&self, _: i32, _: i32) -> i32 {
        0
    }
    fn inside(&self, _: i32, _: i32) -> bool {
        true
    }
}

fn machine(b: &Building, e: EntityId) -> Option<MachineId> {
    match b.get(e)?.shape {
        Shape::Block { kind: BuildKind::Machine { id }, .. } => Some(id),
        _ => None,
    }
}

/// Forward only, and through every line for each thing.
fn slow(c: &Content, b: &Building, team: TeamId, from: MachineId, to: &[MachineId]) -> bool {
    let own = || b.all().filter(|(_, built)| built.team == team);
    let mut open: Vec<(EntityId, bool, bool)> =
        own().filter(|(e, _)| machine(b, *e) == Some(from)).map(|(e, _)| (e, true, true)).collect();
    let mut seen: BTreeSet<_> = open.iter().copied().collect();
    while let Some((at, goods, force)) = open.pop() {
        for (_, built) in own() {
            let Shape::Line { kind, from, to: end, .. } = &built.shape else { continue };
            let shaft = c.transport(*kind).unwrap().kind == TransportKind::Shaft;
            let next = match (from.entity == at, end.entity == at) {
                (true, _) => end.entity,
                (_, true) if shaft => from.entity,
                _ => continue,
            };
            if !(if shaft { force } else { goods }) {
                continue;
            }
            let there = machine(b, next);
            if there.is_some_and(|m| to.contains(&m)) {
                return true;
            }
            let chest = there.is_none_or(|m| c.machine(m).unwrap().kind == MachineKind::Storage);
            let on = (next, !shaft && chest, shaft);
            if (on.1 || on.2) && seen.insert(on) {
                open.push(on);
            }
        }
    }
    false
}

#[test]
fn joined_or_not_is_the_same_as_searching_through_everything() {
    let c = Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data")).unwrap();
    let kinds = ["foresters_lodge", "shaping_bench", "joiner_bench", "chest", "horse_mill"];
    let kinds = kinds.map(|id| c.find_machine(id).unwrap());
    let splitter = (0..).map(ff_content::TransportId).find(|t| c.transport(*t).unwrap().kind.is_junction()).unwrap();
    let lines = ["belt_1", "shaft_1"].map(|id| c.find_transport(id).unwrap());
    let mut rng = Rng::new(7, "ways");
    let mut answers = [0; 2];
    for _ in 0..60 {
        let (mut b, mut next) = (Building::new(), 0);
        let mut blocks: Vec<(EntityId, TeamId)> = vec![];
        for n in 0..14 {
            let kind = match rng.below(7) as usize {
                i if i < kinds.len() => BuildKind::Machine { id: kinds[i] },
                _ => BuildKind::Junction { id: splitter },
            };
            let team = TeamId(u16::from(n % 5 == 4));
            let pos = Pos::new(n % 4 * 14_000, 0, n / 4 * 14_000);
            let plan = b.plan_block(&c, &Flat, &[], team, SiteId(team.0), &kind, pos, rng.below(4) as u8).unwrap();
            next += 1;
            b.commit(EntityId(next), plan);
            blocks.push((EntityId(next), team));
        }
        for tries in 0..1500 {
            let mut end = || {
                let (entity, team) = blocks[rng.below(blocks.len() as u64) as usize];
                (PortRef { entity, port: rng.below(6) as u8 }, team)
            };
            let ((from, team), (to, other)) = (end(), end());
            if team == other && from.entity != to.entity {
                if let Ok(plan) = b.plan_line(&c, &Flat, team, lines[tries % 2], from, to, &[]) {
                    next += 1;
                    b.commit(EntityId(next), plan);
                }
            }
        }
        for _ in 0..4 {
            for team in [TeamId(0), TeamId(1)] {
                for kind in kinds {
                    let all: Vec<_> =
                        b.all().filter(|(e, x)| x.team == team && machine(&b, *e) == Some(kind)).collect();
                    assert!(b.of_team(team, Kind::Machine(kind)).eq(all.iter().map(|(e, _)| *e)));
                    for to in [&kinds[..1], &kinds[1..2], &kinds[3..], &[kind]] {
                        let right = slow(&c, &b, team, kind, to);
                        assert_eq!(b.leads(&c, team, kind, to), right, "{kind:?} to {to:?}");
                        answers[usize::from(right)] += 1;
                    }
                }
            }
            let in_order: Vec<_> = b.all().filter(|(e, _)| machine(&b, *e).is_some()).map(|(e, _)| e).collect();
            assert!(b.of_kinds(kinds.into_iter().map(Kind::Machine)).into_iter().eq(in_order));
            // Something goes, with all that hangs on it.
            let (gone, _) = blocks.swap_remove(rng.below(blocks.len() as u64) as usize);
            for e in b.removal(gone).into_iter().rev() {
                b.remove(&c, e).unwrap();
            }
        }
    }
    assert!(answers.iter().all(|n| *n > 500), "both answers are asked for: {answers:?}");
}
