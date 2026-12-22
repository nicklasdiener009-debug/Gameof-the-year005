//! All sounds and what each machine, ground and place sounds like, from the texts in `data/`.

use crate::synth;
use serde_json::Value;
use std::collections::BTreeMap;

/// Each has a volume of its own.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Group {
    /// Fights and people.
    People,
    Factory,
    Around,
    Menus,
}

pub struct Sound {
    /// The same thing a few times, so that it never sounds like a copy.
    pub takes: Vec<Vec<f32>>,
    pub group: Group,
    /// 1 to 6 as in docs/plan/world-art/SOUND.md; 1 to 3 turn the factory down.
    pub rank: u8,
    /// Metres. 0: not in the world, always heard.
    pub reach: f32,
}

/// A strike in the round of a machine, counted in turns of its drive shaft; [`crate::TURNS`] are a round.
#[derive(Clone, Copy, Debug)]
pub struct Beat {
    pub sound: usize,
    pub first: f32,
    /// 1, 2, 4 or 8, so that a round closes; also a half or a quarter.
    pub every: f32,
    pub gain: f32,
}

/// What a kind of machine sounds like while it runs.
#[derive(Clone, Debug, Default)]
pub struct Kind {
    pub name: String,
    pub bed: Option<usize>,
    pub beats: Vec<Beat>,
}

pub struct Book {
    pub sounds: Vec<Sound>,
    names: BTreeMap<String, usize>,
    pub kinds: Vec<Kind>,
    /// By the numbers of the simulation: name of the step's sound, and how far it carries against grass.
    pub grounds: Vec<(String, usize, f32)>,
    /// Pitches that machines of one kind take, so that many of them sound together.
    pub scale: Vec<f32>,
}

impl Book {
    /// The sounds of the game.
    pub fn new() -> Result<Self, String> {
        Self::read(include_str!("../data/sounds.json"), include_str!("../data/machines.json"))
    }

    pub fn read(sounds: &str, machines: &str) -> Result<Self, String> {
        let text: Value = serde_json::from_str(sounds).map_err(|e| format!("sounds: {e}"))?;
        let mut book = Self { sounds: vec![], names: BTreeMap::new(), kinds: vec![], grounds: vec![], scale: vec![] };
        for (name, s) in text.as_object().ok_or("sounds: not a list of names")? {
            let wrong = |why: &str| format!("{name}: {why}");
            let group = match s["group"].as_str() {
                Some("people") => Group::People,
                Some("factory") => Group::Factory,
                Some("around") => Group::Around,
                Some("menus") => Group::Menus,
                _ => return Err(wrong("no group")),
            };
            // The seed comes from the name, so a new sound changes no other.
            let seed = name.bytes().fold(7u64, |h, b| h.wrapping_mul(1_000_003) ^ u64::from(b));
            let takes = (0..s["takes"].as_u64().unwrap_or(1)).map(|n| synth::make(s, seed.wrapping_add(n)));
            let takes = takes.collect::<Result<Vec<_>, _>>().map_err(|e| wrong(&e))?;
            let rank = s["rank"].as_u64().ok_or_else(|| wrong("no rank"))? as u8;
            let reach = s["reach"].as_f64().ok_or_else(|| wrong("no reach"))? as f32;
            book.names.insert(name.clone(), book.sounds.len());
            book.sounds.push(Sound { takes, group, rank, reach });
        }

        let text: Value = serde_json::from_str(machines).map_err(|e| format!("machines: {e}"))?;
        let numbers = text["scale"].as_array().ok_or("machines: no scale")?;
        book.scale = numbers.iter().filter_map(|n| Some(n.as_f64()? as f32)).collect();
        for (name, m) in text["machines"].as_object().ok_or("machines: no list")? {
            let bed = m["bed"].as_str().map(|b| book.need(b)).transpose()?;
            let mut beats = vec![];
            for b in m["beats"].as_array().into_iter().flatten() {
                let part = |n: usize| b[n].as_f64().map(|x| x as f32);
                let sound = book.need(b[0].as_str().unwrap_or_default())?;
                let (first, every) = part(1).zip(part(2)).ok_or_else(|| format!("{name}: a beat without a time"))?;
                if every <= 0.0 || (crate::TURNS as f32 / every).fract() != 0.0 {
                    return Err(format!("{name}: {} turns are no whole number of {every}", crate::TURNS));
                }
                beats.push(Beat { sound, first, every, gain: part(3).unwrap_or(1.0) });
            }
            book.kinds.push(Kind { name: name.clone(), bed, beats });
        }
        for g in text["grounds"].as_array().into_iter().flatten() {
            let name = g[0].as_str().unwrap_or_default();
            let sound = book.need(&format!("step_{name}"))?;
            book.grounds.push((name.to_owned(), sound, g[1].as_f64().unwrap_or(1.0) as f32));
        }
        Ok(book)
    }

    pub fn find(&self, name: &str) -> Option<usize> {
        self.names.get(name).copied()
    }

    pub(crate) fn need(&self, name: &str) -> Result<usize, String> {
        self.find(name).ok_or_else(|| format!("there is no sound {name}"))
    }

    pub fn names(&self) -> impl Iterator<Item = (&str, &Sound)> {
        self.names.iter().map(|(name, &n)| (name.as_str(), &self.sounds[n]))
    }

    pub fn find_kind(&self, name: &str) -> Option<usize> {
        self.kinds.iter().position(|k| k.name == name)
    }
}
