//! The factory against the slow reference, with random changes in between.

mod common;

use common::{assert_conserved, content, slow::Slow, Maker};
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
    states: BTreeSet<String>,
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
            seen.states.insert(format!("{:?}", v.state));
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
    for seed in 0..24 {
        let (mut f, mut s) = (Factory::new(&c, 1), Slow::new(&c));
        let mut m = Maker::new(&c, seed, 0);
        m.build(&mut f, 15 + seed as usize * 3, &mut |change, _| {
            s.change(change);
        });
        for tick in 1..=4000 {
            f.tick(&c);
            s.tick();
            // Quiet and busy times take turns, so that things also run their course.
            if tick % 1000 < 500 && m.rng.below(3) == 0 {
                let change = m.random(&f);
                m.apply(&mut f, change, &mut |change, out| {
                    seen.changes += 1;
                    assert_eq!(out, s.change(change), "seed {seed}, tick {tick}: {change:?}");
                });
            }
            if tick % 7 == 0 || tick < 200 {
                compare(&f, &s, &m, &format!("seed {seed}, tick {tick}"), &mut seen);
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
        "{} items made, percents {:?}, {} burnt, {} blocked, {} changes, {} belts with over 5 items",
        seen.made.len(),
        seen.pct,
        seen.burnt,
        seen.blocked,
        seen.changes,
        seen.full_belts
    );
    assert!(seen.made.len() > 15 && seen.pct.len() > 5 && seen.burnt > 50 && seen.changes > 1000);
    assert!(seen.blocked > 100 && seen.full_belts > 1000);
    assert_eq!(seen.states.len(), 7, "{:?}", seen.states);
}
