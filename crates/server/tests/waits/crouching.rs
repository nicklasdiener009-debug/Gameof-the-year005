//! Crouching with two players: the own steps and those the server counts are the same, and a team mate sees it.
use crate::common::*;
use ff_api::{Axis, PlayerCommand, TeamId};
use ff_protocol::Moving;

#[test]
fn one_crouches_and_the_other_sees_it() {
    let content = easy_content();
    let map = ff_terrain::Map::test_map(&content);
    let mut s = Stage::on("crouching", FAST, content, map);
    let (ada, bo) = (s.join("Ada", 0), s.join("Bo", 0));
    let id = s.players[ada].client.player().unwrap();
    let real = |s: &Stage| s.server().game().world.players().get(id).unwrap().pos;
    let start = s.map.start(TeamId(0));
    let creep = |forward| PlayerCommand::Creep { right: Axis::new(0), forward: Axis::new(forward), turn: 0 };
    let low = |s: &Stage| s.players[bo].client.others().first().is_some_and(|o| o.moving.has(Moving::CROUCHES));

    s.players[ada].client.send(creep(127));
    s.until(20, "crouching, as the team mate sees it", low);
    s.until(20, "a way of 5 m", |s| real(s).z > start.z + 5000);
    s.players[ada].client.send(creep(0));
    s.run(120);
    let there = real(&s);
    let me = s.players[ada].client.me().feet;
    assert!((me[0] - f64::from(there.x)).hypot(me[2] - f64::from(there.z)) < 1.0, "{me:?} {there:?}");
    assert!(low(&s), "still low when standing still");
    s.players[ada].client.send(walk(0, 0));
    s.until(20, "standing up", |s| !low(s));
}
