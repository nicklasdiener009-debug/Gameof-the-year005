//! What changed while the line was broken is right again when it is back.

mod common;

use common::*;
use ff_api::PlayerCommand;
use ff_server::Options;
use std::time::Duration;

#[test]
fn a_site_that_others_built_on_meanwhile() {
    let mut s = Stage::new("meanwhile", FAST);
    let ada = s.join("Ada", 0);
    s.conjure(ada, &["plank", "peg"]);
    let at = s.players[ada].client.me().pos;
    let place = s.players[ada].placing("chest", at.x + 4000, at.z);
    let chest = s.build(ada, place);
    let put = s.players[ada].put(chest, "peg", 3);
    s.act(ada, put);
    s.run(150);
    assert_eq!(s.players[ada].inside(chest, "peg"), 3);

    // The server goes, and comes back at the same address. Ada's game notices nothing yet.
    let address = s.server().address();
    s.server.take();
    std::thread::sleep(Duration::from_millis(300));
    s.start(Options { listen: address, ..Options::default() });
    let sleeping = s.players.remove(0);
    let bob = s.join("Bob", 0);
    let peg = s.players[bob].item("peg");
    s.act(bob, PlayerCommand::Take { entity: chest, item: peg, amount: 3 });

    s.players.push(sleeping);
    s.until(30, "the taken pegs are gone for Ada too", |s| {
        let ada = &s.players[1];
        ada.client.machine(chest).is_some() && ada.inside(chest, "peg") == 0
    });
    s.assert_mirrors(1, 1);
}
