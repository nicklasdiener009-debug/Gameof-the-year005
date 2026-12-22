//! Not checks but measurements, with 40 players on one server. Run them alone:
//! `cargo test --release -p ff-server --test speed -- --ignored --nocapture --test-threads 1`

mod common;

use common::*;
use ff_api::*;
use ff_base::{hash32, Pos, STEPS_PER_TICK};
use ff_client_core::State as Shown;
use ff_content::Content;
use ff_net::Limits;
use ff_save::{Head, State, Store};
use ff_server::{Entry, Game, Options};
use ff_terrain::{Land, Map, Pack, PackDeposit, Site};
use std::sync::Arc;
use std::time::{Duration, Instant};

fn show(what: &str, times: &mut [Duration]) {
    times.sort_unstable();
    let part = |n: usize| times[(times.len() - 1) * n / 100].as_secs_f64() * 1e3;
    println!("{what}: middle {:.2} ms, 99 % {:.2} ms, worst {:.2} ms", part(50), part(99), part(100));
}

#[test]
#[ignore]
fn forty_players() {
    let mut s = Stage::new("speed", FAST);
    s.server.take().unwrap().stop().unwrap();
    s.start(Options { limits: Limits { per_address: 100, ..Limits::server() }, ..open() });
    for n in 0..40u16 {
        let who = s.join(&format!("P{n}"), n / 4);
        s.conjure(who, &["plank", "peg", "rope", "iron_bar", "nail", "iron_strap", "timber_beam"]);
        // A working bench for each, at the first free place around.
        let at = s.players[who].client.me().pos;
        let places = (0..36).map(|i| (at.x + i % 6 * 7000 - 17_500, at.z + i / 6 * 8000 - 20_000));
        for (x, z) in places {
            let bench = s.players[who].placing("shaping_bench", x, z);
            if s.attempt(who, bench).is_ok() {
                let bench = s.server().game().world.building().all().last().unwrap().0;
                // Those that are out of reach just stand there.
                let recipe = s.content.find_recipe("nail");
                let _ = s.attempt(who, PlayerCommand::SetRecipe { entity: bench, recipe });
                let iron = s.players[who].put(bench, "iron_bar", 10);
                let _ = s.attempt(who, iron);
                break;
            }
        }
    }
    let (mut steps, mut ticks, mut flushes, mut updates) = (vec![], vec![], vec![], vec![]);
    let before = s.server().bytes_out;
    let start = Instant::now();
    for n in 0..1800 {
        for (i, p) in s.players.iter_mut().enumerate() {
            if (n + i) % 45 == 0 {
                p.client.send([walk(127, 0), walk(-127, 0)][(n + i) / 45 % 2].clone());
            }
            let now = Instant::now();
            p.client.update(STEP_US);
            updates.push(now.elapsed());
            p.client.notes();
        }
        let server = s.server.as_mut().unwrap();
        let now = Instant::now();
        server.step().unwrap();
        let took = now.elapsed();
        if server.game().world.step().is_multiple_of(3) {
            flushes.push(server.last_flush);
            ticks.push(took - server.last_flush);
        } else {
            steps.push(took);
        }
        std::thread::sleep((start + REAL * n as u32).saturating_duration_since(Instant::now()));
    }
    assert_eq!(s.server().players(), 40);
    let kb = (s.server().bytes_out - before) as f64 / 1000.0 / 30.0 / 40.0;
    println!("{} things built, {kb:.1} kB a second for each player", s.server().game().world.building().all().count());
    show("a step", &mut steps);
    show("a step with a tick and messages, without the flush", &mut ticks);
    show("the flush", &mut flushes);
    show("a client's update", &mut updates);
}

/// Teams, and how many modules of five machines and three belts each of them has, in
/// columns from west to east.
const TEAMS: i32 = 10;
const MODULES: i32 = 400;
const COLUMNS: i32 = 10;
const ROWS: i32 = MODULES / COLUMNS;
const WIDE: i32 = 44_000;
const LONG: i32 = 40_000;
/// Where the builder stands in a module.
const STAND: (i32, i32) = (25_500, 21_500);

