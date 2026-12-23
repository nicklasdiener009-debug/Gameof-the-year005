//! A very rare find with two players on a real server: both learn of it, walk there, open it
//! together and share what is in it. A server that is killed on the way changes nothing.
#![allow(unsafe_code)] // the C interface, which other helpers here use

mod common;

use common::*;
use ff_api::Event;
use ff_client_core::Note;

/// One after a minute, down at once, ten seconds for one to open.
fn quick() -> ff_content::Content {
    let mut c = easy_content();
    // Plans to be found stay to be found.
    for (u, real) in c.unlocks.iter_mut().zip(ff_client_core::content().unwrap().unlocks) {
        u.how = if real.how == ff_content::How::Found { real.how } else { u.how };
    }
    for (id, value) in [
        ("find_gap_min_minutes", 1),
        ("find_gap_max_minutes", 1),
        ("find_warning_minutes", 0),
        ("find_open_seconds", 20),
        ("find_near_m", 15),
        ("find_far_m", 30),
    ] {
        c.balance.insert(id.into(), value);
    }
    c
}

/// Walks both there.
fn go_to(s: &mut Stage, who: &[usize], x: i32, z: i32) {
    let mut last = vec![None; who.len()];
    for _ in 0..60 * 60 {
        let mut done = true;
        for (n, &p) in who.iter().enumerate() {
            let at = s.players[p].client.me().pos;
            let toward = |far: i32| if far.abs() < 1500 { 0 } else { 127 * far.signum() as i8 };
            let step = (toward(x - at.x), toward(z - at.z));
            done &= step == (0, 0);
            if last[n] != Some(step) {
                s.players[p].client.send(walk(step.0, step.1));
                last[n] = Some(step);
            }
        }
        s.run(1);
        if done {
            return;
        }
    }
    panic!("never got there");
}

fn heard(s: &Stage, who: usize, what: impl Fn(&Event) -> bool) -> bool {
    s.players[who].notes.iter().any(|n| matches!(n, Note::Event(e) if what(e)))
}

#[test]
fn two_players_open_a_find_together() {
    let mut s = Stage::with("finds", FAST, quick());
    let ada = s.join("Ada", 0);
    let bob = s.join("Bob", 0);
    s.until(90, "a find", |s| [ada, bob].iter().all(|p| !s.players[*p].client.finds().is_empty()));
    let f = s.players[ada].client.finds()[0];
    assert_eq!(s.players[bob].client.finds()[0], f, "both are told the same");
    assert!([ada, bob].iter().all(|p| heard(&s, *p, |e| matches!(e, Event::FindFell { .. }))));

    go_to(&mut s, &[ada, bob], f.pos.x, f.pos.z);
    s.until(5, "somebody holding it", |s| s.players[bob].client.finds()[0].percent > 0);
    let halfway = s.server().game().world.finds()[0].held;

    // The server is killed. Both come back, and it goes on from there.
    s.players.clear();
    s.server.take();
    s.start(open());
    let ada = s.join("Ada", 0);
    let bob = s.join("Bob", 0);
    assert!(s.server().game().world.finds()[0].held >= halfway / 2);

    let plans = s.players[ada].client.unlocks().len();
    s.until(30, "it is open", |s| [ada, bob].iter().all(|p| heard(s, *p, |e| matches!(e, Event::FindOpened { .. }))));
    let kind = &s.content.finds[usize::from(f.kind)];
    let (parts, drawings): (u32, usize) = (kind.parts, kind.drawings as usize);
    let c = s.content.clone();
    let got = |s: &Stage, who: usize| {
        let ids = c.parts.iter().map(|p| c.item(p.item).unwrap().id.as_str());
        ids.map(|id| s.players[who].has(id)).sum::<u32>()
    };
    s.until(20, "the parts", |s| got(s, ada) + got(s, bob) >= parts && s.players[ada].client.finds().is_empty());
    assert!(got(&s, ada) > 0 && got(&s, bob) > 0, "both have some");
    s.until(10, "the plans", |s| s.players[ada].client.unlocks().len() == plans + drawings);
    assert!(s.server().game().world.imbalance().is_empty());
}
