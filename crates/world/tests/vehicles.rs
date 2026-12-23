//! Rail carts and barges: the same rounds as the horse carts, on rails that need force and
//! on water. Both players of the team share them.

mod common;

use common::*;
use ff_animals::carts::Phase;
use ff_api::*;
use ff_content::Content;
use ff_terrain::{Land, Map, Pack};
use std::sync::Arc;

/// Two players of one team on the test map. The second one's commands count too.
fn two(c: Arc<Content>, map: Map) -> (Game, PlayerId) {
    let mut w = ff_world::World::new(c, Arc::new(map), 7).unwrap();
    w.apply(&started(1)).unwrap();
    let me = w.apply(&join("Ada", 0)).unwrap().unwrap();
    let mut g = Game { w, me };
    let other = g.join("Bob", 0);
    (g, other)
}

fn build(g: &mut Game, id: &str, x: i32, z: i32) -> EntityId {
    let c = g.w.content().clone();
    let cost = match kind(&c, id) {
        BuildKind::Machine { id } => &c.machine(id).unwrap().build_cost,
        _ => unreachable!(),
    };
    for (item, n) in cost {
        let id = &c.item(*item).unwrap().id;
        while g.has(id) < *n {
            g.conjure(&[id]);
        }
    }
    g.place(id, x, z, 0)
}

/// Puts a round from `from` to `to` on it, and one vehicle of this kind, paid by `who`.
fn round(g: &mut Game, from: EntityId, to: EntityId, kind: &str) -> (EntityId, Result<(), Refusal>) {
    let stop = |yard, load| RouteStop { yard, load, only: None, via: vec![], wait: None };
    g.act(PlayerCommand::SetRoute { route: None, stops: vec![stop(from, true), stop(to, false)] });
    let route = g.w.carts().routes().last().unwrap().0;
    let kind = g.line(kind);
    for (item, n) in g.w.content().transport(kind).unwrap().build_cost.clone() {
        let id = g.w.content().item(item).unwrap().id.clone();
        while g.has(&id) < n {
            g.conjure(&[&id]);
        }
    }
    (route, g.attempt(PlayerCommand::AssignCart { route, kind }))
}

fn fill(g: &mut Game, yard: EntityId, id: &str, amount: u32) {
    let mut left = amount;
    while left > 0 {
        if g.has(id) == 0 {
            g.conjure(&[id]);
        }
        let n = g.has(id).min(left);
        g.act(PlayerCommand::Put { entity: yard, item: g.item(id), amount: n });
        left -= n;
    }
}

fn until(g: &mut Game, most: u64, what: &str, good: impl Fn(&Game) -> bool) {
    let start = g.w.tick();
    while !good(g) {
        assert!(g.w.tick() < start + most, "{what}");
        g.run(30);
        g.assert_balanced();
    }
}

/// The test map with level land, so that the big yards fit anywhere.
fn flat(c: &Content) -> Pack {
    let mut pack = Pack::read(&Map::test_map(c).to_pack()).unwrap();
    pack.land = Land::made_up(pack.land.side(), |_, _| 0);
    pack
}

fn content() -> Content {
    let mut c = easy_content(true);
    let mill = usize::from(c.find_machine("windmill").unwrap().0);
    c.machines[mill].generates_w = 100_000;
    let station = usize::from(c.find_machine("rail_station").unwrap().0);
    c.machines[station].power_w = 30_000;
    let dock = usize::from(c.find_machine("river_dock").unwrap().0);
    c.machines[dock].power_w = 0;
    c
}

