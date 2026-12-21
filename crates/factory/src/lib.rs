//! Machines, belts, pipes, power, carts and routes.
//!
//! A `Factory` holds all sites. It changes only in two ways: `change` between two ticks
//! and `tick`. The same content, changes and ticks always give the same state and hash,
//! also after saving and loading in between.

use ff_api::{EntityId, PortRef, Refusal, SiteChange, SiteId, Stack};
use ff_base::{Bad, Reader};
use ff_content::{Content, ItemId, RecipeId};
use std::collections::BTreeMap;

/// What goes in and out of the world through factories, for the proof that nothing
/// appears or vanishes: extracted + made + put = used + burnt + taken + inside.
#[derive(Clone, Default, PartialEq, Eq, Debug)]
pub struct Flows {
    pub extracted: u64,
    pub made: u64,
    pub used: u64,
    pub burnt: u64,
    pub put: u64,
    /// By `Take`, and everything handed back by `Remove` and `SetRecipe`.
    pub taken: u64,
}

/// What a player sees when looking at a machine.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct View {
    pub recipe: Option<RecipeId>,
    pub on: bool,
    /// Everything inside, without what is being worked on.
    pub inside: Vec<Stack>,
    /// 0 to 1000; `None` when it isn't working.
    pub progress: Option<u16>,
    /// 0 to 100; 100 for things that need no power.
    pub power_pct: u8,
}

#[derive(Clone)]
pub struct Factory {}

impl Factory {
    pub fn new(_content: &Content, _sites: u16) -> Self {
        todo!()
    }

    /// Would `change` succeed right now? Changes nothing.
    pub fn check(&self, _content: &Content, _site: SiteId, _change: &SiteChange) -> Result<(), Refusal> {
        todo!()
    }

    /// Carries out a change, or refuses and leaves everything as it was. Gives back the
    /// items that come out: taken ones, and everything that was inside something removed.
    pub fn change(&mut self, _content: &Content, _site: SiteId, _change: &SiteChange) -> Result<Vec<Stack>, Refusal> {
        todo!()
    }

    /// Computes one tick (50 ms) of every site.
    pub fn tick(&mut self, _content: &Content) {
        todo!()
    }

    /// The same for one site alone, for clients that mirror it.
    pub fn tick_site(&mut self, _content: &Content, _site: SiteId) {
        todo!()
    }

    pub fn view(&self, _content: &Content, _entity: EntityId) -> Option<View> {
        todo!()
    }

    /// Items on a belt from its end to its start: item, and ticks travelled so far.
    pub fn belt_items(&self, _entity: EntityId) -> Vec<(ItemId, u32)> {
        todo!()
    }

    /// Is something connected to this port?
    pub fn port_used(&self, _port: PortRef) -> bool {
        todo!()
    }

    /// All items inside machines, stores and on belts, also those being worked on.
    pub fn inside(&self) -> BTreeMap<ItemId, u64> {
        todo!()
    }

    pub fn flows(&self) -> &BTreeMap<ItemId, Flows> {
        todo!()
    }

    /// The complete state of one site: for its hash, for saves and for mirrors.
    pub fn write_site(&self, _site: SiteId, _out: &mut Vec<u8>) {
        todo!()
    }

    /// Replaces a site by what `write_site` wrote. Bytes may come from a damaged file:
    /// they are checked, and never cause a panic now or in a later tick.
    pub fn read_site(&mut self, _content: &Content, _site: SiteId, _r: &mut Reader) -> Result<(), Bad> {
        todo!()
    }
}
