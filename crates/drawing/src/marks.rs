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
//! ```
//!
//! Before the models stand the colours of the liquids: `liquid coal_tar 17120f`.

use crate::inside::{Stop, Way, Ways};
use crate::vec3::Vec3;
use std::collections::BTreeMap;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u32)]
pub enum EffectKind {
    Fire = 1,
    Smoke = 2,
    Light = 3,
}

#[derive(Clone, Debug, Default)]
pub struct Model {
    pub name: String,
    pub ways: Ways,
    pub effects: Vec<(EffectKind, Vec3)>,
    /// Where a tank shows how full it is: the foot of the glass, and its height.
    pub gauge: Option<(Vec3, f32)>,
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

/// Reads the colours of the liquids, 0xrrggbb, by their text ids.
pub fn liquids(text: &str) -> Result<BTreeMap<String, u32>, String> {
    let mut out = BTreeMap::new();
    for (i, line) in text.lines().enumerate().filter(|(_, l)| l.starts_with("liquid ")) {
        let mut words = line.split_whitespace().skip(1);
        let colour = |w: &str| u32::from_str_radix(w, 16).ok().filter(|c| (1..1 << 24).contains(c));
        match (words.next(), words.next().and_then(colour), words.next()) {
            (Some(name), Some(colour), None) => out.insert(name.into(), colour),
            _ => return Err(format!("line {}: {line}", i + 1)),
        };
    }
    Ok(out)
}

/// Reads all models. The number of a model is its place in the list.
pub fn read(text: &str) -> Result<Vec<Model>, String> {
    let mut models: Vec<Model> = vec![];
    let mut marks = Marks::default();
    let finish = |models: &mut Vec<Model>, marks: &mut Marks| {
        if let Some(m) = models.last_mut() {
            m.ways = std::mem::take(marks).ways(m.effects.iter().any(|e| e.0 == EffectKind::Fire));
        }
    };
    for (i, line) in text.lines().enumerate() {
        let wrong = || format!("line {}: {line}", i + 1);
        let mut words = line.split_whitespace();
        let Some(name) = words.next().filter(|&n| n != "liquid") else { continue };
        if name == "model" {
            finish(&mut models, &mut marks);
            models.push(Model { name: words.next().ok_or_else(wrong)?.into(), ..Default::default() });
            continue;
        }
        let model = models.last_mut().ok_or_else(wrong)?;
        let mut number = || {
            let n = words.next().and_then(|w| w.parse::<f32>().ok()).filter(|n| n.is_finite());
            n.ok_or_else(wrong)
        };
        let at = Vec3::new(number()?, number()?, number()?);
        let mut stop = Stop { at, share: None, hot: 0.0 };
        let (mut wait, mut high) = (false, 1.0);
        while let Some(word) = words.next() {
            let mut number = || words.next().and_then(|w| w.parse::<f32>().ok()).filter(|n| n.is_finite());
            match word {
                "wait" => wait = true,
                "at" => stop.share = Some(number().ok_or_else(wrong)?),
                "high" => high = number().ok_or_else(wrong)?,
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
                _ => return Err(wrong()),
            };
            model.effects.push((kind, at));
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
        assert_eq!(m[0].effects, [(EffectKind::Fire, Vec3::new(0.0, 1.0, 0.0))]);
        assert!(m[1].ways.into.is_empty());
    }

    #[test]
    fn liquids_have_colours() {
        let text = "liquid water 3f6f8f\nliquid ink 0e1016\nmodel a\n";
        assert_eq!(liquids(text).expect("readable").get("ink"), Some(&0x0e_1016));
        assert_eq!(read(text).expect("readable").len(), 1);
        for bad in ["liquid water", "liquid water 0", "liquid water 1000000", "liquid water 3f6f8f x"] {
            assert!(liquids(bad).expect_err(bad).starts_with("line 1"));
        }
    }

    #[test]
    fn mistakes_name_their_line() {
        for bad in [
            "fire_1 0 0 0",
            "model a\nfire_1 0 0",
            "model a\nfire_1 0 0 nan",
            "model a\nway_up_1 0 0 0",
            "model a\nfire_1 0 0 0 x",
        ] {
            assert!(read(bad).expect_err(bad).starts_with("line "));
        }
    }
}
