//! From the microphone to pieces for the network.

use crate::opus::Encoder;
use crate::{PIECE, RATE};

/// How loud speech is made on average (root of the mean square), so that a weak microphone is heard
/// as well as a strong one, and how much louder at most.
const WISHED: f32 = 0.1;
const MOST_LOUDER: f32 = 6.0;
const LEAST_LOUDER: f32 = 0.3;
/// Quieter than this is the room, not speech: it must not turn the microphone up.
const ROOM: f32 = 0.004;
/// Samples from the sound system that are looked at in one call: a second at the fastest rate.
const MOST_AT_ONCE: usize = 192_000 * 2;

pub struct Mouth {
    encoder: Encoder,
    /// At 48,000 a second, not sent yet.
    waiting: Vec<f32>,
    /// Where the next sample lies between two of the microphone, and the last one of it.
    between: f64,
    last: f32,
    louder: f32,
    talking: bool,
    number: u16,
}

impl Mouth {
    pub fn new() -> Option<Self> {
        let encoder = Encoder::new()?;
        Some(Self { encoder, waiting: vec![], between: 0.0, last: 0.0, louder: 1.0, talking: false, number: 0 })
    }

    pub fn talks(&self) -> bool {
        self.talking
    }

    /// What the microphone gave since the last time, all channels of a moment together, `rate` a second.
    /// Hands back pieces with their numbers. When `talking` ends, what is left goes out, then an empty one.
    pub fn speak(&mut self, sound: &[f32], channels: usize, rate: u32, talking: bool) -> Vec<(u16, Vec<u8>)> {
        let mut out = vec![];
        if talking {
            self.talking = true;
            if (1..=8).contains(&channels) && (8_000..=192_000).contains(&rate) {
                self.take(&sound[..sound.len().min(MOST_AT_ONCE)], channels, rate);
            }
        } else if self.talking {
            let whole = self.waiting.len().div_ceil(PIECE) * PIECE;
            self.waiting.resize(whole, 0.0);
        }
        let whole = self.waiting.len() / PIECE;
        for n in 0..whole {
            let mut piece = [0.0; PIECE];
            piece.copy_from_slice(&self.waiting[n * PIECE..][..PIECE]);
            self.level(&mut piece);
            if let Some(bytes) = self.encoder.encode(&piece) {
                out.push((self.next(), bytes));
            }
        }
        self.waiting.drain(..whole * PIECE);
        if !talking && std::mem::take(&mut self.talking) {
            out.push((self.next(), vec![]));
            (self.between, self.last) = (0.0, 0.0);
        }
        out
    }

    fn next(&mut self) -> u16 {
        self.number = self.number.wrapping_add(1);
        self.number
    }

    /// One channel at 48,000 a second. The encoder cuts off what lies above speech, so a straight line
    /// between two samples is enough.
    fn take(&mut self, sound: &[f32], channels: usize, rate: u32) {
        let step = f64::from(rate) / RATE as f64;
        for moment in sound.chunks_exact(channels) {
            let one = moment.iter().sum::<f32>() / channels as f32;
            let one = if one.is_finite() { one.clamp(-1.0, 1.0) } else { 0.0 };
            while self.between < 1.0 {
                self.waiting.push(self.last + (one - self.last) * self.between as f32);
                self.between += step;
            }
            self.between -= 1.0;
            self.last = one;
        }
    }

    fn level(&mut self, piece: &mut [f32; PIECE]) {
        let loud = (piece.iter().map(|x| x * x).sum::<f32>() / PIECE as f32).sqrt();
        let before = self.louder;
        if loud > ROOM {
            let goal = (WISHED / loud).clamp(LEAST_LOUDER, MOST_LOUDER);
            // Down at once, up within seconds, or the pauses would be pumped up.
            let pace = if goal < self.louder { 0.5 } else { 0.06 };
            self.louder += (goal - self.louder) * pace;
        }
        for (n, x) in piece.iter_mut().enumerate() {
            let now = before + (self.louder - before) * (n as f32 / PIECE as f32);
            *x = bent(*x * now);
        }
    }
}

/// Peaks are bent, not cut.
fn bent(x: f32) -> f32 {
    const FROM: f32 = 0.7;
    let over = x.abs() - FROM;
    if over <= 0.0 {
        return x;
    }
    (FROM + (1.0 - FROM) * (over / (1.0 - FROM)).tanh()).copysign(x)
}
