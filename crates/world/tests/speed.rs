//! What one step costs with 40 players in a large factory. Run it alone, in release mode:
//! cargo test -p ff-world --release --test speed -- --ignored --nocapture

mod common;

use common::*;
use ff_api::*;
use ff_base::{Pos, Rng, Wire};
use ff_content::*;
use ff_terrain::Map;
use ff_world::World;
use std::sync::Arc;
use std::time::{Duration, Instant};

const PLAYERS: i32 = 40;
/// Each player builds this many modules, one after the other to the north.
const MODULES: i32 = 124;
/// Room of a module from west to east and from south to north.
const WIDE: i32 = 44_000;
const LONG: i32 = 40_000;
/// Where the builder stands in a module: a lane between the machines, close to all.
const STAND: (i32, i32) = (26_000, 18_000);
const SITES: (i32, i32) = (5, 4);

/// Flat land with a grove for each module, 20 sites, and a start for each player.
fn flat_map(c: &Content) -> Map {
    let (wide, long) = (WIDE * PLAYERS, LONG * MODULES + 40_000);
    let points = ((wide / 2000 + 1) as u32, (long / 2000 + 1) as u32);
    let mut out = b"FFMP".to_vec();
    out.extend_from_slice(&1u16.to_le_bytes());
    ((0i32, 0i32), points).put(&mut out);
    out.extend(std::iter::repeat_n(0u8, (points.0 * points.1) as usize));
    let (w, l) = (wide / SITES.0, LONG * MODULES / SITES.1); // no module lies across a border
    let sites = (0..SITES.0).flat_map(|i| (0..SITES.1).map(move |k| (i * w + w / 2, k * l + l / 2)));
    sites.collect::<Vec<(i32, i32)>>().put(&mut out);
    (0..PLAYERS).map(|p| (p * WIDE + STAND.0, STAND.1)).collect::<Vec<(i32, i32)>>().put(&mut out);
    ((PLAYERS * MODULES) as u64).put(&mut out);
    for p in 0..PLAYERS {
        for m in 0..MODULES {
            ("oak_log_grove".to_string(), p * WIDE + 20_000, m * LONG + 7000, 100u16).put(&mut out);
        }
    }
    Map::from_pack(c, &out).unwrap()
}

struct Crew {
    w: World,
    all: Vec<PlayerId>,
}

impl Crew {
    fn run(&mut self, steps: u32) {
        (0..steps).for_each(|_| self.w.advance());
    }
    fn each(&mut self, command: impl Fn(&World, usize) -> PlayerCommand) {
        for i in 0..self.all.len() {
            let command = command(&self.w, i);
            let done = self.w.apply(&Command::Player { player: self.all[i], command: command.clone() });
            done.unwrap_or_else(|e| panic!("player {i}: {command:?}: {e:?}"));
        }
    }
    fn conjure(&mut self, id: &str) {
        let recipe = self.w.content().find_recipe(&format!("~{id}")).unwrap();
        self.each(|_, _| PlayerCommand::CraftByHand { recipe, times: 1 });
        self.run(3);
    }
}

/// A lodge, two benches in a row, a chest and a horse mill, joined by belts and shafts.
fn build(crew: &mut Crew, module: i32) {
    let c = crew.w.content().clone();
    let first = crew.w.building().all().last().map_or(1, |(e, _)| e.0 + 1);
    let players = crew.all.len() as u32;
    // Everyone places the same thing in turn, so ids follow from the order.
    let of = move |thing: u32, i: usize| EntityId(first + thing * players + i as u32);
    for (id, x, z) in [
        ("foresters_lodge", 20_000, 7000),
        ("shaping_bench", 20_000, 17_000),
        ("shaping_bench", 20_000, 26_000),
        ("chest", 20_000, 33_000),
        ("horse_mill", 32_500, 8000),
    ] {
        let kind = kind(&c, id);
        crew.each(|_, i| PlayerCommand::Place {
            kind: kind.clone(),
            pos: Pos::new(i as i32 * WIDE + x, 0, module * LONG + z),
            turn: QuarterTurn::default(),
        });
    }
    let line = |kind: &str, a: (u32, u8), b: (u32, u8)| {
        let kind = c.find_transport(kind).unwrap();
        move |w: &World, i: usize| {
            let (from, to) = (port(of(a.0, i), a.1), port(of(b.0, i), b.1));
            PlayerCommand::PlaceLine { kind, from, to, via: way(w, kind, from, to) }
        }
    };
    crew.each(line("belt_1", (0, 0), (1, 0)));
    crew.each(line("belt_1", (1, 1), (2, 0)));
    crew.each(line("belt_1", (2, 1), (3, 0)));
    crew.each(line("shaft_1", (4, 1), (0, 2)));
    crew.each(line("shaft_1", (0, 1), (1, 2)));
    crew.each(line("shaft_1", (1, 3), (2, 3)));
    for (bench, recipe) in [(1, "plank"), (2, "peg")] {
        let recipe = c.find_recipe(recipe);
        crew.each(|_, i| PlayerCommand::SetRecipe { entity: of(bench, i), recipe });
    }
    let item = c.find_item("fodder").unwrap();
    crew.each(|_, i| PlayerCommand::Put { entity: of(4, i), item, amount: 50 });
}

