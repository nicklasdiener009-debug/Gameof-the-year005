//! Two players of one team begin a new game on the real land with the real content, and do only
//! what the engine lets a person do: walk, look, press keys, and send what the screens send.
//!
//! The land is not in git, so it is asked for by name:
//!
//!     FF_MAP=... cargo test --release -p ff-server --test whole_game -- --ignored --nocapture

#[path = "common/clocked.rs"]
mod clocked;
mod common;

use common::*;
use ff_api::{Axis, BuildKind, EntityId, Ground, PlayerCommand};
use ff_base::Pos;
use ff_client_core::{key, Choice, Felt, Fingers, Shape, Sight, State, Use};
use ff_content::{ItemId, PortKind};
use ff_server::Options;
use ff_terrain::Map;
use std::sync::Arc;

struct Two {
    s: Stage,
    /// Where each thing was put; a client only knows what is near.
    put: std::collections::BTreeMap<EntityId, Pos>,
}

fn root() -> std::path::PathBuf {
    std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../..")
}

fn pack(name: &str) -> Vec<u8> {
    let file = std::env::var(name).unwrap_or_else(|_| panic!("{name} names the map pack"));
    std::fs::read(root().join(file)).unwrap()
}

impl Two {
    fn new(name: &str, content: ff_content::Content, who: &[&str]) -> Self {
        let mut s = Stage::with(name, std::time::Duration::ZERO, content).on_the_clock();
        s.server.take().unwrap().stop().unwrap();
        s.folder = Folder::new(&format!("{name}-real"));
        s.map = Arc::new(Map::from_pack(&s.content, &pack("FF_MAP")).unwrap());
        s.start(Options { new: Some(7), ..open() });
        for who in who {
            s.join(who, 0);
        }
        Self { s, put: Default::default() }
    }

    fn feet(&self, who: usize) -> Pos {
        self.s.players[who].client.me().pos
    }

    /// Looks at a place and has the fingers on these keys for one picture.
    fn press(&mut self, who: usize, at: Pos, keys: u32) -> (Sight, Vec<Felt>) {
        let feet = self.feet(who);
        let eye = [f64::from(feet.x), f64::from(feet.y) + 1600.0, f64::from(feet.z)];
        let way = [f64::from(at.x) - eye[0], f64::from(at.y) - eye[1], f64::from(at.z) - eye[2]];
        let long = way.iter().map(|v| v * v).sum::<f64>().sqrt();
        self.s.players[who].client.handle(
            eye,
            way.map(|v| v / long),
            Some(Fingers { held: keys, pressed: keys, raise: 0 }),
            0.017,
        )
    }

    /// Walks as with the keys: straight there, and around what is in the way.
    fn go(&mut self, who: usize, to: Pos, near: i32) {
        let (mut last, mut around) = (self.feet(who), 0);
        for step in 0..60 * 120 {
            let from = self.feet(who);
            if step % 30 == 29 {
                around = if around == 0 && from.distance(last) < 300 { 4 } else { (around - 1).max(0) };
                last = from;
            }
            let (x, z) = (f64::from(to.x - from.x), f64::from(to.z - from.z));
            let there = x.hypot(z) < f64::from(near);
            if there || step % 6 == 0 {
                let turn = (x.atan2(z) / std::f64::consts::TAU * 65536.0).round() as i32 as u16;
                let turn = if around > 0 { turn.wrapping_add(16384) } else { turn };
                let forward = Axis::new(if there { 0 } else { 127 });
                let go = PlayerCommand::Move { right: Axis::new(0), forward, turn, jump: false, sprint: true };
                self.s.players[who].client.send(go);
            }
            if there {
                return self.s.run(20);
            }
            self.s.frame();
        }
        panic!("{who} never gets from {:?} to {to:?}", self.feet(who));
    }

    /// Gathers by hand with the use key.
    fn gather(&mut self, who: usize, kind: &str, item: &str, amount: u32) {
        let from = self.feet(who);
        let resource = self.s.content.find_resource(kind).unwrap();
        let near = self.s.map.deposits().filter(|(_, d)| d.resource == resource);
        // Not where the player's own machines stand on it.
        let free = near.map(|(_, d)| d.pos).filter(|p| self.put.values().all(|b| b.distance(*p) > 12_000));
        let at = free.min_by_key(|p| p.distance(from)).unwrap();
        println!("{who}: {item} is {} m away", at.distance(from) / 1000);
        self.go(who, at, 2000);
        let (sight, _) = self.press(who, at, key::USE);
        assert_eq!(sight.use_would, Use::Gather);
        self.s.until(600, item, |s| s.players[who].has(item) >= amount);
        println!("{who}: has {item}, tick {}", self.s.server().game().world.tick());
    }

