//! What step the server is at, guessed from what it sends, and which moment to draw.
//!
//! The moment drawn lies so far in the past that news usually arrive before it, and on a
//! bad line farther than on a good one. It runs on evenly: at most a tenth faster or
//! slower than real time, so nobody sees it being adjusted.

use ff_base::STEPS_PER_SECOND;

/// So many messages show how much a line wobbles: a second.
const WINDOW: u32 = 20;
/// Drawn at least this many steps behind: two messages.
const LEAST_BEHIND: f64 = 6.0;
const SPARE: f64 = 2.0;
const MOST_BEHIND: f64 = 60.0;
/// Without news the world goes on for half a second, then it stands still.
const ALONE: f64 = 30.0;
/// Too far off to catch up unnoticed.
const JUMP: f64 = 90.0;

#[derive(Default)]
pub struct Times {
    /// All in steps. The guess for "now" on the server, less the shortest delay.
    server: f64,
    shown: f64,
    behind: f64,
    last: u64,
    started: bool,
    /// In this window: by how much news came at least later than guessed, and how old the
    /// newest one was at most when the next one came. The second counts lost ones, too.
    seen: u32,
    earliest: f64,
    oldest: f64,
}

impl Times {
    pub fn start(&mut self, step: u64) {
        // After coming back, what is drawn goes on from where it was.
        let shown = if self.shown > step as f64 || self.shown + JUMP < step as f64 { step as f64 } else { self.shown };
        *self = Self { server: step as f64, shown, behind: LEAST_BEHIND, last: step, ..Self::default() };
    }

    /// True once the first bodies of this connection have arrived.
    pub fn started(&self) -> bool {
        self.started
    }

    pub fn last(&self) -> u64 {
        self.last
    }

    pub fn shown_steps(&self) -> f64 {
        self.shown
    }

    pub fn pass(&mut self, microseconds: u64) {
        let steps = microseconds.min(1_000_000) as f64 * STEPS_PER_SECOND as f64 / 1e6;
        self.server = (self.server + steps).min(self.last as f64 + ALONE);
        let goal = (self.server - self.behind).max(0.0);
        let off = goal - (self.shown + steps);
        self.shown = if off.abs() > JUMP { goal } else { self.shown + steps + off.clamp(-steps / 10.0, steps / 10.0) };
        self.shown = self.shown.min(self.last as f64 + ALONE);
    }

    /// News from this step came in. False if newer ones were here before.
    pub fn heard(&mut self, step: u64) -> bool {
        self.started = true;
        // How late it is, compared with the best guess so far.
        let late = self.server - step as f64;
        if late < 0.0 {
            self.server = step as f64;
        }
        let late = late.max(0.0);
        if self.seen == 0 {
            (self.earliest, self.oldest) = (late, 0.0);
        }
        let newer = step > self.last || self.last == 0;
        self.earliest = self.earliest.min(late);
        if newer {
            self.oldest = self.oldest.max(self.server - self.last as f64);
        }
        self.seen += 1;
        if self.seen == WINDOW {
            // If everything came late, the guess was too far ahead.
            self.server -= self.earliest;
            let wanted = (self.oldest - self.earliest + SPARE).clamp(LEAST_BEHIND, MOST_BEHIND);
            // More at once, less only little by little: what got lost once gets lost again.
            self.behind = if wanted > self.behind { wanted } else { self.behind + (wanted - self.behind) / 16.0 };
            self.seen = 0;
        }
        self.last = self.last.max(step);
        newer
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// 20 messages a second, each up to `wobble` steps late: the moment drawn runs evenly
    /// and soon has all news before it.
    #[test]
    fn what_is_drawn_runs_evenly() {
        let mut rng = ff_base::Rng::new(4, "times");
        for wobble in [0, 5, 20] {
            let mut t = Times::default();
            t.start(1000);
            let mut under_way = Vec::new();
            let (mut before, mut missing) = (0.0, 0);
            for now in 1..6000u64 {
                if now % 3 == 0 {
                    under_way.push((now + 5 + rng.below(wobble + 1), 1000 + now));
                }
                t.pass(16_667);
                under_way.retain(|(at, step)| {
                    if *at == now {
                        t.heard(*step);
                    }
                    *at > now
                });
                if now > 600 {
                    let pace = t.shown_steps() - before;
                    assert!((0.89..1.12).contains(&pace), "{pace}");
                    missing += u32::from(t.shown_steps() > t.last() as f64);
                }
                before = t.shown_steps();
            }
            assert!(missing < 60, "wobble {wobble}: {missing}");
            let behind = 6999.0 - t.shown_steps();
            assert!(behind < 5.0 + LEAST_BEHIND + 2.0 * wobble as f64 + 3.0, "wobble {wobble}: {behind}");
        }
    }
}
