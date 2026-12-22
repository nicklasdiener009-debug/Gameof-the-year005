//! The other bad-line tests run on lines that keep the game's clock. This one keeps real QUIC
//! over a bad and cut line in the server's tests. It asserts only what is true at the end,
//! however slow the machine is.

mod common;

use common::*;
use ff_client_core::State;
use ff_net::relay::{Relay, MOBILE};
use std::sync::atomic::Ordering;

#[test]
fn a_cut_line_over_the_real_network() {
    let mut s = Stage::new("real-line", REAL);
    let relay = Relay::start(s.server().address(), MOBILE, 7);
    let secret = s.server().invitation().split_once('#').unwrap().1.to_string();
    let ada = s.join_at(&format!("{}#{secret}", relay.address), "Ada", 0);
    s.conjure(ada, &["plank", "peg", "nail"]);
    let at = s.players[ada].client.me().pos;
    let chest = s.players[ada].placing("chest", at.x + 4000, at.z);
    let chest = s.build(ada, chest);

    relay.switches.cut.store(true, Ordering::Relaxed);
    let put = s.players[ada].put(chest, "nail", 5);
    let ticket = s.players[ada].client.send(put);
    s.until(40, "broken line", |s| *s.players[ada].client.state() != State::Playing);
    relay.switches.cut.store(false, Ordering::Relaxed);
    s.until(60, "answer", |s| s.players[ada].answer(ticket).is_some());

    assert_eq!(s.players[ada].answer(ticket), Some(Ok(())), "done once after coming back");
    s.until(30, "nails", |s| s.players[ada].inside(chest, "nail") == 5);
    assert_eq!(s.players[ada].client.differences(), 0);
}
