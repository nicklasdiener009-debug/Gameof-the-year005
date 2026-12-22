//! The factory against the slow reference, with random changes in between.

mod common;

use common::{assert_conserved, bytes, content, nonsense, slow::Slow, Maker};
use ff_api::*;
use ff_base::{Reader, Rng};
use ff_content::*;
use ff_factory::Factory;
use std::collections::BTreeSet;

#[derive(Default)]
struct Seen {
    made: BTreeSet<ff_content::ItemId>,
    pct: BTreeSet<u8>,
    burnt: u64,
    blocked: u64,
    changes: u64,
    full_belts: u64,
    refused: u64,
    parked: u64,
    old_runs: u64,
}

/// The same change to both, which have to agree on whether it is allowed.
fn change_both(f: &mut Factory, s: &mut Slow, m: &mut Maker, change: &SiteChange, seen: &mut Seen, when: &str) {
    let allowed = s.allows(change);
    match f.change(m.c, m.site, change) {
        Ok(out) => {
            assert!(allowed, "{when}: only the slow one refuses {change:?}");
            assert_eq!(out, s.change(change), "{when}: {change:?}");
            m.done(change);
            seen.changes += 1;
        }
        Err(e) => {
            assert!(!allowed, "{when}: only the fast one refuses {change:?}: {e:?}");
            seen.refused += 1;
        }
    }
}

/// Content after an update that changes the balance in many places.
fn rebalanced(c: &Content, rng: &mut Rng) -> Content {
    let mut new = c.clone();
    let solid: Vec<ItemId> =
        (0..c.items.len() as u16).map(ItemId).filter(|i| c.item(*i).unwrap().form == Form::Solid).collect();
    let crafters: Vec<MachineId> = (0..c.machines.len() as u16)
        .map(MachineId)
        .filter(|m| c.machine(*m).unwrap().kind == MachineKind::Crafter)
        .collect();
    for r in &mut new.recipes {
        let list = if rng.below(2) == 0 { &mut r.inputs } else { &mut r.outputs };
        let other = solid[rng.below(solid.len() as u64) as usize];
        match rng.below(12) {
            0..=3 => list.iter_mut().for_each(|a| a.1 = 1 + rng.below(6) as u32),
            4 if list.iter().all(|a| a.0 != other) => list[0].0 = other,
            5 if list.iter().all(|a| a.0 != other) => list.push((other, 2)),
            6 => r.machines = vec![crafters[rng.below(crafters.len() as u64) as usize]],
            7 => r.ticks = 1 + rng.below(u64::from(r.ticks) * 2) as u32,
            8 => r.power_w = Some(rng.below(30_000) as u32),
            _ => {}
        }
    }
    for m in new.machines.iter_mut().filter(|m| m.kind == MachineKind::Generator) {
        m.fuels.iter_mut().for_each(|f| f.ticks = 1 + rng.below(u64::from(f.ticks) * 2) as u32);
        if m.fuels.len() > 1 && rng.below(2) == 0 {
            m.fuels.remove(0);
        }
    }
    new
}

fn compare(f: &Factory, s: &Slow, m: &Maker, when: &str, seen: &mut Seen) {
    for e in s.entities() {
        let view = f.view(m.c, e);
        assert_eq!(view, s.view(e), "{e:?} {when}");
        assert_eq!(f.contents(m.c, e), s.contents(e), "{e:?} {when}");
        let items = f.belt_items(e);
        assert_eq!(items, s.belt_items(e), "{e:?} {when}");
        seen.full_belts += u64::from(items.len() > 5);
        if let Some(v) = view {
            seen.pct.insert(v.power_pct);
            seen.blocked += u64::from(v.progress == Some(1000));
        }
    }
    let flows: Vec<_> = f.flows().iter().collect();
    assert_eq!(flows, s.flows.iter().collect::<Vec<_>>(), "{when}");
}

#[test]
fn equals_the_slow_reference() {
    let c = content();
    let mut seen = Seen::default();
    let mut rng = Rng::new(3, "updates");
    let updates = [rebalanced(&c, &mut rng), rebalanced(&c, &mut rng)];
    for seed in 0..16 {
        let (mut f, mut s) = (Factory::new(&c, 1), Slow::new(&c));
        let mut m = Maker::new(&c, seed, 0);
        m.build(&mut f, 15 + seed as usize * 3, &mut |change, _| {
            s.change(change);
        });
        for tick in 1..=4000 {
            // The game is updated twice, and then back to where it began.
            if tick % 1100 == 0 {
                m.c = updates.get(tick / 1100 - 1).unwrap_or(&c);
                let saved = bytes(&f, 0);
                f = Factory::new(m.c, 1);
                f.read_site(m.c, SiteId(0), &mut Reader::new(&saved)).unwrap();
                s.new_content(m.c);
                assert_conserved(&f, &format!("seed {seed}, after the update at tick {tick}"));
                let left = s.leftovers();
                (seen.parked, seen.old_runs) = (seen.parked + left.0, seen.old_runs + left.1);
                m.feed(&mut f, &mut |change, _| {
                    s.change(change);
                });
            }
            f.tick(m.c);
            s.tick();
            if tick % 7 == 0 || tick < 200 {
                compare(&f, &s, &m, &format!("seed {seed}, tick {tick}"), &mut seen);
            }
            // Quiet and busy times take turns, so that things also run their course.
            if tick % 1000 < 500 && m.rng.below(3) == 0 {
                // Often several in one tick.
                for _ in 0..1 + m.rng.below(4) {
                    let planned = if m.rng.below(4) > 0 { m.random(&f) } else { None };
                    let change = planned.unwrap_or_else(|| nonsense(&mut m.rng));
                    change_both(&mut f, &mut s, &mut m, &change, &mut seen, &format!("seed {seed}, tick {tick}"));
                }
            }
        }
        assert_conserved(&f, &format!("seed {seed}"));
        for (item, w) in f.flows() {
            seen.burnt += w.burnt;
            if w.made > 0 {
                seen.made.insert(*item);
            }
        }
    }
    // The comparison is worth nothing if little happened.
    println!(
        "{} items made, percents {:?}, {} burnt, {} blocked, {} changes, {} belts with over 5 items, \
         {} refused, {} parked, {} runs with old amounts",
        seen.made.len(),
        seen.pct,
        seen.burnt,
        seen.blocked,
        seen.changes,
        seen.full_belts,
        seen.refused,
        seen.parked,
        seen.old_runs
    );
    assert!(seen.made.len() > 15 && seen.pct.len() > 5 && seen.burnt > 50 && seen.changes > 1000);
    assert!(seen.blocked > 100 && seen.full_belts > 1000);
    assert!(seen.refused > 1000 && seen.parked > 100 && seen.old_runs > 5);
}
