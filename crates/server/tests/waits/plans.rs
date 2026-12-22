//! Areas, copies and steps back with two players on a real server, also over bad lines.

use crate::common::*;
use ff_api::*;
use ff_base::Pos;
use ff_client_core::{key, Choice, Fingers, Fittings, Left, Section, Shape};
use ff_content::{ItemId, StructureId};
use ff_net::relay::{Profile, Relay, AWFUL, MOBILE};
use std::collections::BTreeMap;
use std::sync::atomic::Ordering;
use std::sync::Arc;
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

/// Conjures until the bag holds this many.
fn stock(s: &mut Stage, who: usize, item: &str, n: u32) {
    while s.players[who].has(item) < n {
        let before = s.players[who].has(item);
        s.conjure(who, &[item]);
        s.until(20, "more goods", |s| s.players[who].has(item) > before);
    }
}

#[test]
fn a_planned_row_of_hearths_is_set_down_and_fed() {
    let mut s = Stage::new("planned-row", FAST);
    let ada = s.join("Ada", 0);
    s.join("Bob", 0);
    let c = s.content.clone();
    let machine = c.find_machine("hearth").unwrap();
    let recipe = c.find_recipe("iron_bar").unwrap();
    let find = |id| c.find_transport(id).unwrap();
    let with = Fittings { belt: find("belt_1"), splitter: find("splitter"), merger: find("merger") };
    let row = Section::row(&c, recipe, machine, 3, with).unwrap();
    // Three machines, three splitters and three mergers; their feeds and the two buses.
    assert_eq!((row.parts.len(), row.runs.len()), (9, 10));
    for (item, n) in
        [("plank", 90), ("peg", 10), ("iron_strap", 30), ("limestone", 60), ("cog_wheel", 30), ("rope", 10)]
    {
        stock(&mut s, ada, item, n);
    }

    let mut hands = Hands::new(&s, ada);
    hands.at = [0.0, 14_000.0];
    s.players[ada].client.hold(Some(Choice::Section(Arc::new(row))));
    hands.frame(&mut s, 0);
    hands.press(&mut s, key::PLACE);
    s.until(90, "the whole row", |s| floors(s).len() == 19 && quiet(s, ada));

    // Ore from a chest at the open end of the bus reaches every hearth.
    let splitter = BuildKind::Junction { id: with.splitter };
    let mut entrances: Vec<(Pos, EntityId)> = floors(&s)
        .into_iter()
        .filter_map(|(e, shape)| match shape {
            Shape::Block { kind, pos, .. } if kind == splitter => Some((pos, e)),
            _ => None,
        })
        .collect();
    entrances.sort_by_key(|(pos, _)| pos.x);
    let (at, first) = entrances[0];
    let chest = c.find_machine("chest").unwrap();
    let chest = PlayerCommand::Place {
        kind: BuildKind::Machine { id: chest },
        pos: Pos::new(at.x - 5000, at.y, at.z),
        turn: QuarterTurn::new(1),
    };
    let chest = s.build(ada, chest);
    let from = PortRef { entity: chest, port: 1 };
    let to = PortRef { entity: first, port: 0 };
    s.act(ada, PlayerCommand::PlaceLine { kind: with.belt, from, to, via: vec![] });
    stock(&mut s, ada, "iron_ore", 30);
    // To the chest, to put it in by hand.
    for _ in 0..60 * 30 {
        let me = s.players[ada].client.me().pos;
        let (x, z) = (f64::from(at.x - 5000 - me.x), f64::from(at.z - 3000 - me.z));
        if x.hypot(z) < 500.0 {
            break;
        }
        let part = 127.0 / x.hypot(z).max(1.0);
        s.players[ada].client.send(walk((x * part) as i8, (z * part) as i8));
        s.run(1);
    }
    s.players[ada].client.send(walk(0, 0));
    s.run(60);
    let n = s.players[ada].has("iron_ore");
    let put = s.players[ada].put(chest, "iron_ore", n);
    s.act(ada, put);
    let hearths: Vec<EntityId> = floors(&s)
        .into_iter()
        .filter_map(|(e, shape)| match shape {
            Shape::Block { kind: BuildKind::Machine { id }, .. } if id == machine => Some(e),
            _ => None,
        })
        .collect();
    assert_eq!(hearths.len(), 3);
    s.until(90, "ore in every hearth", |s| hearths.iter().all(|h| s.players[ada].inside(*h, "iron_ore") > 0));
}
