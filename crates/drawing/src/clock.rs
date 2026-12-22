//! Time for everything that is animated on the graphics chip.
//!
//! A material knows only `phase + rate * time`. Time wraps every [`PERIOD`] seconds, so that it stays
//! precise after days of play. Rates are whole cycles per period, so the wrap can't be seen.

pub const PERIOD: f64 = 4096.0;

#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Cycle {
    pub phase: f32,
    /// Cycles per second, a multiple of 1 / PERIOD.
    pub rate: f32,
}

impl Cycle {
    pub fn new(phase: f64, per_second: f64) -> Self {
        Self { phase: phase.rem_euclid(1.0) as f32, rate: ((per_second * PERIOD).round() / PERIOD) as f32 }
    }

    pub fn at(self, now: f64) -> f64 {
        (self.phase as f64 + self.rate as f64 * wrapped(now)).rem_euclid(1.0)
    }

    /// Another speed from now on, without a jump.
    pub fn with_rate(self, now: f64, per_second: f64) -> Self {
        let next = Self::new(0.0, per_second);
        Self { phase: (self.at(now) - next.at(now)).rem_euclid(1.0) as f32, rate: next.rate }
    }
}

pub fn wrapped(now: f64) -> f64 {
    now.rem_euclid(PERIOD)
}

#[cfg(test)]
mod tests {
    use super::*;

    fn apart(a: f64, b: f64) -> f64 {
        let d = (a - b).rem_euclid(1.0);
        d.min(1.0 - d)
    }

    #[test]
    fn a_change_of_speed_does_not_jump() {
        let mut c = Cycle::new(0.3, 1.7);
        for (now, rate) in [(10.0, 0.0), (999.5, 2.31), (4095.9, 0.4), (200_000.25, 3.0)] {
            let before = c.at(now);
            c = c.with_rate(now, rate);
            assert!(apart(before, c.at(now)) < 1e-4, "jump at {now}");
        }
    }

    #[test]
    fn the_wrap_can_not_be_seen() {
        for rate in [0.1, 1.234, 19.99] {
            let c = Cycle::new(0.7, rate);
            let step = c.rate as f64 * 0.002;
            assert!(apart(c.at(PERIOD - 0.001) + step, c.at(PERIOD + 0.001)) < 1e-6);
        }
    }
}