/// The south-west corner of a module. The columns go north and south in turn, so the next
/// one is always near.
fn corner(team: i32, module: i32) -> (i32, i32) {
    let (column, row) = (module / ROWS, module % ROWS);
    let row = if column % 2 == 0 { row } else { ROWS - 1 - row };
    ((team * COLUMNS + column - TEAMS * COLUMNS / 2) * WIDE, (row - ROWS / 2) * LONG)
}

/// Flat land with one site for each team and a grove for each module.
fn flat_map(c: &Content) -> Map {
    let mut pack = Pack::bare(Land::made_up(35, |_, _| 0));
    pack.resources = vec!["oak_log_grove".into()];
    pack.site_kinds = vec!["ore".into()];
    pack.starts = (0..TEAMS as u16).collect();
    for team in 0..TEAMS {
        let x = corner(team, 0).0 + COLUMNS * WIDE / 2;
        pack.sites.push(Site { id: format!("ore_{team}"), kind: 0, region: 0, x, z: 0, radius_m: 800 });
        for (x, z) in (0..MODULES).map(|m| corner(team, m)) {
            let (x, z) = (x + 20_000, z + 7000);
            pack.deposits.push(PackDeposit { resource: 0, purity_pct: 100, site: team as u16, x, z });
        }
    }
    Map::new(c, pack).unwrap()
}

/// Every team fills its site, by the same commands as players at home.
fn build(c: &Arc<Content>, map: &Arc<Map>) -> Game {
    let mut g = Game::new(c.clone(), map.clone(), 1).unwrap();
    g.world.apply(&Command::Server { command: ServerCommand::Started { epoch: 1 } }).unwrap();
    for team in 0..TEAMS as u16 {
        let name = format!("P{}", team * 4);
        let token = hash32(format!("the token of {name}, long enough").as_bytes());
        g.carry_out(&Entry::Join { name, team: TeamId(team), token, run: 1, code: None }).unwrap();
    }
    let all: Vec<PlayerId> = g.world.players().all().map(|p| p.0).collect();
    let each = |g: &mut Game, command: &dyn Fn(usize) -> PlayerCommand| {
        for (i, player) in all.iter().enumerate() {
            let command = command(i);
            let done = g.world.apply(&Command::Player { player: *player, command: command.clone() });
            done.unwrap_or_else(|e| panic!("team {i}: {command:?}: {e:?}"));
        }
    };
    for m in 0..MODULES {
        loop {
            let at: Vec<Pos> = all.iter().map(|p| g.world.players().get(*p).unwrap().pos).collect();
            let way = |i: usize| {
                let to = |d: i32| if d.abs() < 300 { 0 } else { 127 * d.signum() as i8 };
                let (x, z) = corner(i as i32, m);
                (to(x + STAND.0 - at[i].x), to(z + STAND.1 - at[i].z))
            };
            each(&mut g, &|i| walk(way(i).0, way(i).1));
            if (0..all.len()).all(|i| way(i) == (0, 0)) {
                break;
            }
            g.world.advance();
        }
        for id in ["plank", "peg", "rope", "nail", "iron_strap", "timber_beam", "iron_bar"] {
            let (item, recipe) = (c.find_item(id).unwrap(), c.find_recipe(&format!("~{id}")).unwrap());
            while g.world.players().get(all[0]).unwrap().bag.count(item) < 60 {
                each(&mut g, &|_| PlayerCommand::CraftByHand { recipe, times: 1 });
                (0..4).for_each(|_| g.world.advance());
            }
        }
        let first = g.world.building().all().last().map_or(1, |(e, _)| e.0 + 1);
        for (id, x, z) in [
            ("foresters_lodge", 20_000, 7000),
            ("shaping_bench", 20_000, 17_000),
            ("shaping_bench", 20_000, 26_000),
            ("chest", 20_000, 33_000),
            ("chest", 32_500, 8000),
        ] {
            let kind = BuildKind::Machine { id: c.find_machine(id).unwrap() };
            each(&mut g, &|i| {
                let from = corner(i as i32, m);
                let pos = Pos::new(from.0 + x, 0, from.1 + z);
                PlayerCommand::Place { kind: kind.clone(), pos, turn: QuarterTurn::default() }
            });
        }
        // Everybody places the same in turn, so the ids follow from the order.
        let of = |thing: i32, i: usize| EntityId(first + (thing * TEAMS) as u32 + i as u32);
        let belt = c.find_transport("belt_1").unwrap();
        for (a, out, b) in [(0, 0, 1), (1, 1, 2), (2, 1, 3)] {
            each(&mut g, &|i| {
                let (from, to) = (PortRef { entity: of(a, i), port: out }, PortRef { entity: of(b, i), port: 0 });
                PlayerCommand::PlaceLine { kind: belt, from, to, via: vec![] }
            });
        }
        for (bench, recipe) in [(1, "plank"), (2, "peg")] {
            let recipe = c.find_recipe(recipe);
            each(&mut g, &|i| PlayerCommand::SetRecipe { entity: of(bench, i), recipe });
        }
        g.world.take_changes();
        g.world.take_events();
    }
    while !g.world.step().is_multiple_of(STEPS_PER_TICK) {
        g.world.advance();
    }
    g
}

