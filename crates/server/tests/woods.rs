//! A tree that one player fells is down for the other too, and for whoever comes later.

mod common;

use common::*;
use ff_api::PlayerCommand;
use ff_terrain::Map;

#[test]
fn a_tree_falls_for_both_players() {
    let content = easy_content();
    let mut map = Map::test_map(&content);
    let start = map.start(ff_api::TeamId(0));
    let at = map.land().on_ground(start.x, start.z + 3000);
    map.plant("dead_tree", at.x, at.z);
    let mut s = Stage::on("woods", FAST, content, map);
    let address = s.invitation();
    let ada = s.join_at(&address, "Ada", 0);
    let bo = s.join_at(&address, "Bo", 0);
    s.run(30);
    assert!(s.players[bo].client.fallen().is_empty());
    s.players[ada].client.send(PlayerCommand::Chop { at });
    let foot = (at.x, at.y, at.z);
    for who in [ada, bo] {
        s.until(60 * 10, "it is down", |s| s.players[who].client.fallen().contains_key(&foot));
    }
    // Nothing is in the way of Bo there any more, neither here nor on the server.
    go(&mut s, bo, at.x);
    s.players[bo].client.send(walk(0, 127));
    s.until(60 * 10, "Bo walks over it", |s| s.players[bo].client.me().pos.z > at.z + 1000);
    s.players[bo].client.send(walk(0, 0));
    let cy = s.join_at(&address, "Cy", 0);
    s.until(60, "Cy knows", |s| s.players[cy].client.fallen().contains_key(&foot));
}
