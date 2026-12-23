//! All sounds and what each machine, ground and place sounds like, from the texts in `data/`.

use crate::synth;
use serde_json::Value;
use std::collections::BTreeMap;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::OnceLock;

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
    /// Whole numbers, half the memory: read them with [`value`].
    pub takes: Vec<Vec<i16>>,
    pub group: Group,
    /// 1 to 6 as in docs/plan/world-art/SOUND.md; 1 to 3 turn the factory down.
    pub rank: u8,
    /// Metres. 0: not in the world, always heard.
    pub reach: f32,
    /// A blow between people: the music makes way.
    pub fight: bool,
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

impl Kind {
    /// Nothing is heard while it runs: a chest.
    pub fn silent(&self) -> bool {
        self.bed.is_none() && self.beats.is_empty()
    }
}

/// What a bed or a call of the land depends on; all of a list are multiplied.
#[derive(Clone, Copy, Debug)]
pub enum By {
    Wind,
    Calm,
    Trees,
    Day,
    Night,
    /// Less of it the more snow lies.
    Warm,
}

/// A call that is heard now and then: a bird, a stone that falls.
pub struct Call {
    pub sound: usize,
    /// How often, when everything speaks for it.
    pub a_minute: f32,
    /// Metres away, from and to; and above the ground.
    pub near: f32,
    pub far: f32,
    pub high: f32,
    pub by: Vec<By>,
}

/// What a region sounds like without anybody in it.
pub struct Land {
    pub name: String,
    pub beds: Vec<(usize, f32, Vec<By>)>,
    pub calls: Vec<Call>,
}

pub struct Book {
    pub sounds: Vec<Sound>,
    names: BTreeMap<String, usize>,
    pub kinds: Vec<Kind>,
    /// By the numbers of the simulation: name of the step's sound, and how far it carries against grass.
    pub grounds: Vec<(String, usize, f32)>,
    /// Pitches that machines of one kind take, so that many of them sound together.
    pub scale: Vec<f32>,
    /// The wild first, then the regions in the order of the content, then the expedition places.
    pub lands: Vec<Land>,
    /// By `Kind.Variant`; empty until [`Book::new`] has read them.
    events: BTreeMap<String, Vec<usize>>,
}

fn by(text: &Value) -> Result<Vec<By>, String> {
    let one = |b: &Value| match b.as_str() {
        Some("wind") => Ok(By::Wind),
        Some("calm") => Ok(By::Calm),
        Some("trees") => Ok(By::Trees),
        Some("day") => Ok(By::Day),
        Some("night") => Ok(By::Night),
        Some("warm") => Ok(By::Warm),
        _ => Err(format!("lands: nothing depends on {b}")),
    };
    text.as_array().into_iter().flatten().map(one).collect()
}

type Takes = Result<Vec<Vec<i16>>, String>;

/// A stored sample as the mixer counts it.
pub fn value(x: i16) -> f32 {
    f32::from(x) / f32::from(i16::MAX)
}

fn stored(x: Vec<f32>) -> Vec<i16> {
    // A cast from a float holds at the ends.
    x.into_iter().map(|x| (x * f32::from(i16::MAX)).round() as i16).collect()
}

/// All takes of all sounds, in the order of the text. Several at once: it is most of the work when the
/// game starts.
fn make_all(text: &serde_json::Map<String, Value>) -> Vec<Takes> {
    let all: Vec<_> = text.iter().collect();
    let done: Vec<OnceLock<Takes>> = all.iter().map(|_| OnceLock::new()).collect();
    let next = AtomicUsize::new(0);
    let work = || {
        while let Some((n, (name, s))) = {
            let n = next.fetch_add(1, Ordering::Relaxed);
            all.get(n).map(|one| (n, one))
        } {
            // The seed comes from the name, so a new sound changes no other.
            let seed = name.bytes().fold(7u64, |h, b| h.wrapping_mul(1_000_003) ^ u64::from(b));
            let takes =
                (0..s["takes"].as_u64().unwrap_or(1)).map(|take| synth::make(s, seed, take).map(stored)).collect();
            let _ = done[n].set(takes);
        }
    };
    let helpers = std::thread::available_parallelism().map_or(1, |n| n.get().clamp(1, 8));
    std::thread::scope(|s| (0..helpers).for_each(|_| drop(s.spawn(work))));
    done.into_iter().map(|d| d.into_inner().unwrap_or_else(|| Err("was not made".into()))).collect()
}

