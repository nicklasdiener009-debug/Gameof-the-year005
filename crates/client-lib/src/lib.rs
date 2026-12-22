//! The one library that an engine loads: the client core (`ff_`, include/ff_client.h) and the menus
//! (`ffm_`, include/ff_menus.h) in one file, so that both work on the same running game.
//!
//! Naming the crates is enough: their C functions are then visible from outside, and nothing else.

pub use ff_client_core as client_core;
pub use ff_menus as menus;
