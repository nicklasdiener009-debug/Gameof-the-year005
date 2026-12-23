//! Who comes into which team, and what becomes of those who are gone.
#![allow(unsafe_code)] // the C interface

mod common;

use common::*;
use ff_client_core::c::*;
use ff_client_core::{Client, State};
use ff_server::Options;
use std::ffi::{CStr, CString};
use std::ptr::null;
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;

/// A server as strangers find it.
fn closed(name: &str, content: ff_content::Content) -> Stage {
    let mut s = Stage::with(name, FAST, content);
    s.server.take().unwrap().stop().unwrap();
    s.start(Options::default());
    s
}

/// Tries to come in with a code. Gives the place in `players`, or why not.
fn try_in(s: &mut Stage, name: &str, team: u16, code: &str) -> Result<usize, String> {
    let (address, token) = (s.server().invitation(), format!("the token of {name}, long enough"));
    let (content, map, team) = (s.content.clone(), s.map.clone(), ff_api::TeamId(team));
    let client = Client::connect_with_code(content, map, &address, name, team, &token, code).unwrap();
    s.players.push(Player { client, notes: vec![] });
    let n = s.players.len() - 1;
    s.until(30, "an answer", |s| *s.players[n].client.state() != State::Connecting);
    match s.players[n].client.state().clone() {
        State::Ended(why) => {
            s.players.pop();
            Err(why)
        }
        _ => Ok(n),
    }
}

fn code(s: &Stage, who: usize) -> String {
    s.players[who].client.join_code().unwrap().to_string()
}

#[test]
fn only_members_let_others_in() {
    let mut s = closed("doors", easy_content());
    // Ada founds a team, and Eve another one. The map has two starts.
    let ada = try_in(&mut s, "Ada", 0, "").unwrap();
    let eve = try_in(&mut s, "Eve", 1, "").unwrap();
    let (ours, theirs) = (code(&s, ada), code(&s, eve));
    assert!(ours.len() == 8 && ours != theirs);
    for team in [2, u16::MAX] {
        assert_eq!(try_in(&mut s, "Bob", team, "").unwrap_err(), "This team does not exist here.");
    }
    assert!(try_in(&mut s, "Bob", 0, "").unwrap_err().contains("Ask one of them for the join code"));
    assert_eq!(try_in(&mut s, "Bob", 0, &theirs).unwrap_err(), "This join code is wrong.");
    // Now even the right one has to wait, and nobody learns from the answer that it is.
    let too_soon = try_in(&mut s, "Bob", 0, &ours).unwrap_err();
    assert!(too_soon.starts_with("Too many wrong join codes. Try again in 1 "), "{too_soon}");
    assert_eq!(s.server().game().world.players().all().count(), 2);
    s.run(70);
    // As a person types it.
    let typed = format!("{} {}", ours[..4].to_lowercase(), &ours[4..]);
    let bob = try_in(&mut s, "Bob", 0, &typed).unwrap();
    assert_eq!(code(&s, bob), ours);
    let team = |s: &Stage, name: &str| {
        let game = s.server().game();
        game.world.players().get(game.person(name).unwrap().player).unwrap().team.0
    };
    assert_eq!((team(&s, "Ada"), team(&s, "Bob"), team(&s, "Eve")), (0, 0, 1));

    for name in ["Cyd", "Dan"] {
        try_in(&mut s, name, 0, &ours).unwrap();
    }
    assert_eq!(try_in(&mut s, "Fay", 0, &ours).unwrap_err(), "This team has no place left.");

    // The server is killed. The code comes back out of the log, and members need none.
    s.players.clear();
    s.server.take();
    s.start(Options::default());
    let bob = try_in(&mut s, "Bob", 1, "").unwrap();
    assert_eq!((code(&s, bob), team(&s, "Bob")), (ours, 0));
}

/// The menus know the code of a friend, but not the number of the team.
#[test]
fn a_code_finds_its_team() {
    const ANY: u16 = ff_protocol::ANY_TEAM.0;
    let mut s = closed("doors-any", easy_content());
    let ada = try_in(&mut s, "Ada", ANY, "").unwrap();
    let eve = try_in(&mut s, "Eve", ANY, "").unwrap();
    let team = |s: &Stage, who: usize| s.players[who].client.team().0;
    assert_eq!((team(&s, ada), team(&s, eve)), (0, 1), "each founds one");
    let no_place = try_in(&mut s, "Bob", ANY, "").unwrap_err();
    assert!(no_place.starts_with("Every team here has members"), "{no_place}");
    let theirs = code(&s, eve);
    assert_eq!(try_in(&mut s, "Bob", ANY, "ABCDEFGH").unwrap_err(), "This join code is wrong.");
    assert!(try_in(&mut s, "Bob", ANY, &theirs).unwrap_err().contains("Try again"), "guessing costs time here, too");
    s.run(70);
    let bob = try_in(&mut s, "Bob", ANY, &theirs).unwrap();
    assert_eq!(team(&s, bob), 1);
    // Who is known comes back without anything, and not into another team.
    s.players.clear();
    s.run(5);
    for code in ["", "ABCDEFGH"] {
        let bob = try_in(&mut s, "Bob", ANY, code).unwrap();
        assert_eq!(team(&s, bob), 1);
    }
}

