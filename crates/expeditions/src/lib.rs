//! One round on an extraction map: who comes in with what, what is lost, and what goes home.
//!
//! The rule behind everything here is that each item has exactly one rightful place, see
//! "Trips" in `docs/plan/INTERFACES.md`. The ledger is the judge. This crate says what the
//! world of the round has to tell it, and holds back whatever it has not confirmed yet:
//!
//! - What a player brought belongs to their trip until that is settled. Somebody else gets
//!   it only after the ledger has agreed to the hand-over.
//! - What was found here belongs to nobody, and whoever picks it up has it.
//! - A trip ends once, with one list. [`Round::to_settle`] names it until it is confirmed.
//!
//! The world around it checks reach, holds the bags, and moves the goods in the same step.
//! An operation is done as a whole or refused, and a refused one changes nothing. There is
//! no clock here: `now` is the world's tick.

mod round;
mod rules;
mod state;

pub use round::{Arrival, Bags};
pub use rules::Rules;
pub use state::{Goods, HandOver, Outcome, Pile, PileId, Round, Settle, Size};

#[cfg(test)]
mod tests;
