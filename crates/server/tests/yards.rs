//! Rail yards and river docks with two players: a rail cart and a barge bring goods from
//! one yard to the next, and each only goes between yards of its own kind.

mod common;

use common::*;
use ff_api::*;
use ff_terrain::{Land, Map, Pack, Site};
use std::sync::Arc;

/// Where the two yards of a pair stand along the way, and the water between the docks.
const WEST: i32 = 20_000;
const EAST: i32 = 80_000;

#[test]
fn a_rail_cart_brings_goods_to_the_next_rail_yard() {
    bring("rail_cart", "rail_station", -21_000);
}

#[test]
fn a_barge_brings_goods_to_the_next_river_dock() {
    bring("boat", "river_dock", 19_000);
}

/// Two yards of one kind, north or south of the way, and a vehicle that goes between them.
fn bring(vehicle: &str, yard: &str, north: i32) {
    // Force for the yards is tried in crates/world/tests/vehicles.rs.
    let mut content = easy_content();
    content.machines.iter_mut().filter(|m| m.id == yard).for_each(|m| m.power_w = 0);
    let mut s = Stage::with(vehicle, FAST, content);
    s.server.take().unwrap().stop().unwrap();

    // Flat land with a river across it, north of the way that runs east.
    let c = s.content.clone();
    let mut pack = Pack::bare(Land::made_up(8, |_, _| 0));
    pack.land.set_water(|x, z| (z > 0 && (26_000..74_000).contains(&x)).then_some(50));
    pack.site_kinds = vec!["start".into()];
    pack.sites = vec![Site { id: "yards".into(), kind: 0, region: 0, x: 0, z: 0, radius_m: 250 }];
    pack.starts = vec![0];
    s.map = Arc::new(Map::new(&c, pack).unwrap());
    s.folder = Folder::new(&format!("{vehicle}-river"));
    s.start(ff_server::Options { new: Some(7), ..open() });

    let (ada, bob) = (s.join("Ada", 0), s.join("Bob", 0));
    let way = s.players[ada].client.me().pos.z;
    go(&mut s, ada, WEST);
    let from = build_paid(&mut s, ada, yard, WEST, way + north);
    go(&mut s, ada, EAST);
    let to = build_paid(&mut s, ada, yard, EAST, way + north);
    let cart_yard = build_paid(&mut s, ada, "cart_stop", EAST, way - north);
    go(&mut s, ada, WEST);
    go(&mut s, bob, WEST);

    let stop = |yard, load| RouteStop { yard, load, only: None, via: vec![] };
    let mixed = PlayerCommand::SetRoute { route: None, stops: vec![stop(from, true), stop(cart_yard, false)] };
    assert_eq!(s.attempt(ada, mixed), Err(Refusal::NotPossibleHere {}));

    s.conjure(ada, &["plank"]);
    let amount = s.players[ada].has("plank").min(30);
    let put = s.players[ada].put(from, "plank", amount);
    s.act(ada, put);
    s.act(ada, PlayerCommand::SetRoute { route: None, stops: vec![stop(from, true), stop(to, false)] });
    let route = s.server().game().world.carts().routes().last().unwrap().0;

    let horse = PlayerCommand::AssignCart { route, kind: c.find_transport("cart").unwrap() };
    assert_eq!(s.attempt(ada, horse), Err(Refusal::NotPossibleHere {}), "{vehicle}");

    let kind = c.find_transport(vehicle).unwrap();
    for (item, n) in &c.transport(kind).unwrap().build_cost {
        let item = c.item(*item).unwrap().id.as_str();
        while s.players[ada].has(item) < *n {
            s.conjure(ada, &[item]);
        }
    }
    s.act(ada, PlayerCommand::AssignCart { route, kind });
    s.until(20, vehicle, |s| s.players[bob].client.carts().iter().any(|c| c.kind == kind));
    s.until(120, vehicle, |s| s.players[bob].inside(to, "plank") == amount);

    // What lies in the yard is still there after the server has been away.
    let held = |s: &Stage| {
        let mut bytes = Vec::new();
        s.server().game().world.factory().write_site(ff_api::SiteId(0), &mut bytes);
        bytes
    };
    let before = held(&s);
    s.server.take().unwrap().stop().unwrap();
    s.start(open());
    // The clock of the site is at its start; all the rest must be as it was.
    assert!(held(&s).ends_with(&before[before.len() - 24..]));
}
