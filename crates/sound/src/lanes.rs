//! Voices of other players on their way to the sound card. The game's thread puts sound in, the sound
//! card's takes it out, and neither ever waits for the other. What is said isn't stored anywhere else.

use crate::RATE;
use std::sync::atomic::{AtomicU32, AtomicU64, Ordering};

/// So many can be heard at the same time.
pub const LANES: usize = 5;
/// Room for this many samples of each: more than a second.
const ROOM: usize = 1 << 16;
/// How fast a voice moves from one loudness to another, per sample.
const GLIDE: f32 = 1.0 / (0.02 * RATE as f32);
/// While somebody speaks, everything else is so loud.
const UNDER_VOICES: f32 = 0.55;

pub struct Lane {
    ring: Box<[AtomicU32]>,
    /// Counted from the start, and only ever up.
    put: AtomicU64,
    taken: AtomicU64,
    sides: [AtomicU32; 2],
}

impl Default for Lane {
    fn default() -> Self {
        Self {
            ring: (0..ROOM).map(|_| AtomicU32::new(0)).collect(),
            put: AtomicU64::new(0),
            taken: AtomicU64::new(0),
            sides: Default::default(),
        }
    }
}

impl Lane {
    /// Samples that are not played yet.
    pub fn left(&self) -> usize {
        (self.put.load(Ordering::Relaxed) - self.taken.load(Ordering::Acquire)) as usize
    }

    /// Only for the game's thread. What there is no room for is left out.
    pub fn put(&self, sound: &[f32]) {
        let from = self.put.load(Ordering::Relaxed);
        let fits = sound.len().min(ROOM - self.left());
        for (n, x) in sound[..fits].iter().enumerate() {
            self.ring[(from as usize + n) % ROOM].store(x.to_bits(), Ordering::Relaxed);
        }
        self.put.store(from + fits as u64, Ordering::Release);
    }

    /// How loud it is left and right.
    pub fn sides(&self, sides: [f32; 2]) {
        for (kept, side) in self.sides.iter().zip(sides) {
            kept.store(side.to_bits(), Ordering::Relaxed);
        }
    }
}

/// The sound card's side of them.
#[derive(Default)]
pub struct Playing {
    gains: [[f32; 2]; LANES],
    /// How loud everything else is.
    others: Option<f32>,
}

impl Playing {
    /// Adds the voices to what is in `out`, left and right in turn.
    pub fn add(&mut self, lanes: &[Lane; LANES], out: &mut [f32]) {
        let frames = out.len() / 2;
        let ready =
            lanes.each_ref().map(|l| (l.put.load(Ordering::Acquire) - l.taken.load(Ordering::Relaxed)) as usize);
        let goal = if ready.iter().any(|n| *n > 0) { UNDER_VOICES } else { 1.0 };
        let mut others = self.others.unwrap_or(1.0);
        if others != 1.0 || goal != 1.0 {
            // Down within a syllable, up again after a breath.
            let pace = if goal < others { 0.05 } else { 0.4 };
            for frame in out.chunks_exact_mut(2) {
                others += (goal - others) / (pace * RATE as f32);
                frame.iter_mut().for_each(|x| *x *= others);
            }
            self.others = Some(if goal - others < 1e-3 && goal == 1.0 { 1.0 } else { others });
        }
        for ((lane, gains), ready) in lanes.iter().zip(&mut self.gains).zip(ready) {
            let goal = lane.sides.each_ref().map(|s| f32::from_bits(s.load(Ordering::Relaxed)));
            if ready == 0 {
                *gains = goal;
                continue;
            }
            let from = lane.taken.load(Ordering::Relaxed);
            let count = ready.min(frames);
            for (n, frame) in out.chunks_exact_mut(2).take(count).enumerate() {
                let x = f32::from_bits(lane.ring[(from as usize + n) % ROOM].load(Ordering::Relaxed));
                for ((to, gain), goal) in frame.iter_mut().zip(gains.iter_mut()).zip(goal) {
                    *gain += (goal - *gain).clamp(-GLIDE, GLIDE);
                    *to += x * *gain;
                }
            }
            lane.taken.store(from + count as u64, Ordering::Release);
        }
        if ready.iter().any(|n| *n > 0) {
            // The rest was within bounds by itself.
            out.iter_mut().for_each(|x| *x = x.clamp(-1.0, 1.0));
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn what_goes_in_comes_out_once_and_in_order() {
        let lanes: [Lane; LANES] = Default::default();
        let mut playing = Playing::default();
        lanes[2].sides([0.5, 0.0]);
        let mut said = 0;
        let mut heard = vec![];
        for turn in 0..400 {
            let some: Vec<f32> = (0..turn * 7 % 900).map(|n| (said + n) as f32 / 400_000.0).collect();
            said += some.len();
            lanes[2].put(&some);
            let mut out = vec![0.0; 960];
            let has = lanes[2].left().min(480);
            playing.add(&lanes, &mut out);
            heard.extend(out.chunks(2).take(has).map(|f| f[0]));
            assert!(out.chunks(2).all(|f| f[1] == 0.0));
        }
        assert!(said > ROOM * 2, "the ring went round");
        assert_eq!(heard.len() + lanes[2].left(), said);
        for (n, x) in heard.iter().enumerate() {
            assert!((x - n as f32 / 800_000.0).abs() < 1e-6, "{n}: {x}");
        }
    }

    #[test]
    fn the_rest_steps_back_while_somebody_speaks() {
        let lanes: [Lane; LANES] = Default::default();
        let mut playing = Playing::default();
        let mut second = |sound: &[f32]| {
            lanes[0].put(sound);
            let mut out = vec![0.5; RATE * 2];
            out.chunks_mut(512).for_each(|part| playing.add(&lanes, part));
            out[RATE * 2 - 1]
        };
        assert_eq!(second(&[]), 0.5);
        assert!((second(&vec![0.0; RATE]) - 0.5 * UNDER_VOICES).abs() < 0.01);
        second(&[]);
        second(&[]);
        assert_eq!(second(&[]), 0.5);
        // Nobody can make more room than there is.
        lanes[1].put(&vec![0.0; ROOM * 2]);
        assert_eq!(lanes[1].left(), ROOM);
    }
}
