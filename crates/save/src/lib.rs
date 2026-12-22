//! Save files, action log, upgrades of old saves (docs/plan/INTERFACES.md section 4).

use ff_base::StateHash;

/// One part of the state, for example one site.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Section {
    pub id: u32,
    /// Tells apart several sections with the same id.
    pub instance: u32,
    /// Version of this section's layout.
    pub version: u16,
    pub bytes: Vec<u8>,
}

/// What a save says about itself.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Head {
    pub step: u64,
    pub world: u64,
    pub content: [u8; 32],
    pub hash: StateHash,
}

/// The hash of a whole state, given its sections in their fixed order.
pub fn hash_sections(_sections: &[Section]) -> StateHash {
    todo!()
}

/// Something that can be saved and brought forward by a log: the world, or a small
/// stand-in for tests.
pub trait State: Sized {
    fn step(&self) -> u64;
    fn sections(&self) -> Vec<Section>;
    /// Carries out one logged command, given as bytes, at the current step.
    fn apply(&mut self, command: &[u8]);
    /// Computes one step.
    fn advance(&mut self);
}
