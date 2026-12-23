//! A disk that takes 300 ms for every flush: people go on moving smoothly, only goods and answers wait, and nobody
//! hears of anything that a crash could undo.
//! `cargo test -p ff-server --test slow_disk -- --nocapture`

mod common;

use common::*;
use ff_client_core::State;
use ff_server::{Options, Server};
use std::time::{Duration, Instant};

const SLOW: Duration = Duration::from_millis(300);
const SECONDS: u32 = 8;

/// What a power cut now would leave: a flush that is still going on is not in it.
fn copy(from: &Folder, name: String) -> Folder {
    let to = Folder::new(&name);
    for file in std::fs::read_dir(&from.0).unwrap().map(|f| f.unwrap().path()) {
        // Old saves are deleted while we copy.
        let _ = std::fs::copy(&file, to.0.join(file.file_name().unwrap()));
    }
    to
}

struct Felt {
    /// Of the server.
    longest_step: Duration,
    /// How long Ada saw Bob stand while he walked.
    longest_stop: u32,
    answered: usize,
}

/// Bob walks to and fro and makes things, and Ada looks on.
fn play(name: &str) -> Felt {
    let mut s = Stage::new(name, REAL);
    s.server.take().unwrap().stop().unwrap();
    // Also the turn from one log to the next is slow.
    s.start(Options { save_every_steps: 150, ..open() });
    let (ada, bob) = (s.join("Ada", 0), s.join("Bob", 0));
    s.server.as_mut().unwrap().slow_disk(SLOW);
    let mut felt = Felt { longest_step: Duration::ZERO, longest_stop: 0, answered: 0 };
    let (mut tickets, mut crashes) = (vec![], vec![]);
    let (mut before, mut stop) = (None, 0);
    let mut next = Instant::now();
    for n in 0..60 * SECONDS {
        if n % 90 == 0 {
            s.players[bob].client.send(walk(if n / 90 % 2 == 0 { 127 } else { -127 }, 0));
        }
        if n % 20 == 0 {
            let peg = s.players[bob].conjuring("peg");
            tickets.push(s.players[bob].client.send(peg));
        }
        let server = s.server.as_mut().unwrap();
        let start = Instant::now();
        server.step_ahead().unwrap();
        felt.longest_step = felt.longest_step.max(start.elapsed());
        for p in &mut s.players {
            p.client.update(STEP_US);
            p.notes.extend(p.client.notes());
        }
        if n % 37 == 36 {
            let told = tickets.iter().filter(|t| s.players[bob].answer(**t).is_some()).max().copied();
            crashes.push((copy(&s.folder, format!("{name}-{n}")), told));
        }
        let now = s.players[ada].client.others().first().map(|o| o.feet);
        stop = if now == before { stop + 1 } else { 0 };
        before = now;
        if n > 60 {
            felt.longest_stop = felt.longest_stop.max(stop);
        }
        next = (next + REAL).max(Instant::now());
        let server = s.server.as_mut().unwrap();
        server.rest(next.saturating_duration_since(Instant::now())).unwrap();
        std::thread::sleep(next.saturating_duration_since(Instant::now()));
    }
    s.server.as_mut().unwrap().slow_disk(Duration::ZERO);
    s.players[bob].client.send(walk(0, 0));
    s.until(20, "answers", |s| tickets.iter().all(|t| s.players[bob].answer(*t).is_some()));
    assert!(s.players.iter().all(|p| *p.client.state() == State::Playing));
    felt.answered = tickets.len();
    s.run(30);
    let id = s.players[bob].client.me().player.unwrap();
    assert_eq!(s.server().game().world.players().get(id).unwrap().pos, s.players[bob].client.me().pos);

    let mut told_anything = 0;
    for (folder, told) in crashes {
        let again = Server::open(&folder.0, s.content.clone(), s.map.clone(), open()).unwrap();
        let done = again.game().person("Bob").unwrap().done;
        assert!(told.is_none_or(|told| done >= told), "told of {told:?}, but only {done} is safe");
        told_anything += u32::from(told.is_some());
    }
    assert!(told_anything > 5, "{told_anything}");
    felt
}

#[test]
fn only_goods_wait_for_a_slow_disk() {
    let felt = play("slow-disk");
    println!(
        "longest step {:?}, Bob stood for {} frames, {} answers",
        felt.longest_step, felt.longest_stop, felt.answered
    );
    assert!(felt.longest_step < SLOW / 2, "{:?}", felt.longest_step);
    assert!(felt.longest_stop < 12, "{} frames", felt.longest_stop);
}
