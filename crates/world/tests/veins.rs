//! Working a vein with fire and water, and hunting for its heart.

mod common;

use common::*;
use ff_api::*;
use ff_base::Pos;

fn signs(g: &mut Game) -> Vec<VeinSign> {
    let vein = |e| match e {
        Event::Vein { sign, .. } => Some(sign),
        _ => None,
    };
    g.w.take_events().into_iter().filter_map(vein).collect()
}

/// At the iron, with a fire that has just been lit.
fn burning() -> (Game, EntityId, Pos) {
    let mut g = Game::new(easy_content(true));
    let (_, at) = g.deposit(g.item("iron_ore")).unwrap();
    g.conjure(&["oak_log", "plank", "peg"]);
    g.walk(at.x, at.z - 5000);
    signs(&mut g);
    let fire = g.place("fire_stack", at.x, at.z - 2000, 0);
    assert_eq!(signs(&mut g), [VeinSign::Lit {}]);
    (g, fire, at)
}

fn lying(g: &Game, item: &str) -> u32 {
    g.w.parcels().values().filter_map(|p| p.items.get(&g.item(item))).sum()
}

#[test]
fn water_on_glowing_rock_bursts_it_and_the_wrong_moment_gives_less() {
    let (mut g, fire, at) = burning();
    let rich = u32::from(g.w.map().deposit(g.deposit(g.item("iron_ore")).unwrap().0).unwrap().purity_pct);
    g.run(60 * 46);
    assert_eq!(signs(&mut g), [VeinSign::Glows {}]);
    let stranger = g.join("Bob", 1);
    assert!(g.try_as(stranger, PlayerCommand::Quench { fire }).is_err());
    g.walk(at.x, at.z - 14_000);
    assert_eq!(g.attempt(PlayerCommand::Quench { fire }), Err(Refusal::TooFar {}));
    g.walk(at.x, at.z - 4000);
    g.act(PlayerCommand::Quench { fire });
    let item = g.item("iron_ore");
    let full = 60 * rich / 100;
    assert!(signs(&mut g).contains(&VeinSign::Cracked { item, amount: full }));
    assert_eq!(lying(&g, "iron_ore"), full);
    assert_eq!(g.attempt(PlayerCommand::Quench { fire }), Err(Refusal::NoSuchThing {}));
    g.assert_balanced();

    // Too early.
    let fire = g.place("fire_stack", at.x, at.z - 2000, 0);
    g.run(60 * 20);
    assert_eq!(g.attempt(PlayerCommand::Quench { fire }), Err(Refusal::Busy {}), "cold rock");
    g.run(60 * 5);
    g.act(PlayerCommand::Quench { fire });
    assert_eq!(lying(&g, "iron_ore"), full + full * 40 / 100);
    // Nobody looks after this one.
    g.place("fire_stack", at.x, at.z - 2000, 0);
    g.run(60 * 110);
    assert_eq!(lying(&g, "iron_ore"), full + full * 40 / 100 + full * 15 / 100);
    g.assert_balanced();
}

#[test]
fn fires_burn_only_at_rock_and_only_a_few_at_once() {
    let (mut g, fire, at) = burning();
    for n in 1..3 {
        g.place("fire_stack", at.x + n * 2500, at.z - 2000, 0);
    }
    assert_eq!(g.try_place("fire_stack", at.x - 2500, at.z - 2000, 0), Err(Refusal::NoRoom {}));
    // Taken away before it has done anything: nothing comes of it.
    g.act(PlayerCommand::Remove { entity: fire });
    g.run(60 * 2);
    assert_eq!(g.attempt(PlayerCommand::Quench { fire }), Err(Refusal::NoSuchThing {}));
    let (_, clay) = g.deposit(g.item("clay")).unwrap();
    g.walk(clay.x, clay.z - 5000);
    assert_eq!(g.try_place("sounding_stake", clay.x, clay.z - 2000, 0), Err(Refusal::NotPossibleHere {}));
}

#[test]
fn stakes_lead_to_the_heart_of_the_vein() {
    let mut g = Game::new(easy_content(true));
    let (vein, at) = g.deposit(g.item("iron_ore")).unwrap();
    let heart = g.w.heart(vein, 0);
    assert!((4000..=18_000).contains(&Pos { y: at.y, ..heart }.distance(at)), "{heart:?} {at:?}");
    g.conjure(&["oak_log", "plank", "peg"]);
    g.walk(heart.x, heart.z - 6000);
    signs(&mut g);
    g.place("sounding_stake", heart.x, heart.z - 5000, 0);
    g.run(60 * 4);
    assert_eq!(signs(&mut g), [VeinSign::Rings { metres: 5 }]);
    g.place("sounding_stake", heart.x + 500, heart.z, 0);

    // A save in the middle of it goes on the same.
    let mut again = Game { w: loaded(&g.w, &g.w.sections()).unwrap(), me: g.me };
    for g in [&mut g, &mut again] {
        g.run(60 * 4);
        let item = g.item("iron_ore");
        assert!(matches!(signs(g)[..], [VeinSign::Heart { item: i, amount }] if i == item && amount >= 75));
        assert_eq!(g.w.hearts_found(vein), 1);
    }
    assert_eq!(g.w.sections(), again.w.sections());
    // There is no new one for a while.
    g.place("sounding_stake", heart.x + 500, heart.z, 0);
    g.run(60 * 4);
    assert_eq!(signs(&mut g), [VeinSign::Silent {}]);
    g.assert_balanced();
}

/// Until the next second a stack that was taken away is still among the fires, in a save as well.
#[test]
fn a_save_right_after_a_fire_was_taken_away_is_the_same_world() {
    let (mut g, fire, _) = burning();
    g.run(61);
    g.act(PlayerCommand::Remove { entity: fire });
    let saved = g.w.sections();
    let mut back = loaded(&g.w, &saved).unwrap();
    assert!(back.sections() == saved);
    for _ in 0..120 {
        g.w.advance();
        back.advance();
    }
    assert!(back.sections() == g.w.sections());
}

#[test]
fn a_fire_is_no_gate() {
    let (mut g, fire, _) = burning();
    g.run(60 * 70);
    assert!(g.attempt(PlayerCommand::Release { entity: fire }).is_err());
    assert!(g.w.parcels().is_empty());
}