    /// By hand, with everything it is made of.
    fn obtain(&mut self, who: usize, item: &str, amount: u32) {
        let had = self.s.players[who].has(item);
        if had >= amount {
            return;
        }
        let c = self.s.content.clone();
        let id = c.find_item(item).unwrap();
        let ground = c.resources.iter().filter(|r| r.item == id).map(|r| r.id.clone()).next();
        if let Some(kind) = ground {
            return self.gather(who, &kind, item, amount);
        }
        let recipe =
            c.recipes.iter().find(|r| r.by_hand && r.outputs[0].0 == id).unwrap_or_else(|| panic!("{item} by hand"));
        let times = (amount - had).div_ceil(recipe.outputs[0].1);
        self.hold(who, recipe.inputs.iter().map(|(input, n)| (*input, n * times)));
        let recipe = c.find_recipe(&recipe.id).unwrap();
        self.s.act(who, PlayerCommand::CraftByHand { recipe, times: times as u16 });
        self.s.until(1200, item, |s| s.players[who].has(item) >= amount);
        println!("{who}: made {amount} {item}, tick {}", self.s.server().game().world.tick());
    }

    /// All of these at once: making one can use up another that was already there.
    fn hold(&mut self, who: usize, all: impl IntoIterator<Item = (ItemId, u32)>) {
        let c = self.s.content.clone();
        let all: Vec<_> = all.into_iter().map(|(item, n)| (c.item(item).unwrap().id.clone(), n)).collect();
        while all.iter().any(|(item, n)| self.s.players[who].has(item) < *n) {
            for (item, n) in &all {
                self.obtain(who, item, *n);
            }
        }
    }

    fn pay(&mut self, who: usize, unlock: &str) {
        let c = self.s.content.clone();
        let id = c.find_unlock(unlock).unwrap();
        let cost = &c.unlock(id).unwrap().cost;
        self.hold(who, cost.iter().copied());
        for (item, amount) in cost {
            self.s.act(who, PlayerCommand::GiveForUnlock { unlock: id, item: *item, amount: *amount });
        }
        self.s.until(20, unlock, |s| s.players.iter().all(|p| p.client.unlocks().contains(&id)));
        println!("unlocked {unlock}, tick {}", self.s.server().game().world.tick());
    }

    fn pay_for(&mut self, who: usize, machine: &str) {
        let c = self.s.content.clone();
        self.hold(who, c.machine(c.find_machine(machine).unwrap()).unwrap().build_cost.iter().copied());
    }

    /// Puts something down with a click, a few metres before the feet, wherever it may stand.
    fn put(&mut self, who: usize, id: &str) -> EntityId {
        let c = self.s.content.clone();
        let kind = BuildKind::Machine { id: c.find_machine(id).unwrap() };
        let before = self.s.server().game().world.building().all().count();
        self.s.players[who].client.hold(Some(Choice::Block(kind)));
        let mut said = vec![];
        for far in [6000, 8000, 10_000, 12_000] {
            for around in 0..12 {
                let angle = f64::from(around) / 12.0 * std::f64::consts::TAU;
                let feet = self.feet(who);
                let (x, z) =
                    (feet.x + (angle.sin() * f64::from(far)) as i32, feet.z + (angle.cos() * f64::from(far)) as i32);
                let at = Pos::new(x, self.s.map.height(x, z), z);
                let (sight, _) = self.press(who, at, 0);
                let Some(ghost) = sight.ghost else { continue };
                if let Err(why) = ghost.allowed {
                    said.push(why);
                    continue;
                }
                self.press(who, at, key::PLACE);
                self.press(who, at, 0);
                self.s.run(60);
                let world = &self.s.server().game().world;
                let (now, last) = (world.building().all().count(), world.building().all().last().map(|b| b.0));
                if now > before {
                    self.s.players[who].client.hold(None);
                    let new = last.unwrap();
                    self.put.insert(new, at);
                    return new;
                }
                let notes = &self.s.players[who].notes;
                println!("{id}: clicked but nothing stands: {:?}", &notes[notes.len().saturating_sub(3)..]);
            }
        }
        panic!("{id} can stand nowhere: {said:?}");
    }

