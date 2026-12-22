//! Fights with steered blades, of two or of many: strikes, guards, stamina, hits.
//!
//! `Fight` decides on the server. `step` is the same fight without the waiting for slow connections; a client uses it
//! to show its own fighter at once.

mod bytes;
mod contact;
mod fight;
mod fighter;
pub mod maths;
mod numbers;
mod place;
mod strike;

pub use contact::{step, Contact, Ghost, Kind, Pairs};
pub use fight::{Event, Fight, What, MOST_FIGHTERS};
pub use fighter::{blend, side_of, Fighter, Input, Pose, BRACE, DODGE, FREE, OPEN, POWER, RECOVER, SWING, WIND};
pub use numbers::{Rules, PARTS_OF_BODY};
pub use place::Field;
pub use strike::{covers, faces, guard_pose};

#[cfg(test)]
mod tests;
