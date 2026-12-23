//! The farm and storage buildings with two players: every one can be paid for and put down,
//! both see it, and what one puts into a store the other finds there.

mod common;

use common::*;
use ff_api::*;
use ff_base::Pos;
use ff_content::{Flow, PortKind};
use ff_terrain::{Land, Map, Pack, PackDeposit, Site};
use std::sync::Arc;

/// Each with what it must stand on.
const BUILDINGS: [(&str, Option<&str>); 12] = [
    ("foresters_lodge", Some("oak_log_grove")),
    ("farmstead", Some("flax_field")),
    ("pasture", Some("wool_pasture")),
    ("goose_pen", None),
    ("kennel", None),
    ("storehouse", None),
    ("wall_store", None),
    ("market_hall", None),
    ("expedition_gate", None),
    ("cart_stop", None),
    ("rail_station", None),
    ("river_dock", None),
];
/// Restarts the stage on flat land with these fields and groves on it.
fn on_flat_land(s: &mut Stage, name: &str, fields: Vec<(&str, (i32, i32))>) {
    let mut pack = Pack::bare(Land::made_up(8, |_, _| 0));
    pack.resources = fields.iter().map(|f| f.0.to_string()).collect();
    pack.site_kinds = vec!["start".into()];
    pack.sites = vec![Site { id: "farms".into(), kind: 0, region: 0, x: 0, z: 0, radius_m: 250 }];
    pack.starts = vec![0];
    for (resource, (_, (x, z))) in (0..).zip(fields) {
        pack.deposits.push(PackDeposit { resource, purity_pct: 100, site: 0, x, z });
    }
    s.map = Arc::new(Map::new(&s.content, pack).unwrap());
    s.folder = Folder::new(name);
    s.start(ff_server::Options { new: Some(7), ..open() });
}

/// The free way along the row, and between two neighbours.
const WAY: i32 = 4000;

#[test]
fn two_players_put_up_the_farm_and_storage_buildings() {
    let mut s = Stage::new("farms", FAST);
    s.server.take().unwrap().stop().unwrap();

    // Flat land, with a row of places north and south of a way that runs east.
    let c = s.content.clone();
    let mut places = vec![];
    let mut east = [8000, 8000];
    for (i, (id, _)) in BUILDINGS.iter().enumerate() {
        let size = c.machine(c.find_machine(id).unwrap()).unwrap().size;
        let side = i % 2;
        let x = east[side] + size.x / 2;
        east[side] += size.x + WAY;
        places.push((x, (WAY + size.z / 2) * if side == 0 { 1 } else { -1 }));
    }
    let fields = BUILDINGS.iter().zip(&places).filter_map(|((_, field), place)| Some(((*field)?, *place)));
    on_flat_land(&mut s, "farms-row", fields.collect());

    let (ada, bob) = (s.join("Ada", 0), s.join("Bob", 0));
    let way = s.players[ada].client.me().pos.z;
    let mut built = vec![];
    for ((id, _), (x, z)) in BUILDINGS.iter().zip(&places) {
        go(&mut s, ada, *x);
        built.push(build_paid(&mut s, ada, id, *x, way + z));
    }
    for (entity, (id, _)) in built.iter().zip(&BUILDINGS) {
        let kind = c.find_machine(id).unwrap();
        for who in [ada, bob] {
            let seen = |s: &Stage| s.players[who].client.machine(*entity).is_some();
            s.until(20, id, seen);
        }
        let shape = s.server().game().world.building().get(*entity).map(|b| b.shape.clone());
        assert!(
            matches!(shape, Some(ff_client_core::Shape::Block { kind: BuildKind::Machine { id: put }, .. }) if put == kind),
            "{id}: {shape:?}"
        );
    }

    // Ada fills the storehouse, Bob finds it there.
    let store = built[5];
    go(&mut s, ada, places[5].0);
    go(&mut s, bob, places[5].0);
    s.conjure(ada, &["plank"]);
    let amount = s.players[ada].has("plank").min(30);
    let put = s.players[ada].put(store, "plank", amount);
    s.act(ada, put);
    s.until(20, "planks in the store", |s| s.players[bob].inside(store, "plank") == amount);
    s.run(120);
    s.assert_mirrors(ada, 1);
    s.assert_mirrors(bob, 1);
}

/// What makes a factory one's own. Both see every piece.
const DECORATION: [&str; 14] = [
    "name_board",
    "fingerpost",
    "lamp_post",
    "brazier",
    "banner",
    "pennant_line",
    "rail_fence",
    "iron_railing",
    "hedge",
    "flower_box",
    "bench",
    "trestle_table",
    "rain_barrel",
    "boardwalk",
];

