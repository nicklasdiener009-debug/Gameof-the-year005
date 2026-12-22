//! What a player hears in and beside a factory, measured, because a test can't listen.

use ff_sound::*;
use std::collections::BTreeSet;
use std::sync::{Arc, OnceLock};

const TICK: usize = 800;
const FPS: f64 = 60.0;

fn book() -> Arc<Book> {
    static BOOK: OnceLock<Arc<Book>> = OnceLock::new();
    Arc::clone(BOOK.get_or_init(|| Arc::new(Book::new().unwrap())))
}

struct Yard {
    ear: Ear,
    post: Post,
    speaker: Speaker,
    head: Head,
    frame: u32,
    most: usize,
    all: Vec<f32>,
}

impl Yard {
    fn new() -> Self {
        let (post, speaker) = desk(book());
        let head = Head { at: [0.0, 1.7, 0.0], turn: 0.0 };
        Self { ear: Ear::new(book()).unwrap(), post, speaker, head, frame: 0, most: 0, all: vec![] }
    }

    /// `phase` is where the shaft stands, in lengths of 8 turns.
    fn machine(&mut self, key: u64, kind: &str, at: Place, phase: f32, state: State) {
        let kind = book().find_kind(kind).unwrap();
        self.ear.machine(
            key,
            Some(Machine { kind, at, phase: phase * 8.0 / TURNS as f32, rate: 0.5 / TURNS as f32, state }),
        );
    }

    /// One picture, and the sound that belongs to it.
    fn frame(&mut self, walkers: &[Walker]) {
        self.ear.head(self.head);
        self.ear.walkers(walkers, 1.0 / FPS as f32);
        self.ear.look(f64::from(self.frame) / FPS, self.post.played());
        self.post.hand_over(&mut self.ear, self.head, Room::Open, Volumes::default());
        let from = self.all.len();
        self.all.resize(from + TICK * 2, 0.0);
        self.speaker.fill(&mut self.all[from..]);
        self.most = self.most.max(self.speaker.sounding());
        self.frame += 1;
    }

    fn seconds(&mut self, n: f64) {
        (0..(n * FPS) as u32).for_each(|_| self.frame(&[]));
    }

    /// 45 machines across, 7 m apart, of all kinds.
    fn factory(&mut self, count: u64) {
        let names: Vec<String> = book().kinds.iter().map(|k| k.name.clone()).collect();
        for n in 0..count {
            let at = [(n % 45) as f32 * 7.0 - 154.0, 1.0, (n / 45) as f32 * 7.0 - 154.0 + 3.0];
            self.machine(n, &names[n as usize % names.len()], at, n as f32 * 0.618 % 1.0, State::Running);
        }
    }

    fn mono(&self) -> Vec<f32> {
        self.all.chunks(2).map(|p| (p[0] + p[1]) * 0.5).collect()
    }
}

/// Loudness between two pitches, in decibels, for each twentieth of a second.
fn band(x: &[f32], low: f32, high: f32) -> Vec<f32> {
    let pass = |x: Vec<f32>, pitch: f32, high: bool| {
        // A usual filter of the second order.
        let w = std::f32::consts::TAU * pitch / RATE as f32;
        let (sin, cos) = w.sin_cos();
        let alpha = sin / std::f32::consts::SQRT_2;
        let edge = if high { 1.0 + cos } else { 1.0 - cos };
        let b = [edge / 2.0, if high { -edge } else { edge }, edge / 2.0].map(|b| b / (1.0 + alpha));
        let a = [-2.0 * cos, 1.0 - alpha].map(|a| a / (1.0 + alpha));
        let mut s = [0.0; 4];
        let step = |x: f32| {
            let y = b[0] * x + b[1] * s[0] + b[2] * s[1] - a[0] * s[2] - a[1] * s[3];
            s = [x, s[0], y, s[2]];
            y
        };
        x.into_iter().map(step).collect::<Vec<_>>()
    };
    let x = pass(pass(x.to_vec(), low, true), high, false);
    x.chunks(RATE / 20)
        .map(|p| 10.0 * (p.iter().map(|x| x * x).sum::<f32>() / p.len() as f32 + 1e-12).log10())
        .collect()
}

