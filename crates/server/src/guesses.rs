//! Wrong join codes. After each one its address has to wait longer, so that trying them
//! out leads nowhere: about twelve an hour, of 25 thousand million.

use ff_base::STEPS_PER_SECOND;
use std::collections::BTreeMap;
use std::net::IpAddr;

/// After the first wrong one, and at most.
const FIRST_WAIT_STEPS: u64 = STEPS_PER_SECOND;
const LONGEST_WAIT_STEPS: u64 = 600 * STEPS_PER_SECOND;
/// So long after the last wait an address starts anew.
const FORGET_STEPS: u64 = 3600 * STEPS_PER_SECOND;
/// When more addresses guess at the same time, the one that waits the least is forgotten.
const MOST_ADDRESSES: usize = 4096;

#[derive(Default)]
pub struct Guesses(BTreeMap<IpAddr, Wrong>);

struct Wrong {
    times: u32,
    /// The step from which on the address may try again.
    again: u64,
}

impl Guesses {
    /// So many seconds this address still has to wait.
    pub fn wait(&self, from: IpAddr, step: u64) -> Option<u64> {
        let left = self.0.get(&from)?.again.checked_sub(step).filter(|left| *left > 0)?;
        Some(left.div_ceil(STEPS_PER_SECOND))
    }

    pub fn wrong(&mut self, from: IpAddr, step: u64) {
        self.0.retain(|_, w| step < w.again + FORGET_STEPS);
        if self.0.len() >= MOST_ADDRESSES && !self.0.contains_key(&from) {
            let least = self.0.iter().min_by_key(|(_, w)| w.again).map(|(ip, _)| *ip);
            least.and_then(|ip| self.0.remove(&ip));
        }
        let w = self.0.entry(from).or_insert(Wrong { times: 0, again: 0 });
        w.again = step + (FIRST_WAIT_STEPS << w.times.min(20)).min(LONGEST_WAIT_STEPS);
        w.times += 1;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn address(n: u32) -> IpAddr {
        IpAddr::V4(n.into())
    }

    #[test]
    fn guessing_leads_nowhere() {
        let mut g = Guesses::default();
        let (me, day) = (address(1), 24 * 3600 * STEPS_PER_SECOND);
        // Somebody who tries again as soon as it is allowed, for a day.
        let mut tries = 0;
        for step in 0..day {
            if g.wait(me, step).is_none() {
                g.wrong(me, step);
                tries += 1;
            }
        }
        assert!((100..200).contains(&tries), "{tries}");
        assert_eq!(g.wait(address(2), day), None, "others don't wait");
        // An hour without a guess, and the first mistake costs a second again.
        let later = day + LONGEST_WAIT_STEPS + FORGET_STEPS;
        g.wrong(me, later);
        assert_eq!(g.wait(me, later), Some(1));
        assert_eq!(g.wait(me, later + STEPS_PER_SECOND), None);
    }

    #[test]
    fn the_list_has_an_end() {
        let mut g = Guesses::default();
        for _ in 0..10 {
            g.wrong(address(0), 0);
        }
        (1..10_000).for_each(|n| g.wrong(address(n), 0));
        assert_eq!(g.0.len(), MOST_ADDRESSES);
        assert!(g.wait(address(0), 0).is_some_and(|s| s > 60), "whoever guessed most still waits");
    }
}
