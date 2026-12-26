//! Players on a real server, through real connections. One program, because most of the time these
//! tests wait for a clock, and so they wait side by side.

#[path = "../common/clocked.rs"]
mod clocked;
#[path = "../common/mod.rs"]
mod common;

mod course;
mod crouching;
mod doorways;
mod feels;
mod fencing;
mod honest;
mod hunting;
mod in_order;
mod picture;
mod plans;
/// Also used by `cheats.rs`, which needs more of it.
#[allow(dead_code)]
#[path = "../common/raw.rs"]
mod raw;
mod riding;
mod swords;
mod together;
mod wagons;
mod water;
