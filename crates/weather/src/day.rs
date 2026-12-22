//! The clock, and where sun and moon stand.

use crate::{between, gently, ALL, DAY_TICKS, DEGREE};
use ff_base::{sin, UNIT};

/// The sun rises and sets, in thousandths of minutes since midnight: at five and at nine.
pub const DAWN: i32 = 5 * 60 * ALL;
pub const DUSK: i32 = 21 * 60 * ALL;
const MIDNIGHT: i32 = 24 * 60 * ALL;
/// A world begins at eight in the morning.
const BEGINS: i32 = 8 * 60 * ALL;
/// Three quarters of a day are light: the hours of the night pass faster.
const LIGHT_TICKS: u64 = DAY_TICKS * 3 / 4;

/// Highest places, and the lowest of the sun, in hundredths of a degree.
const SUN_TOP: i32 = 48 * DEGREE;
const SUN_LOW: i32 = -30 * DEGREE;
const MOON_TOP: i32 = 42 * DEGREE;
/// Full night and full day.
const DARK: i32 = -8 * DEGREE;
const BRIGHT: i32 = 6 * DEGREE;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Light {
    /// Height of the sun above the horizon, and where it stands.
    pub sun_height: i32,
    pub sun_from: i32,
    /// The moon is up while the sun is not. Below the horizon its height is less than 0.
    pub moon_height: i32,
    pub moon_from: i32,
    /// 0 by day, 1000 in the night, in between while it dawns.
    pub night: i32,
}

/// The day, and thousandths of minutes since its midnight.
pub(crate) fn clock(tick: u64) -> (u32, i32) {
    let begins = LIGHT_TICKS * (BEGINS - DAWN) as u64 / (DUSK - DAWN) as u64;
    let since_dawn = tick % DAY_TICKS + begins;
    let part = since_dawn % DAY_TICKS;
    let clock = if part < LIGHT_TICKS {
        between(DAWN, DUSK, part as i64, LIGHT_TICKS as i64)
    } else {
        between(DUSK, MIDNIGHT + DAWN, (part - LIGHT_TICKS) as i64, (DAY_TICKS - LIGHT_TICKS) as i64)
    };
    let mut day = tick / DAY_TICKS + since_dawn / DAY_TICKS;
    if clock >= MIDNIGHT {
        day += 1;
    }
    (day.min(u64::from(u32::MAX)) as u32, clock % MIDNIGHT)
}

pub(crate) fn light(clock: i32) -> Light {
    let day = DUSK - DAWN;
    let arc = |part: i32, whole: i32, top: i32| top * sin((i64::from(part) * 32768 / i64::from(whole)) as u16) / UNIT;
    let (sun_height, sun_from, moon_height, moon_from) = if (DAWN..DUSK).contains(&clock) {
        let part = clock - DAWN;
        let from = between(80 * DEGREE, 280 * DEGREE, part.into(), day.into());
        (arc(part, day, SUN_TOP), from, -arc(part, day, MOON_TOP), (from + 180 * DEGREE) % (360 * DEGREE))
    } else {
        let (part, night) = ((clock + MIDNIGHT - DUSK) % MIDNIGHT, MIDNIGHT - day);
        let sun = between(280 * DEGREE, 440 * DEGREE, part.into(), night.into()) % (360 * DEGREE);
        // It rises a little further south than it set, so that shadows don't lie along the walls.
        let moon = between(100 * DEGREE, 260 * DEGREE, part.into(), night.into());
        (arc(part, night, SUN_LOW), sun, arc(part, night, MOON_TOP), moon)
    };
    let night = gently(ALL, 0, (sun_height - DARK).into(), (BRIGHT - DARK).into());
    Light { sun_height, sun_from, moon_height, moon_from, night }
}

/// The first tick of a world at which it is this late, in thousandths of minutes since midnight.
pub fn tick_of(clock: i32) -> u64 {
    let clock = clock.rem_euclid(MIDNIGHT);
    let night = MIDNIGHT - (DUSK - DAWN);
    let since_dawn = if (DAWN..DUSK).contains(&clock) {
        (clock - DAWN) as u64 * LIGHT_TICKS / (DUSK - DAWN) as u64
    } else {
        LIGHT_TICKS + (clock - DUSK).rem_euclid(MIDNIGHT) as u64 * (DAY_TICKS - LIGHT_TICKS) / night as u64
    };
    let begins = LIGHT_TICKS * (BEGINS - DAWN) as u64 / (DUSK - DAWN) as u64;
    (since_dawn + DAY_TICKS - begins) % DAY_TICKS
}