fn middle(mut x: Vec<f32>) -> f32 {
    x.sort_by(f32::total_cmp);
    x[x.len() / 2]
}

#[test]
fn every_machine_that_works_has_a_sound() {
    let folder = concat!(env!("CARGO_MANIFEST_DIR"), "/../../content/data/machines");
    let (mut works, book) = (BTreeSet::new(), book());
    for file in std::fs::read_dir(folder).unwrap() {
        let text = std::fs::read_to_string(file.unwrap().path()).unwrap();
        let text: serde_json::Value = serde_json::from_str(&text).unwrap();
        for m in text.as_array().unwrap() {
            if ["crafter", "extractor", "generator", "power_storage"].contains(&m["kind"].as_str().unwrap()) {
                works.insert(m["id"].as_str().unwrap().to_owned());
            }
        }
    }
    let have: BTreeSet<String> = book.kinds.iter().map(|k| k.name.clone()).collect();
    assert_eq!(works, have);
    for (name, sound) in book.names() {
        for take in &sound.takes {
            assert!(take.iter().all(|x| x.is_finite() && x.abs() <= 0.95), "{name}");
            assert!(take.iter().any(|x| x.abs() > 0.003), "{name} is silent");
        }
    }
}

#[test]
fn at_most_48_sounds_with_2000_machines() {
    let mut y = Yard::new();
    y.factory(2000);
    y.ear.air(Air { wind: 0.6, trees: 0.5, night: 0.5, room: Room::Open, water: Some([10.0, 0.0, 5.0]) });
    let people: Vec<Walker> = (0..8)
        .map(|n| Walker {
            key: n,
            at: [n as f32, 0.0, 5.0],
            ground: 0,
            in_air: false,
            armour: 1.0,
            own: n == 0,
            friend: false,
        })
        .collect();
    let clash = book().find("blade_clash").unwrap();
    for f in 0..600 {
        let people: Vec<Walker> =
            people.iter().map(|w| Walker { at: [w.at[0], 0.0, w.at[2] + f as f32 * 0.09], ..*w }).collect();
        y.ear.happen(clash, Some([3.0, 1.0, 3.0]), 1.0);
        y.frame(&people);
    }
    assert!(y.most > 30 && y.most <= 48, "{}", y.most);
    assert!(y.all.iter().all(|x| x.abs() <= 0.95));
}

/// The plan: the steps of an enemy 15 m away, at least 6 dB above the factory from 1 to 4 kHz.
#[test]
fn a_loud_factory_hides_no_enemy() {
    let runner = |f: u32| {
        let at = [-8.0 + f as f32 * 0.09, 0.0, 14.0];
        [Walker { key: 9, at, ground: 5, in_air: false, armour: 0.0, own: false, friend: false }]
    };
    let mut both = Yard::new();
    both.factory(2000);
    both.seconds(2.0);
    let mut alone = Yard::new();
    alone.seconds(2.0);
    for f in 0..180 {
        both.frame(&runner(f));
        alone.frame(&runner(f));
    }
    let skip = 2 * RATE;
    let (both, alone) = (both.mono(), alone.mono());
    let rest: Vec<f32> = both[skip..].iter().zip(&alone[skip..]).map(|(b, a)| b - a).collect();
    let (steps, rest) = (band(&alone[skip..], 1000.0, 4000.0), band(&rest, 1000.0, 4000.0));
    let heard: Vec<f32> = steps
        .iter()
        .zip(&rest)
        // While a step sounds; the first one turns the factory down.
        .skip(10)
        .filter(|(s, _)| **s > steps.iter().copied().fold(-99.0, f32::max) - 8.0)
        .map(|(s, r)| s - r)
        .collect();
    let above = middle(heard.clone());
    assert!(heard.len() > 5 && above >= 6.0, "{above} dB, {heard:?}");
}

