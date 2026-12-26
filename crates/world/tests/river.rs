//! Washing out a soft vein with a flood, and logs that a river carries home.

mod common;

use common::*;
use ff_api::*;
use ff_base::Pos;
use ff_terrain::{Map, Pack};
use ff_world::World;
use std::sync::Arc;

fn signs(g: &mut Game) -> Vec<VeinSign> {
    let vein = |e| match e {
        Event::Vein { sign, .. } => Some(sign),
        _ => None,
    };
    g.w.take_events().into_iter().filter_map(vein).collect()
}

fn lying(g: &Game, item: &str) -> u32 {
    g.w.parcels().values().filter_map(|p| p.items.get(&g.item(item))).sum()
}

fn same_after_loading(g: &Game) {
    let saved = g.w.sections();
    assert!(loaded(&g.w, &saved).unwrap().sections() == saved);
}

#[test]
fn a_gate_left_alone_washes_out_far_more() {
    let mut g = Game::new(easy_content(true));
    let (_, at) = g.deposit(g.item("clay")).unwrap();
    g.conjure(&["oak_log", "plank", "nail"]);
    g.walk(at.x, at.z - 5000);
    assert_eq!(g.try_place("fire_stack", at.x, at.z - 2000, 0), Err(Refusal::NotPossibleHere {}), "clay doesn't crack");
    let gate = g.place("flood_gate", at.x, at.z - 2000, 0);
    signs(&mut g);
    let open = PlayerCommand::Release { entity: gate };
    assert_eq!(g.attempt(open.clone()), Err(Refusal::Busy {}), "only a trickle");
    assert_eq!(g.attempt(PlayerCommand::Quench { fire: gate }), Err(Refusal::Invalid {}));

    g.run(60 * 121);
    g.act(open.clone());
    let half = lying(&g, "clay");
    assert!(matches!(signs(&mut g)[..], [VeinSign::Flooded { amount, .. }] if amount == half));
    g.run(60 * 241);
    assert_eq!(signs(&mut g), [VeinSign::Full {}]);
    same_after_loading(&g);
    g.act(open.clone());
    let full = lying(&g, "clay") - half;
    assert!(full >= 30 && full > 3 * half, "{half} and {full}");
    assert_eq!(g.w.parcels().len(), 1, "it lies with the rest");
    assert_eq!(g.attempt(open), Err(Refusal::Busy {}));

    // A stranger can't open it, and it can be taken down like anything else.
    g.run(60 * 100);
    let eve = g.join("Eve", 1);
    assert!(g.try_as(eve, PlayerCommand::Release { entity: gate }).is_err());
    g.act(PlayerCommand::Remove { entity: gate });
    g.run(120);
    g.assert_balanced();
}

/// Water runs east and down, past a slide in the middle, with a boom at each end.
#[test]
fn logs_go_down_the_river_and_never_up() {
    let c = Arc::new(easy_content(true));
    let mut pack = Pack::read(&Map::test_map(&c).to_pack()).unwrap();
    let start = Map::new(&c, pack.clone()).unwrap().start(TeamId(0));
    let near = start.z + 20_000;
    pack.land.set_water(|x, z| {
        let down = (x - start.x).div_euclid(20_000) * 10;
        ((z - near).abs() <= 8000 && (x - start.x).abs() <= 120_000).then_some(start.y / 10 + 400 - down)
    });
    let mut g = Game::on(World::new(c.clone(), Arc::new(Map::new(&c, pack).unwrap()), 7).unwrap());
    g.conjure(&["oak_log", "plank", "nail"]);
    let bank = near - 13_000;
    g.walk(start.x, bank - 5000);
    let slide = g.place("log_slide", start.x, bank, 0);
    assert_eq!(g.try_place("log_boom", start.x, start.z - 40_000, 0).err(), Some(Refusal::NotPossibleHere {}), "dry");
    let drive = PlayerCommand::Release { entity: slide };
    assert_eq!(g.attempt(drive.clone()), Err(Refusal::NotPossibleHere {}), "nothing catches them");

    g.walk(start.x - 60_000, bank - 5000);
    g.place("log_boom", start.x - 60_000, bank, 0);
    g.walk(start.x, bank - 5000);
    assert_eq!(g.attempt(drive.clone()), Err(Refusal::NotPossibleHere {}), "it lies upstream");
    g.walk(start.x + 60_000, bank - 5000);
    let boom = g.place("log_boom", start.x + 60_000, bank, 0);
    g.walk(start.x, bank - 5000);
    signs(&mut g);

    let had = g.has("oak_log");
    assert!(had > 0);
    g.act(drive.clone());
    assert_eq!((g.has("oak_log"), lying(&g, "oak_log")), (0, 0));
    let [VeinSign::Adrift { amount, seconds, .. }] = signs(&mut g)[..] else { panic!("not adrift") };
    assert!(amount == had && (10..60).contains(&seconds), "{amount} in {seconds} s");
    g.assert_balanced();
    same_after_loading(&g);
    assert_eq!(g.attempt(drive), Err(Refusal::NotEnoughItems {}));

    g.run(60 * (u32::from(seconds) + 2));
    assert_eq!(lying(&g, "oak_log"), had);
    assert!(matches!(signs(&mut g)[..], [VeinSign::Landed { amount, .. }] if amount == had));
    let at: Pos = g.w.parcels().values().next().unwrap().pos;
    assert_eq!(at.x, start.x + 60_000);
    assert!(g.w.building().get(boom).is_some());
    g.assert_balanced();
}
