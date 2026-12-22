//! What a player points at and what the building tool makes of it.
//!
//! Client side, but without any engine: it turns a look into a wish (`PlayerCommand`)
//! and a ghost to draw. It knows no rule. Whether something may be built, and what it
//! costs, only the simulation says.

mod eyes;
mod grip;
mod route;
mod scene;
mod tool;

pub use eyes::{Eyes, Step};
pub use grip::{key, Felt, Fingers, Grip, Shown, Sight};
pub use scene::{Hit, Scene, Socket, Thing, What};
pub use tool::{Choice, Ghost, Look, Proposal, Tool, MANY, REACH, ROW};