fn report(what: &str, mut times: Vec<Duration>) {
    times.sort();
    let sum: Duration = times.iter().sum();
    let at = |pct: usize| times[(times.len() - 1) * pct / 100];
    println!("{what}: mean {:?}, 99% {:?}, worst {:?}", sum / times.len() as u32, at(99), at(100));
}

#[test]
#[ignore = "measures time"]
fn one_step_of_a_large_world() {
    let mut c = easy_content(true);
    let real = real_content();
    // With the power that they really need.
    c.machines.iter_mut().zip(&real.machines).for_each(|(m, r)| m.power_w = r.power_w);
    let c = Arc::new(c);
    let mut w = World::new(c.clone(), Arc::new(flat_map(&c)), 1).unwrap();
    w.apply(&started(1)).unwrap();
    let all = (0..PLAYERS as u16).map(|i| w.apply(&join(&format!("p{i}"), i)).unwrap().unwrap()).collect();
    let mut crew = Crew { w, all };

    let begin = Instant::now();
    for module in 0..MODULES {
        while crew.w.players().get(crew.all[0]).unwrap().pos.z < module * LONG + STAND.1 {
            crew.each(|_, _| walk(0, 127));
            crew.run(1);
        }
        crew.each(|_, _| stand());
        for id in ["plank", "peg", "rope", "nail", "iron_strap", "timber_beam", "iron_bar", "fodder"] {
            let least = if id == "plank" { 150 } else { 50 };
            while crew.w.players().get(crew.all[0]).unwrap().bag.count(c.find_item(id).unwrap()) < least {
                crew.conjure(id);
            }
        }
        build(&mut crew, module);
    }
    let count = |machines: bool| {
        let all = crew.w.building().all();
        all.filter(|(_, b)| matches!(b.shape, ff_building::Shape::Block { .. }) == machines).count()
    };
    println!(
        "{} machines and {} belts and shafts, built in {:?} and {} steps",
        count(true),
        count(false),
        begin.elapsed(),
        crew.w.step()
    );
    crew.run(60 * 60);

    // Everybody runs about among the machines and works on them.
    let mut rng = Rng::new(1, "speed");
    let (mut steps, mut ticks, mut commands) = (vec![], vec![], vec![]);
    let recipe = c.find_recipe("~plank").unwrap();
    for step in 0..60 * 30 {
        for (i, &player) in crew.all.iter().enumerate() {
            let command = match (step + i) % 30 {
                0 => walk(rng.below(256) as u8 as i8, rng.below(256) as u8 as i8),
                10 => PlayerCommand::CraftByHand { recipe, times: 1 },
                20 => {
                    let BuildKind::Structure { id } = kind(&c, "timber_wall") else { unreachable!() };
                    let pos = crew.w.players().get(player).unwrap().pos.plus(Pos::new(2000, 0, 3000));
                    PlayerCommand::Place { kind: BuildKind::Structure { id }, pos, turn: QuarterTurn::default() }
                }
                _ => continue,
            };
            let begin = Instant::now();
            let _ = crew.w.apply(&Command::Player { player, command });
            commands.push(begin.elapsed());
        }
        let begin = Instant::now();
        crew.w.advance();
        let took = begin.elapsed();
        if crew.w.step().is_multiple_of(3) {
            ticks.push(took)
        } else {
            steps.push(took)
        }
    }
    let views = crew.w.building().all().filter_map(|(e, _)| crew.w.factory().view(&c, e));
    let running = views.filter(|v| v.progress.is_some_and(|p| p < 1000)).count();
    println!("{running} machines are running, the others wait for goods or room");
    report("a step with a factory tick", ticks);
    report("a step without one", steps);
    report("a command", commands);

    let begin = Instant::now();
    let saved = crew.w.sections();
    let bytes: usize = saved.iter().map(|s| s.bytes.len()).sum();
    println!("writing the state: {:?}, {bytes} bytes", begin.elapsed());
    let begin = Instant::now();
    let w = loaded(&crew.w, &saved).unwrap();
    println!("reading it: {:?}", begin.elapsed());
    let begin = Instant::now();
    assert_eq!(w.imbalance(), []);
    println!("counting every item: {:?}", begin.elapsed());
}

fn walk(right: i8, forward: i8) -> PlayerCommand {
    let (right, forward) = (Axis::new(right), Axis::new(forward));
    PlayerCommand::Move { right, forward, turn: 0, jump: false, sprint: true }
}
