//! Two real clients with swords, one of them behind a bad line: the own sword obeys at once, and what is seen of
//! both flows.

use crate::common::*;
use ff_api::*;
use ff_client_core::{Sword, SwordDoing};
use ff_net::clockwork::Relay;
use ff_net::relay::{Profile, AWFUL, HOME, MOBILE};
use ff_protocol::PARTS;

/// The fastest blade, in degrees a second, with something for turning the body.
const FASTEST: f64 = 1000.0;

#[derive(Default, Debug)]
struct Seen {
    before: Option<Sword>,
    /// The most that the blade turned and the feet went in one frame, in degrees and millimetres.
    turned: f64,
    went: f64,
    /// Frames in which the blade was faster than any blade can be.
    jerks: u32,
    frames: u32,
    strikes: u32,
}

impl Seen {
    fn look(&mut self, s: &Sword) {
        if let Some(b) = self.before.replace(*s) {
            let turned = (s.yaw - b.yaw).hypot(s.pitch - b.pitch);
            let went = (s.feet[0] - b.feet[0]).hypot(s.feet[2] - b.feet[2]);
            (self.turned, self.went) = (self.turned.max(turned), self.went.max(went));
            self.jerks += u32::from(turned > FASTEST / 60.0);
            self.frames += 1;
            let began = |s: &Sword| matches!(s.doing, SwordDoing::Strikes { .. });
            self.strikes += u32::from(began(s) && !began(&b));
        }
    }
}

struct Report {
    own: Seen,
    other: Seen,
    /// The longest that the own sword took to obey, in frames.
    waited: u32,
    /// How often it took more than two.
    late: u32,
    /// How often the other one really struck, on the server.
    struck: u32,
    /// How often the server spoke of the own fighter, and how often it said something else.
    words: (u64, u64),
}

fn fence(name: &str, line: Profile, apart: f64, seconds: u32) -> Report {
    fence_on(name, line, 33, apart, seconds)
}

fn fence_on(name: &str, line: Profile, seed: u64, apart: f64, seconds: u32) -> Report {
    let mut s = Stage::clocked(name);
    let relay = Relay::start(s.server().address(), line, seed);
    let secret = s.server().invitation().split_once('#').unwrap().1.to_string();
    let ada = s.join("Ada", 0);
    let bob = s.join_at(&format!("{}#{secret}", relay.address), "Bob", 2);
    s.act(ada, PlayerCommand::Draw {});
    s.act(bob, PlayerCommand::Draw {});
    s.until(10, "two swords", |s| [ada, bob].iter().all(|p| s.players[*p].client.swords().len() == 2));

    let mut r = Report { own: Seen::default(), other: Seen::default(), waited: 0, late: 0, struck: 0, words: (0, 0) };
    let (mut pressed, mut before) = (None, (0, 0));
    let (rival, mut strikes) = (s.players[ada].client.me().player.unwrap(), false);
    for n in 0..(seconds + 6) * 60 {
        for me in [ada, bob] {
            let swords = s.players[me].client.swords().to_vec();
            let [own, other] = swords[..] else { continue };
            let (east, north) = (other.feet[0] - own.feet[0], other.feet[2] - own.feet[2]);
            let turn = (east.atan2(north) / std::f64::consts::TAU * 65_536.0).round() as i32 as u16;
            let gap = east.hypot(north);
            let forward = if gap > apart + 100.0 {
                90
            } else if gap < apart - 100.0 {
                -90
            } else {
                0
            };
            // both strike in turn, from a side that changes, and hold a guard in between
            let beat = (n + if me == ada { 0 } else { 75 }) % 150;
            let left = if (n / 150) % 2 == 0 { -1 } else { 1 };
            let buttons = if n < 300 {
                0
            } else if beat < 6 {
                1
            } else if (70..130).contains(&beat) {
                2
            } else {
                0
            };
            if me == bob {
                let free = matches!(own.doing, SwordDoing::Nothing {});
                let obeys = matches!(own.doing, SwordDoing::WindsUp { .. });
                pressed = match pressed {
                    None if buttons == 1 && free => Some(0),
                    Some(waited) if obeys => {
                        r.waited = r.waited.max(waited);
                        r.late += u32::from(waited > 2);
                        None
                    }
                    Some(waited) if waited < 60 => Some(waited + 1),
                    _ => None,
                };
                if n == 360 {
                    before = s.players[me].client.fight_words();
                }
                if n > 360 {
                    r.own.look(&own);
                    r.other.look(&other);
                }
            }
            let (right, forward) = (Axis::new(0), Axis::new(forward));
            let (yaw, pitch) = (left * 60_000, 40_000);
            let wish = PlayerCommand::Fight { seen: 0, yaw, pitch, turn, reach: 0, buttons, right, forward };
            s.players[me].client.send(wish);
        }
        s.frame();
        let phase = s.server().game().world.fights().fighter(rival).map(|f| f.phase);
        let now = phase == Some(ff_combat::SWING);
        r.struck += u32::from(n > 360 && now && !strikes);
        strikes = now;
    }
    let after = s.players[bob].client.fight_words();
    r.words = (after.0 - before.0, after.1 - before.1);
    println!("{name}: waited {} frames, {} of {} words were news", r.waited, r.words.1, r.words.0);
    println!("  own   {:?}\n  other {:?}", r.own, r.other);

    // away with it, and on foot again to the same place
    let still =
        |turn| PlayerCommand::Move { right: Axis::new(0), forward: Axis::new(0), turn, jump: false, sprint: false };
    s.players[ada].client.send(still(0));
    s.players[bob].client.send(still(0));
    s.run(150);
    s.act(ada, PlayerCommand::Sheathe {});
    s.act(bob, PlayerCommand::Sheathe {});
    s.until(10, "no sword", |s| [ada, bob].iter().all(|p| s.players[*p].client.swords().is_empty()));
    s.players[bob].client.send(walk(127, 0));
    s.run(60);
    s.players[bob].client.send(walk(0, 0));
    let id = s.players[bob].client.me().player.unwrap();
    s.until(10, "one place", |s| {
        s.server().game().world.players().get(id).unwrap().pos == s.players[bob].client.me().pos
    });
    assert_eq!(s.players[bob].client.health().parts, [100; PARTS]);
    r
}

