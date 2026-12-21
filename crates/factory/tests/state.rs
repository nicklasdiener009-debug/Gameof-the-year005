//! Saving, loading, mirroring, damaged bytes, independent sites.

mod common;

use common::{assert_conserved, bytes, content, port, Maker};
use ff_api::*;
use ff_base::{Reader, Rng, Wire};
use ff_content::*;
use ff_factory::Factory;

const SITES: u16 = 3;

fn load(c: &Content, into: &mut Factory, site: u16, bytes: &[u8]) {
    let mut r = Reader::new(bytes);
    into.read_site(c, SiteId(site), &mut r).unwrap();
    r.end().unwrap();
}

fn all_bytes(f: &Factory) -> Vec<Vec<u8>> {
    (0..SITES).map(|s| bytes(f, s)).collect()
}

/// Three sites with a maker each, run for a while.
fn world<'a>(c: &'a Content, seed: u64, size: usize) -> (Factory, Vec<Maker<'a>>) {
    let mut f = Factory::new(c, SITES);
    let mut makers: Vec<_> = (0..SITES).map(|s| Maker::new(c, seed * 10 + u64::from(s), s)).collect();
    makers.iter_mut().for_each(|m| m.build(&mut f, size, &mut |_, _| ()));
    (f, makers)
}

/// The same random changes to all of them.
fn change(c: &Content, m: &mut Maker, all: &mut [&mut Factory]) {
    let Some(change) = m.random(all[0]) else { return };
    let results: Vec<_> = all.iter_mut().map(|f| f.change(c, m.site, &change)).collect();
    assert!(results.iter().all(|r| *r == results[0]), "{change:?}: {results:?}");
    if results[0].is_ok() {
        m.done(&change);
    }
}

#[test]
fn loading_changes_nothing_that_follows() {
    let c = content();
    for seed in 0..8 {
        let (mut never, mut makers) = world(&c, seed, 30);
        let (mut often, mut mirror) = (never.clone(), never.clone());
        for tick in 1..=2500 {
            never.tick(&c);
            often.tick(&c);
            // The mirror knows only site 1.
            mirror.tick_site(&c, SiteId(1));
            for m in &mut makers {
                if m.rng.below(8) > 0 {
                    continue;
                }
                if m.site == SiteId(1) {
                    change(&c, m, &mut [&mut never, &mut often, &mut mirror]);
                } else {
                    change(&c, m, &mut [&mut never, &mut often]);
                }
            }
            if makers[0].rng.below(40) == 0 {
                // Into a new factory, as after a restart, and one site into a running one.
                let saved = all_bytes(&often);
                often = Factory::new(&c, SITES);
                saved.iter().enumerate().for_each(|(s, b)| load(&c, &mut often, s as u16, b));
                assert_eq!(all_bytes(&often), saved);
                load(&c, &mut mirror, 1, &saved[1]);
            }
            if tick % 25 == 0 {
                assert_eq!(all_bytes(&never), all_bytes(&often), "seed {seed}, tick {tick}");
                assert_eq!(bytes(&never, 1), bytes(&mirror, 1), "seed {seed}, tick {tick}");
                assert_eq!(never.flows(), often.flows());
            }
        }
        assert_conserved(&never, "never loaded");
        assert_conserved(&often, "often loaded");
    }
}

#[test]
fn the_order_of_building_does_not_show() {
    let c = content();
    for seed in 0..10 {
        let mut a = Factory::new(&c, 1);
        let mut log = vec![];
        Maker::new(&c, seed, 0).build(&mut a, 40, &mut |change, _| log.push(change.clone()));
        let step = |c: &SiteChange| match c {
            SiteChange::AddMachine { .. } | SiteChange::AddJunction { .. } => 0,
            SiteChange::SetRecipe { .. } => 1,
            _ => 2,
        };
        // Other places in memory: backwards, and with things that come and go again.
        let mut b = Factory::new(&c, 1);
        let chest = SiteChange::AddMachine {
            entity: EntityId(9_999_999),
            kind: c.find_machine("chest").unwrap(),
            deposit: None,
        };
        b.change(&c, SiteId(0), &chest).unwrap();
        log.reverse();
        log.sort_by_key(step);
        for change in &log {
            b.change(&c, SiteId(0), change).unwrap();
        }
        b.change(&c, SiteId(0), &SiteChange::Remove { entity: EntityId(9_999_999) }).unwrap();
        for tick in 0..1500 {
            assert_eq!(bytes(&a, 0), bytes(&b, 0), "seed {seed}, tick {tick}");
            a.tick(&c);
            b.tick(&c);
        }
    }
}

