//! Trades, meals and drinks.

mod common;

use common::*;
use ff_api::*;
use ff_base::STEPS_PER_SECOND;
use ff_content::Content;

fn content() -> Content {
    let mut c = easy_content(true);
    c.balance.insert("fare_minutes".into(), 1);
    c
}

fn choose(first: Option<Trade>, second: Option<Trade>) -> PlayerCommand {
    PlayerCommand::ChooseTrades { first, second }
}

#[test]
fn two_trades_change_the_bag_and_the_pace_and_are_saved() {
    let mut g = Game::new(content());
    let bo = g.join("Bo", 0);
    let slots = |g: &Game| g.w.players().get(g.me).unwrap().bag.slots().len();
    let before = slots(&g);
    let porter = Some(Trade::Porter {});
    assert_eq!(g.attempt(choose(porter, porter)), Err(Refusal::Invalid {}));
    g.act(choose(Some(Trade::Scout {}), porter));
    assert_eq!(slots(&g), before * 3 / 2);
    assert_eq!(g.w.knack(g.me).walk_pct, 112);
    assert_eq!(g.w.knack(g.me).breath_pct, 85);
    assert_eq!(g.attempt(choose(porter, Some(Trade::Scout {}))), Err(Refusal::Invalid {}));

    // The scout gets further than the other in the same time.
    let start = |g: &Game, p| g.w.players().get(p).unwrap().pos;
    let (a, b) = (start(&g, g.me), start(&g, bo));
    let walk =
        PlayerCommand::Move { right: Axis::default(), forward: Axis::new(127), turn: 0, jump: false, sprint: false };
    g.act(walk.clone());
    g.try_as(bo, walk).unwrap();
    g.run(120);
    let (mine, theirs) = (start(&g, g.me).z - a.z, start(&g, bo).z - b.z);
    assert!(mine * 100 > theirs * 108, "{mine} {theirs}");

    let again = loaded(&g.w, &g.w.sections()).unwrap();
    assert!(again.sections() == g.w.sections());
    assert_eq!(again.knack(g.me), g.w.knack(g.me));
}

#[test]
fn a_bag_that_holds_too_much_keeps_its_porter() {
    let mut g = Game::new(content());
    g.act(choose(Some(Trade::Porter {}), None));
    let solid: Vec<String> = (g.w.content().items.iter())
        .filter(|i| i.form == ff_content::Form::Solid)
        .map(|i| i.id.clone())
        .take(41)
        .collect();
    for id in &solid {
        g.conjure(&[id]);
    }
    assert_eq!(g.attempt(choose(None, None)), Err(Refusal::NoRoom {}));
}

#[test]
fn a_meal_and_a_drink_are_used_up_and_wear_off() {
    let mut g = Game::new(content());
    let bread = g.item("barley_bread");
    assert_eq!(g.attempt(PlayerCommand::Eat { item: bread }), Err(Refusal::NotEnoughItems {}));
    let plank = g.item("plank");
    assert_eq!(g.attempt(PlayerCommand::Eat { item: plank }), Err(Refusal::NotPossibleHere {}));
    g.conjure(&["barley_bread", "strong_ale"]);
    let had = g.has("barley_bread");
    g.act(PlayerCommand::Eat { item: bread });
    g.act(PlayerCommand::Eat { item: g.item("strong_ale") });
    assert_eq!(g.has("barley_bread"), had - 1);
    let k = g.w.knack(g.me);
    assert_eq!((k.breath_pct, k.heal_pct, k.knock_pct), (108, 75, 75));
    g.assert_balanced();
    let again = loaded(&g.w, &g.w.sections()).unwrap();
    assert!(again.sections() == g.w.sections());
    g.run(61 * STEPS_PER_SECOND as u32);
    assert_eq!(g.w.knack(g.me), Default::default());
}