    fn put_in(&mut self, who: usize, entity: EntityId, item: &str, amount: u32) {
        let put = self.s.players[who].put(entity, item, amount);
        self.s.act(who, put);
    }

    fn block(&self, entity: EntityId) -> (BuildKind, Pos, u8) {
        match &self.s.players[0].client.building().get(entity).unwrap().shape {
            Shape::Block { kind, pos, turn } => (kind.clone(), *pos, *turn),
            Shape::Line { .. } => panic!("a line"),
        }
    }

    fn stands(&self, entity: EntityId) -> Pos {
        self.put[&entity]
    }

    /// Where a line of this sort joins a machine, in the world, and a place to stand before that.
    fn openings(&self, entity: EntityId, sort: PortKind) -> Vec<(Pos, Pos)> {
        let (BuildKind::Machine { id }, pos, turn) = self.block(entity) else { panic!("no machine") };
        let ports = self.s.content.machine(id).unwrap().ports.iter();
        ports
            .filter(|p| p.kind == sort)
            .map(|p| {
                let (at, out) = (pos.plus(p.pos.quarter_turns(turn)), p.out.quarter_turns(turn));
                (at, at.plus(Pos::new(out.x * 3000, 0, out.z * 3000)))
            })
            .collect()
    }

    fn shaft(&mut self, who: usize, from: EntityId, to: EntityId) {
        self.line(who, "shaft_1", PortKind::Shaft, from, to);
    }

    /// Two clicks: on an opening of the one, and on one of the other.
    fn line(&mut self, who: usize, id: &str, sort: PortKind, from: EntityId, to: EntityId) {
        let kind = self.s.content.find_transport(id).unwrap();
        let before = self.s.server().game().world.building().all().count();
        for (start, before_start) in self.openings(from, sort) {
            for (end, before_end) in self.openings(to, sort) {
                self.s.players[who].client.hold(Some(Choice::Line(kind)));
                let mut said = None;
                for (at, stand) in [(start, before_start), (end, before_end)] {
                    self.go(who, stand, 1000);
                    // The ghost comes back a moment after a click.
                    for _ in 0..60 {
                        said = self.press(who, at, 0).0.ghost.map(|g| g.allowed);
                    }
                    self.press(who, at, key::PLACE);
                    self.press(who, at, 0);
                }
                self.s.run(60);
                self.s.players[who].client.hold(None);
                if self.s.server().game().world.building().all().count() > before {
                    return;
                }
                println!("no {id} from {start:?} to {end:?}: {said:?}");
            }
        }
        panic!("no {id} at all");
    }

    /// The place of this kind in the ground that is nearest to here.
    fn ground(&self, from: Pos, kind: &str) -> Pos {
        let resource = self.s.content.find_resource(kind).unwrap();
        let near = self.s.map.deposits().filter(|(_, d)| d.resource == resource);
        near.map(|(_, d)| d.pos).min_by_key(|p| p.distance(from)).unwrap()
    }

    /// A machine paid for, placed here, with its own horse mill, driven and running.
    fn driven(&mut self, who: usize, id: &str, near: Pos) -> EntityId {
        let c = self.s.content.clone();
        let mut all: std::collections::BTreeMap<_, _> =
            ["plank", "peg", "barley"].map(|i| (c.find_item(i).unwrap(), 20)).into();
        for machine in ["horse_mill", id] {
            for (item, n) in &c.machine(c.find_machine(machine).unwrap()).unwrap().build_cost {
                *all.entry(*item).or_insert(0) += n;
            }
        }
        self.hold(who, all);
        self.go(who, near, 4000);
        let new = self.put(who, id);
        let mill = self.put(who, "horse_mill");
        self.shaft(who, mill, new);
        self.go(who, self.stands(mill), 9000);
        self.put_in(who, mill, "barley", 20);
        println!("{id} stands and is driven, tick {}", self.s.server().game().world.tick());
        new
    }

