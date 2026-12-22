//! Reads `data/music.json` and works it out into notes in the order in which they are played.
//!
//! A line is written as `d5:1.5 e5:.5 | r:2`: note and beats, `r` rests, `|` ends a bar. What
//! accompanies it is worked out from the chords: broken chords, held voices that move as little as
//! they can, a bass, a drone.

use super::player::Layer;
use serde_json::Value;

pub const TEXT: &str = include_str!("../../data/music.json");
/// The most parts in a section.
pub const PARTS: usize = 16;

/// Half tones above the tonic of the seven steps.
const MODES: [(&str, [i32; 7]); 4] = [
    ("aeolian", [0, 2, 3, 5, 7, 8, 10]),
    ("dorian", [0, 2, 3, 5, 7, 9, 10]),
    ("mixolydian", [0, 2, 4, 5, 7, 9, 10]),
    ("phrygian", [0, 1, 3, 5, 7, 8, 10]),
];

#[derive(Clone, Copy, Debug)]
pub struct Event {
    /// In beats.
    pub at: f32,
    pub lasts: f32,
    pub part: u8,
    pub note: u8,
    /// The step above, for a short note before; 0: none.
    pub grace: u8,
    pub loud: f32,
    /// Of the great clock, 1 to 12.
    pub stroke: u8,
}

#[derive(Clone, Debug)]
pub struct Part {
    pub play: usize,
    /// Another instrument that may take it over, so many half tones higher.
    pub or: Option<(usize, i32)>,
    pub stage: u8,
    pub chance: f32,
    pub layer: Layer,
    /// How many parts from this one on stand for one another.
    pub twins: usize,
    /// Seconds that it may be late.
    pub loose: f32,
}

pub struct Section {
    pub beats: f32,
    pub tempo: f32,
    pub breathes: bool,
    pub parts: Vec<Part>,
    pub events: Vec<Event>,
    /// Notes of the chord of each bar, for the check.
    #[cfg_attr(not(test), allow(dead_code))]
    pub chords: Vec<Vec<i32>>,
}

pub struct Piece {
    pub name: String,
    pub region: u8,
    pub night: bool,
    /// Where it belongs, as in [`super::Mood::scene`].
    pub scene: u8,
    /// It ends with the call of the great clock.
    pub clock: bool,
    pub tempo: f32,
    pub bar: f32,
    /// Orders of the sections.
    pub forms: Vec<Vec<usize>>,
    pub sections: Vec<Section>,
    pub endless: bool,
}

impl Piece {
    pub fn places(&self, form: usize) -> usize {
        self.forms[form].len() + usize::from(self.clock)
    }

    pub fn index(&self, form: usize, place: usize) -> Option<usize> {
        self.forms[form].get(place).copied()
    }

    pub fn section(&self, form: usize, place: usize) -> &Section {
        &self.sections[self.index(form, place).unwrap_or(self.sections.len() - 1)]
    }
}

pub struct Score {
    pub pieces: Vec<Piece>,
    pub raid: Piece,
    /// In the order of [`super::Mood::cue`], from 1 on.
    pub cues: Vec<Piece>,
    /// Seconds of the pause after entering the menu or an expedition, and between their pieces.
    scenes: [[[f32; 2]; 2]; 2],
    pub first_rest: [f32; 2],
    pub rest: [f32; 2],
    pub rest_after_raid: f32,
    pub rest_after_fight: f32,
}

/// `eb4` is 63, `c4` 60.
fn note(text: &str) -> Option<i32> {
    let letter = text.chars().next()?;
    let step = [9, 11, 0, 2, 4, 5, 7][(letter as usize).checked_sub('a' as usize).filter(|&n| n < 7)?];
    let rest = &text[1..];
    let (shift, octave) = match rest.chars().next()? {
        'b' => (-1, &rest[1..]),
        '#' => (1, &rest[1..]),
        _ => (0, rest),
    };
    Some(step + shift + 12 * (octave.parse::<i32>().ok()? + 1))
}

