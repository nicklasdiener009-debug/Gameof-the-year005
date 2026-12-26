//! Save files, action log, upgrades of old saves (docs/plan/INTERFACES.md section 4).
//!
//! * [`encode`] and [`decode`]: one save file as bytes.
//! * [`LogWriter`], [`read_log`], [`replay`]: the action log.
//! * [`Store`] and [`recover`]: the folder of one world, safe against crashes. How it
//!   stays safe is explained at the top of `store.rs`.

mod disk;
mod epoch;
mod error;
mod file;
mod log;
mod replay;
mod store;
mod upgrade;
mod writer;

#[cfg(test)]
extern crate self as ff_save;
#[cfg(test)]
#[path = "../tests/common/mod.rs"]
mod common;
#[cfg(test)]
mod crash_tests;
#[cfg(test)]
mod sim;

pub use disk::read_file;
pub use error::Error;
pub use ff_base::Section;
use ff_base::{hash32, StateHash};
pub use file::{decode, encode, MAX_FILE, MAX_UNPACKED, SAVE_VERSION};
pub use log::{read_log, Ending, Log, LogHead, LogWriter, Record, LOG_VERSION, MAX_COMMAND, MAX_LOG};
pub use replay::{replay, Difference};
pub use store::{
    has_world, hold, moments, recover, Dropped, LogReport, Moment, Recovered, Recovery, Report, Saved, Store,
    KEPT_SAVES,
};
pub use upgrade::section_version;

/// What a save says about itself.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Head {
    pub step: u64,
    pub world: u64,
    pub content: [u8; 32],
    /// `hash_sections` of the sections as they are stored in the file.
    pub hash: StateHash,
}

impl Head {
    pub fn new(step: u64, world: u64, content: [u8; 32], sections: &[Section]) -> Self {
        Self { step, world, content, hash: hash_sections(sections) }
    }
}

/// The hash of a whole state, given its sections in their fixed order.
///
/// It is the hash of a list with one entry per section: id, instance, version, length
/// and the full hash of its bytes.
pub fn hash_sections(sections: &[Section]) -> StateHash {
    let mut list = Vec::with_capacity(sections.len() * 50);
    for s in sections {
        list.extend_from_slice(&s.id.to_le_bytes());
        list.extend_from_slice(&s.instance.to_le_bytes());
        list.extend_from_slice(&s.version.to_le_bytes());
        list.extend_from_slice(&(s.bytes.len() as u64).to_le_bytes());
        list.extend_from_slice(&hash32(&s.bytes));
    }
    StateHash::of(&list)
}

/// Something that can be saved and brought forward by a log: the world, or a small
/// stand-in for tests.
pub trait State: Sized {
    fn step(&self) -> u64;
    fn sections(&self) -> Vec<Section>;
    /// Carries out one logged command, given as bytes, at the current step. The bytes are
    /// those given to `Store::command`; they name the player themselves.
    fn apply(&mut self, command: &[u8]);
    /// Computes one step.
    fn advance(&mut self);
}
