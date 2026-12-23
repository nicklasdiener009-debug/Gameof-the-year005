//! A team of two fills a trade contract from what its bench makes.

mod common;

use common::*;
use ff_api::{PlayerCommand, Refusal, TeamId};

const BELL: u64 = 24_000; // ticks: the market's bell of twenty minutes

#[test]
fn two_players_fill_an_order() {
    // Of the market's goods only planks can be made here, so they are what is ordered.
    let mut c = easy_content(true);
    let no: Vec<_> = ["brick", "rope", "gearbox"].iter().filter_map(|i| c.find_item(i)).collect();
    c.recipes.iter_mut().for_each(|r| r.outputs.retain(|(i, _)| !no.contains(i)));
    c.machines.iter_mut().filter(|m| m.id == "market_hall").for_each(|m| m.build_cost.clear());
    let mut g = Game::new(c);
    let other = g.join("Bo", 0);
    g.conjure(&["barley", "oak_log"]);
    g.conjure(&["plank", "peg", "iron_bar", "nail", "iron_strap", "timber_beam", "rope"]);
    let at = g.pos();
    let bench = g.place("shaping_bench", at.x, at.z + 7000, 0);
    let mill = g.place("horse_mill", at.x + 12_000, at.z + 7000, 0);
    let market = g.place("market_hall", at.x, at.z - 12_000, 0);
    g.connect("shaft_1", port(mill, 1), port(bench, 3));
    let plank = g.item("plank");
    g.run(120);
    let order = g.w.order(TeamId(0)).expect("posted").clone();
    assert_eq!((order.item, order.need, order.first, order.rate), (plank, 37, 19, 130));

    let deliver = |amount| PlayerCommand::DeliverOrder { market, item: plank, amount };
    assert_eq!(g.attempt(deliver(19)), Err(Refusal::NotPossibleHere {}), "not taken yet");
    g.walk(at.x, at.z - 4_500);
    g.act(PlayerCommand::AcceptOrder { market, item: plank });
    let held = g.has("plank");
    assert!(held >= 19);
    assert_eq!(g.attempt(deliver(19)), Err(Refusal::NotEnoughItems {}), "old stock doesn't count");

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
    g.run(60 * 180);
    g.act(deliver(19));
    assert_eq!(g.w.order(TeamId(0)).unwrap().delivered, 19);

    // Saved and loaded in the middle, the order is the same.
    let again = loaded(&g.w, &g.w.sections()).unwrap();
    assert_eq!(again.order(TeamId(0)), g.w.order(TeamId(0)));

    // The second half: the other player brings the rest.
    while g.w.tick() % BELL < BELL / 2 + 20 {
        g.run(60);
    }
    feed(&mut g);
    g.run(60 * 180);
    let rest = PlayerCommand::DeliverOrder { market, item: plank, amount: 18 };
    let bo_has_none = g.try_as(other, rest.clone());
    assert!(matches!(bo_has_none, Err(Refusal::TooFar {} | Refusal::NotEnoughItems {})), "{bo_has_none:?}");
    let coins = g.w.progress().team(TeamId(0)).unwrap().coins();
    g.act(rest);
    let value = u64::from(g.w.content().item(plank).unwrap().value);
    assert_eq!(g.w.progress().team(TeamId(0)).unwrap().coins(), coins + 37 * value * 130 / 100);
    g.assert_balanced();
}