/// Root and notes, 0 to 11: `Dm`, `Bb`, `F#m`, `D5` without a third.
fn chord(text: &str) -> Option<(i32, Vec<i32>)> {
    let long = if text[1..].starts_with(['b', '#']) { 2 } else { 1 };
    let root = note(&format!("{}4", text[..long].to_lowercase()))? % 12;
    let steps: &[i32] = match &text[long..] {
        "" => &[0, 4, 7],
        "m" => &[0, 3, 7],
        "5" => &[0, 7],
        _ => return None,
    };
    Some((root, steps.iter().map(|s| (root + s) % 12).collect()))
}

/// Three notes of the chord that lie closest to those before.
fn closest(chord: &[i32], before: [i32; 3], [low, high]: [i32; 2]) -> [i32; 3] {
    let fits: Vec<i32> = (low..=high).filter(|n| chord.contains(&(n % 12))).collect();
    let mut best = (i32::MAX, before);
    for &a in &fits {
        for &b in fits.iter().filter(|&&b| b - a >= 3 && b - a <= 10) {
            for &c in fits.iter().filter(|&&c| c - b >= 3 && c - b <= 10) {
                let all = chord.iter().all(|n| [a, b, c].iter().any(|x| x % 12 == *n));
                let moves = (a - before[0]).abs() + (b - before[1]).abs() + (c - before[2]).abs();
                if all && moves < best.0 {
                    best = (moves, [a, b, c]);
                }
            }
        }
    }
    best.1
}

fn number(from: &Value, key: &str, otherwise: f32) -> f32 {
    from[key].as_f64().map_or(otherwise, |n| n as f32)
}

fn span(from: &Value) -> Result<[f32; 2], String> {
    let part = |n: usize| from[n].as_f64().map(|x| x as f32);
    part(0).zip(part(1)).map(|(a, b)| [a, b]).ok_or_else(|| format!("not two numbers: {from}"))
}

fn words(from: &Value) -> impl Iterator<Item = &str> {
    from.as_str().unwrap_or_default().split_whitespace()
}

struct Reader<'a> {
    names: Vec<&'a str>,
    piece: &'a Value,
    tonic: i32,
    mode: [i32; 7],
    bar: f32,
}

