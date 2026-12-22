//! The server's process is killed in the middle of the game. Whatever was answered is still
//! so afterwards, and whatever was not is done once.

mod common;

use common::*;
use ff_api::{Axis, PlayerCommand};
use ff_base::STEPS_PER_SECOND;
use ff_client_core::State;
use ff_server::{run, Options, Server, Speed, Stop};
use std::io::{BufRead, BufReader};
use std::process::{Child, Command, Stdio};
use std::sync::Arc;

const FOLDER: &str = "FF_TEST_WORLD";
const LISTEN: &str = "FF_TEST_LISTEN";

/// Not a test: the server in a process of its own, started by the test below.
#[test]
#[ignore]
fn server_process() {
    let Some(folder) = std::env::var_os(FOLDER) else { return };
    let content = Arc::new(easy_content());
    let map = Arc::new(ff_terrain::Map::test_map(&content));
    let options = Options {
        listen: std::env::var(LISTEN).unwrap().parse().unwrap(),
        save_every_steps: 2 * STEPS_PER_SECOND,
        ..Options::default()
    };
    let server = Server::open(folder.as_ref(), content, map, options).unwrap();
    println!("ready {}", server.invitation());
    run(server, Speed::Real, None, &Stop::default(), None).unwrap();
}

fn spawn(folder: &std::path::Path, listen: &str) -> (Child, String) {
    let mut child = Command::new(std::env::current_exe().unwrap())
        .args(["--ignored", "--exact", "server_process", "--nocapture"])
        .env(FOLDER, folder)
        .env(LISTEN, listen)
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .spawn()
        .unwrap();
    // The first word may stand behind what the test harness writes.
    let mut lines = BufReader::new(child.stdout.take().unwrap()).lines();
    let ready = lines.find_map(|l| l.unwrap().split_once("ready ").map(|(_, a)| a.to_string())).unwrap();
    (child, ready)
}

#[test]
fn nothing_that_was_answered_is_lost() {
    let mut s = Stage::new("killed", REAL);
    s.server.take().unwrap().stop().unwrap();
    let (mut child, address) = spawn(&s.folder.0, "127.0.0.1:0");
    let listen = address.split_once('#').unwrap().0;

    let ada = s.join_at(&address, "Ada", 0);
    s.conjure(ada, &["plank", "peg", "nail"]);
    let start = s.players[ada].client.me().pos;
    let chest = s.players[ada].placing("chest", start.x + 4000, start.z);
    s.act(ada, chest);
    s.until(5, "chest", |s| s.players[ada].client.building().all().count() == 1);
    let chest = s.players[ada].client.building().all().next().unwrap().0;

    // One nail after the other, faster than the answers come, while the server dies.
    let mut wishes = Vec::new();
    for round in 0..3 {
        for _ in 0..70 + 13 * round {
            if wishes.len() % 90 == 89 {
                let more = s.players[ada].conjuring("nail");
                s.players[ada].client.send(more);
            }
            let put = s.players[ada].put(chest, "nail", 1);
            wishes.push(s.players[ada].client.send(put));
            s.run(2);
        }
        child.kill().unwrap();
        child.wait().unwrap();
        (child, _) = spawn(&s.folder.0, listen);
        s.until(20, "coming back", |s| *s.players[ada].client.state() != State::Playing);
        s.until(20, "coming back", |s| *s.players[ada].client.state() == State::Playing);
    }
    s.until(60, "answers", |s| wishes.iter().all(|w| s.players[ada].answer(*w).is_some()));
    let done = wishes.iter().filter(|w| s.players[ada].answer(**w) == Some(Ok(()))).count();
    assert!(done > 200, "only {done} of {}", wishes.len());
    s.until(20, "nails", |s| s.players[ada].inside(chest, "nail") == done as u32);
    assert_eq!(s.players[ada].client.differences(), 0);

    child.kill().unwrap();
    child.wait().unwrap();
    s.start(Options::default());
    let world = &s.server().game().world;
    let nails = world.factory().contents(&s.content, chest);
    assert_eq!(nails.iter().map(|n| n.amount).sum::<u32>(), done as u32);
    assert_eq!(world.imbalance(), []);
    assert_eq!(world.epoch(), 6, "every start is counted");
}

/// Stopping in good order: clients hear it and come back by themselves.
#[test]
fn a_stop_is_not_the_end() {
    let mut s = Stage::new("stopped", FAST);
    let ada = s.join("Ada", 0);
    s.conjure(ada, &["plank"]);
    let listen = s.server().address();
    let (place, planks) = (s.players[ada].client.me().pos, s.players[ada].has("plank"));
    s.server.take().unwrap().stop().unwrap();
    s.until(10, "end", |s| *s.players[ada].client.state() == State::Connecting);
    s.start(Options { listen, ..Options::default() });
    s.until(20, "coming back", |s| *s.players[ada].client.state() == State::Playing);
    s.until(5, "body", |s| s.players[ada].client.me().pos == place);
    assert_eq!(s.players[ada].has("plank"), planks);
    let peg = s.players[ada].conjuring("peg");
    assert_eq!(s.attempt(ada, peg), Ok(()));
}

