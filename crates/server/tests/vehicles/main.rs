//! Horses and carts on a real server. One program, because most of the time these tests wait
//! for a clock, and so they wait side by side. The longest ones have the first names.

#[path = "../common/mod.rs"]
mod common;

mod riding;
mod wagons;
