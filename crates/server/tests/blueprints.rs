//! Two players at an old machine, over the real line: both learn its plan.

mod common;

use common::*;
use ff_api::{Event, TeamId};
use ff_client_core::Note;
use ff_content::{How, StageId};
use ff_terrain::{Map, Pack, Place};

#[test]
fn two_players_search_an_old_machine() {
    // Everything is unlocked here, so one way of working is put back into the ruins.
    let mut content = easy_content();
    let first = content.stages.iter().enumerate().min_by_key(|(_, s)| s.order).unwrap().0;
    let found = content.unlocks.iter_mut().find(|u| u.id.starts_with("find_")).unwrap();
    (found.how, found.stage) = (How::Found, StageId(first as u16));
    found.needs.clear();
    let mut pack = Pack::read(&Map::test_map(&content).to_pack()).unwrap();
    let at = Map::test_map(&content).start(TeamId(0));
    pack.places.push(Place { kind: "ruin".into(), x: at.x, z: at.z });
    let map = Map::new(&content, pack).unwrap();
    let mut s = Stage::on("blueprints", FAST, content, map);
    let (ada, bob) = (s.join("Ada", 0), s.join("Bob", 0));
    s.until(20, "a search", |s| s.players[bob].client.searching().is_some_and(|(_, percent)| percent > 0));
    assert_eq!(s.players[ada].client.searching().map(|s| s.0), Some((at.x, at.z)));
    s.until(40, "a plan", |s| [ada, bob].iter().all(|p| s.players[*p].client.searched().contains(&(at.x, at.z))));
    s.run(30);
    for who in [ada, bob] {
        assert_eq!(s.players[who].client.searching(), None);
        let notes = &s.players[who].notes;
        assert!(notes.iter().any(|n| matches!(n, Note::Event(Event::Unlocked { .. }))), "{notes:?}");
    }
    // Who comes later is told what the team has searched.
    let cid = s.join("Cid", 0);
    s.until(20, "the news", |s| s.players[cid].client.searched().contains(&(at.x, at.z)));
}