/// Out of reach of everybody nothing can come as a surprise, whatever the line does.
#[test]
fn alone_the_sword_is_always_right() {
    let r = fence("shadow", MOBILE, 5000.0, 12);
    assert!(r.waited <= 2 && r.own.strikes >= 3 && r.other.strikes >= 3, "{}", r.waited);
    assert!(r.words.0 > 150 && r.words.1 * 10 < r.words.0, "{:?}", r.words);
    assert_eq!((r.own.jerks, r.other.jerks), (0, 0));
}

#[test]
fn a_fight_flows_at_home() {
    let r = fence("fence-home", HOME, 1300.0, 15);
    assert!(r.waited <= 2 && r.own.strikes >= 3 && r.other.strikes >= 3);
    // blades that meet are corrected, but hardly ever so that it shows
    assert!(r.own.jerks * 25 < r.own.frames && r.other.jerks * 25 < r.other.frames);
}

#[test]
fn a_fight_flows_on_the_road() {
    // How often the other one gets to strike is up to the fight, and a blow a frame earlier changes all that follows.
    // So several fights, and each strike there was has to be seen.
    let (mut struck, mut seen, mut own, mut late) = (0, 0, 0, 0);
    for seed in 33..39 {
        let r = fence_on("fence-mobile", MOBILE, seed, 1300.0, 15);
        assert!(r.own.strikes >= 3);
        (own, late) = (own + r.own.strikes, late + r.late);
        // blades that meet are corrected, but hardly ever so that it shows
        assert!(r.own.jerks * 25 < r.own.frames && r.other.jerks * 25 < r.other.frames);
        assert!(r.other.strikes.abs_diff(r.struck) <= 1, "{} of {}", r.other.strikes, r.struck);
        (struck, seen) = (struck + r.struck, seen + r.other.strikes);
    }
    // Blades that have just met hold up the next strike, and that the server alone knows.
    assert!(late * 10 < own, "{late} of {own} strikes came late");
    assert!(struck >= 9 && seen >= 9, "{seen} of {struck}");
}

#[test]
fn a_fight_goes_on_over_an_awful_line() {
    let r = fence("fence-awful", AWFUL, 1300.0, 15);
    assert!(r.waited <= 2 && r.own.jerks * 10 < r.own.frames);
}