#[test]
fn two_players_decorate() {
    let mut s = Stage::new("decoration", FAST);
    let (ada, bob) = (s.join("Ada", 0), s.join("Bob", 0));
    let c = s.content.clone();
    let at = s.players[ada].client.me().pos;
    for (i, id) in (0..).zip(DECORATION) {
        let kind = c.find_structure(id).unwrap();
        let structure = c.structure(kind).unwrap();
        for (item, n) in &structure.build_cost {
            let item = c.item(*item).unwrap().id.as_str();
            while s.players[ada].has(item) < *n {
                s.conjure(ada, &[item]);
            }
        }
        // Two rows beside the players, on the 50 cm grid of building pieces.
        let grid = |v: i32| v.div_euclid(500) * 500;
        let (x, z) = (grid(at.x) + 3000 + 5000 * (i / 2), grid(at.z) + if i % 2 == 0 { 4000 } else { -4000 });
        let pos = Pos::new(x, s.players[ada].client.land().height(x, z), z);
        go(&mut s, ada, x);
        let kind_of = BuildKind::Structure { id: kind };
        let entity = s.build(ada, PlayerCommand::Place { kind: kind_of, pos, turn: QuarterTurn::default() });
        for who in [ada, bob] {
            let seen = |s: &Stage| s.players[who].client.building().get(entity).is_some();
            s.until(20, id, seen);
        }
    }
}

/// What is dug or grown, and what it gives.
const GROWERS: [(&str, &str, &str); 3] = [
    ("foresters_lodge", "oak_log_grove", "oak_log"),
    ("farmstead", "flax_field", "flax"),
    ("pasture", "wool_pasture", "wool"),
];

/// Walks north or south until the place is reached.
fn north(s: &mut Stage, who: usize, z: i32) {
    for _ in 0..60 * 60 {
        let far = z - s.players[who].client.me().pos.z;
        let step = if far.abs() < 1000 { 0 } else { 127 * far.signum() as i8 };
        s.players[who].client.send(walk(0, step));
        s.run(1);
        if step == 0 {
            return;
        }
    }
    panic!("never got there");
}

/// A belt from the first opening that gives to the first one that takes.
fn line(s: &mut Stage, who: usize, from: (EntityId, &str), to: (EntityId, &str)) -> Result<(), Refusal> {
    let c = s.content.clone();
    let port = |(entity, machine): (EntityId, &str), flow| {
        let ports = &c.machine(c.find_machine(machine).unwrap()).unwrap().ports;
        let port = ports.iter().position(|p| p.kind == PortKind::Belt && p.flow == flow).unwrap();
        PortRef { entity, port: port as u8 }
    };
    let kind = c.find_transport("belt_1").unwrap();
    for (item, _) in &c.transport(kind).unwrap().build_cost {
        let item = c.item(*item).unwrap().id.as_str();
        while s.players[who].has(item) < 40 {
            s.conjure(who, &[item]);
        }
    }
    s.attempt(who, PlayerCommand::PlaceLine { kind, from: port(from, Flow::Out), to: port(to, Flow::In), via: vec![] })
}

/// Ada builds, Bob watches the goods come in: grown, carried by belt into a storehouse,
/// and on into a wall store.
#[test]
fn what_grows_is_stored_and_both_see_it() {
    let mut s = Stage::new("growing", FAST);
    s.server.take().unwrap().stop().unwrap();
    let places: Vec<(i32, i32)> = (0..3).map(|i| (-30_000 + 30_000 * i, 12_000)).collect();
    on_flat_land(&mut s, "growing-row", GROWERS.iter().zip(&places).map(|(g, p)| (g.1, *p)).collect());

    let (ada, bob) = (s.join("Ada", 0), s.join("Bob", 0));
    let way = s.players[ada].client.me().pos.z;
    for ((grower, _, item), (x, z)) in GROWERS.into_iter().zip(places) {
        // West of the row of buildings, where the way north stays free.
        for who in [ada, bob] {
            north(&mut s, who, way);
            go(&mut s, who, x - 11_000);
        }
        // The openings stand in one line, so the belts run straight north.
        let grown = build_paid(&mut s, ada, grower, x, way + z);
        for who in [ada, bob] {
            north(&mut s, who, way + z + 12_000);
        }
        let store = build_paid(&mut s, ada, "storehouse", x + 1500, way + z + 17_000);
        let wall = build_paid(&mut s, ada, "wall_store", x + 1000, way + z + 29_000);
        line(&mut s, ada, (grown, grower), (store, "storehouse")).unwrap();
        line(&mut s, ada, (store, "storehouse"), (wall, "wall_store")).unwrap();
        s.until(90, item, |s| s.players[bob].inside(wall, item) >= 5);
    }
    s.run(120);
    s.assert_mirrors(ada, 1);
    s.assert_mirrors(bob, 1);
}