/// 20,000 machines on ten sites, and everybody runs about among the things of their team.
/// With `FF_STILL` nobody moves.
#[test]
#[ignore]
fn a_large_world() {
    let mut s = Stage::new("empty", FAST);
    s.server.take().unwrap().stop().unwrap();
    s.folder = Folder::new("large");
    s.map = Arc::new(flat_map(&s.content));
    let g = build(&s.content, &s.map);
    let blocks = g.world.building().all().filter(|(e, _)| g.world.building().solid(*e).is_some()).count();
    println!("{blocks} machines and {} belts", g.world.building().all().count() - blocks);
    let start = Instant::now();
    let sections = g.sections();
    let written = start.elapsed();
    let head = Head::new(g.step(), 1, s.content.hash, &sections);
    let bytes: usize = sections.iter().map(|s| s.bytes.len()).sum();
    println!("the state: {bytes} bytes, written in {written:?} and hashed in {:?}", start.elapsed() - written);
    Store::create(&s.folder.0, [0; 20], &head, &sections).unwrap().finish(g.step(), head.hash).unwrap();
    s.start(Options {
        limits: Limits { per_address: 100, ..Limits::server() },
        save_every_steps: 600,
        ..Options::default()
    });
    let address = s.server().invitation();
    for n in 0..40u16 {
        let client = s.client(&address, &format!("P{n}"), n / 4);
        s.players.push(Player { client, notes: vec![] });
    }

    let still = std::env::var_os("FF_STILL").is_some();
    let (mut coming, mut steps, mut ticks, mut seconds, mut saves) = (vec![], vec![], vec![], vec![], vec![]);
    let (mut all, mut without, mut flushes) = (vec![], vec![], vec![]);
    let (mut n, mut measured, mut next) = (0, 0, Instant::now());
    while measured < 60 * 60 {
        for (i, p) in s.players.iter_mut().enumerate() {
            if !still && (n + i).is_multiple_of(45) {
                p.client.send(walk([127, -127][(n + i) / 45 % 2], 0));
            }
            p.client.update(STEP_US);
            p.client.notes();
        }
        n += 1;
        let server = s.server.as_mut().unwrap();
        let now = Instant::now();
        server.step().unwrap();
        let took = now.elapsed();
        let step = server.game().step();
        let ready = |p: &Player| p.client.mirrors().first().is_some_and(|m| m.confirmed > 0);
        if measured == 0 && !s.players.iter().all(ready) {
            assert!(n < 60 * 120, "{:?}", s.players.iter().map(|p| p.client.state()).collect::<Vec<_>>());
            coming.push(took);
        } else {
            measured += 1;
            if step.is_multiple_of(STEPS_PER_TICK) {
                all.push(took);
                without.push(took - server.last_flush);
                flushes.push(server.last_flush);
            }
            match step {
                _ if step.is_multiple_of(600) => saves.push(took),
                _ if step.is_multiple_of(60) => seconds.push(took),
                _ if step.is_multiple_of(STEPS_PER_TICK) => ticks.push(took),
                _ => steps.push(took),
            }
        }
        // Forty clients and the server in one place may be too much for real time.
        next = (next + REAL).max(Instant::now());
        std::thread::sleep(next.saturating_duration_since(Instant::now()));
    }
    assert!(s.players.iter().all(|p| *p.client.state() == Shown::Playing && p.client.differences() == 0));
    show("while forty join", &mut coming);
    show("a step", &mut steps);
    show("a tick", &mut ticks);
    show("a tick with the hash of everything", &mut seconds);
    show("a tick with a save", &mut saves);
    show("all ticks", &mut all);
    show("all ticks without the flush", &mut without);
    show("the flush, which waits for the disk", &mut flushes);
}

