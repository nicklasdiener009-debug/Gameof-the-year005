//! A disk that takes 300 ms for every flush: people go on moving smoothly, only goods and answers wait, and nobody
//! hears of anything that a crash could undo.
//! `cargo test -p ff-server --test slow_disk -- --nocapture`

mod common;

use common::*;
use ff_api::TeamId;
use ff_client_core::{key, Fingers, State};
use ff_protocol::LineState;
use ff_server::{Options, Server};
use ff_terrain::{Blocks, Map, Pack, Place, Spot};
use std::collections::BTreeMap;
use std::path::Path;
use std::sync::Arc;
use std::time::{Duration, Instant};

const SLOW: Duration = Duration::from_millis(300);
const SECONDS: u32 = 8;

/// What a power cut now would leave: a flush that is still going on is not in it.
fn copy(from: &Folder, name: String) -> Folder {
    let to = Folder::new(&name);
    copy_all(&from.0, &to.0);
    to
}

fn copy_all(from: &Path, to: &Path) {
    // Old saves and rounds that are over are deleted while we copy.
    for file in std::fs::read_dir(from).into_iter().flatten().flatten().map(|f| f.path()) {
        let to = to.join(file.file_name().unwrap());
        if file.is_dir() {
            let _ = std::fs::create_dir_all(&to);
            copy_all(&file, &to);
            if !file.exists() {
                // No crash leaves half of a folder that is moved away in one step.
                let _ = std::fs::remove_dir_all(&to);
            }
        } else {
            let _ = std::fs::copy(&file, to);
        }
    }
}

struct Felt {
    /// Of the server.
    longest_step: Duration,
    /// How long Ada saw Bob stand while he walked.
    longest_stop: u32,
    answered: usize,
}

/// Bob walks to and fro and makes things, and Ada looks on.
fn play(name: &str) -> Felt {
    let mut s = Stage::new(name, REAL);
    s.server.take().unwrap().stop().unwrap();
    // Also the turn from one log to the next is slow.
    s.start(Options { save_every_steps: 150, ..open() });
    let (ada, bob) = (s.join("Ada", 0), s.join("Bob", 0));
    s.server.as_mut().unwrap().slow_disk(SLOW);
    let mut felt = Felt { longest_step: Duration::ZERO, longest_stop: 0, answered: 0 };
    let (mut tickets, mut crashes) = (vec![], vec![]);
    let (mut before, mut stop) = (None, 0);
    let mut next = Instant::now();
    for n in 0..60 * SECONDS {
        if n % 90 == 0 {
            s.players[bob].client.send(walk(if n / 90 % 2 == 0 { 127 } else { -127 }, 0));
        }
        if n % 20 == 0 {
            let peg = s.players[bob].conjuring("peg");
            tickets.push(s.players[bob].client.send(peg));
        }
        let server = s.server.as_mut().unwrap();
        let start = Instant::now();
        server.step_ahead().unwrap();
        felt.longest_step = felt.longest_step.max(start.elapsed());
        for p in &mut s.players {
            p.client.update(STEP_US);
            p.notes.extend(p.client.notes());
        }
        if n % 37 == 36 {
            let told = tickets.iter().filter(|t| s.players[bob].answer(**t).is_some()).max().copied();
            crashes.push((copy(&s.folder, format!("{name}-{n}")), told));
        }
        let now = s.players[ada].client.others().first().map(|o| o.feet);
        stop = if now == before { stop + 1 } else { 0 };
        before = now;
        if n > 60 {
            felt.longest_stop = felt.longest_stop.max(stop);
        }
        next = (next + REAL).max(Instant::now());
        let server = s.server.as_mut().unwrap();
        server.rest(next.saturating_duration_since(Instant::now())).unwrap();
        std::thread::sleep(next.saturating_duration_since(Instant::now()));
    }
    s.server.as_mut().unwrap().slow_disk(Duration::ZERO);
    s.players[bob].client.send(walk(0, 0));
    s.until(20, "answers", |s| tickets.iter().all(|t| s.players[bob].answer(*t).is_some()));
    assert!(s.players.iter().all(|p| *p.client.state() == State::Playing));
    felt.answered = tickets.len();
    s.run(30);
    let id = s.players[bob].client.me().player.unwrap();
    assert_eq!(s.server().game().world.players().get(id).unwrap().pos, s.players[bob].client.me().pos);

    let mut told_anything = 0;
    for (folder, told) in crashes {
        let again = Server::open(&folder.0, s.content.clone(), s.map.clone(), open()).unwrap();
        let done = again.game().person("Bob").unwrap().done;
        assert!(told.is_none_or(|told| done >= told), "told of {told:?}, but only {done} is safe");
        told_anything += u32::from(told.is_some());
    }
    assert!(told_anything > 5, "{told_anything}");
    felt
}

#[test]
fn only_goods_wait_for_a_slow_disk() {
    let felt = play("slow-disk");
    println!(
        "longest step {:?}, Bob stood for {} frames, {} answers",
        felt.longest_step, felt.longest_stop, felt.answered
    );
    assert!(felt.longest_step < SLOW / 2, "{:?}", felt.longest_step);
    assert!(felt.longest_stop < 12, "{} frames", felt.longest_stop);
}