#[test]
fn sites_are_independent() {
    let c = content();
    let (mut whole, _) = world(&c, 77, 60);
    let mut backwards = whole.clone();
    let parts: Vec<Factory> = std::thread::scope(|s| {
        let threads: Vec<_> = (0..SITES)
            .map(|site| {
                let (mut f, c) = (whole.clone(), &c);
                s.spawn(move || {
                    (0..3000).for_each(|_| f.tick_site(c, SiteId(site)));
                    f
                })
            })
            .collect();
        threads.into_iter().map(|t| t.join().unwrap()).collect()
    });
    for _ in 0..3000 {
        whole.tick(&c);
        (0..SITES).rev().for_each(|s| backwards.tick_site(&c, SiteId(s)));
    }
    assert_eq!(all_bytes(&whole), all_bytes(&backwards));
    for (site, f) in parts.iter().enumerate() {
        assert_eq!(bytes(&whole, site as u16), bytes(f, site as u16));
    }
    assert!(whole.flows().values().map(|f| f.made).sum::<u64>() > 100);
}

fn random_change(rng: &mut Rng) -> SiteChange {
    // Small numbers hit existing things; the others are extreme.
    let mut n = |small: u64| match rng.below(6) {
        0 => [0, 1, 255, 65535, u64::from(u32::MAX), 100_001][rng.below(6) as usize],
        _ => rng.below(small),
    };
    let entity = EntityId(n(300) as u32);
    let mut p = || PortRef { entity: EntityId(n(300) as u32), port: n(5) as u8 };
    let (a, b) = (p(), p());
    let (kind, amount) = (TransportId(n(40) as u16), n(100) as u32);
    let item = ItemId(n(200) as u16);
    match n(9) {
        0 => SiteChange::AddMachine {
            entity,
            kind: MachineId(n(50) as u16),
            deposit: (n(2) == 0).then(|| Deposit { item, purity_pct: n(300) as u16 }),
        },
        1 => SiteChange::AddJunction { entity, kind },
        2 => SiteChange::AddBelt { entity, kind, from: a, to: b, travel: n(100) as u32, gap: n(20) as u32 },
        3 => SiteChange::AddShaft { entity, kind, a, b },
        4 => SiteChange::Remove { entity },
        5 => SiteChange::SetRecipe { entity, recipe: Some(RecipeId(n(300) as u16)) },
        6 => SiteChange::SetSwitch { entity, on: n(2) == 0 },
        7 => SiteChange::Take { entity, item, amount },
        _ => SiteChange::Put { entity, item, amount },
    }
}

#[test]
fn a_refused_change_leaves_no_trace() {
    let c = content();
    let mut reasons = std::collections::BTreeSet::new();
    let mut accepted = 0;
    for seed in 0..6 {
        let mut f = Factory::new(&c, 1);
        let mut m = Maker::new(&c, seed, 0);
        m.build(&mut f, 40, &mut |_, _| ());
        let mut before = bytes(&f, 0);
        for i in 0..6000 {
            let change = if i % 4 == 0 { m.random(&f) } else { None }.unwrap_or_else(|| random_change(&mut m.rng));
            let checked = f.check(&c, SiteId(0), &change);
            let inside = match change {
                SiteChange::Remove { entity } | SiteChange::SetRecipe { entity, .. } => Some(f.contents(&c, entity)),
                _ => None,
            };
            assert_eq!(bytes(&f, 0), before);
            match f.change(&c, SiteId(0), &change) {
                Ok(out) => {
                    accepted += 1;
                    assert_eq!(checked, Ok(()));
                    assert!(inside.is_none_or(|i| i == out), "{change:?}");
                    m.done(&change);
                }
                Err(e) => {
                    reasons.insert(format!("{e:?}"));
                    assert_eq!(checked, Err(e));
                    assert_eq!(bytes(&f, 0), before, "{change:?}");
                }
            }
            if i % 5 == 0 {
                f.tick(&c);
            }
            before = bytes(&f, 0);
        }
        assert_conserved(&f, "after nonsense");
    }
    println!("{accepted} accepted, refusals {reasons:?}");
    assert!(accepted > 1000 && reasons.len() >= 7, "{accepted} {reasons:?}");
}

