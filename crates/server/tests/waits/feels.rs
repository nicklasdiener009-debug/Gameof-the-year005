//! Two engines in one fight, through the C interface: keys that are pressed for a single frame, and a moment too
//! early, reach the other player.
#![allow(unsafe_code)] // the C interface

use crate::common::*;
use ff_client_core::c::*;

const DRAW: u32 = 36;
const FIGHT: u32 = 38;
const STRIKES: u32 = 2;
const RECOVERS: u32 = 3;

struct Engine(*mut FfClient);

impl Drop for Engine {
    fn drop(&mut self) {
        // SAFETY: opened once, closed here.
        unsafe { ff_close(self.0) }
    }
}

impl Engine {
    fn send(&self, wish: FfWish) {
        // SAFETY: open, and the wish lives until the call is over.
        unsafe { ff_send(self.0, &FfWish { size: size_of::<FfWish>() as u32, ..wish }) };
    }

    fn fights(&self) -> (Vec<FfSword>, Vec<FfBlow>) {
        // SAFETY: open; what the frame points to holds until the next update, and is copied before.
        unsafe {
            let f = &*(*ff_frame(self.0)).fights;
            let swords = (0..f.sword_count).map(|n| *f.swords.add(n)).collect();
            (swords, (0..f.blow_count).map(|n| *f.blows.add(n)).collect())
        }
    }
}

fn frame(s: &mut Stage, engines: &[Engine]) {
    for e in engines {
        // SAFETY: open.
        unsafe { ff_update(e.0, STEP_US) };
    }
    s.frame();
}

#[test]
fn a_tap_that_comes_too_early_still_strikes_the_other() {
    let mut s = Stage::clocked("feels");
    let engines = [("Ada", 0), ("Bob", 2)].map(|(name, team)| {
        let address = s.invitation();
        let client = s.client(&address, name, team);
        Engine(Box::into_raw(Box::new(FfClient::running(client))))
    });
    for _ in 0..120 {
        frame(&mut s, &engines);
    }
    // SAFETY: all zero is a wish of nothing.
    let nothing = || unsafe { std::mem::zeroed::<FfWish>() };
    engines.iter().for_each(|e| e.send(FfWish { what: DRAW, ..nothing() }));

    // Ada goes to a sword's length from Bob, taps for one frame, and again for one frame while her arm is not free yet.
    let (mut taps, mut strikes, mut blows, mut was) = (vec![], [0; 2], 0, [0; 2]);
    for n in 0..900 {
        let (swords, _) = engines[0].fights();
        if let [own, other] = swords[..] {
            let (east, north) = (other.feet.x - own.feet.x, other.feet.z - own.feet.z);
            let turn = (east.atan2(north) / std::f64::consts::TAU * 65_536.0).round() as i32 as u16;
            let gap = east.hypot(north);
            let near = (1.0..1.4).contains(&gap);
            let nearly = own.doing == RECOVERS && own.since > 0.15;
            let tap = near && (taps.is_empty() && own.doing == 0 || taps.len() == 1 && nearly);
            if tap {
                taps.push((n, own.doing));
            }
            engines[0].send(FfWish {
                what: FIGHT,
                forward: if near { 0 } else { (gap - 1.2).signum() as i32 * 90 },
                turn: turn.into(),
                yaw: 60.0,
                pitch: 40.0,
                buttons: tap.into(),
                ..nothing()
            });
        }
        frame(&mut s, &engines);
        // Counted where Bob sees it.
        let (swords, met) = engines[1].fights();
        blows += met.iter().filter(|b| b.what == 1).count();
        for sword in &swords {
            let who = usize::from(sword.own == 1);
            let strike = sword.doing == STRIKES;
            strikes[who] += usize::from(strike && was[who] != STRIKES);
            was[who] = sword.doing;
        }
    }
    println!("taps {taps:?}, strikes {strikes:?}, blows {blows}");
    assert_eq!((taps.len(), strikes, blows), (2, [2, 0], 2));
}
