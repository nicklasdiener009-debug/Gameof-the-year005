//! What the screens show: the factory planner, build menu, machine window, bag and chests,
//! stage, and body. No engine code and no drawing.
//!
//! A screen asks a [`Screens`] a question in JSON and gets JSON back, which is what `ff_query`
//! carries. The questions are listed in `README.md`. The answers come from two things:
//! [`Catalogue`], the content folder, and [`Game`], what the player's side knows of the world.
//! The client core fills `Game` from its mirror; until then `standin` plays one from a file.
//!
//! Decimals are fine here, because nothing flows back into the simulation.

mod answers;
mod catalogue;
mod game;
mod lesson;
mod line;
mod live;
mod plan;
mod simplex;
pub mod standin;

pub use answers::Screens;
pub use catalogue::*;
pub use game::*;
pub use line::{line, LineAnswer};
pub use live::Paths;
pub use plan::*;
