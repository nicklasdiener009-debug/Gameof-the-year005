//! Draws a factory of any size at a steady cost.
//!
//! The caller hands over a [`layout::Layout`] once, then every 50 ms tick what changed and where
//! the goods are, and every frame the time and the camera. See README.md for how it stays cheap.

pub mod clock;
pub mod goods;
pub mod grid;
pub mod inside;
pub mod layout;
pub mod looks;
pub mod mesh;
pub mod model;
pub mod parts;
pub mod view;
