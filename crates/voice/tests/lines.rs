//! Something like speech goes through mouth, line and throat, played by a sound card in real time.

use ff_voice::{Mouth, Throat, MOST_BYTES, PIECE, RATE};

/// Syllables of a deep voice: four a second, with a pause in between.
fn speech(rate: usize, seconds: f32) -> Vec<f32> {
    let hum = |t: f32| (1..12).map(|n| (t * 130.0 * n as f32 * std::f32::consts::TAU).sin() / n as f32).sum::<f32>();
    (0..(rate as f32 * seconds) as usize)
        .map(|n| n as f32 / rate as f32)
        .map(|t| hum(t) * 0.12 * (t * 4.0 * std::f32::consts::PI).sin().max(0.0))
        .collect()
}

fn loud(sound: &[f32]) -> f32 {
    (sound.iter().map(|x| x * x).sum::<f32>() / sound.len().max(1) as f32).sqrt()
}

/// Everything said, in pieces, as 60 pictures a second hand it over.
fn pieces(sound: &[f32], channels: usize, rate: usize) -> Vec<(u16, Vec<u8>)> {
    let mut mouth = Mouth::new().unwrap();
    let mut all: Vec<_> =
        sound.chunks(rate / 60 * channels).flat_map(|c| mouth.speak(c, channels, rate as u32, true)).collect();
    all.extend(mouth.speak(&[], channels, rate as u32, false));
    all
}

struct Heard {
    sound: Vec<f32>,
    /// Times it had begun and then had nothing to play although more came later.
    holes: usize,
    ends: bool,
}

/// `comes` tells for each piece after how many milliseconds it is there, or that it is lost.
fn heard(pieces: &[(u16, Vec<u8>)], comes: impl Fn(usize) -> Option<usize>) -> Heard {
    let mut throat = Throat::new().unwrap();
    let mut line: Vec<(usize, usize)> = (0..pieces.len()).filter_map(|n| Some((n * 40 + comes(n)?, n))).collect();
    line.sort_unstable();
    let last = line.last().unwrap().0;
    let (mut lane, mut at) = (vec![], 0);
    let (mut holes, mut dry) = (0, true);
    for ms in (0..last + 1500).step_by(16) {
        while line.first().is_some_and(|l| l.0 <= ms) {
            let (number, bytes) = pieces[line.remove(0).1].clone();
            throat.came(number, bytes);
        }
        throat.sound(lane.len() - at, &mut lane);
        at += (16 * RATE / 1000).min(lane.len() - at);
        let empty = at == lane.len();
        if empty && !dry && ms < last {
            holes += 1;
        }
        dry = empty;
    }
    Heard { sound: lane, holes, ends: !throat.talks() }
}

#[test]
fn a_voice_comes_out_as_it_went_in() {
    let said = speech(RATE, 3.0);
    let all = pieces(&said, 1, RATE);
    let bytes: usize = all.iter().map(|p| p.1.len()).sum();
    assert!(all.iter().all(|p| p.1.len() <= MOST_BYTES), "a piece is too large");
    assert!(bytes * 8 / 3 < 20_000, "{} bits a second", bytes * 8 / 3);
    assert_eq!(all.last().unwrap().1.len(), 0, "the end is told");
    let h = heard(&all, |_| Some(30));
    assert!(h.ends && h.holes == 0, "{} holes", h.holes);
    // The syllables are where they were: the outline of both runs alike.
    let outline = |s: &[f32]| s.chunks(RATE / 50).map(loud).collect::<Vec<_>>();
    let (a, b) = (outline(&said), outline(&h.sound));
    let alike = |shift: usize| {
        let pairs: Vec<_> = a.iter().zip(b.iter().skip(shift)).collect();
        let over = |f: &dyn Fn(&(&f32, &f32)) -> f32| pairs.iter().map(f).sum::<f32>();
        over(&|(x, y)| *x * *y) / (over(&|(x, _)| *x * *x) * over(&|(_, y)| *y * *y)).sqrt()
    };
    let best = (0..20).map(alike).fold(0.0, f32::max);
    assert!(best > 0.95, "only {best} alike");
}

