//! When the next full hour begins, for the raids. The simulation has no clock: this is the
//! only place where the time of day gets in, as a command that is noted in the log.

use ff_api::ServerCommand;
use ff_base::TICKS_PER_SECOND;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

/// The world may be this far off before it is told again. A slow world falls behind.
const OFF_TICKS: u64 = 2 * TICKS_PER_SECOND;
/// So late a world may be at the full hour.
const LATE_TICKS: u64 = 60 * TICKS_PER_SECOND;
/// And so long after it raids may still open: as late as the world may be, and the minute in
/// which they open. A server that comes back later has slept through that hour.
const LATE_MS: u64 = 120_000;
const HOUR: Duration = Duration::from_secs(3600);
const TICK_MS: u64 = 1000 / TICKS_PER_SECOND;

/// The time since 1970.
pub fn clock() -> Duration {
    SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default()
}

/// What the world has to be told now. `tick` is its own time, and `known` the hour it waits
/// for with the tick at which it starts. `is_over` says which hours it has had already.
pub fn due(
    now: Duration,
    tick: u64,
    known: Option<(u32, u64)>,
    is_over: impl Fn(u32) -> bool,
) -> Option<ServerCommand> {
    let hour = u32::try_from(now.as_secs() / HOUR.as_secs() + 1).ok()?;
    let left = HOUR.as_millis() as u64 - (now.as_millis() % HOUR.as_millis()) as u64;
    let in_ticks = left.div_ceil(TICK_MS);
    let since_full = HOUR.as_millis() as u64 - left;
    let right = match known {
        // Somebody set the clock back.
        None => is_over(hour),
        Some((next, starts)) if next == hour => starts.abs_diff(tick + in_ticks) <= OFF_TICKS,
        // The hour that has just begun: raids open now, and the world drops it by itself. A
        // slow world may still wait for it a little, and must not lose its sign-ups.
        Some((next, starts)) if next + 1 == hour => starts <= tick + LATE_TICKS && since_full <= LATE_MS,
        // It slept through that one. Or the clock was set back: then it has to wait.
        Some((next, _)) => next > hour,
    };
    (!right).then_some(ServerCommand::HourAhead { hour, in_ticks: in_ticks as u32 })
}

#[cfg(test)]
mod tests {
    use super::*;

    const S: u64 = TICKS_PER_SECOND;

    fn at(hour: u64, seconds: u64) -> Duration {
        HOUR * hour as u32 + Duration::from_secs(seconds)
    }
    fn told(now: Duration, tick: u64, known: Option<(u32, u64)>) -> Option<ServerCommand> {
        due(now, tick, known, |_| false)
    }
    fn ahead(hour: u32, seconds: u64) -> Option<ServerCommand> {
        Some(ServerCommand::HourAhead { hour, in_ticks: (seconds * S) as u32 })
    }

    #[test]
    fn an_hour_is_told_once() {
        assert_eq!(told(at(100, 600), 5000, None), ahead(101, 3000));
        let known = Some((101, 5000 + 3000 * S));
        assert_eq!(told(at(100, 600), 5000, known), None);
        assert_eq!(told(at(100, 3599), 5000 + 2999 * S, known), None);
        assert_eq!(told(at(100, 700), 5000 + 101 * S, known), None, "a second off is nothing");
        assert_eq!(told(at(100, 700), 5000 + 90 * S, known), ahead(101, 2900), "the world is slow");
    }

    #[test]
    fn from_one_hour_to_the_next() {
        let known = Some((101, 9000));
        assert_eq!(told(at(101, 0), 9000, known), None, "raids open now");
        assert_eq!(told(at(101, 61), 9000 + 61 * S, None), ahead(102, 3539));
        assert_eq!(told(at(101, 1), 8980, known), None, "a second late, its sign-ups stay");
        assert_eq!(told(at(101, 600), 5000, known), ahead(102, 3000), "it slept through the hour");
    }

    #[test]
    fn after_a_long_sleep_or_with_a_wrong_clock() {
        assert_eq!(told(at(110, 0), 5000, Some((101, 9000))), ahead(111, 3600));
        assert_eq!(told(at(99, 0), 5000, Some((101, 9000))), None);
        assert_eq!(told(Duration::MAX, 5000, None), None);
        assert_eq!(due(at(100, 600), 5000, None, |hour| hour <= 101), None, "it had that hour");
    }

    /// The world's own time stands still while the server is off, so by that alone the hour
    /// would still be to come.
    #[test]
    fn an_hour_is_over_when_the_server_was_off() {
        let known = Some((101, 9000));
        assert_eq!(told(at(101, 3000), 9000 - 30 * S, known), ahead(102, 600), "off from 30 s before it");
        assert_eq!(told(at(101, 3000), 9000 + 20 * S, known), ahead(102, 600), "off in its first minute");
        assert_eq!(told(at(101, 3480), 9000 - 30 * S, known), ahead(102, 120), "the next one isn't swallowed");
        assert_eq!(told(at(101, 90), 9000 + 40 * S, known), None, "a slow world goes on");
    }
}
