//! What a model says about itself: its openings, the way of goods through it, fire, smoke and light.
//!
//! `tools/marks.py` in this crate reads it from the finished models into a small text, one mark per line:
//!
//! ```text
//! model hearth
//! port_belt_in_1 0 1 -2.5
//! way_in_1_1 0 1 -1 wait
//! way_in_1_2 0 1.1 0 at 0.4 hot 1
//! fire_1 0 1.12 -0.95
//! gauge_1 2 0.5 -2.9 high 3
//! smoke_1 0 6.75 0.75 size 1.4
//! sparks_1 1.2 0.9 0 per 12 at 0.5
//! model alarm_bell
//! states ready ringing cut
//! ```
//!
//! `size` of fire, smoke, steam, sparks and dust: 1 is as it was made. `per`: strokes of a hammer in one cycle, a whole
//! number, and `at` the share of a stroke at which it strikes; without them sparks fly all the time.

use crate::inside::{Stop, Way, Ways};
use crate::vec3::Vec3;
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u32)]
pub enum EffectKind {
    Fire = 1,
    Smoke = 2,
    Light = 3,
    Steam = 4,
    Sparks = 5,
    Dust = 6,
}

/// Something that a machine gives off while it works.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Effect {
    pub kind: EffectKind,
    pub at: Vec3,
    pub size: f32,
    /// Strokes in a cycle, and at which share of a stroke it strikes.
    pub strokes: (f32, f32),
}

/// So often that nobody sees single strokes.
const ALL_THE_TIME: f32 = 240.0;

#[derive(Clone, Debug, Default)]
pub struct Model {
    pub name: String,
    pub ways: Ways,
    pub effects: Vec<Effect>,
    /// Where a tank shows how full it is: the foot of the glass, and its height.
    pub gauge: Option<(Vec3, f32)>,
    /// What it can be, the usual first, when parts of it are only seen in some of that.
    pub states: Vec<String>,
}

/// `in_2_3` is the third mark of the second way in. A port has no third part.
fn numbered(name: &str) -> Option<(bool, u32, u32)> {
    let mut parts = name.split('_');
    let out = match parts.next()? {
        "in" => false,
        "out" => true,
        _ => return None,
    };
    Some((out, parts.next()?.parse().ok()?, parts.next().map_or(Some(0), |n| n.parse().ok())?))
}

/// Keys: whether it goes out, number of the opening, number of the mark.
#[derive(Default)]
struct Marks {
    ports: BTreeMap<(bool, u32), Vec3>,
    stops: BTreeMap<(bool, u32, u32), (Stop, bool)>,
}

impl Marks {
    fn ways(&self, hot: bool) -> Ways {
        let mut ways = Ways::default();
        for (&(out, n), &port) in &self.ports {
            let marks: Vec<_> = self.stops.range((out, n, 0)..=(out, n, u32::MAX)).map(|s| *s.1).collect();
            let stops: Vec<_> = marks.iter().map(|m| m.0).collect();
            if out {
                let change = ways.into.first().map_or(0.0, Way::end_share);
                ways.out.push(Way::outwards(port, &stops, change, hot));
            } else {
                ways.into.push(Way::inwards(port, &stops, marks.iter().position(|m| m.1), hot));
            }
        }
        ways
    }
}

/// Reads all models. The number of a model is its place in the list.
pub fn read(text: &str) -> Result<Vec<Model>, String> {
    let mut models: Vec<Model> = vec![];
    let mut marks = Marks::default();
    let finish = |models: &mut Vec<Model>, marks: &mut Marks| {
        if let Some(m) = models.last_mut() {
            m.ways = std::mem::take(marks).ways(m.effects.iter().any(|e| e.kind == EffectKind::Fire));
        }
    };
    for (i, line) in text.lines().enumerate() {
        let wrong = || format!("line {}: {line}", i + 1);
        let mut words = line.split_whitespace();
        let Some(name) = words.next() else { continue };
        if name == "model" {
            finish(&mut models, &mut marks);
            models.push(Model { name: words.next().ok_or_else(wrong)?.into(), ..Default::default() });
            continue;
        }
        let model = models.last_mut().ok_or_else(wrong)?;
        if name == "states" {
            model.states = words.map(String::from).collect();
            continue;
        }
        let mut number = || {
            let n = words.next().and_then(|w| w.parse::<f32>().ok()).filter(|n| n.is_finite());
            n.ok_or_else(wrong)
        };
        let at = Vec3::new(number()?, number()?, number()?);
        let mut stop = Stop { at, share: None, hot: 0.0 };
        let (mut wait, mut high) = (false, 1.0);
        let (mut size, mut per) = (1.0, ALL_THE_TIME);
        while let Some(word) = words.next() {
            let mut number = || words.next().and_then(|w| w.parse::<f32>().ok()).filter(|n| n.is_finite());
            match word {
                "wait" => wait = true,
                "at" => stop.share = Some(number().ok_or_else(wrong)?),
                "high" => high = number().ok_or_else(wrong)?,
                "size" => size = number().filter(|&n| n > 0.0).ok_or_else(wrong)?,
                // A whole number, or the strokes would jump when a cycle ends.
                "per" => per = number().filter(|&n| n >= 1.0 && n.fract() == 0.0).ok_or_else(wrong)?,
                "hot" => stop.hot = number().ok_or_else(wrong)?,
                _ => return Err(wrong()),
            }
        }
        if let Some(rest) = name.strip_prefix("port_belt_") {
            let (out, n, _) = numbered(rest).ok_or_else(wrong)?;
            marks.ports.insert((out, n), at);
        } else if let Some(rest) = name.strip_prefix("way_") {
            marks.stops.insert(numbered(rest).ok_or_else(wrong)?, (stop, wait));
        } else if name.starts_with("gauge_") {
            model.gauge = Some((at, high));
        } else {
            let kind = match name.split('_').next() {
                Some("fire") => EffectKind::Fire,
                Some("smoke") => EffectKind::Smoke,
                Some("light") => EffectKind::Light,
                Some("steam") => EffectKind::Steam,
                Some("sparks") => EffectKind::Sparks,
                Some("dust") => EffectKind::Dust,
                _ => return Err(wrong()),
            };
            model.effects.push(Effect { kind, at, size, strokes: (per, stop.share.unwrap_or(0.0)) });
        }
    }
    finish(&mut models, &mut marks);
    Ok(models)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_text_gives_models_with_ways() {
        let m = read("model a\nport_belt_in_1 0 1 -2\nway_in_1_1 0 1 0 at 0.3 hot 1\nport_belt_out_1 0 1 2\nfire_1 0 1 0\nmodel b\n");
        let m = m.expect("readable");
        assert_eq!((m.len(), m[0].ways.into.len(), m[0].ways.out.len()), (2, 1, 1));
        assert_eq!(m[0].ways.into[0].end_share(), 0.3);
        assert_eq!((m[0].effects[0].kind, m[0].effects[0].at), (EffectKind::Fire, Vec3::new(0.0, 1.0, 0.0)));
        assert!(m[1].ways.into.is_empty());
    }

    #[test]
    fn mistakes_name_their_line() {
        for bad in [
            "fire_1 0 0 0",
            "model a\nfire_1 0 0",
            "model a\nfire_1 0 0 nan",
            "model a\nway_up_1 0 0 0",
            "model a\nfire_1 0 0 0 x",
            "model a\nsparks_1 0 0 0 per 2.5",
            "model a\nsmoke_1 0 0 0 size 0",
        ] {
            assert!(read(bad).expect_err(bad).starts_with("line "));
        }
    }
}
