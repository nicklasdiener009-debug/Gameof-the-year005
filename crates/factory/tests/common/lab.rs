//! A factory small enough to check by hand.

use super::{content, port};
use ff_api::*;
use ff_content::*;
use ff_factory::Factory;

pub struct Lab {
    pub c: Content,
    pub f: Factory,
}

impl Lab {
    pub fn new() -> Self {
        let c = content();
        Self { f: Factory::new(&c, 1), c }
    }
    pub fn item(&self, name: &str) -> ItemId {
        self.c.find_item(name).unwrap()
    }
    pub fn try_change(&mut self, change: SiteChange) -> Result<Vec<Stack>, Refusal> {
        self.f.change(&self.c, SiteId(0), &change)
    }
    pub fn change(&mut self, change: SiteChange) -> Vec<Stack> {
        self.try_change(change.clone()).unwrap_or_else(|e| panic!("{change:?}: {e:?}"))
    }
    pub fn machine(&mut self, e: u32, name: &str) {
        let kind = self.c.find_machine(name).unwrap();
        self.change(SiteChange::AddMachine { entity: EntityId(e), kind, deposit: None, team: TeamId(0) });
    }
    pub fn extractor(&mut self, e: u32, name: &str, item: &str, purity_pct: u16) -> Result<Vec<Stack>, Refusal> {
        let deposit = Some(Deposit { item: self.item(item), purity_pct });
        self.try_change(SiteChange::AddMachine {
            entity: EntityId(e),
            kind: self.c.find_machine(name).unwrap(),
            deposit,
            team: TeamId(0),
        })
    }
    pub fn junction(&mut self, e: u32, name: &str) -> Result<Vec<Stack>, Refusal> {
        self.try_change(SiteChange::AddJunction {
            entity: EntityId(e),
            kind: self.c.find_transport(name).unwrap(),
            team: TeamId(0),
        })
    }
    pub fn recipe(&mut self, e: u32, name: &str) -> Result<Vec<Stack>, Refusal> {
        let recipe = Some(self.c.find_recipe(name).unwrap());
        self.try_change(SiteChange::SetRecipe { entity: EntityId(e), recipe })
    }
    pub fn gap(&self) -> u32 {
        self.c.transport(self.c.find_transport("belt_1").unwrap()).unwrap().gap_ticks
    }
    /// So long that this many items and one more stand on it.
    pub fn belt(&mut self, e: u32, from: (u32, u8), to: (u32, u8), places: u32) -> Result<Vec<Stack>, Refusal> {
        let gap = self.gap();
        self.any_belt(e, from, to, places * gap, gap)
    }
    pub fn any_belt(
        &mut self,
        e: u32,
        from: (u32, u8),
        to: (u32, u8),
        travel: u32,
        gap: u32,
    ) -> Result<Vec<Stack>, Refusal> {
        let kind = self.c.find_transport("belt_1").unwrap();
        let (from, to) = (port(from.0, from.1), port(to.0, to.1));
        self.try_change(SiteChange::AddBelt { entity: EntityId(e), kind, from, to, travel, gap })
    }
    pub fn shaft(&mut self, e: u32, a: (u32, u8), b: (u32, u8)) -> Result<Vec<Stack>, Refusal> {
        let kind = self.c.find_transport("shaft_1").unwrap();
        let (a, b) = (port(a.0, a.1), port(b.0, b.1));
        self.try_change(SiteChange::AddShaft { entity: EntityId(e), kind, a, b })
    }
    /// On flat ground.
    pub fn pipe(&mut self, e: u32, from: (u32, u8), to: (u32, u8)) -> Result<Vec<Stack>, Refusal> {
        self.pipe_at(e, from, to, (0, 0))
    }
    /// With the heights of both ends in metres.
    pub fn pipe_at(
        &mut self,
        e: u32,
        from: (u32, u8),
        to: (u32, u8),
        metres: (i32, i32),
    ) -> Result<Vec<Stack>, Refusal> {
        let kind = self.c.find_transport("pipe_1").unwrap();
        let (from, to) = (port(from.0, from.1), port(to.0, to.1));
        self.try_change(SiteChange::AddPipe {
            entity: EntityId(e),
            kind,
            from,
            to,
            heights: (metres.0 * 1000, metres.1 * 1000),
        })
    }
    pub fn put(&mut self, e: u32, item: &str, amount: u32) -> Result<Vec<Stack>, Refusal> {
        let item = self.item(item);
        self.try_change(SiteChange::Put { entity: EntityId(e), item, amount })
    }
    pub fn take(&mut self, e: u32, item: &str, amount: u32) -> Result<Vec<Stack>, Refusal> {
        let item = self.item(item);
        self.try_change(SiteChange::Take { entity: EntityId(e), item, amount })
    }
    pub fn run(&mut self, ticks: u32) {
        (0..ticks).for_each(|_| self.f.tick(&self.c));
    }
    pub fn count(&self, e: u32, item: &str) -> u32 {
        let item = self.item(item);
        self.f.view(&self.c, EntityId(e)).unwrap().inside.iter().find(|s| s.item == item).map_or(0, |s| s.amount)
    }
    pub fn pct(&self, e: u32) -> u8 {
        self.f.view(&self.c, EntityId(e)).unwrap().power_pct
    }
    pub fn progress(&self, e: u32) -> Option<u16> {
        self.f.view(&self.c, EntityId(e)).unwrap().progress
    }
}
