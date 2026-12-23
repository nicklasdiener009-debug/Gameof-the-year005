//! What a player sees: even movement on a bad line, copies of sites that repair
//! themselves, and only what they may see. And an engine in C on a real server.

use crate::common::*;
use ff_api::*;
use ff_client_core::{Client, State};
use ff_net::clockwork::Relay;
use ff_net::relay::MOBILE;
use std::path::Path;
use std::sync::Arc;

fn way(a: [f64; 3], b: [f64; 3]) -> f64 {
    ((a[0] - b[0]).powi(2) + (a[2] - b[2]).powi(2)).sqrt()
}

/// Ada runs in a square and jumps, on a line with 90 ms and 3 % loss. She sees herself
/// move at once and without jerks; so does Bob, a moment later.
#[test]
fn everybody_moves_evenly() {
    let mut s = Stage::clocked("even");
    let (at, secret) = (s.server().address(), s.server().invitation());
    let secret = secret.split_once('#').unwrap().1.to_string();
    let relays = [1, 2].map(|seed| Relay::start(at, MOBILE, seed));
    let ada = s.join_at(&format!("{}#{secret}", relays[0].address), "Ada", 0);
    let bob = s.join_at(&format!("{}#{secret}", relays[1].address), "Bob", 0);
    s.until(10, "others", |s| !s.players[bob].client.others().is_empty());
    s.run(120);
    let me = |s: &Stage| s.players[ada].client.me().feet;
    let seen = |s: &Stage| s.players[bob].client.others().first().map(|o| o.feet);
    let start = me(&s);
    let (mut mine, mut theirs) = (vec![], vec![]);
    let (mut before, mut before_seen) = (start, seen(&s).unwrap());
    for n in 0..900 {
        if n % 90 == 0 {
            let (right, forward) = [(127, 0), (0, 127), (-127, 0), (0, -127)][n / 90 % 4];
            let command = PlayerCommand::Move {
                right: Axis::new(right),
                forward: Axis::new(forward),
                turn: 0,
                jump: n % 180 == 0,
                sprint: true,
            };
            s.players[ada].client.send(command);
        }
        s.frame();
        if n == 3 {
            assert!(way(me(&s), start) > 100.0, "she moves at once");
        }
        mine.push(way(me(&s), before));
        before = me(&s);
        let now = seen(&s).expect("Bob always sees her");
        theirs.push(way(now, before_seen));
        before_seen = now;
    }
    let most = |all: &[f64]| all.iter().copied().fold(0.0, f64::max);
    let usual = mine[..80].iter().sum::<f64>() / 80.0;
    println!("a step {usual:.0} mm; longest own {:.0}, seen {:.0}", most(&mine), most(&theirs));
    assert!(most(&mine) < usual * 1.6 && most(&theirs) < usual * 1.6);

    s.players[ada].client.send(walk(0, 0));
    s.run(120);
    let truth = s.server().game().world.players().get(PlayerId(1)).unwrap().pos;
    assert_eq!(s.players[ada].client.me().pos, truth);
    assert!(way(seen(&s).unwrap(), me(&s)) < 1.0);
}

/// A client that computes wrongly notices it, and gets the site anew.
#[test]
fn a_wrong_copy_is_replaced() {
    let mut s = Stage::new("wrong", FAST);
    let ada = s.join("Ada", 0);
    s.conjure(ada, &["plank", "peg", "nail", "iron_strap", "timber_beam", "rope", "iron_bar"]);
    let at = s.players[ada].client.me().pos;
    let bench = s.players[ada].placing("shaping_bench", at.x + 5000, at.z);
    let bench = s.build(ada, bench);
    let nail = s.content.find_recipe("nail");
    s.act(ada, PlayerCommand::SetRecipe { entity: bench, recipe: nail });
    let put = s.players[ada].put(bench, "iron_bar", 10);
    s.act(ada, put);

    // The same content by its hash, but nails take longer here.
    let mut wrong = easy_content();
    wrong.recipes[usize::from(nail.unwrap().0)].ticks += 7;
    let address = s.server().invitation();
    let token = "the token of Bob, long enough";
    let client = Client::connect(Arc::new(wrong), s.map.clone(), &address, "Bob", TeamId(0), token).unwrap();
    s.players.push(Player { client, notes: vec![] });
    s.until(30, "difference", |s| s.players[1].client.differences() == 1);
    let ticks = |s: &Stage| s.players[1].client.mirrors().first().and_then(|m| m.shown_tick);
    s.until(30, "second difference", |s| s.players[1].client.differences() == 2);
    assert!(ticks(&s).is_some());
    assert_eq!(s.players[1].client.state(), &State::Playing);
    s.assert_mirrors(ada, 1);
}

