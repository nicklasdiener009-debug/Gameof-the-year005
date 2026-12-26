//! What players learn by doing.

mod common;

use common::*;
use ff_api::*;
use ff_base::STEPS_PER_SECOND;
use ff_content::Content;
use ff_world::World;
use std::sync::Arc;

const MINUTE: u32 = 60 * STEPS_PER_SECOND as u32;
const FIGHTING: usize = 0;
const BUILDING: usize = 2;

/// One thing done is a rank, and every skill is open from the first stage.
fn quick() -> Content {
    let mut c = easy_content(true);
    for n in 1..=5 {
        c.balance.insert(format!("skill_rank_{n}"), n);
    }
    c.skills.iter_mut().for_each(|s| s.stage = 1);
    c
}

fn number(g: &Game, id: &str) -> u8 {
    g.w.content().skills.iter().find(|s| s.id == id).unwrap_or_else(|| panic!("{id}")).number
}

fn learn(g: &Game, id: &str) -> PlayerCommand {
    PlayerCommand::SetSkill { skill: number(g, id), on: true }
}

fn give_back(g: &Game, id: &str) -> PlayerCommand {
    PlayerCommand::SetSkill { skill: number(g, id), on: false }
}

/// Makes something by hand so many times, one after the other.
fn work(g: &mut Game, times: u32) {
    let recipe = g.recipe("~peg");
    for _ in 0..times {
        g.act(PlayerCommand::CraftByHand { recipe, times: 1 });
        g.run(5);
    }
}

fn practice(g: &Game, branch: usize) -> u32 {
    g.w.learner(g.me).map_or(0, |l| l.practice[branch])
}

#[test]
fn work_by_hand_gives_a_rank_and_a_skill_that_is_kept_and_given_back() {
    let mut g = Game::new(quick());
    let bo = g.join("Bo", 0);
    assert_eq!(g.attempt(learn(&g, "sure_hands")), Err(Refusal::NotPossibleHere {}), "nothing done yet");
    g.w.take_events();
    work(&mut g, 1);
    let told: Vec<_> = g.w.take_events().into_iter().filter(|e| matches!(e, Event::Ranked { .. })).collect();
    let ranked = Event::Ranked { branch: BUILDING as u8, rank: 1 };
    assert_eq!(told, [ranked]);
    assert_eq!(g.attempt(learn(&g, "busy_bench")), Err(Refusal::NotPossibleHere {}), "the one before it is missing");
    assert_eq!(g.attempt(learn(&g, "steady_breath")), Err(Refusal::NotPossibleHere {}), "another branch");
    assert_eq!(g.attempt(PlayerCommand::SetSkill { skill: 99, on: true }), Err(Refusal::NoSuchThing {}));
    g.act(learn(&g, "sure_hands"));
    assert_eq!(g.attempt(learn(&g, "sure_hands")), Err(Refusal::Invalid {}));
    assert_eq!(g.attempt(learn(&g, "busy_bench")), Err(Refusal::NotPossibleHere {}), "one rank, one skill");
    work(&mut g, 1);
    g.act(learn(&g, "busy_bench"));
    assert_eq!(g.w.knack(g.me).hand_pct, 110 * 112 / 100);
    assert_eq!(g.w.knack(bo), Default::default(), "the other has learned nothing");

    let again = loaded(&g.w, &g.w.sections()).unwrap();
    assert!(again.sections() == g.w.sections());
    assert_eq!(again.knack(g.me), g.w.knack(g.me));

    assert_eq!(g.attempt(give_back(&g, "sure_hands")), Err(Refusal::NotPossibleHere {}), "the other rests on it");
    g.act(give_back(&g, "busy_bench"));
    g.act(give_back(&g, "sure_hands"));
    assert_eq!(g.w.knack(g.me), Default::default());
    assert_eq!(practice(&g, BUILDING), 2, "what was practised stays");
}

#[test]
fn a_minute_teaches_only_so_much() {
    let mut g = Game::new(easy_content(true));
    work(&mut g, 30);
    assert_eq!(practice(&g, BUILDING), 10);
    assert_eq!(practice(&g, FIGHTING), 0);
    g.run(MINUTE);
    work(&mut g, 3);
    assert_eq!(practice(&g, BUILDING), 13);
}