impl Reader<'_> {
    fn instrument(&self, name: &Value) -> Result<usize, String> {
        self.names.iter().position(|n| Some(*n) == name.as_str()).ok_or_else(|| format!("no instrument {name}"))
    }

    fn above(&self, note: i32) -> i32 {
        (note + 1..note + 4).find(|n| self.mode.contains(&(n - self.tonic).rem_euclid(12))).unwrap_or(note + 2)
    }

    fn part(&self, p: &Value) -> Result<Part, String> {
        let or = p["or"].is_string().then(|| self.instrument(&p["or"])).transpose()?;
        Ok(Part {
            play: self.instrument(&p["play"])?,
            or: or.map(|i| (i, number(p, "or_up", 0.0) as i32)),
            stage: number(p, "stage", 1.0) as u8,
            chance: number(p, "chance", 1.0),
            layer: [Layer::Home, Layer::Danger, Layer::Raid][(number(p, "layer", 0.0) as usize).min(2)],
            twins: 1,
            loose: if p["beats"].is_string() { 0.008 } else { 0.022 },
        })
    }

    fn line(&self, text: &str, part: u8, loud: f32, beats: f32) -> Result<Vec<Event>, String> {
        let (mut out, mut at, mut bars) = (vec![], 0.0f32, 0.0);
        for word in text.split_whitespace() {
            if word == "|" {
                bars += 1.0;
                if at < bars * self.bar - 0.001 {
                    return Err(format!("bar {bars} is short: {text}"));
                }
                continue;
            }
            let (name, lasts) = word.split_once(':').ok_or_else(|| format!("not a note: {word}"))?;
            let lasts = format!("0{lasts}").parse::<f32>().map_err(|_| format!("not a length: {word}"))?;
            if name != "r" {
                let n = note(name).ok_or_else(|| format!("not a note: {word}"))?;
                // A phrase is four bars: it swells and sinks again.
                let phrase = at / (4.0 * self.bar) % 1.0;
                let arc = 0.84 + 0.24 * (std::f32::consts::PI * (phrase * 0.9 + 0.05)).sin();
                let first = if at % self.bar < 0.01 { 1.06 } else { 1.0 };
                let grace = if lasts >= 1.0 { self.above(n) as u8 } else { 0 };
                out.push(Event { at, lasts, part, note: n as u8, grace, loud: loud * arc * first, stroke: 0 });
            }
            at += lasts;
        }
        if (at - beats).abs() > 0.001 {
            return Err(format!("{at} beats instead of {beats}: {text}"));
        }
        Ok(out)
    }

    /// What one entry plays in a section: one list of notes, or several that stand for one another.
    fn play(&self, p: &Value, chords: &[(i32, Vec<i32>)], beats: f32) -> Result<Vec<Vec<Event>>, String> {
        let loud = 10f32.powf(number(p, "level", 0.0) / 20.0);
        let up = number(p, "up", 0.0) as i32;
        let event = |at: f32, lasts: f32, n: i32, loud: f32| Event {
            at,
            lasts,
            part: 0,
            note: n as u8,
            grace: 0,
            loud,
            stroke: 0,
        };
        let bars = || chords.iter().enumerate().map(|(n, c)| (n as f32 * self.bar, c));
        let mut basses = vec![];
        for (root, _) in chords {
            let before = basses.last().copied().unwrap_or(45);
            let fits = (40..=52).filter(|n| n % 12 == *root);
            basses.push(fits.min_by_key(|n| (n - before).abs() + (n - 45).abs()).unwrap_or(45));
        }
        if p["notes"].is_string() {
            return Ok(vec![self.line(p["notes"].as_str().unwrap_or_default(), 0, loud, beats)?]);
        }
        if let Some(patterns) = p["pattern"].as_array() {
            let mut before = [55, 59, 64];
            let voicings: Vec<[i32; 3]> = chords
                .iter()
                .map(|(_, c)| {
                    before = closest(c, before, [52, 69]);
                    before
                })
                .collect();
            let mut out = vec![];
            for pattern in patterns {
                let steps: Vec<_> = words(pattern).collect();
                if steps.len() as f32 != self.bar * 2.0 {
                    return Err(format!("a pattern has an eighth for each word: {pattern}"));
                }
                let mut events = vec![];
                for (n, (at, _)) in bars().enumerate() {
                    for (s, step) in steps.iter().enumerate() {
                        let Ok(which) = step.parse::<usize>() else { continue };
                        let pitch = if which == 1 { basses[n] } else { voicings[n][(which - 2).min(2)] } + up;
                        let from = s as f32 / 2.0;
                        let weight = if s == 0 { 1.0 } else { 0.78 };
                        events.push(event(
                            at + from,
                            (self.bar - from).min(if which == 1 { 9.0 } else { 2.0 }),
                            pitch,
                            loud * weight,
                        ));
                    }
                }
                out.push(events);
            }
            return Ok(out);
        }
        if p["hold"].is_array() {
            let [low, high] = span(&p["hold"])?.map(|n| n as i32);
            let mut before = [low + 2, (low + high) / 2, high - 3];
            // A note that stays in the next chord is not sung again.
            let mut open: [Option<Event>; 3] = [None; 3];
            let mut events = vec![];
            for (at, (_, c)) in bars() {
                before = closest(c, before, [low, high]);
                for (voice, n) in open.iter_mut().zip(before) {
                    match voice {
                        Some(e) if i32::from(e.note) == n && e.lasts < self.bar * 4.0 => e.lasts += self.bar,
                        _ => events.extend(voice.replace(event(at, self.bar, n, loud))),
                    }
                }
            }
            events.extend(open.into_iter().flatten());
            return Ok(vec![events]);
        }
        if p["drone"].is_array() {
            let [root, fifth] = span(&p["drone"])?.map(|n| n as i32);
            return Ok(vec![vec![event(0.0, beats, root, loud), event(0.0, beats, fifth, loud * 0.7)]]);
        }
        if p["bass"] == true {
            return Ok(vec![bars().zip(&basses).map(|((at, _), n)| event(at, self.bar, *n, loud)).collect()]);
        }
        if p["beats"].is_string() {
            let steps: Vec<_> = words(&p["beats"]).collect();
            let pitch = if p["play"] == "frame_drum" { 50 } else { 36 };
            let mut events = vec![];
            for (at, _) in bars() {
                for (s, step) in steps.iter().enumerate().filter(|(_, s)| **s != ".") {
                    let weight = if *step == "x" { 1.0 } else { 0.55 };
                    events.push(event(at + s as f32 / 2.0, 4.0, pitch, loud * weight));
                }
            }
            return Ok(vec![events]);
        }
        Err(format!("plays nothing: {p}"))
    }

    fn section(&self, s: &Value) -> Result<Section, String> {
        let chords = words(&s["chords"]).map(|c| chord(c).ok_or_else(|| format!("no chord {c}")));
        let chords = chords.collect::<Result<Vec<_>, _>>()?;
        let beats = chords.len() as f32 * self.bar;
        let (mut parts, mut events) = (vec![], vec![]);
        for p in s["lines"].as_array().into_iter().chain(self.piece["with"].as_array()).flatten() {
            let part = self.part(p)?;
            let ways = self.play(p, &chords, beats)?;
            for (n, way) in ways.iter().enumerate() {
                let index = parts.len() as u8;
                // Only a tune is ornamented.
                let tune = p["or"].is_string();
                let grace = |e: &Event| if tune { e.grace } else { 0 };
                events.extend(way.iter().map(|e| Event { part: index, grace: grace(e), ..*e }));
                parts.push(Part { twins: if n == 0 { ways.len() } else { 0 }, ..part.clone() });
            }
        }
        if parts.len() > PARTS {
            return Err(format!("{} parts are too many", parts.len()));
        }
        events.sort_by(|a, b| a.at.total_cmp(&b.at));
        let chords = chords.into_iter().map(|(_, c)| c).collect();
        Ok(Section { beats, tempo: number(self.piece, "tempo", 60.0), breathes: true, parts, events, chords })
    }

    /// Eleven strokes and a long silence. In the fifth stage the twelfth falls into it.
    fn clock(&self, clock: &Value) -> Result<Section, String> {
        let steps: Vec<i32> =
            clock["steps"].as_array().into_iter().flatten().filter_map(Value::as_i64).map(|n| n as i32).collect();
        if steps.len() != 12 {
            return Err("the clock has twelve strokes".into());
        }
        let mut tonic = self.tonic;
        while tonic > 64 {
            tonic -= 12;
        }
        let pitch = |step: i32| tonic + self.mode[(step - 1).rem_euclid(7) as usize] + 12 * (step - 1).div_euclid(7);
        let part = |play: &str, stage: u8| {
            Ok::<_, String>(Part {
                play: self.instrument(&play.into())?,
                or: None,
                stage,
                chance: 1.0,
                layer: Layer::Home,
                twins: 1,
                loose: 0.0,
            })
        };
        // The clock itself, a string instrument that follows it, a drone beneath; then the twelfth.
        let parts = vec![
            part("bell", 1)?,
            part("psaltery", 1)?,
            part("low_strings", 2)?,
            part("voices", 4)?,
            part("bell", 5)?,
            part("dulcimer", 5)?,
            part("voices", 5)?,
        ];
        let mut events = vec![];
        let mut add = |part: u8, at: f32, lasts: f32, note: i32, loud: f32, stroke: u8| {
            events.push(Event { at, lasts, part, note: note as u8, grace: 0, loud, stroke });
        };
        for (n, step) in steps.iter().enumerate() {
            let (at, stroke) = (2.0 + n as f32, n as u8 + 1);
            if stroke < 12 {
                add(0, at, 2.5, pitch(*step) - 12, 0.6 + 0.02 * n as f32, stroke);
                add(1, at, 2.0, pitch(*step), 0.8, 0);
            } else {
                add(4, at, 6.0, tonic - 12, 1.1, stroke);
                add(5, at, 4.0, tonic + 12, 1.0, 0);
                [-12, -5, 0].iter().for_each(|n| add(6, at, 5.0, tonic + n, 1.0, 0));
            }
        }
        add(2, 0.0, 11.0, tonic - 24 + if tonic < 60 { 12 } else { 0 }, 0.5, 0);
        [-5, 0].iter().for_each(|n| add(3, 4.0, 8.0, tonic + n, 0.7, 0));
        events.sort_by(|a, b| a.at.total_cmp(&b.at));
        let tempo = number(clock, "tempo", 60.0);
        Ok(Section { beats: 22.0, tempo, breathes: false, parts, events, chords: vec![] })
    }
}

