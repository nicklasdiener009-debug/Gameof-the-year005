use crate::Move;
use std::collections::BTreeMap;

/// Turns the lossy, repeated, reordered `Moves` of one connection into at most one
/// movement input a step. The server keeps one per connection and starts a new one when
/// a player comes back, because the numbers then start again.
///
/// Three rules, and nothing else is needed:
/// - every number is used at most once, and only in rising order;
/// - a missing number is not waited for: the last input holds, as `PlayerCommand::Move`
///   says, and the missing one is too old when it still comes;
/// - at most `MOST_WAITING` inputs wait. After a hiccup the oldest are skipped, so
///   nobody plays seconds behind, and nobody can save up steps and run faster.
#[derive(Clone, Default, Debug)]
pub struct MoveInbox {
    /// The last number taken out or skipped.
    done: u32,
    waiting: BTreeMap<u32, Move>,
}

impl MoveInbox {
    /// 100 ms: enough for the wobble of a usual connection.
    pub const MOST_WAITING: usize = 6;

    pub fn receive(&mut self, moves: &[Move]) {
        for m in moves {
            if m.number <= self.done {
                continue;
            }
            // The first one with a number counts; a second version changes nothing.
            self.waiting.entry(m.number).or_insert(*m);
            if self.waiting.len() > Self::MOST_WAITING {
                if let Some((skipped, _)) = self.waiting.pop_first() {
                    self.done = skipped;
                }
            }
        }
    }

    /// Call once a step. `None`: nothing new, the last input holds.
    pub fn next_step(&mut self) -> Option<Move> {
        let (number, next) = self.waiting.pop_first()?;
        self.done = number;
        Some(next)
    }

    /// The last number used or skipped, for `Bodies`. The client predicts from there on.
    pub fn done(&self) -> u32 {
        self.done
    }
}
