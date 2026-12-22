//! What stands where. Metres; y is up.

use godot::builtin::{Color, Vector3};
use std::collections::BTreeSet;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Roof {
    /// Digs or drives.
    Straw,
    /// Fire and metal.
    Slate,
    /// Wood and cloth.
    Green,
    /// Assembles or stores.
    Tile,
}

/// One kind of machine, as far as drawing is concerned.
#[derive(Clone, Debug)]
pub struct Kind {
    pub id: String,
    pub size: Vector3,
    pub roof: Roof,
    /// Of the simple shape; a finished model knows its own.
    pub chimneys: u8,
    /// Turns of the drive shaft per second while running.
    pub turns: f32,
}

#[derive(Clone, Copy, Debug)]
pub struct Machine {
    pub kind: u16,
    /// Middle of the floor.
    pub at: Vector3,
    /// Radians around y.
    pub turn: f32,
}

/// A belt or lift: a line through `points[first..first + count]`.
#[derive(Clone, Copy, Debug)]
pub struct Belt {
    pub first: u32,
    pub count: u16,
    pub speed: f32,
    pub good: u16,
    /// Metres that goods fall onto it from the machine they come from.
    pub drop: f32,
    /// How much its goods still glow when they come from a machine, 0 to 1.
    pub hot: f32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum RodKind {
    Pipe,
    Shaft,
}

#[derive(Clone, Copy, Debug)]
pub struct Rod {
    pub kind: RodKind,
    pub from: Vector3,
    pub to: Vector3,
}

/// A support under a belt.
#[derive(Clone, Copy, Debug)]
pub struct Leg {
    pub foot: Vector3,
    pub height: f32,
    /// Radians around y; 0 for a belt along z.
    pub turn: f32,
}

#[derive(Clone, Copy, Debug)]
pub struct Good {
    /// 0 to `parts::SHAPES - 1`.
    pub shape: u8,
    pub colour: Color,
}

#[derive(Clone, Debug, Default)]
pub struct Layout {
    pub kinds: Vec<Kind>,
    pub goods: Vec<Good>,
    pub machines: Vec<Machine>,
    pub points: Vec<Vector3>,
    pub belts: Vec<Belt>,
    pub rods: Vec<Rod>,
    /// Splitters, mergers and sorters.
    pub joints: Vec<Vector3>,
    pub legs: Vec<Leg>,
    /// Taken away. They keep their numbers, so that nobody else has to count again.
    pub gone_machines: BTreeSet<u32>,
    pub gone_belts: BTreeSet<u32>,
}

impl Layout {
    pub fn path(&self, belt: u32) -> &[Vector3] {
        let b = &self.belts[belt as usize];
        &self.points[b.first as usize..b.first as usize + b.count as usize]
    }

    pub fn add_belt(&mut self, path: &[Vector3], speed: f32, good: u16) -> u32 {
        let first = self.points.len() as u32;
        self.points.extend_from_slice(path);
        self.belts.push(Belt { first, count: path.len() as u16, speed, good, drop: 0.0, hot: 0.0 });
        self.belts.len() as u32 - 1
    }
}

/// The signal arm shows the same four states, so that nobody depends on colour.
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub enum State {
    #[default]
    Running,
    Waiting,
    Blocked,
    NoPower,
}

/// How a belt looks from afar, where its goods are painted on.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct BeltState {
    pub moving: bool,
    pub goods_per_metre: f32,
}
