//! Game in the wild: an arrow brings meat and hides, people scare it, and it is all saved.

mod common;

use common::*;
use ff_animals::wild::Seen;
use ff_api::*;
use ff_base::{cos, sin, Pos};
use ff_combat::{BOW, POWER};
use ff_world::World;

fn pos(w: &World, player: PlayerId) -> Pos {
    w.players().get(player).unwrap().pos
}

fn go(w: &mut World, player: PlayerId, command: PlayerCommand) {
    w.apply(&Command::Player { player, command }).unwrap();
}

/// Two players, and the number of each.
fn two(wary: bool) -> (World, PlayerId, PlayerId) {
    let mut c = easy_content(true);
    if !wary {
        ["still", "walk", "run"].iter().for_each(|k| _ = c.balance.insert(format!("wild_wary_{k}_mm"), 0));
    }
    let mut w = world(c);
    w.apply(&started(1)).unwrap();
    let a = w.apply(&join("Ada", 0)).unwrap().unwrap();
    let b = w.apply(&join("Bo", 1)).unwrap().unwrap();
    (w, a, b)
}

fn nearest(w: &World, from: Pos) -> Seen {
    nearest_beyond(w, from, 0)
}

/// The nearest deer that is not already this near.
fn nearest_beyond(w: &World, from: Pos, near: u64) -> Seen {
    let place = |a: &Seen| Pos::new(a.x, 0, a.z);
    let from = Pos::new(from.x, 0, from.z);
    let deer = w.game_near(w.step(), &[(0, 0)], u64::MAX).into_iter().filter(|a| a.kind == 0);
    deer.filter(|a| near == 0 || !place(a).within(from, near)).min_by_key(|a| place(a).distance2(from)).expect("deer")
}

/// Runs straight at an animal until it is this near. Says whether it got there.
fn approach(w: &mut World, player: PlayerId, id: u16, near: u64) -> bool {
    for _ in 0..60 * 120 {
        let Some(a) = w.game(id, w.step()) else { return false };
        let at = pos(w, player);
        let (dx, dz) = (a.x - at.x, a.z - at.z);
        if Pos::new(at.x, 0, at.z).within(Pos::new(a.x, 0, a.z), near) {
            go(w, player, stand());
            w.advance();
            return true;
        }
        let most = dx.abs().max(dz.abs()).max(1);
        let part = |d: i32| Axis::new((i64::from(d) * 127 / i64::from(most)) as i8);
        go(w, player, PlayerCommand::Move { right: part(dx), forward: part(dz), turn: 0, jump: false, sprint: true });
        w.advance();
    }
    false
}

/// The direction from one place to another, as the game counts angles.
fn towards(from: Pos, x: i32, z: i32) -> u16 {
    let (dx, dz) = (i64::from(x - from.x), i64::from(z - from.z));
    let along = |a: u16| dx * i64::from(sin(a)) + dz * i64::from(cos(a));
    (0..=u16::MAX).step_by(64).max_by_key(|a| along(*a)).unwrap_or(0)
}

/// Draws the bow to the end at the animal and lets go.
fn shoot(w: &mut World, player: PlayerId, id: u16, pitch: i32) -> Vec<Event> {
    let mut events = vec![];
    for n in 0..150 {
        let Some(a) = w.game(id, w.step()) else { break };
        let turn = towards(pos(w, player), a.x, a.z);
        let buttons = if (100..).contains(&n) { 0 } else { POWER };
        let command = PlayerCommand::Fight {
            seen: w.step() + 1,
            yaw: 0,
            pitch,
            turn,
            reach: 0,
            buttons,
            right: Axis::new(0),
            forward: Axis::new(0),
        };
        go(w, player, command);
        w.advance();
        events.extend(w.take_events());
    }
    events
}

#[test]
fn an_arrow_brings_meat_and_hides_to_one_of_two() {
    hunt(false);
}

#[test]
fn tea_helps_only_the_hunter_recover_more_meat() {
    hunt(true);
}

fn hunt(track: bool) {
    let (mut w, a, b) = two(false);
    if track {
        let recipe = w.content().find_recipe("~trail_tea").unwrap();
        go(&mut w, a, PlayerCommand::CraftByHand { recipe, times: 1 });
        (0..10).for_each(|_| w.advance());
        let item = w.content().find_item("trail_tea").unwrap();
        go(&mut w, a, PlayerCommand::Eat { item });
    }
    let arrows = w.content().find_recipe("~arrow").unwrap();
    go(&mut w, a, PlayerCommand::CraftByHand { recipe: arrows, times: 1 });
    (0..10).for_each(|_| w.advance());
    go(&mut w, a, PlayerCommand::Equip { gear: [BOW, 0, 0, 0].into() });
    let deer = nearest(&w, pos(&w, a)).id;
    assert!(approach(&mut w, a, deer, 8000));
    go(&mut w, a, PlayerCommand::Draw {});
    (0..150).for_each(|_| w.advance());
    let mut got = vec![];
    for pitch in [0, -4000, 4000, -8000, 8000, -12_000, 12_000, 0, -4000, 4000] {
        got.extend(shoot(&mut w, a, deer, pitch));
        if w.game(deer, w.step()).is_none() {
            break;
        }
    }
    assert!(w.game(deer, w.step()).is_none(), "{got:?}");
    let has = |p, id: &str| w.players().get(p).unwrap().bag.count(w.content().find_item(id).unwrap());
    assert_eq!((has(a, "raw_meat"), has(a, "hide")), (if track { 9 } else { 6 }, 2));
    assert_eq!((has(b, "raw_meat"), has(b, "hide")), (0, 0));
    assert!(w.imbalance().is_empty(), "{:?}", w.imbalance());
    let again = loaded(&w, &w.sections()).unwrap();
    assert_eq!(again.wild(), w.wild());
}

#[test]
fn who_runs_up_sends_it_off() {
    let (mut w, a, _) = two(true);
    let deer = nearest_beyond(&w, pos(&w, a), 40_000);
    assert!(approach(&mut w, a, deer.id, 25_000));
    assert!(w.game(deer.id, w.step()).unwrap().fleeing);
    let again = loaded(&w, &w.sections()).unwrap();
    assert_eq!(again.wild(), w.wild());
}

#[test]
fn a_scared_deer_takes_its_herd_along() {
    let (mut w, a, _) = two(true);
    let step = w.step();
    let start = pos(&w, a);
    let first = nearest(&w, start);
    let herd: Vec<u16> = (0..15).map(|n| first.id / 15 * 15 + n).filter(|id| id % 5 < 2).collect();
    assert_eq!(herd.iter().filter(|id| w.game(**id, step).is_some()).count(), 6);
    for _ in 0..60 * 120 {
        let Some(at) = w.game(first.id, w.step()) else { break };
        if herd.iter().filter(|id| w.game(**id, w.step()).is_some_and(|s| s.fleeing)).count() > 1 {
            return;
        }
        let me = pos(&w, a);
        let part = |d: i32| Axis::new(d.signum() as i8 * 127);
        let (right, forward) = (part(at.x - me.x), part(at.z - me.z));
        go(&mut w, a, PlayerCommand::Move { right, forward, turn: 0, jump: false, sprint: true });
        w.advance();
    }
    panic!("no two of a herd fled together");
}
