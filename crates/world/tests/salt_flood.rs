//! The water in the real salt mine. FF_DESTINATIONS points at the output of world/build_extraction.py.

mod common;
use common::*;
use ff_api::Ground;
use ff_base::Pos;
use ff_terrain::{FloodRules, Map};
use std::sync::Arc;

#[test]
#[ignore = "needs FF_DESTINATIONS with the Salt Mine"]
fn the_two_lower_levels_flood_whole_and_have_ways_out() {
    let file = std::path::PathBuf::from(std::env::var_os("FF_DESTINATIONS").unwrap()).join("salt_mine.ffmap");
    let content = Arc::new(real_content());
    let map = Map::from_pack(&content, &std::fs::read(file).unwrap()).unwrap();
    let rules = FloodRules::of(&content);
    let floods = map.floods(&rules);
    assert_eq!(floods.iter().map(|f| f.from / 60).collect::<Vec<_>>(), [1440, 2040]);
    let ups: Vec<Pos> =
        map.places().iter().filter(|p| p.kind == "stairs_down").map(|p| map.land().on_ground(p.x, p.z)).collect();
    for f in &floods {
        // a level floor, and all of the hall is in it: what stands there reaches no further
        for x in (f.low.x..=f.high.x).step_by(2000) {
            for z in (f.low.z..=f.high.z).step_by(2000) {
                assert_eq!(map.height(x, z), f.low.y, "{x} {z}");
            }
        }
        let halls = map
            .blocks()
            .all()
            .iter()
            .map(|b| ff_api::Box3 { low: b.low, high: b.high })
            .filter(|b| b.high.z < f.high.z + 30_000 && b.low.z > f.low.z - 30_000);
        let beside =
            |b: &ff_api::Box3| b.high.x > f.low.x - 60_000 && b.low.x < f.high.x + 60_000 && b.low.y < f.low.y + 1000;
        let out = halls.filter(beside).filter(|b| !f.holds(b.low.x, b.low.z) || !f.holds(b.high.x, b.high.z)).count();
        let spots = map.blocks().spots.iter().filter(|s| f.holds(s.pos.x, s.pos.z) && s.kind == "chest").count();
        let stairs = ups.iter().filter(|p| f.holds(p.x, p.z)).count();
        assert!(out == 0 && spots > 0 && stairs > 1);
    }
    let cage = map.places().iter().find(|p| p.kind == "deep_exit").unwrap();
    assert!(floods[1].holds(cage.x, cage.z));
    let dry = map.places().iter().filter(|p| ["exit", "entrance"].contains(&p.kind.as_str()));
    assert!(dry.clone().count() > 0 && dry.clone().all(|p| !floods.iter().any(|f| f.holds(p.x, p.z))));
}
