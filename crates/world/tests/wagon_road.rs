//! The wagons on the real King's Road. FF_DESTINATIONS points at the output of world/build_extraction.py.

mod common;
use common::*;
use ff_api::*;
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_terrain::Map;
use ff_world::World;
use std::sync::Arc;

#[test]
#[ignore = "needs FF_DESTINATIONS with the King's Road"]
fn the_road_is_free_all_the_way() {
    let file = std::path::PathBuf::from(std::env::var_os("FF_DESTINATIONS").unwrap()).join("kings_road.ffmap");
    let content = Arc::new(real_content());
    let map = Arc::new(Map::from_pack(&content, &std::fs::read(file).unwrap()).unwrap());
    let mut w = World::new(content.clone(), map.clone(), 3).unwrap();
    w.apply(&started(1)).unwrap();
    w.apply(&Command::Server { command: ServerCommand::OpenRound { size: Size::Solo {} } }).unwrap();
    let ada = w.apply(&join("Ada", 0)).unwrap().unwrap();
    let trip = TripId { home: 1, epoch: 1, counter: 1 };
    let group = vec![Arrival { player: ada, trip, goods: Default::default() }];
    w.apply(&Command::Server { command: ServerCommand::Admit { group } }).unwrap();
    let posted = w.guards().count();
    let (mut seconds, mut stood, mut inside, mut wet) = (0u64, vec![], 0, 0);
    loop {
        (0..STEPS_PER_SECOND).for_each(|_| w.advance());
        seconds += 1;
        let wagons = w.wagons();
        if wagons.is_empty() && seconds > 200 {
            break;
        }
        assert!(seconds < 2400, "still there at the end: {:?}", wagons.iter().map(|w| w.pos).collect::<Vec<_>>());
        for wagon in &wagons {
            let p = wagon.pos;
            let body = Box3 {
                low: Pos::new(p.x - 900, p.y + 600, p.z - 900),
                high: Pos::new(p.x + 900, p.y + 1900, p.z + 900),
            };
            map.solids(&body, &mut |s| {
                if body.overlaps(s) {
                    inside += 1;
                    println!("{seconds} at {} {} {}: {s:?}", p.x / 1000, p.y / 1000, p.z / 1000);
                }
            });
            wet += u32::from(map.land().water(p.x, p.z).is_some_and(|w| w > p.y + 200));
        }
        for (id, p, _) in w.guards().filter(|(id, ..)| id.0 >= (1 << 31) + (1 << 20)) {
            let body = Box3 {
                low: Pos::new(p.x - 200, p.y + 400, p.z - 200),
                high: Pos::new(p.x + 200, p.y + 1700, p.z + 200),
            };
            map.solids(&body, &mut |s| {
                if body.overlaps(s) {
                    inside += 1;
                    println!("{seconds} guard {} at {} {} {}: {s:?}", id.0 % 64, p.x / 1000, p.y / 1000, p.z / 1000);
                }
            });
        }
        if let Some(first) = wagons.first().filter(|w| w.stands) {
            if stood.last().is_none_or(|(_, at): &(u64, Pos)| *at != first.pos) {
                stood.push((seconds, first.pos));
            }
        }
    }
    println!("gone after {seconds} s, stood at {stood:?}, {inside} seconds in something, {wet} in water");
    assert_eq!((stood.len(), inside, wet, w.guards().count()), (2, 0, 0, posted));
}