/// The test map with two entrances and an exit within reach of both.
fn round_map(s: &Stage) -> Arc<Map> {
    let at = s.map.start(TeamId(0));
    let mut pack = Pack::read(&s.map.to_pack()).unwrap();
    let place = |kind: &str, x| Place { kind: kind.into(), x: at.x + x, z: at.z };
    pack.places.extend([place("entrance", 0), place("entrance", 3000), place("exit", 1500)]);
    let spot =
        Spot { kind: "guard".into(), place: "yard".into(), tier: 1, pos: s.map.land().on_ground(at.x, at.z + 90_000) };
    pack.blocks = Blocks::new(vec![], vec![], vec![spot]).unwrap();
    Arc::new(Map::from_pack(&s.content, &pack.write()).unwrap())
}

/// Two set off, come into a round, and go home, while somebody else walks about at home. A power cut at any moment
/// neither loses nor doubles what they have, and the server starts again.
#[test]
fn a_trip_does_not_stop_the_world() {
    trip("slow-trip", Server::slow_disk);
}

/// The ledger hears of nothing before the worlds have it on disk, however fast it is itself.
#[test]
fn the_ledger_waits_for_the_worlds() {
    trip("slow-worlds", Server::slow_worlds);
}

/// Everything a player has at home, in the bag or waiting for room.
fn goods(server: &Server, name: &str) -> BTreeMap<String, u64> {
    let game = server.game();
    let id = game.person(name).unwrap().player;
    let bag = game.world.players().get(id).unwrap().bag.slots().iter().flatten();
    let waiting = game.world.trips().into_iter().flat_map(|t| t.parcel(id)).flatten().map(|(i, n)| (*i, *n));
    let mut all = BTreeMap::new();
    for (item, n) in bag.map(|s| (s.item, u64::from(s.amount))).chain(waiting) {
        *all.entry(game.world.content().item(item).unwrap().id.clone()).or_default() += n;
    }
    all
}

fn trip(name: &str, slow: fn(&mut Server, Duration)) {
    let mut content = easy_content();
    for (number, value) in [("first_exit", 2), ("exit", 2), ("body_stays", 2)] {
        content.balance.insert(format!("expedition_{number}_seconds"), value);
    }
    let mut s = Stage::with(name, REAL, content);
    let map = round_map(&s);
    s.server.take().unwrap().stop().unwrap();
    let options = || Options { round_maps: vec![map.clone()], ..open() };
    s.start(options());
    let address = s.invitation();
    for (n, (who, team)) in [("Ada", 0), ("Bob", 0), ("Cid", 1)].into_iter().enumerate() {
        let client = s.client(&address, who, team).with_round_land(map.clone());
        s.players.push(Player { client, notes: vec![] });
        s.until(30, "a bag", |s| !s.players[n].client.slots().is_empty());
        s.conjure(n, &["plank", "peg"]);
    }
    let home = s.players[0].client.world_id().unwrap();
    let bags = |s: &Stage| [0, 1].map(|p| s.players[p].client.bag());
    let before = bags(&s);
    s.run(120);
    slow(s.server.as_mut().unwrap(), SLOW);
    let had = ["Ada", "Bob"].map(|who| goods(s.server(), who));
    let book = |s: &Stage| s.server().ledger().unwrap().lines().cloned().collect::<Vec<_>>();
    let mut written = book(&s);
    s.players[2].client.send(walk(127, 0));

    let (mut longest, mut out, mut crashes) = (Duration::ZERO, [false; 2], vec![]);
    let mut next = Instant::now();
    for n in 0.. {
        assert!(n < 60 * 60, "never home: {out:?}, {} rounds", s.server().rounds().count());
        for (p, out) in out.iter_mut().enumerate() {
            let client = &mut s.players[p].client;
            if *client.state() != State::Playing || client.slots().is_empty() || n % 20 != 0 {
                continue;
            }
            if client.world_id() != Some(home) {
                *out = true;
                let feet = client.me().pos;
                let eye = [f64::from(feet.x), f64::from(feet.y) + 1600.0, f64::from(feet.z)];
                let fingers = Fingers { held: key::USE, pressed: key::USE, raise: 0 };
                if client.round().is_some_and(|r| r.leaves.is_none()) {
                    client.handle(eye, [0.0, 0.0, 1.0], Some(fingers), 0.05);
                }
            } else if !*out {
                client.ready(true);
            }
        }
        if n % 90 == 0 {
            s.players[2].client.send(walk(if n / 90 % 2 == 0 { 127 } else { -127 }, 0));
        }
        let server = s.server.as_mut().unwrap();
        let start = Instant::now();
        server.step_ahead().unwrap();
        longest = longest.max(start.elapsed());
        for p in &mut s.players {
            p.client.update(STEP_US);
        }
        let now = book(&s);
        if n % 41 == 40 || now != written {
            written = now;
            crashes.push(copy(&s.folder, format!("{name}-{n}")));
            next = Instant::now();
        }
        let is_home = |p: usize| {
            let client = &s.players[p].client;
            out[p] && *client.state() == State::Playing && client.world_id() == Some(home) && client.bag() == before[p]
        };
        let server = s.server();
        let over =
            server.rounds().count() == 0 && server.game().world.trips().map_or(0, |t| t.travellers().count()) == 0;
        if over && is_home(0) && is_home(1) {
            println!("home after {:.1} s, longest step {longest:?}, {} power cuts", f64::from(n) / 60.0, crashes.len());
            break;
        }
        next = (next + REAL).max(Instant::now());
        s.server.as_mut().unwrap().rest(next.saturating_duration_since(Instant::now())).unwrap();
        std::thread::sleep(next.saturating_duration_since(Instant::now()));
    }
    assert!(longest < SLOW / 2, "{longest:?}");
    assert!(crashes.len() > 5);

    let mut away = 0;
    for (n, folder) in crashes.iter().enumerate() {
        let mut again = Server::open(&folder.0, s.content.clone(), s.map.clone(), options()).unwrap();
        let there = |server: &Server| server.game().world.trips().map_or(0, |t| t.travellers().count());
        away += u32::from(there(&again) > 0);
        // Nobody comes back: whoever was in the round falls, and whoever was on the way is home with everything.
        for steps in 0.. {
            assert!(steps < 60 * 120, "power cut {n}: {} are still away", there(&again));
            if there(&again) == 0 && again.rounds().count() == 0 {
                break;
            }
            again.step().unwrap();
        }
        assert_eq!(again.game().world.imbalance(), [], "power cut {n}");
        assert!(again.ledger().unwrap().lines().all(|l| l.state != LineState::Open {}), "power cut {n}");
        // Each has what they had, or what the ledger says that came home of it.
        for (who, had) in ["Ada", "Bob"].into_iter().zip(&had) {
            let mut want = had.clone();
            for line in again.ledger().unwrap().lines().filter(|l| l.player == who) {
                if let LineState::Closed { home } = &line.state {
                    line.brought.iter().for_each(|(id, n)| *want.get_mut(id).unwrap() -= n);
                    home.iter().for_each(|(id, n)| *want.entry(id.clone()).or_default() += n);
                    want.retain(|_, n| *n > 0);
                }
            }
            assert_eq!(goods(&again, who), want, "power cut {n}, {who}");
        }
        again.stop().unwrap();
    }
    assert!(away > 2, "{away}");
}

