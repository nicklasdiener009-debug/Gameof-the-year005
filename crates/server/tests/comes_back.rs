//! What changed while the line was broken is right again when it is back.

mod common;

use common::*;
use ff_api::{EntityId, PlayerCommand};
use ff_client_core::State;
use ff_server::Options;
use std::time::Duration;

/// Ada has a chest with three pegs. The server goes and comes back at the same address, and
/// others play, before Ada's game notices anything. Then Ada is the last player.
fn while_ada_is_away(name: &str, others: impl FnOnce(&mut Stage, EntityId)) -> (Stage, EntityId) {
    let mut s = Stage::new(name, FAST);
    let ada = s.join("Ada", 0);
    s.conjure(ada, &["plank", "peg"]);
    let at = s.players[ada].client.me().pos;
    let place = s.players[ada].placing("chest", at.x + 4000, at.z);
    let chest = s.build(ada, place);
    let put = s.players[ada].put(chest, "peg", 3);
    s.act(ada, put);
    s.run(150);
    assert_eq!(s.players[ada].inside(chest, "peg"), 3);

    let address = s.server().address();
    s.server.take();
    std::thread::sleep(Duration::from_millis(300));
    s.start(Options { listen: address, ..Options::default() });
    let sleeping = s.players.remove(0);
    others(&mut s, chest);
    s.players.push(sleeping);
    (s, chest)
}

#[test]
fn a_friend_took_something_meanwhile() {
    let (mut s, chest) = while_ada_is_away("friend", |s, chest| {
        let bob = s.join("Bob", 0);
        let peg = s.players[bob].item("peg");
        s.act(bob, PlayerCommand::Take { entity: chest, item: peg, amount: 3 });
    });
    s.until(30, "the taken pegs are gone for Ada too", |s| {
        let ada = &s.players[1];
        ada.client.machine(chest).is_some() && ada.inside(chest, "peg") == 0
    });
    s.assert_mirrors(1, 1);
}

/// Then the site is sent to nobody any more, and nobody says so: the old copy has to go.
#[test]
fn another_team_built_there_meanwhile() {
    let (mut s, chest) = while_ada_is_away("other", |s, _| {
        let eve = s.join("Eve", 2);
        s.conjure(eve, &["plank", "peg"]);
        let at = s.players[eve].client.me().pos;
        let place = s.players[eve].placing("chest", at.x - 4000, at.z);
        s.build(eve, place);
    });
    s.until(30, "Ada sees the new chest", |s| s.players[1].client.building().all().count() == 2);
    s.run(60);
    let ada = &s.players[1].client;
    assert_eq!((ada.state(), ada.mirrors().len()), (&State::Playing, 0));
    assert_eq!(ada.machine(chest), None);
}
