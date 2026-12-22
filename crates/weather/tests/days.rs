//! Looks at many days, as a player would live through them.

use ff_base::TICKS_PER_SECOND;
use ff_weather::{at, tick_of, Kind, Weather, ALL, DAY_TICKS};

const SECOND: u64 = TICKS_PER_SECOND;

fn every(days: u64, step: u64) -> impl Iterator<Item = (u64, Weather)> {
    (0..days * DAY_TICKS).step_by(step as usize).map(|t| (t, at(0, t)))
}

#[test]
fn a_world_begins_on_a_fair_morning() {
    let w = at(0, 0);
    assert_eq!((w.minute, w.day, w.kind, w.rain, w.wet), (8 * 60, 0, Kind::Fair, 0, 0));
    assert_eq!(w.light.night, 0);
}

#[test]
fn everything_stays_within_its_range() {
    for (t, w) in every(60, 7 * SECOND) {
        for share in [w.cloud, w.rain, w.fog, w.wind, w.wet, w.light.night, w.minute_part] {
            assert!((0..=ALL).contains(&share), "{t}: {w:?}");
        }
        assert!((0..1440).contains(&w.minute) && (0..36000).contains(&w.wind_to), "{t}: {w:?}");
        assert!((0..36000).contains(&w.light.sun_from) && (0..36000).contains(&w.light.moon_from), "{t}: {w:?}");
        // Never without a light in the sky: one of them is up, or just at the horizon.
        assert!(w.light.sun_height.max(w.light.moon_height) >= 0, "{t}: {w:?}");
    }
}

/// Nobody sees the weather jump: in a second everything moves a little.
#[test]
fn nothing_jumps() {
    let mut last = at(0, 0);
    for (t, w) in every(12, SECOND).skip(1) {
        let calm = |a: i32, b: i32, most: i32| assert!((a - b).abs() <= most, "{t}: {last:?} then {w:?}");
        calm(w.cloud, last.cloud, 15);
        calm(w.rain, last.rain, 30);
        calm(w.fog, last.fog, 15);
        calm(w.wind, last.wind, 15);
        calm(w.wet, last.wet, 20);
        calm(w.light.night, last.light.night, 40);
        calm(w.light.sun_height, last.light.sun_height, 20);
        // Round the compass is no jump.
        calm((w.light.sun_from - last.light.sun_from + 36000 + 18000) % 36000, 18000, 30);
        calm((w.wind_to - last.wind_to + 36000 + 18000) % 36000, 18000, 200);
        last = w;
    }
}

#[test]
fn days_have_their_length_and_order() {
    let night = every(1, SECOND).filter(|(_, w)| w.light.sun_height < 0).count() as u64;
    assert!(night.abs_diff(DAY_TICKS / SECOND / 4) <= 1, "a quarter of the time is night");
    let mut last = 0;
    for (t, w) in every(5, SECOND) {
        let now = i64::from(w.day) * 1440 + i64::from(w.minute);
        assert!(now >= last, "{t}: the clock went back");
        last = now;
    }
    assert_eq!(at(0, DAY_TICKS).minute, 8 * 60);
}

/// Rain is a change, not a state: most of the time it is dry, and it never lasts.
#[test]
fn it_rains_now_and_then() {
    let days = 120;
    let (mut rain, mut fair, mut long, mut most) = (0u64, 0u64, 0u64, 0u64);
    let mut kinds = [0u32; 5];
    for (_, w) in every(days, 10 * SECOND) {
        kinds[w.kind as usize] += 1;
        fair += u64::from(w.kind == Kind::Fair);
        if w.rain > 0 {
            rain += 1;
            long += 1;
            most = most.max(long);
        } else {
            long = 0;
        }
    }
    let all = days * DAY_TICKS / (10 * SECOND);
    assert!((8..=20).contains(&(rain * 100 / all)), "{} percent rain", rain * 100 / all);
    assert!(fair * 100 / all >= 40, "{} percent fair", fair * 100 / all);
    assert!(most * 10 <= 10 * 60, "{} seconds of rain on end", most * 10);
    assert!(kinds.iter().all(|&n| n > 0), "{kinds:?}");
}

/// Two mornings in three, in every world.
#[test]
fn mist_comes_on_some_mornings() {
    for seed in 0..4 {
        // The worlds begin at eight, so this is six o'clock.
        let six = (0..DAY_TICKS).step_by(20).find(|&t| at(seed, t).minute == 6 * 60).expect("it gets six");
        let misty = (0..300).filter(|d| at(seed, six + d * DAY_TICKS).fog >= 500).count();
        assert!((170..=235).contains(&misty), "{misty} of 300 mornings in world {seed}");
        let clear = (1..300).filter(|d| at(seed, six + d * DAY_TICKS).fog < 100).count();
        assert!(clear > 40, "{clear} of 300 mornings in world {seed}");
    }
}

#[test]
fn the_ground_gets_wet_and_dries() {
    let wet = every(30, 10 * SECOND).find(|(_, w)| w.rain > 500).expect("it rains").0;
    assert!(at(0, wet + 90 * SECOND).wet > 900);
    let dry = (wet..wet + DAY_TICKS).step_by(200).find(|&t| at(0, t).rain == 0).expect("it stops");
    assert!(at(0, dry + 20 * SECOND).wet > 500 && at(0, dry + 7 * 60 * SECOND).wet == 0);
}

#[test]
fn another_world_has_other_weather() {
    let differ = every(20, 60 * SECOND).filter(|(t, w)| at(7, *t).kind != w.kind).count();
    assert!(differ > 100, "{differ}");
}

/// Players with a newer and an older version in one world must see the same rain.
#[test]
fn the_weather_stays_the_same() {
    let mut all = vec![];
    for (_, w) in every(40, 61 * SECOND) {
        for n in [w.minute, w.cloud, w.rain, w.fog, w.wind, w.wind_to, w.wet, w.light.sun_height, w.light.moon_from] {
            all.extend(n.to_le_bytes());
        }
    }
    assert_eq!(ff_base::StateHash::of(&all).to_string(), "da14861473dc5d313614c232afb83950");
}

#[test]
fn a_moment_can_be_looked_up() {
    for minute in 0..1440 {
        let w = at(0, tick_of(minute * ALL));
        let off = (w.minute * ALL + w.minute_part - minute * ALL).rem_euclid(1440 * ALL);
        assert!(off.min(1440 * ALL - off) <= 60, "{minute}: {w:?}");
    }
}
