//! Areas, copies and steps back with two players on a real server, also over bad lines.

use crate::common::*;
use ff_api::*;
use ff_client_core::{key, Choice, Fingers, Left, Shape};
use ff_content::{ItemId, StructureId};
use ff_net::relay::{Profile, Relay, AWFUL, MOBILE};
use std::collections::BTreeMap;
use std::sync::atomic::Ordering;
use std::time::Duration;

/// A player who looks down from above at a place this far east and north of the start.
struct Hands {
    who: usize,
    held: u32,
    start: [f64; 3],
    at: [f64; 2],
}

impl Hands {
    fn new(s: &Stage, who: usize) -> Self {
        Self { who, held: 0, start: s.players[who].client.me().feet, at: [0.0, 5000.0] }
    }

    fn frame(&mut self, s: &mut Stage, held: u32) {
        s.frame();
        let eye = [self.start[0] + self.at[0], self.start[1] + 12_000.0, self.start[2] + self.at[1] - 100.0];
        let fingers = Fingers { held, pressed: held & !self.held, raise: 0 };
        self.held = held;
        s.players[self.who].client.handle(eye, [0.0, -120.0, 1.0], Some(fingers), 1.0 / 60.0);
    }

    fn press(&mut self, s: &mut Stage, key: u32) {
        self.frame(s, key);
        self.frame(s, 0);
    }

    fn pull(&mut self, s: &mut Stage, from: [f64; 2], to: [f64; 2]) {
        self.at = from;
        self.frame(s, 0);
        self.frame(s, key::PLACE);
        self.at = to;
        self.frame(s, key::PLACE);
        self.frame(s, 0);
    }
}

fn floors(s: &Stage) -> Vec<(EntityId, Shape)> {
    let all = s.server().game().world.building().all();
    all.map(|(e, b)| (e, b.shape.clone())).collect()
}

fn known(s: &Stage, who: usize) -> Vec<(EntityId, Shape)> {
    s.players[who].client.building().all().map(|(e, b)| (e, b.shape.clone())).collect()
}

fn bag(s: &Stage, who: usize) -> BTreeMap<ItemId, u32> {
    let player = s.players[who].client.me().player.unwrap();
    let mut sum = BTreeMap::new();
    let world = &s.server().game().world;
    let slots = world.players().get(player).unwrap().bag.slots();
    slots.iter().flatten().for_each(|i| *sum.entry(i.item).or_default() += i.amount);
    sum
}

fn quiet(s: &Stage, who: usize) -> bool {
    s.players[who].client.left() == Left::default() && known(s, who) == floors(s)
}

fn a_floor_together(name: &str, pace: Duration, line: Option<Profile>) {
    let mut s = Stage::new(name, pace);
    let relay = line.map(|p| Relay::start(s.server().address(), p, 21));
    let direct = s.server().invitation();
    let secret = direct.split_once('#').unwrap().1.to_string();
    let ada = s.join_at(&relay.as_ref().map_or(direct, |r| format!("{}#{secret}", r.address)), "Ada", 0);
    let bob = s.join("Bob", 0);
    s.conjure(ada, &["plank", "plank", "plank", "peg", "nail", "timber_beam", "iron_strap"]);
    let before = bag(&s, ada);
    let floor = s.content.structures.iter().position(|d| d.id == "plank_floor").unwrap();
    let wide = f64::from(s.content.structures[floor].size.x);
    let floor = Choice::Block(BuildKind::Structure { id: StructureId(floor as u16) });

    // An area of twelve while the line breaks in the middle of it.
    let mut hands = Hands::new(&s, ada);
    s.players[ada].client.hold(Some(floor));
    s.players[ada].client.raise(2);
    hands.pull(&mut s, [0.0, 5000.0], [3.0 * wide, 5000.0 + 2.0 * wide]);
    if let Some(r) = &relay {
        r.switches.cut.store(true, Ordering::Relaxed);
        s.run(60 * 8);
        r.switches.cut.store(false, Ordering::Relaxed);
    }
    s.until(90, "a floor of twelve", |s| floors(s).len() == 12 && quiet(s, ada) && quiet(s, bob));
    let first = floors(&s);

    // A copy of four beside it. The other one takes one of them away before it is taken back.
    hands.press(&mut s, key::COPY);
    hands.pull(&mut s, [-wide / 2.0, 5000.0 - wide / 2.0], [1.4 * wide, 5000.0 + 1.4 * wide]);
    let copy = s.players[ada].client.grip().choice().cloned();
    let Some(Choice::Section(copy)) = copy else { panic!("{copy:?}") };
    assert_eq!(copy.parts.len(), 4);
    hands.at = [-2.0 * wide, 5000.0];
    hands.frame(&mut s, 0);
    hands.press(&mut s, key::PLACE);
    s.until(60, "a copy of four", |s| floors(s).len() == 16 && quiet(s, ada) && quiet(s, bob));
    let stolen = floors(&s).iter().map(|f| f.0).max().unwrap();
    s.act(bob, PlayerCommand::Remove { entity: stolen });
    hands.press(&mut s, key::UNDO);
    s.until(60, "the copy gone again", |s| floors(s) == first && quiet(s, ada) && quiet(s, bob));

    // And all of it. What Bob took is in his bag, nothing is lost and nothing doubled.
    hands.press(&mut s, key::UNDO);
    s.until(60, "nothing left", |s| floors(s).is_empty() && quiet(s, ada) && quiet(s, bob));
    let mut together = bag(&s, ada);
    bag(&s, bob).into_iter().for_each(|(item, n)| *together.entry(item).or_default() += n);
    assert_eq!(together, before);
    hands.press(&mut s, key::REDO);
    s.until(60, "the floor again", |s| floors(s).len() == 12 && quiet(s, ada) && quiet(s, bob));
    assert_eq!([ada, bob].map(|p| s.players[p].client.differences()), [0, 0]);
}

#[test]
fn an_area_a_copy_and_steps_back() {
    a_floor_together("plans", FAST, None);
}

#[test]
fn the_same_over_a_mobile_line() {
    a_floor_together("plans-mobile", REAL, Some(MOBILE));
}

#[test]
fn the_same_over_an_awful_line() {
    a_floor_together("plans-awful", REAL, Some(AWFUL));
}