#[test]
fn damaged_bytes_never_panic() {
    let c = content();
    let mut rng = Rng::new(5, "damage");
    let (mut accepted, mut refused) = (0, 0);
    for seed in 0..6 {
        let (mut f, mut makers) = world(&c, 200 + seed, 14);
        (0..400 * seed).for_each(|_| f.tick(&c));
        let good = bytes(&f, 0);
        for round in 0..1500 {
            let mut bad = good.clone();
            if round % 10 == 0 {
                bad = (0..rng.below(60)).map(|_| [0, 1, 2, 3, 20, 127, 128, 255][rng.below(8) as usize]).collect();
            }
            // Mostly one small change: with more, hardly anything is accepted.
            let small = rng.below(4) > 0;
            for _ in 0..if small { 1 } else { 1 + rng.below(3) } {
                let at = rng.below(bad.len().max(1) as u64) as usize;
                let byte = rng.next_u64() as u8;
                match rng.below(8) {
                    _ if small && at < bad.len() => bad[at] ^= 1 << rng.below(3),
                    0 => bad.truncate(at),
                    1 => bad.insert(at.min(bad.len()), byte),
                    2 if at < bad.len() => drop(bad.remove(at)),
                    3 if at < bad.len() => bad[at] = 0,
                    4 if at < bad.len() => bad[at] ^= 1 << (byte % 7),
                    // A number near the largest there is.
                    5 => drop(bad.splice(at..at, [255, 255, 255, 255, 15])),
                    6 if at < bad.len() => bad[at] = 100,
                    _ if at < bad.len() => bad[at] = byte,
                    _ => {}
                }
            }
            let before = bytes(&f, 0);
            let mut g = f.clone();
            if g.read_site(&c, SiteId(0), &mut Reader::new(&bad)).is_err() {
                refused += 1;
                assert_eq!(bytes(&g, 0), before, "a refused site must stay as it was");
                continue;
            }
            accepted += 1;
            // What was accepted has one clean form, which loads again.
            let clean = bytes(&g, 0);
            let mut again = f.clone();
            load(&c, &mut again, 0, &clean);
            assert_eq!(bytes(&again, 0), clean);
            for tick in 0..200 {
                g.tick(&c);
                again.tick(&c);
                if tick % 20 == 0 {
                    if let Some(change) = makers[0].random(&g) {
                        assert_eq!(g.change(&c, SiteId(0), &change), again.change(&c, SiteId(0), &change));
                    }
                }
            }
            assert_eq!(bytes(&g, 0), bytes(&again, 0));
            g.inside();
            g.flows();
            for e in 0..200 {
                g.view(&c, EntityId(e));
                g.contents(&c, EntityId(e));
                g.belt_items(EntityId(e));
            }
        }
    }
    println!("{accepted} accepted, {refused} refused");
    assert!(accepted > 500 && refused > 500, "{accepted} {refused}");
}

#[test]
fn an_entity_cannot_be_on_two_sites() {
    let c = content();
    let mut f = Factory::new(&c, 2);
    let chest = SiteChange::AddMachine { entity: EntityId(1), kind: c.find_machine("chest").unwrap(), deposit: None };
    f.change(&c, SiteId(0), &chest).unwrap();
    assert_eq!(f.change(&c, SiteId(1), &chest), Err(Refusal::Invalid {}));
    let saved = bytes(&f, 0);
    assert!(f.read_site(&c, SiteId(1), &mut Reader::new(&saved)).is_err());
    assert!(f.read_site(&c, SiteId(2), &mut Reader::new(&saved)).is_err());
    assert_eq!(f.change(&c, SiteId(2), &chest), Err(Refusal::NoSuchThing {}));
    assert_eq!(f.change(&c, SiteId(1), &SiteChange::Remove { entity: EntityId(1) }), Err(Refusal::NoSuchThing {}));
}

