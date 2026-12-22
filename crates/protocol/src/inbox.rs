use crate::{Move, Swing};
use ff_api::PlayerCommand;
use std::collections::BTreeMap;

/// What a player wants in one step, on foot or with a sword in the hand.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Stride {
    Walk(Move),
    Fight(Swing),
}

impl Stride {
    pub fn number(&self) -> u32 {
        match self {
            Self::Walk(m) => m.number,
            Self::Fight(s) => s.number,
        }
    }

    /// What the simulation gets. `armed`: this player has a sword in the hand now.
    pub fn command(&self, armed: bool) -> PlayerCommand {
        match self {
            Self::Walk(m) => m.command(),
            Self::Fight(s) => s.command(armed),
        }
    }
}

impl From<Move> for Stride {
    fn from(m: Move) -> Self {
        Self::Walk(m)
    }
}

impl From<Swing> for Stride {
    fn from(s: Swing) -> Self {
        Self::Fight(s)
    }
}

/// Turns the lossy, repeated, reordered `Moves` and `Swings` of one connection into at most one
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
    waiting: BTreeMap<u32, Stride>,
}

impl MoveInbox {
    /// 100 ms: enough for the wobble of a usual connection.
    pub const MOST_WAITING: usize = 6;

    pub fn receive<T: Into<Stride> + Copy>(&mut self, list: &[T]) {
        for stride in list {
            let stride: Stride = (*stride).into();
            if stride.number() <= self.done {
                continue;
            }
            // The first one with a number counts; a second version changes nothing.
            self.waiting.entry(stride.number()).or_insert(stride);
            if self.waiting.len() > Self::MOST_WAITING {
                if let Some((skipped, _)) = self.waiting.pop_first() {
                    self.done = skipped;
                }
            }
        }
    }

    /// Call once a step. `None`: nothing new, the last input holds.
    pub fn next_step(&mut self) -> Option<Stride> {
        let (number, next) = self.waiting.pop_first()?;
        self.done = number;
        Some(next)
    }

    /// The last number used or skipped, for `Bodies` and `Fighters`. The client predicts from there on.
    pub fn done(&self) -> u32 {
        self.done
    }
}
