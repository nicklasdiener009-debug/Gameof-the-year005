//! Day, night and weather for an engine, and a way to hold them still for a film.

use ff_weather::{at, tick_of, Weather, ALL, DEGREE};

/// The same fields as in `ff_weather.h`.
#[repr(C)]
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct FfWeather {
    pub size: u32,
    pub kind: u32,
    pub day: u32,
    pub hour: f32,
    pub sun_height: f32,
    pub sun_from: f32,
    pub moon_height: f32,
    pub moon_from: f32,
    pub night: f32,
    pub cloud: f32,
    pub rain: f32,
    pub fog: f32,
    pub wind: f32,
    pub wind_to: f32,
    pub wet: f32,
    /// The season on the land, see `Content::season_look`.
    pub dry: f32,
    pub turned: f32,
    pub snow: f32,
}

/// `held` is empty in the game. For films: `hour=18.5,rain=0.6` holds these still, `from=5,speed=60` begins at
/// five and lets a day pass 60 times as fast.
pub fn weather(tick: u64, year: [u16; 3], held: &str) -> Result<FfWeather, String> {
    let mut held = Held::read(held)?;
    let clock = |hour: f32| tick_of((hour * 60.0 * ALL as f32) as i32);
    let tick = match (held.take("hour"), held.take("from"), held.take("speed")) {
        (Some(hour), None, None) => clock(hour),
        (None, None, None) => tick,
        (None, from, speed) => from.map_or(0, clock) + (tick as f64 * f64::from(speed.unwrap_or(1.0))) as u64,
        _ => return Err("hour holds the clock still, so it can't go with from or speed".into()),
    };
    let mut out = face(&at(0, tick));
    // The season goes by the game's own time, not by a held clock.
    [out.dry, out.turned, out.snow] = year.map(|share| f32::from(share) / 1000.0);
    let known = |name: &str| held.0.iter().find(|h| h.0 == name).map(|h| h.1);
    let (rain, cloud, wet) = (known("rain"), known("cloud").is_some(), known("wet").is_some());
    for (name, value) in [
        ("cloud", &mut out.cloud),
        ("rain", &mut out.rain),
        ("fog", &mut out.fog),
        ("wind", &mut out.wind),
        ("wind_to", &mut out.wind_to),
        ("wet", &mut out.wet),
        ("dry", &mut out.dry),
        ("turned", &mut out.turned),
        ("snow", &mut out.snow),
    ] {
        if let Some(wanted) = held.take(name) {
            *value = wanted;
        }
    }
    if let Some(rain) = rain {
        // Not from a clear sky, nor onto dry ground.
        out.cloud = if cloud { out.cloud } else { out.cloud.max(0.9) };
        out.wet = if wet { out.wet } else { out.wet.max((rain * 2.0).min(1.0)) };
    }
    held.0.first().map_or(Ok(out), |(name, _)| Err(format!("{name} is not known")))
}

struct Held<'a>(Vec<(&'a str, f32)>);

impl<'a> Held<'a> {
    fn read(text: &'a str) -> Result<Self, String> {
        let mut all = vec![];
        for word in text.split([',', ' ']).filter(|w| !w.is_empty()) {
            let (name, value) = word.split_once('=').ok_or(format!("{word} has no value"))?;
            let most = match name {
                "hour" | "from" => 24.0,
                "speed" => 10_000.0,
                "wind_to" => 360.0,
                _ => 1.0,
            };
            let value = value.parse::<f32>().ok().filter(|v| (0.0..=most).contains(v));
            all.push((name, value.ok_or(format!("{word} should be 0 to {most}"))?));
        }
        Ok(Self(all))
    }

    fn take(&mut self, name: &str) -> Option<f32> {
        let at = self.0.iter().position(|(n, _)| *n == name)?;
        Some(self.0.remove(at).1)
    }
}

fn face(w: &Weather) -> FfWeather {
    let share = |n: i32| n as f32 / ALL as f32;
    let angle = |n: i32| n as f32 / DEGREE as f32;
    FfWeather {
        size: size_of::<FfWeather>() as u32,
        kind: w.kind as u32,
        day: w.day,
        hour: (w.minute as f32 + share(w.minute_part)) / 60.0,
        sun_height: angle(w.light.sun_height),
        sun_from: angle(w.light.sun_from),
        moon_height: angle(w.light.moon_height),
        moon_from: angle(w.light.moon_from),
        night: share(w.light.night),
        cloud: share(w.cloud),
        rain: share(w.rain),
        fog: share(w.fog),
        wind: share(w.wind),
        wind_to: angle(w.wind_to),
        wet: share(w.wet),
        dry: 0.0,
        turned: 0.0,
        snow: 0.0,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_film_holds_what_it_wants() {
        let w = weather(5000, [0; 3], "hour=18.5, rain=0.6").expect("known words");
        assert!((w.hour - 18.5).abs() < 0.01 && w.rain == 0.6 && w.cloud >= 0.9 && w.wet == 1.0, "{w:?}");
        let v = weather(5000, [0; 3], "rain=0.2,cloud=0.3,wet=0").expect("known words");
        assert_eq!((v.rain, v.cloud, v.wet), (0.2, 0.3, 0.0));
        assert_eq!(w.hour, weather(9000, [0; 3], "hour=18.5").expect("a known word").hour);
        let (a, b) = (weather(0, [0; 3], "from=5,speed=60"), weather(200, [0; 3], "from=5,speed=60"));
        let gone = b.expect("known words").hour - a.expect("known words").hour;
        // Ten seconds are ten minutes, of the 36 that hold 16 hours.
        assert!((gone - 16.0 * 10.0 / 36.0).abs() < 0.05, "{gone}");
    }

    #[test]
    fn the_season_shows_and_a_film_may_hold_it() {
        let w = weather(5000, [250, 0, 1000], "").expect("nothing held");
        assert_eq!((w.dry, w.turned, w.snow), (0.25, 0.0, 1.0));
        assert_eq!(weather(5000, [0; 3], "snow=1").expect("a known word").snow, 1.0);
    }

    #[test]
    fn mistakes_are_told() {
        for bad in ["rain", "rain=2", "rain=x", "hail=1", "hour=3,speed=2"] {
            assert!(weather(0, [0; 3], bad).is_err(), "{bad}");
        }
        assert_eq!(weather(77, [0; 3], ""), Ok(face(&at(0, 77))));
    }
}
