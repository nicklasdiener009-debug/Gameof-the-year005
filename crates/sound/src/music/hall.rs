//! The echo of a stone hall: eight delays that feed each other.

use super::PART;

const LINES: usize = 8;
const LENGTHS: [usize; LINES] = [1433, 1831, 2243, 2657, 3119, 3557, 4013, 4519];
/// Samples until the walls answer.
const FIRST: usize = 1056;
/// Seconds until the echo is a thousandth.
const LASTS: f32 = 2.6;

pub struct Hall {
    first: Vec<f32>,
    start: usize,
    lines: [Vec<f32>; LINES],
    at: [usize; LINES],
    stays: [f32; LINES],
    dull: [f32; LINES],
}

impl Hall {
    pub fn new() -> Self {
        Self {
            first: vec![0.0; FIRST],
            start: 0,
            lines: LENGTHS.map(|n| vec![0.0; n]),
            at: [0; LINES],
            stays: LENGTHS.map(|n| 0.001f32.powf(n as f32 / crate::RATE as f32 / LASTS)),
            dull: [0.0; LINES],
        }
    }

    pub fn add(&mut self, from: &[f32; PART], out: &mut [[f32; 2]; PART]) {
        for (x, out) in from.iter().zip(out) {
            let x = std::mem::replace(&mut self.first[self.start], *x);
            self.start = (self.start + 1) % FIRST;
            for n in 0..LINES {
                self.dull[n] += (self.lines[n][self.at[n]] - self.dull[n]) * 0.38;
            }
            let shared = self.dull.iter().sum::<f32>() * (2.0 / LINES as f32);
            for n in 0..LINES {
                // The tiny number keeps silence from becoming slow to compute.
                self.lines[n][self.at[n]] = x + (self.dull[n] - shared) * self.stays[n] + 1e-18;
                self.at[n] = (self.at[n] + 1) % LENGTHS[n];
                out[n % 2] += self.dull[n] * if n % 4 < 2 { 0.5 } else { -0.5 };
            }
        }
    }
}
