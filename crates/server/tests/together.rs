//! Players without a screen build together on a real server, through real connections.

mod common;

use common::*;
use ff_api::*;
use ff_client_core::{Note, State};
use ff_net::relay::{Profile, Relay, AWFUL, HOME, MOBILE};
use std::sync::atomic::Ordering;
use std::time::Duration;

/// Two players of one team build chest, bench and chest with belts between them, each one
/// a part. One is cut off in the middle and comes back. In the end both know what the
/// server knows.
fn build_a_line(name: &str, pace: Duration, line: Option<Profile>) {
    let mut s = Stage::new(name, pace);
    let relays = line.map(|p| [5, 6].map(|seed| Relay::start(s.server().address(), p, seed)));
    let secret = s.server().invitation().split_once('#').unwrap().1.to_string();
    let at = |n: usize| relays.as_ref().map(|r| format!("{}#{secret}", r[n].address));
    let direct = s.server().invitation();
    let ada = s.join_at(&at(0).unwrap_or(direct.clone()), "Ada", 0);
    let bob = s.join_at(&at(1).unwrap_or(direct.clone()), "Bob", 0);
    for who in [ada, bob] {
        s.conjure(who, &["plank", "peg", "rope", "iron_bar", "nail", "iron_strap", "timber_beam"]);
    }
    let start = s.players[ada].client.me().pos;
    let place = |s: &Stage, id: &str, z: i32| {
        s.players[0].client.content().find_machine(id).map(|_| s.players[0].placing(id, start.x + 6000, start.z + z))
    };

    let first = place(&s, "chest", -8000).unwrap();
    let first = s.build(ada, first);
    let bench = place(&s, "shaping_bench", 0).unwrap();
    let bench = s.build(bob, bench);
    let belt = s.players[ada].belt(first, bench);
    let belt = s.build(ada, belt);
    let nail = s.content.find_recipe("nail");
    s.act(bob, PlayerCommand::SetRecipe { entity: bench, recipe: nail });
    let put = s.players[bob].put(first, "iron_bar", 20);
    s.players[bob].client.send(walk(0, -60));
    s.until(20, "way", |s| s.players[bob].client.me().pos.z < start.z - 4000);
    s.players[bob].client.send(walk(0, 0));
    s.act(bob, put);
    s.until(30, "iron on the belt", |s| [ada, bob].iter().all(|p| !s.players[*p].client.belt(belt).is_empty()));

    // Bob drops out. What he wishes meanwhile is done when he is back, once.
    let last = place(&s, "chest", 8000).unwrap();
    let had = s.players[bob].has("plank");
    let wish = match &relays {
        Some(r) => {
            r[1].switches.cut.store(true, Ordering::Relaxed);
            let wish = s.players[bob].client.send(last);
            s.until(40, "broken line", |s| *s.players[bob].client.state() == State::Connecting);
            r[1].switches.cut.store(false, Ordering::Relaxed);
            wish
        }
        None => {
            // A new client with the same name and token knows nothing of before.
            s.players.pop();
            s.run(120);
            assert_eq!(s.join_at(&direct, "Bob", 0), bob);
            s.players[bob].client.send(last)
        }
    };
    s.until(60, "answer", |s| s.players[bob].answer(wish).is_some());
    assert_eq!(s.players[bob].answer(wish), Some(Ok(())));
    let last = s.server().game().world.building().all().last().unwrap().0;
    let belt = s.players[ada].belt(bench, last);
    let belt = s.build(ada, belt);
    s.until(60, "nails at the end", |s| [ada, bob].iter().all(|p| s.players[*p].inside(last, "nail") >= 30));

    s.run(120);
    for who in [ada, bob] {
        s.assert_mirrors(who, 1);
        let p = &s.players[who];
        let known: Vec<EntityId> = p.client.building().all().map(|(e, _)| e).collect();
        assert_eq!(known, [first, bench, known[2], last, belt]);
        let slots = s.server().game().world.players().get(p.client.me().player.unwrap()).unwrap().bag.slots();
        assert_eq!(p.client.slots(), slots);
    }
    assert_eq!(s.players[bob].has("plank") + 10, had, "the chest was paid once");
    assert_eq!(s.server().game().world.imbalance(), []);
    let built = |p: &Player| p.notes.iter().filter(|n| matches!(n, Note::Built { .. })).count();
    assert_eq!(built(&s.players[ada]), 5, "each thing is announced once");
}

#[test]
fn two_build_a_line_and_one_comes_back() {
    build_a_line("line", FAST, None);
}

#[test]
fn over_a_home_line() {
    build_a_line("home", REAL, Some(HOME));
}

#[test]
fn over_a_mobile_line() {
    build_a_line("mobile", REAL, Some(MOBILE));
}

#[test]
fn over_an_awful_line() {
    build_a_line("awful", REAL, Some(AWFUL));
}