/// These bytes are in saves: another result means a new version of the section.
#[test]
fn golden_site() {
    let c = content();
    let mut f = Factory::new(&c, 1);
    let machine = |entity, name: &str| SiteChange::AddMachine {
        entity: EntityId(entity),
        kind: c.find_machine(name).unwrap(),
        deposit: None,
    };
    let (oak, chest) = (c.find_item("oak_log").unwrap(), c.find_machine("chest").unwrap());
    let belt = c.find_transport("belt_1").unwrap();
    for change in [
        machine(1, "chest"),
        machine(2, "chest"),
        SiteChange::AddBelt { entity: EntityId(3), kind: belt, from: port(1, 1), to: port(2, 0), travel: 30, gap: 20 },
        SiteChange::Put { entity: EntityId(1), item: oak, amount: 5 },
    ] {
        f.change(&c, SiteId(0), &change).unwrap();
    }
    (0..25).for_each(|_| f.tick(&c));
    let id = |n: u16| n.to_bytes();
    let expected = [
        vec![25, 2],
        // Each chest: entity, "machine", kind, items.
        [vec![1, 0], id(chest.0), vec![1], id(oak.0), vec![3]].concat(),
        [vec![2, 0], id(chest.0), vec![0]].concat(),
        // One belt with two items: 6 ticks before the end, and as close behind as can be.
        [vec![1, 3], id(belt.0), vec![1, 1, 2, 0, 30, 20, 2], id(oak.0), vec![6], id(oak.0), vec![0]].concat(),
        // No shafts, no networks, one item with what became of it: 5 put in.
        [vec![0, 0, 1], id(oak.0), vec![0, 0, 0, 0, 5, 0]].concat(),
    ]
    .concat();
    assert_eq!(bytes(&f, 0), expected);
}

/// A save from before an update of the content, in which every number was another one.
#[test]
fn a_save_from_other_content_goes_on() {
    let folder = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data");
    let mut files = std::collections::BTreeMap::new();
    files.insert("format.json".to_string(), std::fs::read(folder.join("format.json")).unwrap());
    for kind in std::fs::read_dir(&folder).unwrap().map(|e| e.unwrap()).filter(|e| e.path().is_dir()) {
        for file in std::fs::read_dir(kind.path()).unwrap().map(|e| e.unwrap()) {
            let name = format!("{}/{}", kind.file_name().to_string_lossy(), file.file_name().to_string_lossy());
            files.insert(name, std::fs::read(file.path()).unwrap());
        }
    }
    let first = br#"[{"id": "aaa", "name": "A", "form": "solid", "stack": 9, "stage": "settlement", "category": "x"}]"#;
    files.insert("items/new.json".into(), first.to_vec());
    let (old, new) = (content(), Content::from_files(&files).unwrap());
    let (to_new, to_old) = (new.renumber(&old.names()), old.renumber(&new.names()));
    assert_ne!(old.find_item("plank"), new.find_item("plank"));

    let (mut f, _) = world(&old, 3, 50);
    (0..700).for_each(|_| f.tick(&old));
    let mut g = Factory::new(&new, 1);
    g.read_site(&new, SiteId(0), &mut Reader::renumbered(&bytes(&f, 0), &to_new)).unwrap();
    assert_ne!(bytes(&f, 0), bytes(&g, 0));
    for _ in 0..2000 {
        f.tick(&old);
        g.tick(&new);
    }
    let mut back = Factory::new(&old, 1);
    back.read_site(&old, SiteId(0), &mut Reader::renumbered(&bytes(&g, 0), &to_old)).unwrap();
    assert_eq!(bytes(&back, 0), bytes(&f, 0));
}
