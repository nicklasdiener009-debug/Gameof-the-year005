//! The factory against the slow reference, with random changes in between.

mod common;

use common::{
    assert_busy, assert_conserved, bytes, content, fast, nonsense, rebalanced, slow::Slow, with_wide_tanks, Maker,
};
use ff_api::*;
use ff_base::{Reader, Rng};
use ff_content::*;
use ff_factory::{Factory, State};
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
    speeds: BTreeSet<u8>,
    refused: u64,
    parked: u64,
    old_runs: u64,
    /// Liquids that came through a pipe, and how often a tank held some.
    piped: BTreeSet<ff_content::ItemId>,
    tanks: u64,
    /// How often an engine ran that needs more than its fuel.
    needy: u64,
    /// How often a pump gave something, and how often one lifted it past the push of machines.
    pumping: u64,
    lifted: u64,
}

/// The same change to both, which have to agree on whether it is allowed.
fn change_both(f: &mut Factory, s: &mut Slow, c: &Content, change: &SiteChange, when: &str) -> Option<Vec<Stack>> {
    let allowed = s.allows(change);
    match f.change(c, SiteId(0), change) {
        Ok(out) => {
            assert!(allowed, "{when}: only the slow one refuses {change:?}");
            assert_eq!(out, s.change(change), "{when}: {change:?}");
            Some(out)
        }
        Err(e) => {
            assert!(!allowed, "{when}: only the fast one refuses {change:?}: {e:?}");
            None
        }
    }
}

fn compare(f: &Factory, s: &Slow, m: &Maker, when: &str, seen: &mut Seen) {
    for e in s.entities() {
        let view = f.view(m.c, e);
        assert_eq!(view, s.view(e), "{e:?} {when}");
        assert_eq!(f.contents(m.c, e), s.contents(e), "{e:?} {when}");
        let items = f.belt_items(e);
        assert_eq!(items, s.belt_items(e), "{e:?} {when}");
        seen.full_belts += u64::from(items.len() > 5);
        seen.piped.extend(f.pipe_view(e).filter(|p| p.litres > 0).and_then(|p| p.liquid));
        if let Some(v) = view {
            seen.pct.insert(v.power_pct);
            seen.speeds.insert(v.speed);
            seen.states.insert(format!("{:?}", v.state));
            let liquid = |i: &Stack| m.c.item(i.item).unwrap().form == Form::Liquid;
            seen.tanks += u64::from(v.state == State::Rests && v.inside.iter().any(liquid));
            if s.pump(e).is_some() && matches!(v.state, State::Runs | State::Slowed) {
                seen.pumping += 1;
                seen.lifted += u64::from(s.feeds_higher(e));
            }
            seen.needy += u64::from(v.state == State::Runs && s.needs_more(e));
            seen.blocked += u64::from(v.progress == Some(1000));
        }
    }
    let flows: Vec<_> = f.flows().iter().collect();
    assert_eq!(flows, s.flows.iter().collect::<Vec<_>>(), "{when}");
}

#[test]
fn equals_the_slow_reference() {
    let c = fast(with_wide_tanks());
    let mut seen = Seen::default();
    let mut rng = Rng::new(3, "updates");
    let mut updates = [rebalanced(&c, &mut rng), rebalanced(&c, &mut rng)];
    // The second one slows down what is too fast now.
    updates[1].balance.insert("speed_pct_without_parts".into(), 120);
    // In game 1 the few machines are torn down before they have made anything. The last one
    // has a sorter with two exits for what is too much.
    for seed in (0..17).filter(|seed| *seed != 1).chain([102]) {
        let (mut f, mut s) = (Factory::new(&c, 1), Slow::new(&c));
        let mut m = Maker::new(&c, seed, 0);
        m.build(&mut f, 22 + seed as usize % 16 * 3 + seed as usize % 2 * 20, &mut |change, _| {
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
                    let when = format!("seed {seed}, tick {tick}");
                    if change_both(&mut f, &mut s, m.c, &change, &when).is_some() {
                        m.done(&change);
                        seen.changes += 1;
                    } else {
                        seen.refused += 1;
                    }
                }
            }
        }
        assert_conserved(&f, &format!("seed {seed}"));
        assert_busy(&f, 50);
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
         {} refused, {} parked, {} runs with old amounts, {} liquids through pipes, {} tanks, {} engines with water, \
         {} pumps, {} of them up high",
        seen.made.len(),
        seen.pct,
        seen.burnt,
        seen.blocked,
        seen.changes,
        seen.full_belts,
        seen.refused,
        seen.parked,
        seen.old_runs,
        seen.piped.len(),
        seen.tanks,
        seen.needy,
        seen.pumping,
        seen.lifted
    );
    assert!(
        seen.piped.len() >= 4
            && seen.tanks > 1000
            && seen.needy > 100
            && seen.lifted > 1000
            && seen.pumping > seen.lifted
    );
    assert!(seen.made.len() > 15 && seen.pct.len() > 5 && seen.burnt > 50 && seen.changes > 1000);
    assert!(seen.blocked > 100 && seen.full_belts > 1000);
    assert_eq!(seen.states.len(), 10, "{:?}", seen.states);
    assert!(seen.speeds.len() > 12, "{:?}", seen.speeds);
    assert!(seen.refused > 1000 && seen.parked > 100 && seen.old_runs > 5);
}