    fn feed_and_run(&mut self, who: usize, at: EntityId, recipe: &str, puts: &[(&str, u32)], out: &str, n: u32) {
        let c = self.s.content.clone();
        self.hold(who, puts.iter().map(|(i, n)| (c.find_item(i).unwrap(), *n)));
        self.go(who, self.stands(at), 6000);
        let recipe = Some(c.find_recipe(recipe).unwrap());
        self.s.act(who, PlayerCommand::SetRecipe { entity: at, recipe });
        for (item, n) in puts {
            self.put_in(who, at, item, *n);
        }
        self.s.until(200, out, |s| s.players[who].inside(at, out) >= n);
        println!("{n} {out} made, tick {}", self.s.server().game().world.tick());
    }
}

/// Everything of the first lessons, by one player who is alone.
#[test]
#[ignore = "needs the map that world/build_map.py makes; see above"]
fn one_player_alone_gets_to_a_mine_that_feeds_a_hearth() {
    let mut t = Two::new("alone", ff_client_core::content().unwrap(), &["Ada"]);
    let home = t.feet(0);
    t.pay(0, "first_tools");
    let bench = t.driven(0, "shaping_bench", home);
    t.feed_and_run(0, bench, "plank", &[("oak_log", 10)], "plank", 5);
    t.pay(0, "the_first_field");
    let field = t.ground(home, "barley_field");
    let farm = t.driven(0, "farmstead", field);
    t.s.until(200, "harvest", |s| s.players[0].inside(farm, "barley") >= 5);
    t.pay(0, "fire_and_iron");
    let hearth = t.driven(0, "hearth", home.plus(Pos::new(0, 0, -25_000)));
    t.feed_and_run(0, hearth, "iron_bar", &[("iron_ore", 20)], "iron_bar", 5);
    t.pay(0, "first_mine");
    let vein = t.ground(home, "iron_ore_vein");
    let mine = t.driven(0, "mine_head_1", vein);
    t.s.until(200, "ore from the mine", |s| s.players[0].inside(mine, "iron_ore") >= 5);
    t.pay(0, "moving_goods");
    let hearth = t.driven(0, "hearth", vein.plus(Pos::new(20_000, 0, 0)));
    let c = t.s.content.clone();
    t.s.act(0, PlayerCommand::SetRecipe { entity: hearth, recipe: c.find_recipe("iron_bar") });
    t.hold(0, ["plank", "rope"].map(|i| (c.find_item(i).unwrap(), 40)));
    t.line(0, "belt_1", PortKind::Belt, mine, hearth);
    t.s.until(300, "iron from the belt", |s| s.players[0].inside(hearth, "iron_bar") >= 3);
    println!("one player has a mine feeding a hearth after {} s", t.s.server().game().world.tick() / 20);
}

#[test]
#[ignore = "needs the map that world/build_map.py makes; see above"]
fn from_the_first_ore_to_a_running_machine() {
    let mut t = Two::new("whole-game", ff_client_core::content().unwrap(), &["Ada", "Bob"]);
    t.pay(0, "first_tools");
    t.pay_for(0, "horse_mill");
    let mill = t.put(0, "horse_mill");
    // Bob puts his bench beside it.
    t.pay_for(1, "shaping_bench");
    t.go(1, t.stands(mill), 16_000);
    let bench = t.put(1, "shaping_bench");
    // Bob joins the two with a shaft, Ada feeds the horses, and the bench saws what Bob brings.
    t.hold(1, [(t.s.content.find_item("plank").unwrap(), 30), (t.s.content.find_item("peg").unwrap(), 15)]);
    t.shaft(1, mill, bench);
    t.obtain(0, "barley", 20);
    t.go(0, t.stands(mill), 9000);
    t.put_in(0, mill, "barley", 20);
    t.obtain(1, "oak_log", 10);
    t.go(1, t.stands(bench), 5000);
    let recipe = t.s.content.find_recipe("plank");
    t.s.act(1, PlayerCommand::SetRecipe { entity: bench, recipe });
    t.put_in(1, bench, "oak_log", 10);
    t.s.until(120, "sawn planks", |s| s.players[1].inside(bench, "plank") >= 6);
    let had = t.s.players[1].has("plank");
    let item = t.s.content.find_item("plank").unwrap();
    t.s.act(1, PlayerCommand::Take { entity: bench, item, amount: 6 });
    t.s.until(20, "the planks", |s| s.players[1].has("plank") >= had + 6);
    assert!(t.s.players.iter().all(|p| *p.client.state() == State::Playing));
    println!("two players have a running workshop after {} s", t.s.server().game().world.tick() / 20);
}

#[path = "whole_game/campaign.rs"]
mod campaign;
