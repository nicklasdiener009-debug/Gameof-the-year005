//! Not a check but a measurement, with 40 players on one server:
//! `cargo test --release -p ff-server --test speed -- --ignored --nocapture`

mod common;

use common::*;
use ff_api::*;
use ff_net::Limits;
use ff_server::Options;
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
    s.start(Options { limits: Limits { per_address: 100, ..Limits::server() }, ..Options::default() });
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
