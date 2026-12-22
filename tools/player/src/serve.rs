//! The large factory on the real server, with a client in it for each player: what the server
//! needs for a tick, what it sends to a player, and how large the save is. Real time, because
//! a bad line has its delays in real time.

use super::Done;
use ff_base::{STEPS_PER_SECOND, STEPS_PER_TICK};
use ff_client_core::{Client, State as Shown};
use ff_net::relay::{Relay, AWFUL, MOBILE};
use ff_net::Limits;
use ff_save::{Head, State as _, Store};
use ff_server::{Game, Options, Server};
use ff_world::World;
use serde_json::json;
use std::time::{Duration, Instant};

const STEP: Duration = Duration::from_nanos(1_000_000_000 / STEPS_PER_SECOND);
/// Time to get everybody in and to send them what is around them. Not measured.
const WARM_UP: Duration = Duration::from_secs(60);

/// Plays `seconds` on the server. With `bad_lines`, every second player is on a mobile line and
/// every fourth on an awful one. The last line printed is for the budget check.
pub fn serve(world: World, players: usize, seconds: u64, bad_lines: bool) -> Done {
    let (content, map) = (world.content().clone(), world.map().clone());
    let folder = std::env::temp_dir().join(format!("ff-load-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&folder);
    let result = play(world, content, map, &folder, players, seconds, bad_lines);
    let _ = std::fs::remove_dir_all(&folder);
    result
}

fn play(
    world: World,
    content: std::sync::Arc<ff_content::Content>,
    map: std::sync::Arc<ff_terrain::Map>,
    folder: &std::path::Path,
    players: usize,
    seconds: u64,
    bad_lines: bool,
) -> Done {
    // A save as the server writes it: the built world, and nobody on the list of people yet.
    let mut sections = world.sections();
    let empty = Game::new(content.clone(), map.clone(), 1)?;
    sections.push(empty.sections().pop().ok_or("no list of people")?);
    let options = Options {
        // Saves happen while the ticks are measured.
        save_every_steps: 15 * STEPS_PER_SECOND,
        limits: Limits { per_address: 100, ..Limits::server() },
        ..Options::default()
    };
    let head = Head::new(world.step(), 1, content.hash, &sections);
    drop(world);
    drop(Store::create(folder, options.build, &head, &sections).map_err(|e| e.to_string())?);
    let begin = Instant::now();
    let mut server = Server::open(folder, content.clone(), map.clone(), options)?;
    let load_ms = begin.elapsed().as_secs_f64() * 1000.0;

    let invitation = server.invitation();
    let proof = invitation.split_once('#').ok_or("no fingerprint")?.1.to_string();
    let (mut relays, mut clients, mut lines) = (vec![], vec![], vec![]);
    for i in 0..players {
        let line = match (bad_lines, i % 4) {
            (true, 1) => Some(("mobile", MOBILE)),
            (true, 3) => Some(("awful", AWFUL)),
            _ => None,
        };
        let mut way = invitation.clone();
        if let Some((_, profile)) = line {
            let relay = Relay::start(server.address(), profile, i as u64 + 1);
            way = format!("{}#{proof}", relay.address);
            relays.push(relay);
        }
        let token = format!("the token of p{i}, long enough");
        let team = ff_api::TeamId(i as u16);
        clients.push(Client::connect(content.clone(), map.clone(), &way, &format!("p{i}"), team, &token)?);
        lines.push(line.map_or("good", |(name, _)| name));
    }

    let mut next = Instant::now();
    let mut frame = |server: &mut Server, clients: &mut [Client]| -> Done<Duration> {
        let begin = Instant::now();
        server.step()?;
        let took = begin.elapsed();
        let step_us = u64::try_from(STEP.as_micros()).map_err(|e| e.to_string())?;
        for client in clients {
            client.update(step_us);
            client.notes();
        }
        next += STEP;
        std::thread::sleep(next.saturating_duration_since(Instant::now()));
        Ok(took)
    };
    let begin = Instant::now();
    while begin.elapsed() < WARM_UP && !clients.iter().all(|c| *c.state() == Shown::Playing) {
        frame(&mut server, &mut clients)?;
    }
    for _ in 0..10 * STEPS_PER_SECOND {
        frame(&mut server, &mut clients)?;
    }
    let outside: Vec<usize> = (0..players).filter(|i| *clients[*i].state() != Shown::Playing).collect();
    if let Some(&i) = outside.first() {
        return Err(format!("p{i} on a {} line is not in: {:?}", lines[i], clients[i].state()));
    }

    let sent = server.bytes_out;
    let mut ticks = vec![];
    for _ in 0..seconds * STEPS_PER_SECOND / STEPS_PER_TICK {
        let mut tick = Duration::ZERO;
        for _ in 0..STEPS_PER_TICK {
            tick += frame(&mut server, &mut clients)?;
        }
        ticks.push(tick);
    }
    let down_kbit_s = (server.bytes_out - sent) as f64 * 8.0 / 1000.0 / seconds as f64 / players as f64;
    for (i, client) in clients.iter().enumerate() {
        if *client.state() != Shown::Playing || client.differences() > 0 {
            let (state, wrong) = (client.state(), client.differences());
            return Err(format!("p{i} on a {} line ends {state:?} with {wrong} differences", lines[i]));
        }
    }
    if !server.game().world.imbalance().is_empty() {
        return Err("items are wrong after the run".into());
    }
    let save_bytes: usize = server.game().sections().iter().map(|s| s.bytes.len()).sum();
    ticks.sort_unstable();
    let ms = |part: usize| ticks[(ticks.len() - 1) * part / 100].as_secs_f64() * 1000.0;
    println!(
        "{}",
        json!({
            "players": players, "bad_lines": bad_lines,
            "things": server.game().world.building().all().count(),
            "tick_ms_p99": ms(99), "tick_ms_worst": ms(100), "tick_ms_middle": ms(50),
            "down_kbit_s": down_kbit_s, "save_bytes": save_bytes,
            "memory_mb": super::memory()? / 1000, "load_ms": load_ms,
        })
    );
    server.stop()
}