#[test]
fn taking_from_every_kind_of_thing() {
    let c = content();
    let find = |name: &str| c.find_machine(name).unwrap();
    let solid = |list: &Amounts| list.iter().all(|(i, _)| c.item(*i).unwrap().form == Form::Solid);
    let (mut taken, mut full, mut empty) = (vec![], vec![], vec![]);
    for (id, m) in c.machines.iter().enumerate() {
        let (mut f, mut s) = (Factory::new(&c, 1), Slow::new(&c));
        let (it, kind) = (EntityId(1), MachineId(id as u16));
        let deposits = m.extracts.iter().map(|r| Deposit { item: c.resource(*r).unwrap().item, purity_pct: 100 });
        let deposit = deposits.into_iter().find(|d| solid(&vec![(d.item, 1)]));
        if change_both(
            &mut f,
            &mut s,
            &c,
            &SiteChange::AddMachine { entity: it, kind, deposit, team: TeamId(0) },
            &m.id,
        )
        .is_none()
        {
            continue;
        }
        let change = |f: &mut Factory, s: &mut Slow, change| change_both(f, s, &c, &change, &m.id);
        // Three runs of its first recipe, or some fuel, or some planks.
        let recipe = c.recipes.iter().position(|r| r.machines.contains(&kind) && solid(&r.inputs) && solid(&r.outputs));
        let recipe = recipe.map(|r| RecipeId(r as u16));
        let mut goods = match m.kind {
            MachineKind::Crafter => {
                change(&mut f, &mut s, SiteChange::SetRecipe { entity: it, recipe });
                recipe.map_or(vec![], |r| c.recipe(r).unwrap().inputs.iter().map(|i| (i.0, 2 * i.1)).collect())
            }
            _ => m.fuels.iter().map(|f| (f.item, 2)).collect(),
        };
        goods.push((c.find_item("plank").unwrap(), 5));
        for (item, amount) in goods {
            change(&mut f, &mut s, SiteChange::Put { entity: it, item, amount });
        }
        change(
            &mut f,
            &mut s,
            SiteChange::AddMachine { entity: EntityId(2), kind: find("water_wheel"), deposit: None, team: TeamId(0) },
        );
        if let Some(p) = m.ports.iter().position(|p| p.kind == PortKind::Shaft) {
            let (a, b) = (PortRef { entity: EntityId(2), port: 0 }, PortRef { entity: it, port: p as u8 });
            let kind = c.find_transport("shaft_1").unwrap();
            change(&mut f, &mut s, SiteChange::AddShaft { entity: EntityId(3), kind, a, b }).unwrap();
        }
        // Until there is a product; then products, inputs and a run are inside.
        let ticks = recipe.map_or(100, |r| c.recipe(r).unwrap().ticks * 3 / 2);
        for _ in 0..ticks {
            f.tick(&c);
            s.tick();
        }
        let inside = f.view(&c, it).unwrap().inside;
        if inside.is_empty() { &mut empty } else { &mut full }.push(m.kind);
        for item in (0..c.items.len() as u16 + 1).map(ItemId) {
            let have = inside.iter().find(|i| i.item == item).map_or(0, |i| i.amount);
            for amount in [0, have + 1, u32::MAX, have.div_ceil(3), have - have.div_ceil(3), 1] {
                let out = change(&mut f, &mut s, SiteChange::Take { entity: it, item, amount });
                if let Some(out) = out {
                    assert_eq!(out, [Stack { item, amount }]);
                    taken.push(m.kind);
                }
            }
        }
        assert_eq!(f.view(&c, it).unwrap().inside, [], "{}", m.id);
        assert_eq!(f.contents(&c, it), s.contents(it));
        assert_conserved(&f, &m.id);
    }
    for kind in [MachineKind::Extractor, MachineKind::Crafter, MachineKind::Generator, MachineKind::Storage] {
        assert!(full.contains(&kind) && taken.contains(&kind), "{kind:?}");
    }
    for kind in [MachineKind::PowerStorage, MachineKind::Special] {
        assert!(empty.contains(&kind) && !taken.contains(&kind), "{kind:?}");
    }
    // What is no machine.
    let (mut f, mut s) = (Factory::new(&c, 1), Slow::new(&c));
    let plank = c.find_item("plank").unwrap();
    let port = |e, port| PortRef { entity: EntityId(e), port };
    let belt = c.find_transport("belt_1").unwrap();
    let gap = c.transport(belt).unwrap().gap_ticks;
    let (chest, junction) = (find("chest"), |name| c.find_transport(name).unwrap());
    for change in [
        SiteChange::AddMachine { entity: EntityId(1), kind: chest, deposit: None, team: TeamId(0) },
        SiteChange::AddJunction { entity: EntityId(2), kind: junction("splitter"), team: TeamId(0) },
        SiteChange::AddJunction { entity: EntityId(3), kind: junction("gearbox_1"), team: TeamId(0) },
        SiteChange::AddJunction { entity: EntityId(4), kind: junction("gearbox_1"), team: TeamId(0) },
        SiteChange::AddBelt { entity: EntityId(5), kind: belt, from: port(1, 1), to: port(2, 0), travel: 5 * gap, gap },
        SiteChange::AddShaft { entity: EntityId(6), kind: junction("shaft_1"), a: port(3, 0), b: port(4, 0) },
        SiteChange::Put { entity: EntityId(1), item: plank, amount: 50 },
    ] {
        change_both(&mut f, &mut s, &c, &change, "no machine").unwrap();
    }
    for _ in 0..10 * gap {
        f.tick(&c);
        s.tick();
    }
    assert!(!f.belt_items(EntityId(5)).is_empty());
    for entity in (2..8).map(EntityId) {
        let take = SiteChange::Take { entity, item: plank, amount: 1 };
        assert_eq!(change_both(&mut f, &mut s, &c, &take, "no machine"), None);
    }
}

