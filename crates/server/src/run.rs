//! The clock: calls `Server::step` 60 times a second, measures, and stops in good order.

use crate::server::{say, Server};
use ff_base::STEPS_PER_SECOND;
use std::fs::File;
use std::io::Write;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::{Duration, Instant};

const STEP: Duration = Duration::from_nanos(1_000_000_000 / STEPS_PER_SECOND);
/// If it falls this far behind, the world goes slower instead of rushing after the clock.
const MOST_BEHIND: Duration = Duration::from_millis(250);

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Speed {
    Real,
    Max,
}

/// Tells a running server to stop in good order.
#[derive(Clone, Default)]
pub struct Stop(Arc<AtomicBool>, Option<Instant>);

impl Stop {
    pub fn now(&self) {
        self.0.store(true, Ordering::Relaxed);
    }

    /// The same one, which also ends the run after `at`, as soon as nobody plays.
    pub fn but_rest_at(&self, at: Instant) -> Self {
        Self(self.0.clone(), Some(at))
    }

    pub fn asked(&self) -> bool {
        self.0.load(Ordering::Relaxed) || signal::came()
    }

    /// From now on Ctrl-C and `kill` stop the server in good order, too.
    pub fn on_signals(&self) {
        signal::listen();
    }
}

/// Runs until somebody stops it, or for `steps`. Writes one JSON line a second into
/// `metrics`. After an error nothing more is saved: the next start recovers.
pub fn run(
    mut server: Server,
    speed: Speed,
    steps: Option<u64>,
    stop: &Stop,
    mut metrics: Option<File>,
) -> Result<(), String> {
    let mut left = steps.unwrap_or(u64::MAX);
    let mut next = Instant::now();
    let mut second = Second::default();
    while left > 0 && !stop.asked() {
        let start = Instant::now();
        match speed {
            Speed::Max => server.step()?,
            Speed::Real => server.step_ahead()?,
        }
        second.add(start.elapsed(), server.last_flush);
        left -= 1;
        if server.game().world.step().is_multiple_of(STEPS_PER_SECOND) {
            if server.players() == 0 && stop.1.is_some_and(|at| Instant::now() >= at) {
                break;
            }
            if let Some(file) = &mut metrics {
                if let Err(e) = writeln!(file, "{}", second.line(&server)) {
                    say(&format!("no more metrics: {e}"));
                    metrics = None;
                }
            }
            second = Second { bytes_before: server.bytes_out, ..Second::default() };
        }
        if speed == Speed::Max {
            continue;
        }
        next += STEP;
        let now = Instant::now();
        if next > now {
            server.rest(next - now)?;
            std::thread::sleep(next.saturating_duration_since(Instant::now()));
        } else if now - next > MOST_BEHIND {
            second.behind_ms += (now - next).as_millis();
            next = now;
        }
    }
    server.stop()
}

/// What happened in one second.
#[derive(Default)]
struct Second {
    steps_us: Vec<u128>,
    flush_us: u128,
    behind_ms: u128,
    bytes_before: u64,
}

impl Second {
    fn add(&mut self, step: Duration, flush: Duration) {
        self.steps_us.push(step.as_micros());
        self.flush_us = self.flush_us.max(flush.as_micros());
    }

    fn line(&mut self, server: &Server) -> String {
        self.steps_us.sort_unstable();
        let part = |of: usize| self.steps_us.get(self.steps_us.len().saturating_sub(1) * of / 100).unwrap_or(&0);
        format!(
            "{{\"step\":{},\"players\":{},\"step_us_middle\":{},\"step_us_99\":{},\"step_us_worst\":{},\
             \"flush_us_worst\":{},\"behind_ms\":{},\"bytes_out\":{}}}",
            server.game().world.step(),
            server.players(),
            part(50),
            part(99),
            part(100),
            self.flush_us,
            self.behind_ms,
            server.bytes_out - self.bytes_before,
        )
    }
}

/// Ctrl-C and `kill`. The standard library has no way to hear them, so this asks the C
/// library, which every program contains anyway. The handler only sets a flag.
mod signal {
    use std::sync::atomic::{AtomicBool, Ordering};

    static CAME: AtomicBool = AtomicBool::new(false);
    const INTERRUPT: i32 = 2;
    const TERMINATE: i32 = 15;

    extern "C" fn note(_: i32) {
        CAME.store(true, Ordering::Relaxed);
    }

    #[allow(unsafe_code)]
    pub fn listen() {
        extern "C" {
            fn signal(number: i32, handler: extern "C" fn(i32)) -> usize;
        }
        for number in [INTERRUPT, TERMINATE] {
            // SAFETY: `signal` is in every C library, and storing a flag is allowed in a
            // signal handler.
            unsafe { signal(number, note) };
        }
    }

    pub fn came() -> bool {
        CAME.load(Ordering::Relaxed)
    }
}