#[test]
fn any_microphone_will_do() {
    let usual = loud(&heard(&pieces(&speech(RATE, 4.0), 1, RATE), |_| Some(0)).sound[RATE * 2..]);
    for (rate, channels, strength) in [(16_000, 1, 1.0), (44_100, 2, 1.0), (96_000, 2, 1.0), (48_000, 1, 0.25)] {
        let sound: Vec<f32> = speech(rate, 4.0).iter().flat_map(|x| vec![x * strength; channels]).collect();
        let h = heard(&pieces(&sound, channels, rate), |_| Some(0));
        let seconds = h.sound.len() as f32 / RATE as f32;
        assert!((3.9..4.4).contains(&seconds), "{rate}: {seconds} s");
        let share = loud(&h.sound[RATE * 2..]) / usual;
        assert!((0.5..1.8).contains(&share), "{rate} at {strength}: {share} times as loud");
    }
}

#[test]
fn it_holds_together_on_a_bad_line() {
    let said = speech(RATE, 6.0);
    let all = pieces(&said, 1, RATE);
    // One in seven lost, the others up to 70 ms later than the fastest and so out of order.
    let h = heard(&all, |n| (n % 7 != 3).then_some(40 + n * 37 % 71));
    assert_eq!(h.holes, 0, "it stops in between");
    assert!(h.ends);
    let seconds = h.sound.len() as f32 / RATE as f32;
    assert!((5.9..6.5).contains(&seconds), "{seconds} s");
    // Nothing for a whole second in the middle, then all at once: it must not stay a second late.
    let h = heard(&all, |n| Some(if (50..75).contains(&n) { (75 - n) * 40 } else { 20 }));
    let late = h.sound.len() as f32 / RATE as f32 - 6.0;
    assert!(late < 0.8, "{late} s too much");
}

#[test]
fn the_end_may_get_lost_and_numbers_start_again() {
    let mut all = pieces(&speech(RATE, 2.0), 1, RATE);
    let last = all.len() - 1;
    assert!(heard(&all, |n| (n != last).then_some(0)).ends);
    for p in &mut all {
        p.0 = p.0.wrapping_add(u16::MAX - 20);
    }
    let h = heard(&all, |_| Some(0));
    assert!(h.ends && h.holes == 0);
    assert!((1.9..2.4).contains(&(h.sound.len() as f32 / RATE as f32)));
}

/// Pieces that lie so far apart that each seems to come before another.
#[test]
fn it_never_goes_round_in_circles() {
    let mut throat = Throat::new().unwrap();
    let good = pieces(&speech(RATE, 0.5), 1, RATE);
    let mut out = vec![];
    for turn in 0..50 {
        for (n, number) in [0, 1, 20_000, 20_001, 40_000, 40_001, 40_002].into_iter().enumerate() {
            throat.came(number + turn, good[n].1.clone());
        }
        throat.sound(0, &mut out);
    }
    assert!(out.len() < RATE * 60);
}

#[test]
fn nonsense_does_no_harm() {
    let mut throat = Throat::new().unwrap();
    let mut dice = 1u64;
    let mut roll = |most: u64| {
        dice ^= dice << 13;
        dice ^= dice >> 7;
        dice ^= dice << 17;
        dice % most
    };
    let good = pieces(&speech(RATE, 1.0), 1, RATE);
    let mut out = vec![];
    for n in 0..20_000 {
        let bytes = match roll(3) {
            0 => (0..roll(200)).map(|_| roll(256) as u8).collect(),
            // A good one with a few wrong bytes gets further into the decoder.
            _ => {
                let mut b = good[roll(good.len() as u64) as usize].1.clone();
                for _ in 0..roll(4) {
                    if !b.is_empty() {
                        let at = roll(b.len() as u64) as usize;
                        b[at] = roll(256) as u8;
                    }
                }
                b
            }
        };
        let number = if roll(20) == 0 { roll(65_536) as u16 } else { n as u16 };
        throat.came(number, bytes);
        throat.sound(roll(PIECE as u64 * 20) as usize, &mut out);
        assert!(out.len() < RATE * 10 && out.iter().all(|x| x.abs() <= 1.0));
        out.clear();
    }
}