/// The scenes beyond the world, by their number.
const SCENES: [&str; 2] = ["menu", "expedition"];

impl Score {
    /// Seconds of the first pause and of those between pieces.
    pub fn scene(&self, scene: u8) -> [[f32; 2]; 2] {
        let elsewhere = usize::from(scene).checked_sub(1).and_then(|n| self.scenes.get(n));
        elsewhere.copied().unwrap_or([self.first_rest, self.rest])
    }

    pub fn new() -> Result<Self, String> {
        let text: Value = serde_json::from_str(TEXT).map_err(|e| format!("music: {e}"))?;
        let names: Vec<&str> = text["instruments"].as_object().into_iter().flatten().map(|(n, _)| n.as_str()).collect();
        let piece = |p: &Value, clock: bool| {
            let name = p["name"].as_str().unwrap_or_default().to_owned();
            read(p, &names, clock.then_some(&text["clock"])).map_err(|e| format!("music: {name}: {e}"))
        };
        let mut raid = piece(&text["raid"], false)?;
        raid.endless = true;
        let mut cues = vec![];
        for c in text["cues"].as_array().ok_or("music: no cues")? {
            let mut cue = piece(c, false)?;
            cue.sections.iter_mut().flat_map(|s| &mut s.parts).for_each(|p| p.layer = Layer::Cue);
            cues.push(cue);
        }
        let mut scenes = [[[0.0; 2]; 2]; 2];
        for (scene, name) in scenes.iter_mut().zip(SCENES) {
            let of = &text["scenes"][name];
            *scene = [span(&of["first_rest"])?, span(&of["rest"])?];
        }
        Ok(Self {
            cues,
            scenes,
            pieces: text["pieces"]
                .as_array()
                .ok_or("music: no pieces")?
                .iter()
                .map(|p| piece(p, true))
                .collect::<Result<_, _>>()?,
            raid,
            first_rest: span(&text["first_rest"])?,
            rest: span(&text["rest"])?,
            rest_after_raid: number(&text, "rest_after_raid", 60.0),
            rest_after_fight: number(&text, "rest_after_fight", 60.0),
        })
    }
}