/// Nothing but pipes, tanks, crosses and pumps at all heights, with water from intakes and tar
/// from kilns. Pipes come and go, and so does force.
#[test]
fn liquids_on_hills_equal_the_slow_reference() {
    let c = with_wide_tanks();
    let machine = |name: &str| c.find_machine(name).unwrap();
    let transport = |name: &str| c.find_transport(name).unwrap();
    let (water, coal) = (c.find_item("water").unwrap(), c.find_item("coal").unwrap());
    let uses_water =
        |r: &&Recipe| r.machines.contains(&machine("boiling_vat")) && r.inputs.iter().any(|i| i.0 == water);
    let boil = c.recipes.iter().find(uses_water).and_then(|r| c.find_recipe(&r.id));
    let names = ["water_intake", "water_intake", "kiln", "kiln", "boiling_vat", "cistern", "cistern", "cistern"];
    let heights = [0, 0, 3000, 5000, 7000, 12_000, 14_000, 25_000];
    let (mut pumped, mut poured, mut refused) = (0, 0, 0);
    for seed in 0..60 {
        let mut rng = Rng::new(seed, "hills");
        let (mut f, mut s) = (Factory::new(&c, 1), Slow::new(&c));
        let team = TeamId(0);
        let mut next = 0;
        let mut new = || {
            next += 1;
            EntityId(next)
        };
        let both = |f: &mut Factory, s: &mut Slow, change: &SiteChange| {
            change_both(f, s, &c, change, &format!("seed {seed}")).is_some()
        };
        // One chain of couplings brings force to all.
        let (mut outs, mut ins, mut shafts, mut pipes) = (vec![], vec![], vec![], vec![]);
        let mut chain: Option<EntityId> = None;
        let wheels = 2 + rng.below(8) as usize;
        for i in 0..wheels + 18 {
            let entity = new();
            let pipe_ends = |ports: &[Port], outs: &mut Vec<PortRef>, ins: &mut Vec<PortRef>| {
                for (port, p) in (0u8..).zip(ports).filter(|(_, p)| p.kind == PortKind::Pipe) {
                    let port = PortRef { entity, port };
                    if p.flow != Flow::In {
                        outs.push(port);
                    }
                    if p.flow != Flow::Out {
                        ins.push(port);
                    }
                }
            };
            let ports = if i >= wheels && rng.below(5) < 2 {
                let kind = transport(["pump_1", "pump_1", "pipe_cross"][rng.below(3) as usize]);
                assert!(both(&mut f, &mut s, &SiteChange::AddJunction { entity, kind, team }));
                &c.transport(kind).unwrap().ports
            } else {
                let name = if i < wheels { "water_wheel" } else { names[rng.below(8) as usize] };
                let deposit = (name == "water_intake").then_some(Deposit { item: water, purity_pct: 100 });
                let kind = machine(name);
                assert!(both(&mut f, &mut s, &SiteChange::AddMachine { entity, kind, deposit, team }));
                let recipe = match name {
                    "kiln" => c.find_recipe("coke"),
                    "boiling_vat" => boil,
                    _ => None,
                };
                if recipe.is_some() {
                    assert!(both(&mut f, &mut s, &SiteChange::SetRecipe { entity, recipe }));
                }
                if name == "kiln" {
                    both(&mut f, &mut s, &SiteChange::Put { entity, item: coal, amount: 100 });
                }
                &c.machine(kind).unwrap().ports
            };
            pipe_ends(ports, &mut outs, &mut ins);
            if let Some(port) = ports.iter().position(|p| p.kind == PortKind::Shaft) {
                let gear = new();
                let kind = transport("gearbox_1");
                assert!(both(&mut f, &mut s, &SiteChange::AddJunction { entity: gear, kind, team }));
                shafts.push((PortRef { entity: gear, port: 0 }, PortRef { entity, port: port as u8 }));
                if let Some(last) = chain.replace(gear) {
                    shafts.push((PortRef { entity: last, port: 1 }, PortRef { entity: gear, port: 2 }));
                }
            }
        }
        for (a, b) in shafts {
            assert!(both(&mut f, &mut s, &SiteChange::AddShaft { entity: new(), kind: transport("shaft_1"), a, b }));
        }
        let kind = transport("pipe_1");
        for tick in 0..2400 {
            if tick < 40 || rng.below(60) == 0 {
                if tick >= 40 && rng.below(2) == 0 && !pipes.is_empty() {
                    let entity = pipes.swap_remove(rng.below(pipes.len() as u64) as usize);
                    assert!(both(&mut f, &mut s, &SiteChange::Remove { entity }));
                } else if !outs.is_empty() && !ins.is_empty() {
                    let from = outs[rng.below(outs.len() as u64) as usize];
                    let to = ins[rng.below(ins.len() as u64) as usize];
                    let high = |p: PortRef| heights[((u64::from(p.entity.0) * 7 + seed) % 8) as usize];
                    let entity = new();
                    let add = SiteChange::AddPipe { entity, kind, from, to, heights: (high(from), high(to)) };
                    if both(&mut f, &mut s, &add) {
                        pipes.push(entity);
                    } else {
                        refused += 1;
                    }
                }
            }
            f.tick(&c);
            s.tick();
            for e in s.entities() {
                let view = f.view(&c, e);
                assert_eq!(view, s.view(e), "{e:?}, seed {seed}, tick {tick}");
                let runs = view.is_some_and(|v| matches!(v.state, State::Runs | State::Slowed));
                pumped += u64::from(runs && s.pump(e).is_some());
                poured += u64::from(f.pipe_view(e).is_some_and(|p| p.litres > 0));
            }
            if tick % 500 == 499 {
                let saved = bytes(&f, 0);
                f = Factory::new(&c, 1);
                f.read_site(&c, SiteId(0), &mut Reader::new(&saved)).unwrap();
                assert_eq!(bytes(&f, 0), saved);
            }
        }
        assert_conserved(&f, &format!("seed {seed}"));
    }
    println!("{pumped} ticks of pumps, {poured} of pipes, {refused} refused");
    assert!(pumped > 10_000 && poured > 200_000 && refused > 100);
}
