//! A chest of the big map that somebody emptied stands open for everybody near it.

mod common;

use common::*;

#[test]
fn both_players_are_told_of_the_chest_that_one_of_them_emptied() {
    let mut s = Stage::with("chests", FAST, easy_content());
    let address = s.invitation();
    let ada = s.join_at(&address, "Ada", 0);
    let bo = s.join_at(&address, "Bo", 0);
    let at = s.map.blocks().spots[0].pos;
    assert!(s.players[ada].client.empty_chests().is_empty());

    // Ada walks south to it, Bo stays behind, too far off to be told.
    go(&mut s, ada, at.x);
    s.players[ada].client.send(walk(0, -127));
    s.until(60, "Ada near it", |s| s.players[ada].client.me().pos.z <= at.z + 500);
    s.players[ada].client.send(walk(0, 0));
    s.until(60, "Ada has the goods", |s| !s.players[ada].client.empty_chests().is_empty());
    assert!(s.players[bo].client.empty_chests().is_empty());

    // Bo comes into sight of it, stopping well short.
    go(&mut s, bo, at.x - 30_000);
    s.players[bo].client.send(walk(0, -127));
    s.until(60, "Bo hears of it", |s| !s.players[bo].client.empty_chests().is_empty());
    s.players[bo].client.send(walk(0, 0));
    for who in [ada, bo] {
        assert_eq!(s.players[who].client.empty_chests(), [at]);
    }
}
