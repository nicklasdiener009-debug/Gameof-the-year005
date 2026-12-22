//! Day and weather are worked out from the tick that a client draws (`crates/weather`). So players must
//! draw nearly the same tick, whoever joins later or has a bad line.

mod common;

use common::*;
use ff_net::relay::{Relay, MOBILE};

#[test]
fn a_late_player_on_a_bad_line_has_the_same_moment() {
    let mut s = Stage::new("same-sky", REAL);
    let ada = s.join("Ada", 0);
    s.run(300);
    let relay = Relay::start(s.server().address(), MOBILE, 5);
    let secret = s.server().invitation().split_once('#').unwrap().1.to_string();
    let bob = s.join_at(&format!("{}#{secret}", relay.address), "Bob", 1);
    s.run(240);
    let tick = |n: usize| s.players[n].client.moment().0;
    assert!(tick(ada) > 100, "Ada has played a while: {}", tick(ada));
    // Half a second of rain or sun is nothing that anybody could see.
    assert!(tick(ada).abs_diff(tick(bob)) <= 10, "{} and {}", tick(ada), tick(bob));
}