/// The hammer is heard when it lands: at 0.84 of its stroke, see motion.hlsl in unreal/Make.
#[test]
fn a_hammer_sounds_when_it_lands() {
    let mut y = Yard::new();
    // Two strokes in a turn of the shaft, one a second.
    y.machine(1, "mill", [0.0, 1.0, 4.0], 0.1, State::Running);
    let hammer = book().find("hammer").unwrap();
    let mut heard = vec![];
    for f in 0..300u32 {
        y.ear.look(f64::from(f) / FPS, u64::from(f) * TICK as u64);
        heard.extend(y.ear.strikes.drain(..).filter(|s| s.sound == hammer).map(|s| s.when as f64 / RATE as f64));
    }
    assert_eq!(heard.len(), 5, "{heard:?}");
    for when in heard {
        let turns = 0.1 * 8.0 + when * 0.5;
        let stroke = (turns * 2.0).rem_euclid(1.0);
        assert!((stroke - 0.84 * 2.0 % 1.0).abs() < 0.01, "{stroke}");
    }
}

#[test]
fn a_machine_that_stops_is_heard_and_later_silent() {
    let names = |y: &mut Yard, from: f64, to: f64| {
        let mut all = BTreeSet::new();
        for f in (from * 10.0) as u64..(to * 10.0) as u64 {
            y.ear.look(f as f64 / 10.0, f * RATE as u64 / 10);
            let strikes = y.ear.strikes.drain(..);
            all.extend(strikes.map(|s| s.sound));
        }
        let named =
            |n: &usize| ["waiting", "blocked", "creak", "no_power"].into_iter().find(|w| book().find(w) == Some(*n));
        all.iter().filter_map(named).collect::<BTreeSet<_>>()
    };
    let at = [0.0, 1.0, 6.0];
    for (state, first, later) in [
        (State::Blocked, vec!["blocked", "creak"], vec!["creak"]),
        (State::Waiting, vec!["waiting"], vec!["waiting"]),
        (State::NoPower, vec!["no_power"], vec![]),
    ] {
        let mut y = Yard::new();
        y.machine(1, "hearth", at, 0.0, State::Running);
        assert_eq!(names(&mut y, 0.0, 1.0).len(), 0);
        y.machine(1, "hearth", at, 0.0, state);
        assert_eq!(names(&mut y, 1.0, 12.0), first.into_iter().collect(), "{state:?}");
        assert_eq!(names(&mut y, 12.0, 60.0), later.into_iter().collect(), "{state:?}");
        assert_eq!(names(&mut y, 60.0, 605.0).len(), usize::from(state != State::NoPower));
        assert_eq!(names(&mut y, 605.0, 660.0).len(), 0, "it doesn't nag for ever");
    }
}

#[test]
fn sides_and_distance() {
    let loud = |at: Place, turn: f32| {
        let mut y = Yard::new();
        y.head.turn = turn;
        y.ear.happen(book().find("wall_wood").unwrap(), Some(at), 1.0);
        y.seconds(1.0);
        let side = |n: usize| y.all.iter().skip(n).step_by(2).map(|x| x * x).sum::<f32>();
        (side(0), side(1))
    };
    let (left, right) = loud([10.0, 1.7, 0.0], 0.0);
    assert!(right > left * 2.0, "east is right when looking north: {left} {right}");
    let (left, right) = loud([10.0, 1.7, 0.0], std::f32::consts::PI);
    assert!(left > right * 2.0);
    let far = loud([40.0, 1.7, 0.0], 0.0).1;
    assert!(far < right.max(left) / 10.0 && far > 0.0);
    assert!(loud([200.0, 1.7, 0.0], 0.0).0 < 1e-20, "nobody hears it there");
}

#[test]
fn the_same_again_is_the_same() {
    let sound = || {
        let mut y = Yard::new();
        y.factory(300);
        y.seconds(3.0);
        y.all
    };
    assert!(sound() == sound());
}

/// The game stands still, or tells nothing new: the sound card goes on.
#[test]
fn beds_go_on_and_strikes_dont_pile_up() {
    let mut y = Yard::new();
    y.factory(200);
    for f in 0..2000 {
        y.ear.look(f64::from(f) / FPS, y.post.played());
        y.post.hand_over(&mut y.ear, y.head, Room::Open, Volumes::default());
    }
    let mut out = vec![0.0; RATE * 2];
    y.speaker.fill(&mut out);
    assert!(y.speaker.sounding() <= 48);
    y.speaker.fill(&mut out);
    y.speaker.fill(&mut out);
    assert!(out.iter().any(|x| x.abs() > 1e-4));
}
