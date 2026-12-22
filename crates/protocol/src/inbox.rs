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
    /// Steps walked with the last input that no movement has been used up for yet.
    held: u32,
}

impl MoveInbox {
    /// 100 ms: enough for the wobble of a usual connection.
    pub const MOST_WAITING: usize = 6;
    /// Half a second, so that a silent line is not counted for ever.
    pub const MOST_HELD: u32 = 30;

    pub fn receive(&mut self, moves: &[Move]) {
        for m in moves {
            if m.number <= self.done {
                continue;
            }
            // The first one with a number counts; a second version changes nothing.
            self.waiting.entry(m.number).or_insert(*m);
            if self.waiting.len() > Self::MOST_WAITING {
                if let Some((skipped, _)) = self.waiting.pop_first() {
                    self.held = self.held.saturating_sub(skipped - self.done);
                    self.done = skipped;
                }
            }
        }
    }

    /// Call once a step. `None`: nothing new, the last input holds.
    pub fn next_step(&mut self) -> Option<Move> {
        let Some((number, next)) = self.waiting.pop_first() else {
            // Before the first movement nobody is under way.
            if self.done > 0 {
                self.held = (self.held + 1).min(Self::MOST_HELD);
            }
            return None;
        };
        // A step was walked already for each one that never came.
        self.held = self.held.saturating_sub(number - self.done - 1);
        self.done = number;
        // Only movements that are waiting here can be the late ones of held steps. A game
        // that stood still or runs slow never sends any for them.
        self.held = self.held.min(self.waiting.len() as u32);
        Some(next)
    }

    /// The last number used or skipped.
    pub fn done(&self) -> u32 {
        self.done
    }

    /// The number up to which the body has walked, for `Bodies`. The client predicts from
    /// there on. It is ahead of `done` by the steps that the body walked with the held
    /// input: told only `done`, the client would walk them a second time.
    pub fn walked(&self) -> u32 {
        self.done.saturating_add(self.held)
    }
}
