//! What must not happen to honest players in a fight: lost words, short clicks, lying there, and strangers who count.

use crate::common::*;
use crate::raw::Raw;
use ff_api::*;
use ff_base::Pos;
use ff_client_core::{State, SwordDoing};
use ff_net::clockwork::Relay;
use ff_net::relay::GOOD;
use ff_protocol::{ClientMessage, ServerMessage, Swing};
use std::sync::atomic::Ordering;

fn fight(turn: u16, forward: i8, buttons: u8) -> PlayerCommand {
    let (right, forward) = (Axis::new(0), Axis::new(forward));
    PlayerCommand::Fight { seen: 0, yaw: -60_000, pitch: 40_000, turn, reach: 0, buttons, right, forward }
}

fn at(s: &Stage, id: PlayerId) -> Pos {
    s.server().game().world.players().get(id).unwrap().pos
}

/// The way from one to the other: where to look, and how far it is.
fn way(from: Pos, to: Pos) -> (u16, f64) {
    let (x, z) = (f64::from(to.x - from.x), f64::from(to.z - from.z));
    ((x.atan2(z) / std::f64::consts::TAU * 65_536.0).round() as i32 as u16, x.hypot(z))
}

fn wounds() -> ff_content::Content {
    let mut content = easy_content();
    content.balance.insert("fight_wounds_at_home".into(), 1);
    content.balance.insert("fight_weapons_are_made".into(), 0);
    content
}

fn is_armed(s: &Stage, id: PlayerId) -> bool {
    s.server().game().world.fights().is_armed(id)
}

/// Somebody puts the sword away, and for a second and a half nothing comes through. Then their screen knows it all the
/// same, both of the own sword and of those of others.
#[test]
fn a_sword_put_away_while_the_line_was_dead() {
    for own in [true, false] {
        let mut s = Stage::clocked(if own { "cut-own" } else { "cut-other" });
        let relay = Relay::start(s.server().address(), GOOD, 5);
        let secret = s.server().invitation().split_once('#').unwrap().1.to_string();
        let bob = s.join_at(&format!("{}#{secret}", relay.address), "Bob", 0);
        let who = if own { bob } else { s.join("Ada", 0) };
        let id = s.players[who].client.me().player.unwrap();
        s.act(who, PlayerCommand::Draw {});
        s.until(10, "sword", |s| s.players[bob].client.swords().len() == 1);
        s.run(60);
        s.players[who].client.send(PlayerCommand::Sheathe {});
        s.until(10, "put away", |s| !is_armed(s, id));
        relay.switches.cut_down.store(true, Ordering::Relaxed);
        s.run(90);
        relay.switches.cut_down.store(false, Ordering::Relaxed);
        s.run(180);
        assert_eq!(s.players[bob].client.state(), &State::Playing);
        assert_eq!(s.players[bob].client.swords(), []);
        s.players[bob].client.send(walk(127, 0));
        s.run(60);
        s.players[bob].client.send(walk(0, 0));
        s.run(90);
        let me = s.players[bob].client.me();
        assert_eq!(at(&s, me.player.unwrap()), me.pos);
    }
}

/// Pressed and let go between two steps: one strike, and the hand is free again.
#[test]
fn a_short_click_is_one_strike() {
    let mut s = Stage::clocked("click");
    let ada = s.join("Ada", 0);
    let id = s.players[ada].client.me().player.unwrap();
    s.act(ada, PlayerCommand::Draw {});
    s.until(10, "sword", |s| s.players[ada].client.swords().len() == 1);
    s.run(60);
    s.players[ada].client.send(fight(0, 0, 1));
    s.players[ada].client.send(fight(0, 0, 0));
    let mut struck = false;
    for _ in 0..180 {
        s.frame();
        struck |= matches!(s.players[ada].client.swords()[0].doing, SwordDoing::Strikes { .. });
    }
    assert!(struck);
    assert_eq!(s.players[ada].client.swords()[0].doing, SwordDoing::Nothing {});
    assert_eq!(s.server().game().world.fights().fighter(id).unwrap().phase, 0);
}

/// Somebody without a sword is struck down and goes on pressing "forward". On their own screen they lie there, too.
#[test]
fn whoever_lies_there_goes_nowhere() {
    let mut s = Stage::with("fallen", REAL, wounds()).on_the_clock();
    let (ada, eve) = (s.join("Ada", 0), s.join("Eve", 2));
    let (a, e) = (s.players[ada].client.me().player.unwrap(), s.players[eve].client.me().player.unwrap());
    s.act(ada, PlayerCommand::Draw {});
    let (mut lying, mut went, mut before) = (0, 0, None::<Pos>);
    for n in 0..9000u32 {
        let (turn, far) = way(at(&s, a), at(&s, e));
        let near = far <= 1150.0;
        s.players[ada].client.send(fight(turn, if near { 0 } else { 127 }, u8::from(near && n % 60 < 20)));
        let fallen = s.server().game().world.fights().has_fallen(e);
        s.players[eve].client.send(walk(0, if fallen { 127 } else { 0 }));
        s.frame();
        let me = s.players[eve].client.me().pos;
        if fallen && s.players[eve].client.health().lies_until.is_some() {
            lying += 1;
            // the last push may still be on its way
            if lying > 60 {
                went += before.map_or(0, |b| b.distance(me));
            }
            before = Some(me);
        } else if lying > 0 {
            break;
        }
    }
    assert!(lying > 200, "{lying}");
    assert!(went < 50, "{went} mm on the spot");
}

/// How badly somebody is hurt is known to them and to whoever did it, and to nobody who only looks on.
#[test]
fn strangers_see_blows_and_no_numbers() {
    let mut s = Stage::with("numbers", FAST, wounds()).on_the_clock();
    let mut all = [("Ada", 0), ("Bob", 2), ("Watcher", 2)].map(|(n, team)| Raw::join(&mut s, n, team));
    let ids = ["Ada", "Bob"].map(|n| s.server().game().person(n).unwrap().player);
    all[0].command(1, PlayerCommand::Draw {});
    for number in 1..9000 {
        let (turn, far) = way(at(&s, ids[0]), at(&s, ids[1]));
        let near = far <= 1150.0;
        let buttons = u8::from(near && number % 60 < 20);
        let forward = if near { 0 } else { 127 };
        let seen = s.server().game().world.step();
        let swing = Swing { number, seen, yaw: -60_000, pitch: 40_000, turn, reach: 0, buttons, right: 0, forward };
        all[0].say(&ClientMessage::Swings { list: vec![swing] });
        s.frame();
        all.iter_mut().for_each(Raw::poll);
        if s.server().game().world.fights().has_fallen(ids[1]) {
            break;
        }
    }
    for _ in 0..10 {
        s.frame();
        all.iter_mut().for_each(Raw::poll);
    }
    // of every blow that somebody hears of, they know the number if it is theirs or done to them, else not
    let ids = ["Ada", "Bob", "Watcher"].map(|n| s.server().game().person(n).unwrap().player);
    let (mut own, mut others) = (0, 0);
    for (r, id) in all.iter().zip(ids) {
        let events =
            r.heard.iter().filter_map(|m| if let ServerMessage::Events { list } = m { Some(list) } else { None });
        for event in events.flatten() {
            let Event::Struck { by, who, damage, .. } = event else { continue };
            let concerned = *by == id || *who == id;
            assert_eq!(*damage > 0, concerned, "{id:?} hears {event:?}");
            if concerned {
                own += 1;
            } else {
                others += 1;
            }
        }
    }
    assert!(own >= 8 && others >= 4, "{own} {others}");
}
