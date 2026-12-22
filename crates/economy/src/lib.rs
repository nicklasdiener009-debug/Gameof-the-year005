//! Shared spot market. The caller supplies committed machine completions and
//! permanent sales in log order, draining the old tick before advancing time.
//!
//! Hourly Q and full-rate hundredths are prorated separately. For rate r,
//! a bell from minute a to b gets floor(b*r/60) - floor(a*r/60). Thus 200
//! becomes 66, 67, 67 at the default cadence. Only rounding carries over,
//! never unused quota. Price step and response are per bell.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    InvalidContent,
    UnsafeConversion,
    InvalidRoster,
    WrongBell,
    UnknownTeam,
    InvalidSale,
    Overflow,
}

/// Counts stay exact even after the price signal clips.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct Flow {
    pub made: u64,
    pub surrendered: u64,
}

// All single-row products below fit i128 by construction (u64 counts,
// u32 values, index <= 200). Accumulations and narrowing are fallible.
impl Flow {
    fn load(self, q: i128) -> i128 {
        let cap = 2 * q;
        100 * (i128::from(self.made).min(cap) + i128::from(self.surrendered).min(cap)) / cap
    }

    fn gross(self, value: u32, units: u64, index: i128, q: i128) -> i128 {
        let n = i128::from(units);
        let fresh = (q.min(self.made.into()) - i128::from(self.surrendered)).clamp(0, n);
        i128::from(value) * (n * index.min(100) + fresh * (index - 100).max(0))
    }
}

fn prorate(hourly: i128, minutes: u32, bell: u64) -> i128 {
    let start = i128::from(bell) * i128::from(minutes);
    (start + i128::from(minutes)) * hourly / 60 - start * hourly / 60
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn hourly_output_survives_rounding() {
        assert_eq!([0, 1, 2].map(|b| prorate(200, 20, b)), [66, 67, 67]);
        assert_eq!((0..60).map(|b| prorate(101, 7, b)).sum::<i128>(), 707);
    }

    #[test]
    fn stock_release() {
        let a = Flow { made: 200, surrendered: 0 };
        assert_eq!(a.gross(4, 600, 120, 200), 256000);
        assert_eq!(Flow::default().gross(4, 600, 120, 200), 240000);
        assert_eq!(a.gross(4, 600, 60, 200), 144000);
        assert_eq!(a.load(200), 50);
        assert_eq!(Flow { made: u64::MAX, surrendered: u64::MAX }.load(200), 200);
    }
}
