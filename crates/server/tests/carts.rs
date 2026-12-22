//! Horse carts on a real server: their team sees them drive smoothly, strangers see only
//! what is near, and they go on bringing goods while everybody is away.

mod common;

use common::*;
use ff_api::*;
use ff_net::relay::{Relay, AWFUL};
use std::time::Duration;

fn inside(s: &Stage, yard: EntityId) -> u32 {
    let world = &s.server().game().world;
    let view = world.factory().view(&s.content, yard).unwrap();
    view.inside.iter().map(|s| s.amount).sum()
}

#[test]
fn a_team_sees_its_carts_and_they_go_on_without_it() {
    let mut s = Stage::new("carts", FAST);
    let ada = s.join("Ada", 0);
    let ben = s.join("Ben", 0);
    let at = s.players[ada].client.me().pos;
    let [mine, home] = two_yards(&mut s, ada);
    go(&mut s, ada, at.x);
    let set = there_and_back(mine, home);
    let empty = PlayerCommand::SetRoute { route: None, stops: vec![] };
    assert!(s.players[ada].client.can(&set).is_ok() && s.players[ada].client.can(&empty).is_err());
    s.act(ada, set);
    s.until(20, "route", |s| [ada, ben].iter().all(|p| s.players[*p].client.routes().len() == 1));
    let route = *s.players[ben].client.routes().keys().next().unwrap();
    s.conjure(ada, &["goods_cart", "rope", "plank", "plank"]);
    let assign = PlayerCommand::AssignCart { route, kind: s.content.find_transport("cart").unwrap() };
    assert!(s.players[ada].client.can(&assign).is_ok());
    s.act(ada, assign);
    go(&mut s, ada, at.x - 14_000);
    let planks = s.players[ada].has("plank");
    let put = s.players[ada].put(mine, "plank", planks);
    s.act(ada, put);

    // Both see it leave, drive evenly and arrive.
    let cart = |s: &Stage, p: usize| s.players[p].client.carts().first().cloned();
    s.until(200, "cart", |s| [ada, ben].iter().all(|p| cart(s, *p).is_some_and(|c| c.speed > 0.0)));
    // 3 m/s for 5 s.
    let smooth = |s: &mut Stage, who: &[usize]| {
        let mut before: Vec<_> = who.iter().map(|p| cart(s, *p).unwrap()).collect();
        let mut far = vec![0.0f64; who.len()];
        for _ in 0..60 * 5 {
            s.run(1);
            for (n, p) in who.iter().enumerate() {
                let now = cart(s, *p).unwrap();
                let step = (now.feet[0] - before[n].feet[0]).hypot(now.feet[2] - before[n].feet[2]);
                assert!(step < 200.0, "{step} mm in one frame");
                far[n] += step;
                assert_eq!(now.trip.as_ref().unwrap().luggage[0].1, planks);
                before[n] = now;
            }
        }
        assert!(far.iter().all(|f| (13_000.0..17_000.0).contains(f)), "{far:?}");
    };
    smooth(&mut s, &[ada, ben]);

    // Ben drops out and comes back over an awful line, at the pace of a real clock.
    s.players.pop();
    s.run(30);
    let relay = Relay::start(s.server().address(), AWFUL, 5);
    let secret = s.server().invitation().split_once('#').unwrap().1.to_string();
    s.pace = REAL;
    let ben = s.join_at(&format!("{}#{secret}", relay.address), "Ben", 0);
    s.until(10, "cart again", |s| cart(s, ben).is_some_and(|c| c.speed > 0.0));
    s.run(60);
    smooth(&mut s, &[ada, ben]);
    s.pace = FAST;
    s.players.pop();
    s.until(200, "home", |s| inside(s, home) == planks);
    s.until(20, "empty", |s| cart(s, ada).unwrap().trip.unwrap().luggage.is_empty());

    // Everybody is gone, and the cart brings the next load.
    let more = 60;
    s.conjure(ada, &["plank"]);
    let put = s.players[ada].put(mine, "plank", more);
    s.act(ada, put);
    s.players.clear();
    s.pace = Duration::ZERO;
    s.until(400, "more", |s| inside(s, home) == planks + more);
    let world = &s.server().game().world;
    assert!(world.players().all().all(|(_, p)| !p.here));
    assert_eq!(world.imbalance(), []);
}

#[test]
fn strangers_see_a_cart_but_not_where_it_goes() {
    let mut s = Stage::new("strangers", FAST);
    let ada = s.join("Ada", 0);
    let at = s.players[ada].client.me().pos;
    let [mine, home] = two_yards(&mut s, ada);
    s.act(ada, there_and_back(mine, home));
    let route = s.server().game().world.carts().routes().next().unwrap().0;
    s.conjure(ada, &["goods_cart", "rope"]);
    s.act(ada, PlayerCommand::AssignCart { route, kind: s.content.find_transport("cart").unwrap() });
    // Eve begins far away, and walks there.
    let eve = s.join("Eve", 1);
    s.run(30);
    assert_eq!((s.players[eve].client.carts().len(), s.players[eve].client.routes().len()), (0, 0));
    go(&mut s, eve, at.x);
    s.until(300, "cart", |s| s.players[eve].client.carts().iter().any(|c| c.speed > 0.0));
    let cart = s.players[eve].client.carts()[0].clone();
    assert!(cart.trip.is_none() && s.players[eve].client.routes().is_empty());
    let command = PlayerCommand::Remove { entity: cart.entity };
    assert_eq!(s.players[eve].client.can(&command), Err(Refusal::NotYours {}));
    assert_eq!(s.attempt(eve, command), Err(Refusal::NotYours {}));
}
