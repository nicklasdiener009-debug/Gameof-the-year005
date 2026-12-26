//! The strays that walk at night: they come for who is outside, light keeps them away, and they can be struck down.

mod common;

use common::*;
use ff_api::*;
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_combat::{maths, Field, POWER};

/// Ada and Bo of one team, in a night that has always been there, with one stray at most and nothing to wait for.
fn night(more: &[(&str, i64)]) -> (Game, PlayerId) {
    let mut c = easy_content(true);
    let ours = [
        ("stray_dark_permille", 0),
        ("stray_first_played_minutes", 0),
        ("stray_every_seconds", 1),
        ("stray_most_per_player", 1),
        ("stray_blocks_of_ten", 0),
    ];
    for (id, value) in ours.iter().chain(more) {
        assert!(c.balance.insert((*id).into(), *value).is_some(), "{id} is not in the balance files");
    }
    let mut g = Game::new(c);
    let bo = g.join("Bo", 0);
    (g, bo)
}

fn strays(g: &Game) -> Vec<(PlayerId, Pos)> {
    g.w.guards().filter(|(id, ..)| (STRAYS..BASE_GUARDS).contains(&id.0)).map(|(id, pos, _)| (id, pos)).collect()
}

fn flat(a: Pos, b: Pos) -> f64 {
    f64::from(a.x - b.x).hypot(f64::from(a.z - b.z))
}

fn until(g: &mut Game, seconds: u64, what: &str, mut done: impl FnMut(&Game) -> bool) {
    for _ in 0..seconds * STEPS_PER_SECOND {
        if done(g) {
            return;
        }
        g.run(1);
    }
    panic!("{what}: {:?} at {:?}", strays(g), g.pos());
}

/// The world goes on in the same way after it was saved and loaded here.
fn same_after_loading(g: &mut Game, steps: u32) {
    let mut again = loaded(&g.w, &g.w.sections()).unwrap();
    for _ in 0..steps {
        again.advance();
        g.w.advance();
    }
    assert_eq!(again.sections(), g.w.sections());
}

#[test]
fn one_comes_out_of_the_dark_and_strikes_down_who_stands_there() {
    let (mut g, _) = night(&[]);
    let (me, home) = (g.me, g.pos());
    let bag = g.w.players().get(me).unwrap().bag.clone();
    until(&mut g, 20, "none comes", |g| !strays(g).is_empty());
    assert!(flat(strays(&g)[0].1, home) >= 30_000.0);
    assert!(g.w.take_events().iter().any(|e| matches!(e, Event::Noticed { .. })));
    same_after_loading(&mut g, 300);
    let hurt = |g: &Game| g.w.fights().hurt(me).is_some();
    until(&mut g, 60, "it never strikes", |g| g.w.fights().fallen().next().is_some() || hurt(g));
    same_after_loading(&mut g, 120);
    until(&mut g, 120, "it never strikes anybody down", |g| g.w.fights().fallen().next().is_some());
    same_after_loading(&mut g, 60);
    until(&mut g, 60, "she never gets up", |g| !g.w.fights().has_fallen(me));
    assert_eq!(g.w.players().get(me).unwrap().bag, bag, "nothing is lost at home");
    g.assert_balanced();
}

#[test]
fn it_can_be_struck_down_and_leaves_something() {
    let (mut g, bo) = night(&[("stray_strike_every_steps", 600)]);
    until(&mut g, 20, "none comes", |g| !strays(g).is_empty());
    let first = strays(&g)[0].0;
    g.act(PlayerCommand::Draw {});
    let before = g.has("cog_wheel");
    for step in 0..180 * STEPS_PER_SECOND {
        if g.w.fights().has_fallen(first) {
            break;
        }
        // she faces it and strikes, over and over
        if let Some((_, at)) = strays(&g).into_iter().find(|(id, _)| *id == first) {
            let (x, z) = (i64::from(at.x - g.pos().x), i64::from(at.z - g.pos().z));
            let near = maths::hyp(x, z) < 2400;
            let wish = PlayerCommand::Fight {
                seen: g.w.step() + 1,
                yaw: if step / 90 % 2 == 0 { -70_000 } else { 70_000 },
                pitch: 30_000,
                turn: Field::looks(maths::atan2(-x, z)),
                reach: 0,
                buttons: if near && step % 90 < 40 { POWER } else { 0 },
                right: Axis::new(0),
                forward: Axis::new(0),
            };
            let _ = g.attempt(wish);
        }
        g.run(1);
        assert!(!g.w.fights().has_fallen(g.me), "it wins");
    }
    assert!(g.w.fights().has_fallen(first), "it still stands: {:?}", strays(&g));
    assert_eq!(g.has("cog_wheel"), before + 2, "it leaves something for her");
    same_after_loading(&mut g, 60);
    let _ = g.try_as(bo, stand());
    until(&mut g, 20, "it lies there for good", |g| !g.w.fights().has_fallen(first));
    assert!(strays(&g).iter().all(|(id, _)| *id != first));
    same_after_loading(&mut g, 60);
    g.assert_balanced();
}

#[test]
fn light_keeps_them_away() {
    let (mut g, _) = night(&[("stray_most_per_player", 3)]);
    g.conjure(&["iron_bar", "plank"]);
    let at = g.pos();
    let lamp = g.place("lamp_post", at.x + 2000, at.z, 0);
    let stands = g.w.building().solid(lamp).unwrap().low;
    let mut most = 0;
    for _ in 0..240 {
        g.run(STEPS_PER_SECOND as u32);
        most = most.max(strays(&g).len());
        for (id, pos) in strays(&g) {
            assert!(flat(pos, stands) > 13_000.0, "{id:?} came into the light: {pos:?}");
        }
    }
    assert!(most >= 2, "they come to its edge: {most}");
    let near = strays(&g).iter().filter(|(_, pos)| flat(*pos, stands) < 18_000.0).count();
    assert!(near > 0, "they wait at its edge: {:?}", strays(&g));
    assert!(g.w.fights().hurt(g.me).is_none());
}

#[test]
fn one_that_reaches_nobody_goes_after_a_while() {
    let (mut g, _) = night(&[("stray_stays_seconds", 30)]);
    g.conjure(&["iron_bar", "plank"]);
    let at = g.pos();
    g.place("lamp_post", at.x + 2000, at.z, 0);
    until(&mut g, 20, "none comes", |g| !strays(g).is_empty());
    let first = strays(&g)[0].0;
    until(&mut g, 31, "it stays", |g| strays(g).iter().all(|(id, _)| *id != first));
}

#[test]
fn none_by_day_nor_for_who_has_just_begun() {
    for more in [("stray_dark_permille", 900), ("stray_first_played_minutes", 90)] {
        let (mut g, _) = night(&[more]);
        g.run(120 * STEPS_PER_SECOND as u32);
        assert_eq!(strays(&g), [], "{more:?}");
    }
}