/// Whoever can't decide gets one new round, not one each time.
#[test]
fn ready_and_not_ready_makes_one_round() {
    let mut s = Stage::new("undecided", FAST);
    let map = round_map(&s);
    s.server.take().unwrap().stop().unwrap();
    s.start(Options { round_maps: vec![map.clone()], ..open() });
    let address = s.invitation();
    let client = s.client(&address, "Ada", 0).with_round_land(map);
    s.players.push(Player { client, notes: vec![] });
    s.until(30, "a bag", |s| !s.players[0].client.slots().is_empty());
    s.server.as_mut().unwrap().slow_disk(Duration::from_millis(10));
    let mut seen = std::collections::BTreeSet::new();
    let away = |s: &Stage| s.server().game().world.trips().is_some_and(|t| t.travellers().count() > 0);
    for turn in 0.. {
        assert!(turn < 6, "the round is never used");
        s.players[0].client.ready(true);
        s.until(10, "ready", |s| away(s) || s.players[0].client.party().is_some_and(|p| !p.ready.is_empty()));
        if away(&s) {
            break;
        }
        s.players[0].client.ready(false);
        for _ in 0..60 {
            s.frame();
            seen.extend(s.server().rounds().map(|(id, _)| id));
        }
    }
    assert_eq!(seen.len(), 1);
}

/// A round that was still being made when the server stopped is closed like every other, so the next program takes it.
#[test]
fn a_stop_while_a_round_is_made() {
    for steps in [1, 3, 6, 12] {
        let mut s = Stage::new("slow-stop", REAL);
        let map = round_map(&s);
        s.server.take().unwrap().stop().unwrap();
        s.start(Options { round_maps: vec![map.clone()], ..open() });
        let address = s.invitation();
        let client = s.client(&address, "Ada", 0).with_round_land(map.clone());
        s.players.push(Player { client, notes: vec![] });
        s.until(30, "a bag", |s| !s.players[0].client.slots().is_empty());
        s.server.as_mut().unwrap().slow_disk(Duration::from_millis(30));
        s.players[0].client.ready(true);
        s.until(10, "ready", |s| {
            s.players[0].client.party().is_some_and(|p| !p.ready.is_empty()) || s.server().rounds().count() > 0
        });
        s.run(steps);
        s.server.take().unwrap().stop().unwrap();
        let options = Options { round_maps: vec![map], build: [7; 20], ..open() };
        Server::open(&s.folder.0, s.content.clone(), s.map.clone(), options).unwrap().stop().unwrap();
    }
}
