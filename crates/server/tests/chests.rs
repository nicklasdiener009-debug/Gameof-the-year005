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

/// One leads goods in, the other takes the keepsakes out and pays with them.
#[test]
fn a_keepsake_house_serves_the_whole_team() {
    let mut content = easy_content();
    content.balance.insert("keepsake_worth".into(), 20);
    let mut s = Stage::with("keepsakes", FAST, content);
    let (ada, bob) = (s.join("Ada", 0), s.join("Bob", 0));
    let at = s.players[ada].client.me().pos;
    s.conjure(ada, &["braced_frame", "brick", "linen_cloth", "plank"]);
    s.conjure(bob, &["plank", "cut_stone"]);
    let house = s.players[ada].placing("keepsake_house", at.x, at.z + 7000);
    let house = s.build(ada, house);
    for who in [ada, bob] {
        let put = s.players[who].put(house, "plank", 100);
        s.act(who, put);
    }
    s.until(120, "keepsakes", |s| [ada, bob].iter().all(|p| s.players[*p].inside(house, "keepsake") == 10));
    s.assert_mirrors(ada, 1);
    s.assert_mirrors(bob, 1);
    let item = s.players[bob].item("keepsake");
    s.act(bob, ff_api::PlayerCommand::Take { entity: house, item, amount: 10 });
    let dial = s.players[bob].placing("sundial", at.x + 3000, at.z - 3000);
    s.build(bob, dial);
    assert_eq!(s.players[bob].has("keepsake"), 0);
}
