//! Test players walk over a building through bad lines: through a door, up the stairs, over
//! the edge of the floor and around again. What they see of themselves and of each other has
//! to flow, whatever the line does.

use crate::common::*;
use ff_api::*;
use ff_base::Pos;
use ff_content::StructureId;
use ff_net::clockwork::Relay;
use ff_net::relay::{Profile, AWFUL, HOME, MOBILE};

/// Sprinting, in millimetres a step.
const FAST_MM: f64 = 117.0;

#[derive(Default, Debug)]
struct Seen {
    before: Option<[f64; 3]>,
    /// The longest way in one frame to the side, up and down.
    side: f64,
    up: f64,
    /// Frames in which a running player stood still.
    still: u32,
    jerks: u32,
    frames: u32,
}

impl Seen {
    fn look(&mut self, feet: [f64; 3]) {
        if let Some(b) = self.before.replace(feet) {
            let side = (feet[0] - b[0]).hypot(feet[2] - b[2]);
            self.side = self.side.max(side);
            self.up = self.up.max((feet[1] - b[1]).abs());
            self.still += u32::from(side < 5.0);
            self.jerks += u32::from(side > FAST_MM * 1.3);
            self.frames += 1;
        }
    }
}

struct Report {
    own: Seen,
    /// The runner, as the other player sees them.
    other: Seen,
    rounds: u32,
}

fn run(name: &str, line: Profile, seconds: u64) -> Report {
    let mut s = Stage::clocked(name);
    let relay = Relay::start(s.server().address(), line, 21);
    let secret = s.server().invitation().split_once('#').unwrap().1.to_string();
    let ada = s.join("Ada", 0);
    let bob = s.join_at(&format!("{}#{secret}", relay.address), "Bob", 0);
    for _ in 0..2 {
        s.conjure(ada, &["plank", "peg", "timber_beam", "iron_bar"]);
    }
    let at = s.server().game().world.players().get(s.players[bob].client.me().player.unwrap()).unwrap().pos;
    let place = |x: i32, y: i32, z: i32| Pos::new(at.x + x, at.y + y, at.z + z);
    let things = [
        ("timber_door", place(0, 0, 3000)),
        ("timber_stairs", place(5000, 0, 5000)),
        ("timber_wall", place(5000, 0, 7100)),
        ("plank_floor", place(5000, 4000, 9000)),
        ("shingle_roof", place(5000, 4200, 11_100)),
    ];
    for (id, pos) in things {
        let id = StructureId(s.content.structures.iter().position(|d| d.id == id).unwrap() as u16);
        s.build(ada, PlayerCommand::Place { kind: BuildKind::Structure { id }, pos, turn: QuarterTurn::default() });
    }
    s.until(20, "the building", |s| s.players[bob].client.building().all().count() == things.len());

    // A little beside the middle of the door, up the stairs, up the roof and down again,
    // over the edge and home.
    let way = [
        (380, 5000),
        (2600, 5000),
        (2600, 1500),
        (5000, 1500),
        (5000, 8200),
        (5000, 11_900),
        (5000, 8200),
        (9000, 8200),
        (9000, -1000),
        (380, -1000),
    ];
    let me = s.players[bob].client.me().player.unwrap();
    let mut report = Report { own: Seen::default(), other: Seen::default(), rounds: 0 };
    let (mut next, mut since) = (0, 0);
    for _ in 0..seconds * 60 {
        let now = s.players[bob].client.me().pos;
        let goal = place(way[next].0, 0, way[next].1);
        let (x, z) = (f64::from(goal.x - now.x), f64::from(goal.z - now.z));
        since += 1;
        assert!(since < 60 * 20, "{name}: stuck at {now:?} on the way to {goal:?}");
        if x.hypot(z) < 250.0 {
            (next, since) = ((next + 1) % way.len(), 0);
            report.rounds += u32::from(next == 0);
        }
        let part = 127.0 / x.hypot(z).max(1.0);
        s.players[bob].client.send(walk((x * part) as i8, (z * part) as i8));
        s.frame();
        report.own.look(s.players[bob].client.me().feet);
        if let Some(o) = s.players[ada].client.others().iter().find(|o| o.player == me) {
            report.other.look(o.feet);
        }
    }
    // In the end both know the same place.
    s.players[bob].client.send(walk(0, 0));
    s.until(30, "one place", |s| {
        s.server().game().world.players().get(me).unwrap().pos == s.players[bob].client.me().pos
    });
    println!("{name}: {} rounds\n  own   {:?}\n  other {:?}", report.rounds, report.own, report.other);
    report
}

/// `jerks`: so many frames of the own body may be a third faster than running.
fn check(name: &str, line: Profile, jerks: u32) {
    let r = run(name, line, 24);
    assert!(r.rounds >= 2, "a round takes 8 s without a stop");
    // Nobody stands still while the player wants to run, and corrections glide.
    assert!(r.own.still < 10 && r.own.jerks <= jerks && r.own.up < 500.0, "own: {:?}", r.own);
    assert!(r.other.still < 60 && r.other.jerks == 0 && r.other.up < 500.0, "other: {:?}", r.other);
}

#[test]
fn over_a_home_line() {
    check("course-home", HOME, 5);
}

#[test]
fn over_a_mobile_line() {
    check("course-mobile", MOBILE, 20);
}

#[test]
fn over_an_awful_line() {
    check("course-awful", AWFUL, 80);
}