fn read(p: &Value, names: &[&str], clock: Option<&Value>) -> Result<Piece, String> {
    let mode = MODES.iter().find(|(n, _)| Some(*n) == p["mode"].as_str()).ok_or("no such mode")?.1;
    let tonic = p["tonic"].as_str().and_then(note).ok_or("no tonic")?;
    let bar = number(p, "bar", 4.0);
    let reader = Reader { names: names.to_vec(), piece: p, tonic, mode, bar };
    let (mut letters, mut sections) = (vec![], vec![]);
    for (letter, s) in p["sections"].as_object().ok_or("no sections")? {
        letters.push(letter.as_str());
        sections.push(reader.section(s).map_err(|e| format!("{letter}: {e}"))?);
    }
    let mut forms = vec![];
    for form in p["forms"].as_array().ok_or("no forms")? {
        let places = words(form).map(|w| letters.iter().position(|l| *l == w).ok_or_else(|| format!("no section {w}")));
        forms.push(places.collect::<Result<Vec<_>, _>>()?);
    }
    if forms.is_empty() || forms.iter().any(Vec::is_empty) {
        return Err("an empty form".into());
    }
    if let Some(clock) = clock {
        sections.push(reader.clock(clock)?);
    }
    Ok(Piece {
        name: p["name"].as_str().unwrap_or_default().to_owned(),
        region: number(p, "region", 0.0) as u8,
        night: p["night"] == true,
        scene: SCENES.iter().position(|s| Some(*s) == p["scene"].as_str()).map_or(0, |n| n as u8 + 1),
        clock: clock.is_some(),
        tempo: number(p, "tempo", 60.0),
        bar,
        forms,
        sections,
        endless: false,
    })
}
