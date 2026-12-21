//! One world: all parts together, driven only by commands. See docs/plan/INTERFACES.md.
#![allow(unused_variables)]

use ff_api::{Command, Event, PlayerId, Refusal, SiteChange, SiteId};
use ff_base::{Section};
use ff_content::Content;
use ff_terrain::Map;
use std::sync::Arc;

/// What a loaded world can't be: damaged, or made with something that no longer exists.
pub type LoadError = String;

pub struct World {}

impl World {
    pub fn new(content: Arc<Content>, map: Arc<Map>, seed: u64) -> Self {
        todo!()
    }
    /// Carries out one command at the start of a step, or changes nothing. Gives the new player's number for `Join`.
    pub fn apply(&mut self, command: &Command) -> Result<Option<PlayerId>, Refusal> {
        todo!()
    }
    /// One step of a 60th of a second.
    pub fn advance(&mut self) {
        todo!()
    }
    pub fn step(&self) -> u64 {
        todo!()
    }
    pub fn epoch(&self) -> u32 {
        todo!()
    }
    /// Events since the last call, in order.
    pub fn take_events(&mut self) -> Vec<Event> {
        todo!()
    }
    /// Factory changes since the last call, each with the last tick that ran before it.
    pub fn take_changes(&mut self) -> Vec<(SiteId, u64, SiteChange)> {
        todo!()
    }
    pub fn sections(&self) -> Vec<Section> {
        todo!()
    }
    pub fn from_sections(content: Arc<Content>, map: Arc<Map>, sections: &[Section]) -> Result<Self, LoadError> {
        todo!()
    }
    /// The parts, to look at only.
    pub fn factory(&self) -> &ff_factory::Factory {
        todo!()
    }
    pub fn building(&self) -> &ff_building::Building {
        todo!()
    }
    pub fn players(&self) -> &ff_players::Players {
        todo!()
    }
    pub fn progress(&self) -> &ff_progress::Progress {
        todo!()
    }
    pub fn content(&self) -> &Arc<Content> {
        todo!()
    }
    pub fn map(&self) -> &Arc<Map> {
        todo!()
    }
}
