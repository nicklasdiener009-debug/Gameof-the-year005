//! Duels with steered blades: strikes, guards, stamina, hits.
//!
//! `Duel` decides on the server. `step` is the same fight without the waiting for slow connections; a client uses it
//! to show its own fighter at once.

mod contact;
mod duel;
mod fighter;
mod maths;
mod numbers;
mod strike;

pub use contact::{step, Contact, Ghost, Kind, Pair};
pub use duel::{Duel, Event, What};
pub use fighter::{blend, side_of, Fighter, Input, Pose, BRACE, DODGE, FREE, OPEN, POWER, RECOVER, SWING, WIND};
pub use maths::{v, V3};
pub use numbers::{Rules, PARTS_OF_BODY};
pub use strike::covers;

#[cfg(test)]
mod tests;