/// Twenty people of one team within sight of each other. All of them walk, and each does
/// something every second: puts something in, takes it out, builds, takes away, crafts.
#[test]
#[ignore]
fn twenty_close_together() {
    let mut content = easy_content();
    content.balance.insert("team_most_players".into(), 20);
    let mut s = Stage::with("crowd", FAST, content);
    s.server.take().unwrap().stop().unwrap();
    s.start(Options { limits: Limits { per_address: 100, ..Limits::server() }, ..open() });
    let mut chests = vec![];
    for n in 0..20u16 {
        let who = s.join(&format!("P{n}"), 0);
        s.conjure(who, &["plank", "peg", "nail"]);
        let at = s.players[who].client.me().pos;
        let places = (0..36).map(|i| (at.x + i % 6 * 3000 - 7500, at.z + i / 6 * 3000 - 7500));
        chests.push(places.into_iter().find_map(|(x, z)| {
            let chest = s.players[who].placing("chest", x, z);
            let done = s.attempt(who, chest).is_ok();
            done.then(|| (s.server().game().world.building().all().last().unwrap().0, x, z))
        }));
    }
    let chests: Vec<_> = chests.into_iter().map(|c| c.expect("room for a chest")).collect();
    s.run(120);
    assert!(s.players.iter().all(|p| p.client.others().len() == 19), "all see each other");
    let (seconds, before) = (60, s.server().bytes_out);
    s.players.iter_mut().for_each(|p| p.notes.clear());
    let (mut done, mut sent) = (0, 0);
    for n in 0..seconds * 60 {
        for (i, p) in s.players.iter_mut().enumerate() {
            if (n + i) % 45 == 0 {
                p.client.send([walk(127, 0), walk(-127, 0)][(n + i) / 45 % 2].clone());
            }
            if (n + 3 * i) % 60 == 0 {
                let (_, x, z) = chests[i];
                let at = p.client.me().pos;
                let near = chests.iter().min_by_key(|(_, x, z)| x.abs_diff(at.x).max(z.abs_diff(at.z)));
                let chest = near.unwrap().0;
                let (x, z) = (x, z - 17_000);
                let second = p.client.building().all().find(|(_, b)| match b.shape {
                    ff_client_core::Shape::Block { pos, .. } => (pos.x, pos.z) == (x, z),
                    _ => false,
                });
                let second = second.map(|(e, _)| e);
                let command = match (n + 3 * i) / 60 % 5 {
                    0 => p.put(chest, "nail", 1),
                    1 => PlayerCommand::Take { entity: chest, item: p.item("nail"), amount: 1 },
                    2 => p.placing("chest", x, z),
                    3 => PlayerCommand::Remove { entity: second.unwrap_or_default() },
                    _ => p.conjuring("nail"),
                };
                sent += 1;
                p.client.send(command);
            }
        }
        s.frame();
        for p in &mut s.players {
            done += p.notes.drain(..).filter(|n| matches!(n, ff_client_core::Note::Done { .. })).count();
        }
    }
    let each = (s.server().bytes_out - before) as f64 / seconds as f64 / 20.0;
    println!("{done} of {sent} wishes done; {each:.0} bytes a second for each player, {:.1} kbit/s", each * 0.008);
}