#[test]
fn nobody_has_more_skills_than_they_can_keep_and_later_ones_wait_for_their_stage() {
    let mut c = quick();
    c.balance.insert("skill_most".into(), 2);
    let master = c.skills.iter_mut().find(|s| s.id == "hod_carrier").unwrap();
    master.stage = 2;
    let mut g = Game::new(c);
    work(&mut g, 5);
    g.act(learn(&g, "sure_hands"));
    assert_eq!(g.attempt(learn(&g, "hod_carrier")), Err(Refusal::NotUnlocked {}));
    g.act(learn(&g, "busy_bench"));
    assert_eq!(g.attempt(learn(&g, "master_joiner")), Err(Refusal::NotPossibleHere {}));
}

#[test]
fn a_larger_bag_that_is_full_keeps_its_skill_also_when_the_trade_changes() {
    let mut g = Game::new(quick());
    work(&mut g, 2);
    let slots = |g: &Game| g.w.players().get(g.me).unwrap().bag.slots().len();
    let before = slots(&g);
    g.act(learn(&g, "sure_hands"));
    g.act(learn(&g, "hod_carrier"));
    assert_eq!(slots(&g), before * 11 / 10);
    g.act(PlayerCommand::ChooseTrades { first: Some(Trade::Porter {}), second: None });
    let both = slots(&g);
    assert!(both > before * 3 / 2, "{both}: the trade and the skill");
    g.act(PlayerCommand::ChooseTrades { first: None, second: None });
    assert_eq!(slots(&g), before * 11 / 10);

    let solid = g.w.content().items.iter().filter(|i| i.form == ff_content::Form::Solid && i.id != "peg");
    let solid: Vec<String> = solid.map(|i| i.id.clone()).take(before).collect();
    for id in &solid {
        g.conjure(&[id]);
    }
    assert_eq!(g.attempt(give_back(&g, "hod_carrier")), Err(Refusal::NoRoom {}));
}

#[test]
fn an_old_world_opens_with_other_ranks_and_gives_back_what_no_longer_fits() {
    let mut g = Game::new(quick());
    work(&mut g, 3);
    g.act(learn(&g, "sure_hands"));
    g.act(learn(&g, "busy_bench"));
    let mut c = quick();
    c.balance.insert("skill_rank_2".into(), 4);
    let later = World::from_sections(Arc::new(c), g.w.map().clone(), &g.w.sections()).unwrap();
    let learner = later.learner(g.me).unwrap();
    assert_eq!(learner.skills, [number(&g, "sure_hands")]);
    assert_eq!(learner.practice[BUILDING], 3);
}

#[test]
fn a_trip_teaches_by_its_length_and_one_that_is_turned_away_nothing() {
    let mut g = Game::new(easy_content(true));
    let bo = g.join("Bo", 0);
    let server = |command| Command::Server { command };
    let trip = |g: &mut Game, steps: u32| {
        act(&mut g.w, &server(ServerCommand::Depart { player: bo, home: 1, host: 2 })).unwrap();
        let trip = g.w.trips().unwrap().away(bo).unwrap().trip;
        g.run(steps);
        g.w = loaded(&g.w, &g.w.sections()).unwrap();
        act(&mut g.w, &server(ServerCommand::TripEnded { trip, goods: Default::default() })).unwrap();
        g.w.apply(&join("Bo", 0)).unwrap();
        g.w.learner(bo).map_or(vec![], |l| l.practice.clone())
    };
    assert_eq!(trip(&mut g, 30 * STEPS_PER_SECOND as u32), Vec::<u32>::new());
    assert_eq!(trip(&mut g, 3 * MINUTE), [8, 0, 0, 0, 16]);
}

/// Together the skills are worth about one trade, so that whoever has none is not left behind.
#[test]
fn all_skills_of_one_kind_together_stay_small() {
    let c = real_content();
    let all = c.skills.iter().fold(ff_content::Knack::default(), |all, s| all.and(&s.knack));
    assert!(all.walk_pct <= 115 && all.ride_pct <= 120 && all.breath_pct <= 115 && all.wall_pct <= 140, "{all:?}");
    assert!(all.bag_pct <= 130 && all.hand_pct <= 145 && all.knock_pct >= 75 && all.heal_pct <= 160, "{all:?}");
}
