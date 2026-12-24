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
    let view = again.market_view(TeamId(0));
    assert_eq!(view, g.w.market_view(TeamId(0)));
    assert_eq!(view.goods.iter().find(|g| g.item == plank).unwrap().fresh, 0);
    assert_eq!(again.sections(), g.w.sections());
    g.w = again;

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

#[test]
fn a_belt_sells_at_the_door_and_shares_the_bag_allowance() {
    let mut c = easy_content(true);
    c.machines.iter_mut().filter(|m| m.id == "market_hall").for_each(|m| m.build_cost.clear());
    let mut g = Game::new(c);
    g.conjure(&["plank", "peg", "rope", "iron_bar", "nail", "iron_strap", "timber_beam"]);
    let at = g.pos();
    let chest = g.place("chest", at.x, at.z - 4500, 0);
    let hall = g.place("market_hall", at.x, at.z + 11000, 0);
    let belt = g.connect("belt_1", port(chest, 1), port(hall, 0));
    let item = g.item("plank");
    let left = g.w.market_view(TeamId(0)).full_left;
    g.act(PlayerCommand::Put { entity: chest, item, amount: 6 });
    g.run(1);
    assert_eq!(g.w.market_view(TeamId(0)).full_left, left);
    g.run(60 * 30);
    assert!(g.w.factory().belt_items(belt).is_empty());
    assert_eq!(g.w.progress().team(TeamId(0)).unwrap().coins(), 6);
    g.act(PlayerCommand::Sell { market: hall, item, amount: 4 });
    assert_eq!(g.w.market_view(TeamId(0)).full_left, left - 10);
    g.assert_balanced();
}

#[test]
fn two_empty_bells_raise_both_the_bid_and_the_requested_load() {
    let mut c = easy_content(true);
    c.machines.iter_mut().filter(|m| m.id == "market_hall").for_each(|m| m.build_cost.clear());
    let mut g = Game::new(c);
    let at = g.pos();
    g.place("market_hall", at.x + 10_000, at.z, 0);
    let team = TeamId(0);
    let ours = g.w.port(team).unwrap();
    let theirs = g.w.port(TeamId(1)).unwrap();
    assert_eq!((ours.import.0, theirs.import.0), (theirs.export.0, ours.export.0));
    assert!(ours.import.1 <= theirs.export.1 && theirs.import.1 <= ours.export.1);
    g.run((BELL * 2 * ff_base::STEPS_PER_TICK) as u32);
    let order = g.w.order(team).unwrap();
    let bid = g.w.market_view(team).goods.into_iter().find(|g| g.item == order.item).unwrap();
    assert_eq!((bid.percent, order.rate), (120, 170));
    let hourly = if order.item == g.item("brick") {
        700
    } else if order.item == g.item("plank") {
        400
    } else {
        200
    };
    let normal = hourly - hourly * 2 / 3;
    assert_eq!(order.quota, (normal * 125u64).div_ceil(100));
}

#[test]
fn retiring_a_listing_compensates_a_legacy_partial_order_once() {
    use ff_base::{Section, Wire};
    use ff_economy::orders::{Candidate, Seat, Terms};
    let g = Game::new(easy_content(true));
    let team = TeamId(0);
    // A previous catalogue also listed pegs. Its section predates the wharf.
    let peg = g.item("peg");
    let terms = Terms::load(g.w.content()).unwrap();
    let mut seat = Seat::default();
    let good = Candidate {
        item: peg,
        family: g.w.content().find_machine("shaping_bench").unwrap(),
        index: 120,
        last_load: 10,
        quota: 100,
        value: 2,
    };
    assert!(seat.post(&terms, 0, 1, 100, &[good]));
    seat.accept(true).unwrap();
    seat.made(&terms, peg, Some(good.family), 7);
    seat.deliver(0, 7, false).unwrap();
    let mut bytes = Vec::new();
    1u32.put(&mut bytes);
    team.put(&mut bytes);
    seat.write(&mut bytes);
    let mut sections = g.w.sections();
    sections.push(Section { id: 21, instance: 0, version: 1, bytes });
    let once = loaded(&g.w, &sections).unwrap();
    assert!(once.order(team).is_none());
    assert_eq!(once.progress().team(team).unwrap().coins(), 14);
    let twice = loaded(&once, &once.sections()).unwrap();
    assert_eq!(once.sections(), twice.sections());
}