impl Book {
    /// The sounds of the game.
    pub fn new() -> Result<Self, String> {
        let machines = include_str!("../data/machines.json");
        let mut book = Self::read(include_str!("../data/sounds.json"), machines, include_str!("../data/lands.json"))?;
        book.events(include_str!("../data/events.json"))?;
        Ok(book)
    }

    fn events(&mut self, events: &str) -> Result<(), String> {
        let text: Value = serde_json::from_str(events).map_err(|e| format!("events: {e}"))?;
        for (kind, all) in text.as_object().ok_or("events: not a list of kinds")? {
            for (name, entry) in all.as_object().ok_or("events: a kind without a list")? {
                // What is silent has its reason in an object.
                let sounds = match entry {
                    Value::Array(several) => several.iter().filter_map(Value::as_str).collect(),
                    one => one.as_str().into_iter().collect::<Vec<_>>(),
                };
                let sounds = sounds.iter().map(|s| self.need(s)).collect::<Result<Vec<_>, _>>()?;
                if !sounds.is_empty() {
                    self.events.insert(format!("{kind}.{name}"), sounds);
                }
            }
        }
        Ok(())
    }

    /// The sounds of a game event of `data/events.json`, such as `Event.Crafted`. None when it is silent.
    pub fn event(&self, name: &str) -> &[usize] {
        self.events.get(name).map_or(&[], Vec::as_slice)
    }

    pub fn read(sounds: &str, machines: &str, lands: &str) -> Result<Self, String> {
        let text: Value = serde_json::from_str(sounds).map_err(|e| format!("sounds: {e}"))?;
        let mut book = Self {
            sounds: vec![],
            names: BTreeMap::new(),
            kinds: vec![],
            grounds: vec![],
            scale: vec![],
            lands: vec![],
            events: BTreeMap::new(),
        };
        let text = text.as_object().ok_or("sounds: not a list of names")?;
        for ((name, s), takes) in text.iter().zip(make_all(text)) {
            let wrong = |why: &str| format!("{name}: {why}");
            let group = match s["group"].as_str() {
                Some("people") => Group::People,
                Some("factory") => Group::Factory,
                Some("around") => Group::Around,
                Some("menus") => Group::Menus,
                _ => return Err(wrong("no group")),
            };
            let takes = takes.map_err(|e| wrong(&e))?;
            let rank = s["rank"].as_u64().ok_or_else(|| wrong("no rank"))? as u8;
            let reach = s["reach"].as_f64().ok_or_else(|| wrong("no reach"))? as f32;
            book.names.insert(name.clone(), book.sounds.len());
            let fight = s["fight"] == true;
            book.sounds.push(Sound { takes, group, rank, reach, fight });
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

        let text: Value = serde_json::from_str(lands).map_err(|e| format!("lands: {e}"))?;
        for l in text.as_array().ok_or("lands: no list")? {
            let name = l["name"].as_str().ok_or("lands: one without a name")?.to_owned();
            let (mut beds, mut calls) = (vec![], vec![]);
            for b in l["beds"].as_array().into_iter().flatten() {
                let sound = book.need(b[0].as_str().unwrap_or_default())?;
                beds.push((sound, b[1].as_f64().unwrap_or(1.0) as f32, by(&b[2])?));
            }
            for c in l["calls"].as_array().into_iter().flatten() {
                let sound = book.need(c[0].as_str().unwrap_or_default())?;
                let part = |n: usize| c[n].as_f64().map(|v| v as f32).ok_or_else(|| format!("{name}: {c}"));
                let (a_minute, near, far, high) = (part(1)?, part(2)?, part(3)?, part(4)?);
                calls.push(Call { sound, a_minute, near, far, high, by: by(&c[5])? });
            }
            book.lands.push(Land { name, beds, calls });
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
