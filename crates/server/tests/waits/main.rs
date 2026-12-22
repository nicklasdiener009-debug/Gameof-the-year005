//! Players on a real server, through real connections. One program, because most of the time these
//! tests wait for a clock, and so they wait side by side.

#[path = "../common/clocked.rs"]
mod clocked;
#[path = "../common/mod.rs"]
mod common;

mod course;
mod doorways;
mod in_order;
mod picture;
mod plans;
mod riding;
mod together;
mod wagons;