#[test]
fn a_world_for_one_team() {
    let mut s = closed("doors-one", easy_content());
    s.server.take().unwrap().stop().unwrap();
    s.start(Options { one_team: true, ..Options::default() });
    let ada = try_in(&mut s, "Ada", ff_protocol::ANY_TEAM.0, "").unwrap();
    let ours = code(&s, ada);
    for team in [ff_protocol::ANY_TEAM.0, 1] {
        assert!(try_in(&mut s, "Eve", team, "").is_err());
    }
    assert!(try_in(&mut s, "Bob", ff_protocol::ANY_TEAM.0, &ours).is_ok());
}

/// The number of players a team can have is in the balance files.
#[test]
fn a_team_of_two() {
    let mut content = easy_content();
    content.balance.insert("team_most_players".into(), 2);
    let mut s = closed("doors-two", content);
    let ada = try_in(&mut s, "Ada", 0, "").unwrap();
    let ours = code(&s, ada);
    try_in(&mut s, "Bob", 0, &ours).unwrap();
    assert_eq!(try_in(&mut s, "Cyd", 0, &ours).unwrap_err(), "This team has no place left.");
}

/// A clock that goes on with the world: the server looks at it once in each of the world's
/// seconds, and each look is a second later. With the real one a busy machine falls behind, is
/// told the next hour again, and the quiet world below never hears of it.
fn with_the_world() -> Duration {
    static SECONDS: AtomicU64 = AtomicU64::new(500_000 * 3600 - 1800);
    Duration::from_secs(SECONDS.fetch_add(1, Ordering::Relaxed))
}

/// Always new names, and always another code: nothing of it stays.
#[test]
fn strangers_leave_no_trace() {
    let mut s = closed("doors-names", easy_content());
    s.server.take().unwrap().stop().unwrap();
    s.start(Options { clock: with_the_world, ..Options::default() });
    let ada = try_in(&mut s, "Ada", 0, "").unwrap();
    try_in(&mut s, "Eve", 1, "").unwrap();
    s.run(120); // by then the world has noted that these two play
    let before = ff_save::State::sections(s.server().game());
    let mut waits = 0;
    for n in 0..60 {
        let guess = ["ABCDEFGH", "", "CCCC-CCCC"][n % 3];
        let why = try_in(&mut s, &format!("N{n}"), (n % 4) as u16, guess).unwrap_err();
        waits += u32::from(why.starts_with("Too many"));
    }
    assert!(waits > 10, "{waits}");
    assert_eq!(s.server().game().world.players().all().count(), 2);
    // The world is exactly the one that never saw them: the old one, only later.
    let mut quiet = ff_server::Game::from_sections(s.content.clone(), s.map.clone(), before).unwrap();
    while quiet.world.step() < s.server().game().world.step() {
        ff_save::State::advance(&mut quiet);
    }
    let (is, never) = (ff_save::State::sections(s.server().game()), ff_save::State::sections(&quiet));
    assert_eq!(is.len(), never.len());
    for (is, never) in is.iter().zip(&never) {
        // Section 9 holds when the next full hour is, which the server tells from its clock. A
        // team or player more would make it longer.
        if is.id == 9 {
            assert_eq!(is.bytes.len(), never.bytes.len(), "raids");
        } else {
            assert_eq!(is, never, "section {}/{}", is.id, is.instance);
        }
    }
    assert_eq!(s.players[ada].client.state(), &State::Playing);
}

