//! Ids, whole-number maths, random numbers, byte encoding, hashing.
//! Everything here gives the same result on every computer.

mod maths;
mod rng;
mod wire;

pub use maths::{cos, isqrt, sin, Pos, TURN, UNIT};
pub use rng::Rng;
pub use wire::{Bad, Reader, Renumber, Wire};

/// Steps in a second: movement, duels, animals.
pub const STEPS_PER_SECOND: u64 = 60;
/// Steps in one tick. Factories and everything slow run once a tick.
pub const STEPS_PER_TICK: u64 = 3;
/// Milliseconds in one tick. Every time in the content is a multiple of it.
pub const TICK_MS: u64 = 50;
pub const TICKS_PER_SECOND: u64 = 20;

/// A 16 byte hash of some state.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default)]
pub struct StateHash(pub [u8; 16]);

impl StateHash {
    pub fn of(bytes: &[u8]) -> Self {
        let mut short = [0; 16];
        short.copy_from_slice(&blake3::hash(bytes).as_bytes()[..16]);
        Self(short)
    }
}

impl std::fmt::Debug for StateHash {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        self.0.iter().try_for_each(|b| write!(f, "{b:02x}"))
    }
}

impl std::fmt::Display for StateHash {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(f, "{self:?}")
    }
}

impl Wire for StateHash {
    fn put(&self, out: &mut Vec<u8>) {
        out.extend_from_slice(&self.0);
    }
    fn get(r: &mut Reader) -> Result<Self, Bad> {
        Ok(Self(r.array()?))
    }
}

/// One part of a world's state, for example one site.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Section {
    pub id: u32,
    /// Tells apart several sections with the same id.
    pub instance: u32,
    /// Version of this section's layout.
    pub version: u16,
    pub bytes: Vec<u8>,
}

/// The full 32 byte hash, for content and anything a stranger may try to forge.
pub fn hash32(bytes: &[u8]) -> [u8; 32] {
    *blake3::hash(bytes).as_bytes()
}

/// Defines a number type that can't be mixed up with another one.
#[macro_export]
macro_rules! id {
    ($($(#[$m:meta])* $name:ident($inner:ty);)*) => {$(
        $(#[$m])*
        #[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Debug, Default)]
        pub struct $name(pub $inner);
        impl $crate::Wire for $name {
            fn put(&self, out: &mut Vec<u8>) { self.0.put(out) }
            fn get(r: &mut $crate::Reader) -> Result<Self, $crate::Bad> { Ok(Self($crate::Wire::get(r)?)) }
        }
    )*};
}
