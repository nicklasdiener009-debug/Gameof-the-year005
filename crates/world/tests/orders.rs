//! A team of two fills a trade contract from what its bench makes.

mod common;

use common::*;
use ff_api::{PlayerCommand, Refusal, TeamId};
use ff_world::Listed;

const BELL: u64 = 6000; // ticks: five minutes

#[test]
fn two_players_fill_an_order() {
    let mut g = Game::new(easy_content(true));
    let other = g.join("Bo", 0);
    g.conjure(&["barley", "oak_log", "braced_frame", "brick", "linen_cloth"]);
    g.conjure(&["plank", "peg", "iron_bar", "nail", "iron_strap", "timber_beam", "rope"]);
    let at = g.pos();
    let bench = g.place("shaping_bench", at.x, at.z + 7000, 0);
    let mill = g.place("horse_mill", at.x + 12_000, at.z + 7000, 0);
    let market = g.place("market_hall", at.x, at.z - 12_000, 0);
    g.connect("shaft_1", port(mill, 1), port(bench, 3));
    let plank = g.item("plank");
    g.w.list_goods(BELL, vec![Listed { item: plank, index: 110, last_load: 80, quota: 20 }]);
    g.run(120);
    let order = g.w.order(TeamId(0)).expect("posted").clone();
    assert_eq!((order.item, order.need, order.first, order.rate), (plank, 6, 3, 140));

    let deliver = |amount| PlayerCommand::DeliverOrder { market, item: plank, amount };
    assert_eq!(g.attempt(deliver(3)), Err(Refusal::NotPossibleHere {}), "not taken yet");
    g.walk(at.x, at.z - 4_500);
    g.act(PlayerCommand::AcceptOrder { market, item: plank });
    let held = g.has("plank");
    assert!(held >= 3);
    assert_eq!(g.attempt(deliver(3)), Err(Refusal::NotEnoughItems {}), "old stock doesn't count");

    let feed = |g: &mut Game| {
        g.walk(at.x + 8_000, at.z - 1_000);
        let (barley, log) = (g.item("barley"), g.item("oak_log"));
        g.act(PlayerCommand::Put { entity: mill, item: barley, amount: 40 });
        g.walk(at.x, at.z - 1_000);
        g.act(PlayerCommand::Put { entity: bench, item: log, amount: 40 });
        g.walk(at.x, at.z - 4_500);
    };
    g.act(PlayerCommand::SetRecipe { entity: bench, recipe: Some(g.recipe("plank")) });
    feed(&mut g);
    g.run(60 * 60);
    g.act(deliver(3));
    assert_eq!(g.w.order(TeamId(0)).unwrap().delivered, 3);

    // Saved and loaded in the middle, the order is the same.
    let again = loaded(&g.w, &g.w.sections()).unwrap();
    assert_eq!(again.order(TeamId(0)), g.w.order(TeamId(0)));

    // The second half: the other player brings the rest.
    while g.w.tick() % BELL < BELL / 2 + 20 {
        g.run(60);
    }
    feed(&mut g);
    g.run(60 * 40);
    let rest = PlayerCommand::DeliverOrder { market, item: plank, amount: 3 };
    let bo_has_none = g.try_as(other, rest.clone());
    assert!(matches!(bo_has_none, Err(Refusal::TooFar {} | Refusal::NotEnoughItems {})), "{bo_has_none:?}");
    let coins = g.w.progress().team(TeamId(0)).unwrap().coins();
    g.act(rest);
    let value = u64::from(g.w.content().item(plank).unwrap().value);
    assert_eq!(g.w.progress().team(TeamId(0)).unwrap().coins(), coins + 6 * value * 140 / 100);
    g.assert_balanced();
}