#[test]
fn who_is_long_gone_is_put_away() {
    let mut content = easy_content();
    content.balance.insert("away_body_seconds".into(), 4);
    let mut s = closed("doors-away", content);
    let ada = try_in(&mut s, "Ada", 0, "").unwrap();
    let ours = code(&s, ada);
    let bob = try_in(&mut s, "Bob", 0, &ours).unwrap();
    s.conjure(ada, &["plank", "peg"]);
    s.conjure(bob, &["rope"]);
    s.players[bob].client.send(walk(127, 0));
    s.run(60);
    s.players[bob].client.send(walk(0, 0));
    s.run(60);
    let (at, rope) = (s.players[bob].client.me().pos, s.players[bob].has("rope"));
    let seen = |s: &Stage| s.players[ada].client.others().len();
    assert_eq!(seen(&s), 1);

    // For a while he stands there, and nothing can be built on him.
    s.players.pop();
    s.until(20, "end of Bob", |s| s.server().players() == 1);
    s.run(120);
    let chest = s.players[ada].placing("chest", at.x, at.z);
    assert_eq!((seen(&s), s.attempt(ada, chest.clone())), (1, Err(ff_api::Refusal::Blocked {})));
    s.until(6, "Bob is put away", |s| seen(s) == 0);
    s.act(ada, chest);
    s.act(ada, ff_api::PlayerCommand::Remove { entity: ff_api::EntityId(1) });

    let bob = try_in(&mut s, "Bob", 0, "").unwrap();
    s.until(10, "Bob is back", |s| seen(s) == 1 && !s.players[bob].client.slots().is_empty());
    assert_eq!((s.players[bob].client.me().pos, s.players[bob].has("rope")), (at, rope));
}

/// Two engines that use the C interface: one shows the code, the other passes it on.
#[test]
fn engines_show_and_take_the_code() {
    let mut s = closed("doors-c", ff_client_core::content().unwrap());
    let address = CString::new(s.server().invitation()).unwrap();
    let open = |name: &str, code: Option<&CStr>| {
        let (name, token) = (CString::new(name).unwrap(), c"a secret that is long enough");
        let how = FfOpen {
            size: size_of::<FfOpen>() as u32,
            team: 0,
            address: address.as_ptr(),
            name: name.as_ptr(),
            token: token.as_ptr(),
            map: null(),
            map_size: 0,
            code: code.map_or(null(), CStr::as_ptr),
            round_map: null(),
            round_map_size: 0,
            round_maps: null(),
            round_map_count: 0,
        };
        let mut why = [0; 200];
        let client = unsafe { ff_open(ff_version(), &how, why.as_mut_ptr(), why.len()) };
        assert!(!client.is_null(), "{:?}", unsafe { CStr::from_ptr(why.as_ptr()) });
        client
    };
    // Gives the state it ends up in, and the code that it shows.
    let mut play = |client| {
        for _ in 0..1800 {
            unsafe { ff_update(client, STEP_US) };
            s.frame();
            let frame = unsafe { &*ff_frame(client) };
            let code = unsafe { &*frame.team }.join_code;
            if frame.state != 0 {
                return (frame.state, (!code.is_null()).then(|| unsafe { CStr::from_ptr(code) }.to_owned()));
            }
        }
        panic!("no answer")
    };
    let ada = open("Ada", None);
    let (state, code) = play(ada);
    let code = code.unwrap();
    assert_eq!((state, code.to_bytes().len()), (1, 8));
    let stranger = open("Eve", None);
    assert_eq!(play(stranger), (2, None));
    let bob = open("Bob", Some(&code));
    assert_eq!(play(bob), (1, Some(code)));
    [ada, stranger, bob].into_iter().for_each(|c| unsafe { ff_close(c) });
}

#[test]
fn the_owner_founds_the_first_team() {
    let mut s = closed("doors-owner", easy_content());
    s.server.take().unwrap().stop().unwrap();
    let secret = "what only the owner has";
    s.start(Options { owner: Some(ff_base::hash32(secret.as_bytes())), ..Options::default() });
    let content = s.content.clone();
    let land = s.map.clone();
    let come = |s: &Stage, name: &str, token: &str| {
        let any = ff_protocol::ANY_TEAM;
        let address = s.server().invitation();
        ff_client_core::Client::connect_with_code(content.clone(), land.clone(), &address, name, any, token, "")
            .unwrap()
    };
    let (mut eve, mut ada) = (come(&s, "Eve", "somebody who was faster"), None);
    for n in 0..2000 {
        s.frame();
        eve.update(STEP_US);
        if n == 200 {
            assert!(!eve.came_in());
            ada = Some(come(&s, "Ada", secret));
        }
        if let Some(ada) = &mut ada {
            ada.update(STEP_US);
            if ada.came_in() && eve.came_in() {
                assert_eq!((ada.team().0, eve.team().0), (0, 1));
                return;
            }
        }
    }
    panic!("Ada {:?}, Eve {:?}", ada.unwrap().state(), eve.state());
}