/// The state of a site shows what is in every chest, so only the team whose site it is gets
/// it. Others can't take it away either: they may not build there.
#[test]
fn sites_are_private() {
    let mut s = Stage::new("private", FAST);
    let (ada, eve) = (s.join("Ada", 0), s.join("Eve", 2));
    let chest = |s: &mut Stage, who: usize, x: i32| {
        s.conjure(who, &["plank", "peg", "timber_beam"]);
        let at = s.players[who].client.me().pos;
        s.players[who].placing("chest", at.x + x, at.z)
    };
    let hers = chest(&mut s, ada, 4000);
    let hers = s.build(ada, hers);
    let put = s.players[ada].put(hers, "peg", 3);
    s.act(ada, put);
    let beside = chest(&mut s, eve, -4000);
    assert_eq!(s.attempt(eve, beside), Err(Refusal::NotYours {}));
    s.run(150);
    assert_eq!(s.players[ada].inside(hers, "peg"), 3);
    s.assert_mirrors(ada, 1);
    s.until(5, "the chest", |s| s.players[eve].client.building().get(hers).is_some());
    assert_eq!(s.players[eve].client.machine(hers), None);
    assert!(s.players[eve].client.mirrors().is_empty());
}

/// Whoever runs towards something of another team sees it half a second after it came into
/// sight at the latest.
#[test]
fn what_comes_into_sight_shows_in_time() {
    let mut s = Stage::clocked("sight");
    let (ada, eve) = (s.join("Ada", 0), s.join("Eve", 1));
    s.conjure(ada, &["plank", "peg"]);
    let at = s.players[ada].client.me().pos;
    let chest = s.players[ada].placing("chest", at.x + 4000, at.z);
    let chest = s.build(ada, chest);
    let distance = |s: &Stage| {
        let game = s.server().game();
        let pos = game.world.players().get(game.person("Eve").unwrap().player).unwrap().pos;
        game.world.building().distance(&s.content, chest, pos).unwrap()
    };
    s.players[eve].client.send(walk(-127, 0));
    s.until(60, "way", |s| distance(s) <= 80_000);
    assert!(s.players[eve].client.building().get(chest).is_none());
    let mut steps = 0;
    while s.players[eve].client.building().get(chest).is_none() {
        s.frame();
        steps += 1;
        assert!(steps <= 30, "still not there");
    }
    // And out of it again, a little farther away.
    s.players[eve].client.send(walk(127, 0));
    s.until(20, "way back", |s| distance(s) > 100_000);
    assert!(s.players[eve].client.building().get(chest).is_some());
    s.until(1, "end of sight", |s| s.players[eve].client.building().get(chest).is_none());
}

#[cfg(unix)]
#[test]
fn an_engine_in_c_plays_here() {
    let mut s = Stage::new("c", REAL);
    let ada = s.join("Ada", 0);
    s.pace = FAST;
    let x = s.players[ada].client.me().pos.x;
    new_cart(&mut s, ada);
    go(&mut s, ada, x);
    s.conjure(ada, &["plank", "peg", "nail", "rope", "iron_bar", "timber_beam"]);
    s.pace = REAL;
    s.players.clear();
    let here = Path::new(env!("CARGO_MANIFEST_DIR")).join("../client-core/tests/c/try.c");
    let libraries = std::env::current_exe().unwrap().parent().unwrap().display().to_string();
    let program = s.folder.0.join("try");
    let done = std::process::Command::new("cc")
        .args(["-std=c11", "-D_POSIX_C_SOURCE=199309L", "-o"])
        .args([&program, &here])
        .args([format!("-L{libraries}"), format!("-Wl,-rpath,{libraries}"), "-lff_client_core".into()])
        .status()
        .unwrap();
    assert!(done.success());
    let mut child = std::process::Command::new(program)
        // Cargo's own search path would find the library of an earlier `cargo build` first.
        .env_remove("LD_LIBRARY_PATH")
        .args([s.server().invitation().as_str(), "Ada", "the token of Ada, long enough"])
        .spawn()
        .unwrap();
    for _ in 0..60 * 40 {
        s.frame();
        if let Some(done) = child.try_wait().unwrap() {
            assert!(done.success());
            assert_eq!(s.server().game().world.building().all().count(), 2 + 4);
            assert_eq!(s.server().game().world.carts().routes().count(), 2);
            return;
        }
    }
    child.kill().unwrap();
    panic!("it never ends");
}

/// Two teams meet. Each sees whose people the others are.
#[test]
fn everybody_shows_their_team() {
    let mut s = Stage::new("whose", REAL);
    // A second round of teams begins at the first start again.
    let other = s.server().game().world.map().starts().max(1);
    let (ada, bob) = (s.join("Ada", 0), s.join("Bob", other));
    s.until(10, "others", |s| s.players.iter().all(|p| !p.client.others().is_empty()));
    let seen = |n: usize| s.players[n].client.others().iter().map(|o| o.team.0).collect::<Vec<_>>();
    assert_eq!((seen(ada), seen(bob)), (vec![other], vec![0]));
}