#[test]
fn a_rail_cart_loads_only_with_force_and_one_train_is_on_a_stretch() {
    let c = Arc::new(content());
    let map = Map::new(&c, flat(&c)).unwrap();
    let (mut g, _) = two(c.clone(), map);
    let at = g.pos();
    let here = build(&mut g, "rail_station", at.x - 14_000, at.z + 22_000);
    g.walk(at.x + 60_000, at.z);
    let there = build(&mut g, "rail_station", at.x + 60_000, at.z + 22_000);
    g.walk(at.x - 14_000, at.z);
    let (route, added) = round(&mut g, here, there, "rail_cart");
    added.unwrap();
    // A horse cart has no business on rails.
    let cart = g.line("cart");
    let wrong = g.attempt(PlayerCommand::AssignCart { route, kind: cart });
    assert_eq!(wrong, Err(Refusal::NotPossibleHere {}));
    let train = g.w.carts().all().last().unwrap().0;
    let load = 100;
    fill(&mut g, here, "iron_ore", load);
    // Without force the station stands.
    g.run(60 * 90);
    assert_eq!(g.w.carts().get(train).unwrap().luggage.count(g.item("iron_ore")), 0);
    for (n, station) in [(0, here), (1, there)] {
        let x = g.w.building().solid(station).unwrap().low.x;
        g.walk(x - 6000, at.z - 4000);
        g.walk(x - 6000, at.z + 42_000);
        let mill = build(&mut g, "windmill", x - 4000 - n, at.z + 52_000);
        let shaft = |g: &Game, id: &str| {
            let c = g.w.content();
            let ports = &c.machine(c.find_machine(id).unwrap()).unwrap().ports;
            ports.iter().position(|p| p.kind == ff_content::PortKind::Shaft).unwrap() as u8
        };
        let (from, to) = (port(mill, shaft(&g, "windmill")), port(station, shaft(&g, "rail_station")));
        g.conjure(&["plank", "peg"]);
        g.connect("shaft_1", from, to);
    }
    until(&mut g, 60 * 200, "nothing arrives", |g| g.inside(there, "iron_ore") == load);
    // A second train waits until the stretch ahead is empty.
    g.walk(g.w.building().solid(here).unwrap().low.x, at.z);
    let kind = g.line("rail_cart");
    for (item, n) in g.w.content().transport(kind).unwrap().build_cost.clone() {
        let id = g.w.content().item(item).unwrap().id.clone();
        while g.has(&id) < n {
            g.conjure(&[&id]);
        }
    }
    g.act(PlayerCommand::AssignCart { route, kind });
    for _ in 0..2000 {
        g.run(30);
        let on: Vec<u8> =
            g.w.carts().all().filter(|c| matches!(c.1.phase, Phase::Road { .. })).map(|c| c.1.stop).collect();
        assert!(on.len() < 2 || on[0] != on[1], "two trains on one stretch");
    }
}

/// A river that runs east in a bow to the south: the straight line between the docks is
/// dry land.
#[test]
fn a_barge_finds_its_way_along_the_river() {
    let c = Arc::new(content());
    let mut pack = flat(&c);
    let start = Map::new(&c, pack.clone()).unwrap().start(TeamId(0));
    let middle = |x: i32| start.z + 40_000 + 80_000 - ((x - start.x - 20_000).abs() * 4 / 3).min(80_000);
    pack.land.set_water(|x, z| ((z - middle(x)).abs() <= 20_000).then_some(start.y / 10 + 50));
    let map = Map::new(&c, pack).unwrap();
    let (mut g, _) = two(c.clone(), map);
    let dock = |g: &mut Game, x: i32| {
        g.walk(x, start.z - 16_000);
        build(g, "river_dock", x, start.z + 4000)
    };
    let here = dock(&mut g, start.x - 40_000);
    let there = dock(&mut g, start.x + 80_000);
    g.walk(start.x - 40_000, start.z - 16_000);
    let (route, added) = round(&mut g, here, there, "boat");
    added.unwrap();
    let via = &g.w.carts().route(route).unwrap().stops[0].via;
    assert!(!via.is_empty(), "it goes round the bow");
    for p in via {
        let docked = [here, there].iter().any(|d| g.w.building().distance(g.w.content(), *d, *p) <= Some(12_000));
        assert!(docked || g.w.map().land().water(p.x, p.z).is_some(), "{p:?} is dry");
    }
    let saved = loaded(&g.w, &g.w.sections());
    assert_eq!(saved.err(), None);
}
