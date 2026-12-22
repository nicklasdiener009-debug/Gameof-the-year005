//! The music, measured, because a test can't listen.

use ff_sound::{Band, Mood, RATE, VOICES};

/// Samples for both ears in a tenth of a second.
const TENTH: usize = RATE / 5;

struct Room {
    band: Band,
    all: Vec<f32>,
    most: usize,
    /// The highest stroke of the clock.
    stroke: u8,
}

impl Room {
    fn new() -> Self {
        let mut band = Band::new().unwrap();
        band.hurry();
        Self { band, all: vec![], most: 0, stroke: 0 }
    }

    fn tenth(&mut self, mood: Mood) -> f32 {
        let from = self.all.len();
        self.all.resize(from + TENTH, 0.0);
        self.band.mood(mood);
        self.band.add(&mut self.all[from..], 1.0);
        let heard = self.band.heard();
        self.most = self.most.max(heard.voices);
        self.stroke = self.stroke.max(heard.stroke);
        loud(&self.all[from..])
    }

    fn seconds(&mut self, n: usize, mood: Mood) -> f32 {
        let from = self.all.len();
        (0..n * 10).for_each(|_| {
            self.tenth(mood);
        });
        loud(&self.all[from..])
    }

    /// Up to the end of the piece that plays; seconds.
    fn piece(&mut self, mood: Mood) -> f32 {
        self.tenth(mood);
        let mut tenths = 1;
        while self.band.heard().piece.is_some() {
            self.tenth(mood);
            tenths += 1;
        }
        tenths as f32 / 10.0
    }
}

/// Decibels.
fn loud(x: &[f32]) -> f32 {
    10.0 * (x.iter().map(|x| x * x).sum::<f32>() / x.len() as f32 + 1e-12).log10()
}

/// The part from 1 to 4 kHz, where steps are heard.
fn steps(all: &[f32]) -> f32 {
    let mono = all.chunks_exact(2).map(|p| (p[0] + p[1]) * 0.5);
    // Two one-pole filters each way.
    let part = |hertz: f32| 1.0 - (-std::f32::consts::TAU * hertz / RATE as f32).exp();
    let (low, high) = (part(1000.0), part(4000.0));
    let mut s = [0.0f32; 4];
    let y: Vec<f32> = mono
        .map(|x| {
            s[0] += (x - s[0]) * low;
            let x = x - s[0];
            s[1] += (x - s[1]) * low;
            let x = x - s[1];
            s[2] += (x - s[2]) * high;
            s[3] += (s[2] - s[3]) * high;
            s[3]
        })
        .collect();
    loud(&y)
}

/// Every region's piece, whole: how long, how loud, never too many notes at once, and the clock.
#[test]
fn only_the_last_stage_hears_the_twelfth_stroke() {
    std::thread::scope(|s| {
        for region in 0..=5 {
            s.spawn(move || {
                for stage in [1, 5] {
                    let mut room = Room::new();
                    let mood = Mood { stage, region, ..Mood::default() };
                    let lasts = room.piece(mood);
                    let heard = room.band.heard();
                    let what = format!("region {region}, stage {stage}: {lasts} s, {heard:?}, most {}", room.most);
                    assert_eq!(room.stroke, if stage == 5 { 12 } else { 11 }, "{what}");
                    assert!((85.0..=200.0).contains(&lasts), "{what}");
                    assert!(room.most <= VOICES && heard.missed * 50 <= heard.notes, "{what}");
                    let (level, peak) = (loud(&room.all), room.all.iter().fold(0.0f32, |p, x| p.max(x.abs())));
                    assert!((-37.0..=-22.0).contains(&level) && peak < 0.6, "{what}: {level} dB, peak {peak}");
                }
            });
        }
    });
}

#[test]
fn long_silence_between_pieces() {
    let mut room = Room::new();
    let mood = Mood { region: 2, ..Mood::default() };
    room.piece(mood);
    // The echo dies away.
    room.seconds(8, mood);
    let mut tenths = 80;
    loop {
        let level = room.tenth(mood);
        if room.band.heard().piece.is_some() {
            break;
        }
        assert!(level < -80.0, "{level} dB after {tenths} tenths");
        room.all.clear();
        tenths += 1;
    }
    assert!((1800..=3600).contains(&tenths), "{tenths}");
}

#[test]
fn a_raid_leaves_room_for_footsteps() {
    let mut room = Room::new();
    let mood = |tension: f32| Mood { tension, stage: 5, region: 1, ..Mood::default() };
    room.seconds(20, mood(0.0));
    room.seconds(8, mood(0.5));
    room.all.clear();
    let danger = room.seconds(20, mood(0.5));
    assert!(room.band.heard().raid && room.band.heard().piece.is_none());
    assert!(steps(&room.all) < danger - 28.0, "danger: {danger}, {}", steps(&room.all));
    room.seconds(5, mood(1.0));
    room.all.clear();
    let raid = room.seconds(30, mood(1.0));
    assert!(raid > danger + 1.0, "it grows: {danger}, {raid}");
    assert!(steps(&room.all) < raid - 28.0, "raid: {raid}, {}", steps(&room.all));
    // And after it nothing for a while.
    room.seconds(15, mood(0.0));
    assert!(room.seconds(20, mood(0.0)) < -80.0 && !room.band.heard().raid);
}

#[test]
fn a_fight_silences_it() {
    let mut room = Room::new();
    let mood = Mood { stage: 5, region: 4, ..Mood::default() };
    let before = room.seconds(20, mood);
    room.seconds(3, Mood { silent: true, ..mood });
    assert!(room.seconds(2, Mood { silent: true, ..mood }) < before - 30.0);
    assert!(room.band.heard().piece.is_none());
}

/// The same moods at the same times give the same samples, however they are asked for.
#[test]
fn the_same_again_is_the_same() {
    let play = |part: usize| {
        let mut band = Band::new().unwrap();
        band.hurry();
        let mut all = vec![0.0; TENTH * 150];
        for (n, half) in all.chunks_mut(TENTH * 75).enumerate() {
            band.mood(Mood { tension: n as f32, stage: 5, region: 3, ..Mood::default() });
            half.chunks_mut(part * 2).for_each(|p| band.add(p, 1.0));
        }
        all
    };
    assert!(play(64) == play(480));
}

/// A piece that comes again takes another way through its parts.
#[test]
fn no_two_evenings_are_the_same() {
    let mut room = Room::new();
    let mood = Mood { stage: 3, region: 1, ..Mood::default() };
    room.piece(mood);
    let first = (std::mem::take(&mut room.all), room.band.heard().form);
    room.seconds(8, mood);
    room.all.clear();
    room.band.hurry();
    room.piece(mood);
    assert!(first.1 != room.band.heard().form);
    let level = |x: &[f32]| x.chunks(TENTH * 5).map(loud).collect::<Vec<_>>();
    let (a, b) = (level(&first.0), level(&room.all));
    let apart = a.iter().zip(&b).filter(|(a, b)| (*a - *b).abs() > 1.5).count();
    assert!(apart * 3 > a.len().min(b.len()), "{apart} of {}", a.len());
}
