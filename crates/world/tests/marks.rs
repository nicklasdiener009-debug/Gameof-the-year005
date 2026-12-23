//! The team's marks on the map, the places it has found, and both in saves.

mod common;

use common::*;
use ff_api::*;
use ff_terrain::{Map, Pack, Place};
use ff_world::World;
use std::sync::Arc;

/// Two teams, and near the start of the first one a ruin and a town, far away a cave.
fn game() -> Game {
    let c = Arc::new(easy_content(false));
    let mut pack = Pack::read(&Map::test_map(&c).to_pack()).unwrap();
    let start = Map::test_map(&c).start(TeamId(0));
    let place = |kind: &str, x: i32| Place { kind: kind.into(), x: start.x + x, z: start.z };
    pack.places = vec![place("ruin", 30_000), place("town", 40_000), place("cave", 200_000)];
    let map = Arc::new(Map::new(&c, pack).unwrap());
    let mut w = World::new(c, map, 7).unwrap();
    act(&mut w, &started(1)).unwrap();
    let me = act(&mut w, &join("Ada", 0)).unwrap().unwrap();
    Game { w, me }
}

#[test]
fn a_mark_belongs_to_the_team() {
    let mut g = game();
    let (bea, cy) = (g.join("Bea", 0), g.join("Cy", 1));
    let (x, z) = (g.pos().x, g.pos().z);
    g.act(PlayerCommand::Mark { x, z, kind: 1 });
    let mark = g.w.team_marks(TeamId(0)).unwrap().marks[0];
    assert_eq!((mark.x, mark.z, mark.kind), (x, z, 1));
    assert!(g.w.team_marks(TeamId(1)).is_none_or(|t| t.marks.is_empty()));
    let unmark = PlayerCommand::Unmark { mark: mark.id };
    assert_eq!(g.try_as(cy, unmark.clone()), Err(Refusal::NoSuchThing {}), "another team");
    assert_eq!(g.try_as(bea, unmark.clone()), Ok(()), "anybody of the team");
    assert_eq!(g.try_as(bea, unmark), Err(Refusal::NoSuchThing {}));
}

#[test]
fn what_is_no_mark_is_refused() {
    let mut g = game();
    let mark = |x, kind| PlayerCommand::Mark { x, z: 0, kind };
    assert_eq!(g.attempt(mark(0, MARK_KINDS)), Err(Refusal::Invalid {}));
    assert_eq!(g.attempt(mark(i32::MIN, 0)), Err(Refusal::Invalid {}));
    assert_eq!(g.attempt(mark(i32::MAX, 0)), Err(Refusal::Invalid {}));
    (0..MOST_MARKS).for_each(|n| g.act(mark(n as i32 * 1000, 0)));
    assert_eq!(g.attempt(mark(0, 0)), Err(Refusal::NoRoom {}));
}

#[test]
fn a_place_is_found_by_the_team_that_comes_there() {
    let mut g = game();
    g.run(120);
    let found = |g: &Game, team| g.w.team_marks(TeamId(team)).map_or(0, |t| t.found.len());
    // The ruin is in reach of the start; the town is known to all anyway, the cave is far.
    assert_eq!((found(&g, 0), found(&g, 1)), (1, 0));
}

#[test]
fn marks_and_found_places_come_back_from_a_save() {
    let mut g = game();
    let (x, z) = (g.pos().x, g.pos().z);
    g.act(PlayerCommand::Mark { x, z, kind: 2 });
    g.run(120);
    let sections = g.w.sections();
    let again = World::from_sections(g.w.content().clone(), g.w.map().clone().into(), &sections).unwrap();
    assert_eq!(again.team_marks(TeamId(0)), g.w.team_marks(TeamId(0)));
    assert!(again.sections() == sections);
}
