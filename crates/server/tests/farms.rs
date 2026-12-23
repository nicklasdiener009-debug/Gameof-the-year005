//! The farm and storage buildings with two players: every one can be paid for and put down,
//! both see it, and what one puts into a store the other finds there.

mod common;

use common::*;
use ff_api::*;
use ff_base::Pos;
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
    let mut pack = Pack::bare(Land::made_up(8, |_, _| 0));
    pack.resources = BUILDINGS.iter().filter_map(|b| b.1.map(String::from)).collect();
    pack.site_kinds = vec!["start".into()];
    pack.sites = vec![Site { id: "farms".into(), kind: 0, region: 0, x: 0, z: 0, radius_m: 250 }];
    pack.starts = vec![0];
    for (resource, (x, z)) in (0..).zip(BUILDINGS.iter().zip(&places).filter(|(b, _)| b.1.is_some()).map(|b| *b.1)) {
        pack.deposits.push(PackDeposit { resource, purity_pct: 100, site: 0, x, z });
    }
    s.map = Arc::new(Map::new(&c, pack).unwrap());
    s.folder = Folder::new("farms-row");
    s.start(ff_server::Options { new: Some(7), ..open() });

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
