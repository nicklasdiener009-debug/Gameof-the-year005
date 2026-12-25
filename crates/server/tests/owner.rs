//! What the owner of a world may do with it while others play: shut it, and send somebody out.

mod common;

use common::*;
use ff_client_core::{Client, Parting, State};
use ff_net::relay::{AWFUL, MOBILE};
use ff_protocol::ANY_TEAM;
use ff_server::{Options, Owner, Wish};
use std::time::Duration;

fn token(name: &str) -> String {
    format!("the token of {name}, long enough")
}

fn owned(desk: &Owner) -> Options {
    let owner = Some(ff_base::hash32(token("Ada").as_bytes()));
    Options { desk: Some(desk.clone()), owner, one_team: true, ..Options::default() }
}

/// Bob comes with a token of his choice and a code.
fn knock(s: &mut Stage, token: &str, code: &str) -> usize {
    let address = s.invitation();
    let (content, land) = (s.content.clone(), s.map.clone());
    let client = Client::connect_with_code(content, land, &address, "Bob", ANY_TEAM, token, code).unwrap();
    s.players.push(Player { client, notes: vec![] });
    s.players.len() - 1
}

fn end(s: &Stage, who: usize) -> Option<Parting> {
    s.players[who].client.end()
}

fn plays(s: &Stage, who: usize) -> bool {
    *s.players[who].client.state() == State::Playing && !s.players[who].client.slots().is_empty()
}

fn code(s: &Stage) -> String {
    s.players[0].client.join_code().unwrap_or_default().to_owned()
}

/// Ada's own world with Bob in it.
fn two(name: &str, pace: Duration) -> (Stage, Owner) {
    let mut s = Stage::new(name, pace);
    let desk = Owner::default();
    s.server.take().unwrap().stop().unwrap();
    std::fs::remove_dir_all(&s.folder.0).unwrap();
    s.start(Options { new: Some(7), ..owned(&desk) });
    s.join("Ada", ANY_TEAM.0);
    let invited = code(&s);
    let bob = knock(&mut s, &token("Bob"), &invited);
    s.until(30, "Bob", |s| plays(s, bob));
    (s, desk)
}

#[test]
fn who_is_sent_out_needs_the_new_code_and_is_the_same_player_then() {
    let (mut s, desk) = two("owner-out", FAST);
    let (old, bob) = (code(&s), s.players[1].client.player());
    desk.wish(Wish::SendOut("Ada".into()));
    s.run(30);
    assert!(plays(&s, 0), "never the owner");
    let people: Vec<_> = desk.people().into_iter().map(|p| (p.name, p.online, p.owner)).collect();
    assert_eq!(people, [("Ada".into(), true, true), ("Bob".into(), true, false)]);

    desk.wish(Wish::SendOut("Bob".into()));
    s.until(5, "Bob is out", |s| end(s, 1).is_some());
    assert_eq!(end(&s, 1), Some(Parting::SentAway {}));
    s.until(5, "Ada gets the new code", |s| code(s) != old);
    // The program stops without saving, and the log is played again.
    s.run(30);
    let new = code(&s);
    s.server.take();
    std::thread::sleep(Duration::from_millis(300));
    s.players.clear();
    s.start(owned(&desk));
    s.join("Ada", ANY_TEAM.0);
    assert_eq!(code(&s), new);

    for (token, code, why) in [
        (token("Bob"), "", Parting::NotYou {}),
        (token("Bob"), &*old, Parting::WrongCode {}),
        (token("somebody"), &*old, Parting::WrongCode {}),
    ] {
        // Whoever has guessed wrong waits a little.
        s.run(300);
        let n = knock(&mut s, &token, code);
        s.until(5, "a no", |s| end(s, n).is_some());
        assert_eq!(end(&s, n), Some(why));
    }
    // Another computer, so another token.
    s.run(600);
    let n = knock(&mut s, &token("Bob's new computer"), &new);
    s.until(30, "Bob is back", |s| plays(s, n));
    assert_eq!(s.players[n].client.player(), bob);
    // From now on that token is enough, and nobody else gets in with the code.
    let other = knock(&mut s, &token("somebody"), &new);
    s.until(5, "a no", |s| end(s, other).is_some());
    assert_eq!(end(&s, other), Some(Parting::NotYou {}));
}

#[test]
fn a_shut_world_is_the_owners_alone_and_opens_again() {
    let (mut s, desk) = two("owner-shut", FAST);
    desk.wish(Wish::LetFriendsIn(false));
    s.until(5, "Bob's line ends", |s| *s.players[1].client.state() == State::Connecting);
    s.run(300);
    assert!(plays(&s, 0) && !plays(&s, 1) && end(&s, 1).is_none());
    assert!(s.server().address().ip().is_loopback());
    // Ada's line never breaks, though the server moves to another address.
    desk.wish(Wish::LetFriendsIn(true));
    for _ in 0..1200 {
        s.frame();
        assert_eq!(*s.players[0].client.state(), State::Playing);
    }
    assert!(s.server().address().ip().is_unspecified() && !desk.failed());
    s.until(30, "Bob comes back by himself", |s| plays(s, 1));
}

/// The code and the places arrive on bad lines, too, and Bob's game keeps them for the next time.
#[test]
fn the_new_way_in_arrives_on_bad_lines() {
    for (n, line) in [(1, MOBILE), (2, AWFUL)] {
        let (mut s, desk) = two(&format!("owner-line-{n}"), REAL);
        let relay = ff_net::relay::Relay::start(s.server().address(), line, n);
        let print = s.server().invitation().split_once('#').unwrap().1.to_owned();
        s.players.truncate(1);
        s.run(30);
        let at = s.join_at(&format!("{}#{print}", relay.address), "Bob", ANY_TEAM.0);
        let found = s.players[at].client.found();
        desk.wish(Wish::FoundAt(vec!["192.168.1.5:4020".into(), "203.0.114.7:4020".into()]));
        s.until(20, "Bob knows", |s| s.players[at].client.address().starts_with("192.168.1.5:4020,203.0.114.7:4020#"));
        let kept = found.lock().unwrap().take();
        assert_eq!(kept, Some(format!("{},192.168.1.5:4020,203.0.114.7:4020#{print}", relay.address)));
    }
}

/// A folder stands where each of the next saves would be written, as if the disk had no room for them.
#[test]
fn the_owner_hears_once_that_the_world_is_not_saved() {
    let (mut s, desk) = two("owner-unsaved", FAST);
    let bob = s.players.pop();
    drop(bob);
    s.server.take().unwrap().stop().unwrap();
    let in_the_way: Vec<_> = (1..40).map(|n| s.folder.0.join(format!("{n:010}.save.tmp"))).collect();
    s.start(Options { save_every_steps: 60, ..owned(&desk) });
    s.run(200);
    assert!(!desk.unsaved());
    in_the_way.iter().for_each(|f| std::fs::create_dir(f).unwrap());
    s.until(10, "it is told", |_| desk.unsaved());
    s.run(300);
    assert!(!desk.unsaved(), "once is enough");
    in_the_way.iter().for_each(|f| drop(std::fs::remove_dir(f)));
    s.run(300);
    in_the_way.iter().for_each(|f| std::fs::create_dir(f).unwrap());
    s.until(10, "it is told again", |_| desk.unsaved());
}
