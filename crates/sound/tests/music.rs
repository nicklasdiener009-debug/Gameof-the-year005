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

fn peak(x: &[f32]) -> f32 {
    x.iter().fold(0.0f32, |p, x| p.max(x.abs()))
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

/// Both pieces of every region, whole: how long, how loud, room for footsteps, never too many
/// notes at once, and the clock. They take turns.
#[test]
fn only_the_last_stage_hears_the_twelfth_stroke() {
    std::thread::scope(|s| {
        for region in 0..=5 {
            s.spawn(move || {
                for stage in [1, 5] {
                    let mut room = Room::new();
                    let mood = Mood { stage, region, ..Mood::default() };
                    let mut names = vec![];
                    for _ in 0..3 {
                        room.all.clear();
                        room.stroke = 0;
                        room.band.hurry();
                        room.tenth(mood);
                        names.push(room.band.heard().piece.unwrap());
                        let lasts = room.piece(mood);
                        let heard = room.band.heard();
                        let what = format!("region {region}, stage {stage}: {lasts} s, {heard:?}, most {}", room.most);
                        assert_eq!(room.stroke, if stage == 5 { 12 } else { 11 }, "{what}");
                        assert!((85.0..=200.0).contains(&lasts), "{what}");
                        assert!(room.most <= VOICES && heard.missed * 50 <= heard.notes, "{what}");
                        let (level, peak) = (loud(&room.all), peak(&room.all));
                        assert!((-37.0..=-22.0).contains(&level) && peak < 0.6, "{what}: {level} dB, peak {peak}");
                        assert!(steps(&room.all) < level - 12.0, "{what}: {level} dB, steps {}", steps(&room.all));
                        // The echo dies away.
                        room.seconds(8, mood);
                    }
                    assert!(names[0] != names[1] && names[0] == names[2], "region {region}: {names:?}");
                }
            });
        }
    });
}

/// The night has two pieces of its own: they never follow each other.
#[test]
fn at_night_no_piece_comes_twice_in_a_row() {
    let mut room = Room::new();
    let mood = Mood { night: 1.0, region: 3, ..Mood::default() };
    let mut names: Vec<String> = vec![];
    for _ in 0..10 {
        room.band.hurry();
        room.tenth(mood);
        names.push(room.band.name(room.band.heard().piece.unwrap()).to_owned());
        room.piece(mood);
        room.all.clear();
    }
    assert!(names.windows(2).all(|w| w[0] != w[1]), "{names:?}");
    let own = |n: &String| n == "No hour strikes" || n == "Embers";
    assert!(names.contains(&"No hour strikes".into()) && names.contains(&"Embers".into()), "{names:?}");
    assert!(!names.windows(2).any(|w| own(&w[0]) && own(&w[1])), "{names:?}");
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
    // The other piece of the region comes between.
    room.band.hurry();
    room.piece(mood);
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

/// The new pieces put no more into the band of footsteps than those of the regions: 12 dB down.
/// The menu and each extraction map have their own pieces, with the clock at their end.
#[test]
fn menu_and_expedition_have_their_own_pieces() {
    let abroad = [(2, 0, "The drowned nave"), (2, 1, "The hollow deep"), (2, 2, "The toll road at dusk")];
    for (scene, region, name) in [(1, 4, "Before the twelfth")].into_iter().chain(abroad) {
        for stage in [1, 5] {
            let mut room = Room::new();
            let mood = Mood { scene, region, stage, ..Mood::default() };
            room.band.mood(mood);
            room.band.hurry();
            room.tenth(mood);
            let piece = room.band.heard().piece.unwrap();
            assert_eq!(room.band.name(piece), name);
            let lasts = room.piece(mood);
            let heard = room.band.heard();
            assert_eq!(room.stroke, if stage == 5 { 12 } else { 11 }, "{name}");
            assert!((85.0..=200.0).contains(&lasts), "{name}: {lasts}");
            assert!(heard.missed * 50 <= heard.notes, "{name}: {heard:?}");
            let (level, peak) = (loud(&room.all), peak(&room.all));
            assert!((-37.0..=-22.0).contains(&level) && peak < 0.6, "{name}: {level} dB, peak {peak}");
            assert!(steps(&room.all) < level - 12.0, "{name}: {level} dB, steps {}", steps(&room.all));
        }
    }
}

/// Whoever stays in the menu hears more than one piece.
#[test]
fn the_menu_has_two_pieces() {
    let mut room = Room::new();
    let menu = Mood { scene: 1, stage: 3, ..Mood::default() };
    let mut names = vec![];
    room.band.mood(menu);
    for _ in 0..3 {
        room.band.hurry();
        room.tenth(menu);
        names.push(room.band.name(room.band.heard().piece.unwrap()).to_owned());
        let lasts = room.piece(menu);
        assert!((85.0..=200.0).contains(&lasts), "{lasts}");
        let level = loud(&room.all);
        assert!((-37.0..=-22.0).contains(&level) && steps(&room.all) < level - 12.0, "{names:?}: {level} dB");
        room.seconds(8, menu);
        room.all.clear();
    }
    assert_eq!(names, ["Before the twelfth", "The map on the table", "Before the twelfth"]);
}

#[test]
fn a_change_of_scene_changes_the_piece() {
    let mut room = Room::new();
    let world = Mood { region: 1, ..Mood::default() };
    room.seconds(5, world);
    let menu = Mood { scene: 1, ..world };
    room.seconds(6, menu);
    assert_eq!(room.band.name(room.band.heard().piece.unwrap()), "Before the twelfth");
    room.seconds(15, Mood { scene: 2, region: 0, ..world });
    assert_eq!(room.band.name(room.band.heard().piece.unwrap()), "The drowned nave");
}

/// Short, once, after a fight has ended, and alone.
#[test]
fn cues_play_once() {
    for cue in 1..=7 {
        let mut room = Room::new();
        let mood = Mood { region: 1, ..Mood::default() };
        room.seconds(10, mood);
        let asked = Mood { cue, ..mood };
        // It waits for the end of the fight.
        room.seconds(5, Mood { silent: true, ..asked });
        room.all.clear();
        let mut tenths = 0;
        while tenths == 0 || room.band.heard().cue != 0 {
            room.tenth(asked);
            tenths += 1;
            assert!(tenths < 700, "cue {cue} goes on");
        }
        // The great clock runs only once in a world: that one may take its time.
        let long = if cue == 6 { 400..=600 } else { 50..=150 };
        assert!(long.contains(&tenths), "cue {cue}: {tenths}");
        let (level, peak) = (loud(&room.all), peak(&room.all));
        assert!((-37.0..=-22.0).contains(&level) && peak < 0.6, "cue {cue}: {level} dB, peak {peak}");
        assert!(steps(&room.all) < level - 12.0, "cue {cue}: {level} dB, steps {}", steps(&room.all));
        assert!(room.stroke == 0 && room.band.heard().piece.is_none());
        room.seconds(8, asked);
        assert!(room.seconds(20, asked) < -80.0, "cue {cue} came again");
    }
}