/// Goods go in and out of a hand cart and a ridden horse while the server dies.
#[test]
fn a_horse_and_its_goods_survive() {
    let mut s = Stage::new("killed-horse", REAL);
    let ada = s.join("Ada", 0);
    let (horse, cart) = (new_vehicle(&mut s, ada, "riding_horse", 0), new_vehicle(&mut s, ada, "cargo_rope", 2500));
    s.conjure(ada, &["nail"]);
    s.players.clear();
    s.server.take().unwrap().stop().unwrap();
    let (mut child, address) = spawn(&s.folder.0, "127.0.0.1:0");
    let listen = address.split_once('#').unwrap().0;
    let ada = s.join_at(&address, "Ada", 0);
    s.act(ada, PlayerCommand::Mount { entity: horse });

    let nail = s.players[ada].item("nail");
    let mut wishes = Vec::new();
    for _ in 0..3 {
        for n in 0..60 {
            // In circles near the cart, so that it stays within reach.
            s.players[ada].client.send(PlayerCommand::Move {
                right: Axis::new(0),
                forward: Axis::new(20),
                turn: (n * 3000) as u16,
                jump: false,
                sprint: false,
            });
            let entity = if n % 2 == 0 { horse } else { cart };
            let (put, take) = (
                PlayerCommand::Put { entity, item: nail, amount: 2 },
                PlayerCommand::Take { entity, item: nail, amount: 1 },
            );
            for (command, sum) in [(put, 2), (take, -1)] {
                wishes.push((entity, sum, s.players[ada].client.send(command)));
            }
            s.run(2);
        }
        child.kill().unwrap();
        child.wait().unwrap();
        (child, _) = spawn(&s.folder.0, listen);
        s.until(20, "coming back", |s| *s.players[ada].client.state() != State::Playing);
        s.until(20, "coming back", |s| *s.players[ada].client.state() == State::Playing);
        assert_eq!(s.players[ada].client.me().riding, Some(horse), "still in the saddle");
    }
    s.until(60, "answers", |s| wishes.iter().all(|w| s.players[ada].answer(w.2).is_some()));
    let sum = |s: &Stage, entity| {
        let done = wishes.iter().filter(|w| w.0 == entity && s.players[ada].answer(w.2) == Some(Ok(())));
        done.map(|w| w.1).sum::<i32>() as u32
    };
    let expected = [horse, cart].map(|e| sum(&s, e));
    assert!(expected[0] > 60, "{expected:?}");
    let seen = |s: &Stage, e| {
        let v = s.players[ada].client.vehicles().iter().find(|v| v.entity == e).unwrap();
        v.luggage.iter().flatten().map(|i| i.amount).sum::<u32>()
    };
    s.until(20, "nails", |s| [horse, cart].map(|e| seen(s, e)) == expected);

    child.kill().unwrap();
    child.wait().unwrap();
    s.start(Options::default());
    let world = &s.server().game().world;
    let inside = [horse, cart].map(|e| world.animals().get(e).unwrap().luggage.count(nail));
    assert_eq!(inside, expected);
    assert_eq!(world.imbalance(), []);
}

/// Goods go into a yard and with a horse cart to the next one while the server dies.
#[test]
fn a_cart_brings_everything_through_crashes() {
    let mut s = Stage::new("killed-cart", FAST);
    let ada = s.join("Ada", 0);
    let (yards, cart) = new_cart(&mut s, ada);
    s.conjure(ada, &["nail", "nail"]);
    s.players.clear();
    s.server.take().unwrap().stop().unwrap();
    s.pace = REAL;
    let (mut child, address) = spawn(&s.folder.0, "127.0.0.1:0");
    let listen = address.split_once('#').unwrap().0;
    let ada = s.join_at(&address, "Ada", 0);
    let mut wishes = Vec::new();
    for round in 0..3 {
        for _ in 0..40 {
            let put = s.players[ada].put(yards[0], "nail", 1);
            wishes.push(s.players[ada].client.send(put));
            s.run(5 + round);
        }
        child.kill().unwrap();
        child.wait().unwrap();
        (child, _) = spawn(&s.folder.0, listen);
        s.until(20, "coming back", |s| *s.players[ada].client.state() != State::Playing);
        s.until(20, "coming back", |s| *s.players[ada].client.state() == State::Playing);
    }
    s.until(60, "answers", |s| wishes.iter().all(|w| s.players[ada].answer(*w).is_some()));
    let done = wishes.iter().filter(|w| s.players[ada].answer(**w) == Some(Ok(()))).count() as u32;
    assert!(done > 80, "only {done}");
    child.kill().unwrap();
    child.wait().unwrap();

    s.players.clear();
    s.pace = std::time::Duration::ZERO;
    s.start(Options::default());
    let count = |s: &Stage| {
        let world = &s.server().game().world;
        let inside = |yard| world.factory().contents(&s.content, yard).iter().map(|n| n.amount).sum::<u32>();
        let load = world.carts().get(cart).unwrap().luggage.items().map(|n| n.1).sum::<u32>();
        assert_eq!(world.imbalance(), []);
        [inside(yards[0]), load, inside(yards[1])]
    };
    assert_eq!(count(&s).iter().sum::<u32>(), done);
    s.until(600, "everything there", |s| count(s) == [0, 0, done]);
}
