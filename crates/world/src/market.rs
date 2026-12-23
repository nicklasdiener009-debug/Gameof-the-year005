//! The Market Hall's prices (`ff-economy`): what the machines of each team make moves them,
//! and so does what is sold.

use crate::World;
use ff_api::{Refusal, TeamId};
use ff_content::{Amounts, Content, ItemId};
use ff_economy::{Error, Market, Rules, DATA};
use ff_terrain::Map;

/// The seats of the book: one for each team the land has room for, four or five.
pub(crate) fn new(content: &Content, map: &Map) -> Option<Market> {
    let teams: Vec<TeamId> = (0..map.starts().clamp(4, 5)).map(TeamId).collect();
    Market::new(Rules::load(content, DATA).ok()?, &teams).ok()
}

/// A good whose price moves, as one team sees it.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct MarketGood {
    pub item: ItemId,
    /// Percent of the good's value.
    pub percent: u8,
    /// Pieces that still sell above 100 percent: made by this team since the last bell.
    pub fresh: u32,
}

#[derive(Clone, Default, PartialEq, Eq, Debug)]
pub struct MarketView {
    /// The tick of the next bell. Zero without a market.
    pub next_bell: u64,
    /// Coins the team still gets in full until then; after that only a part.
    pub full_left: u64,
    pub goods: Vec<MarketGood>,
}

impl World {
    pub fn market_view(&self, team: TeamId) -> MarketView {
        let Some(m) = &self.market else { return MarketView::default() };
        let Some(full_left) = m.full_left(team) else { return MarketView::default() };
        let good = |item| {
            let percent = m.price(item)?.index.clamp(0, 255) as u8;
            Some(MarketGood { item, percent, fresh: m.fresh(team, item).min(u32::MAX.into()) as u32 })
        };
        MarketView { next_bell: m.next_bell(), full_left, goods: m.goods().filter_map(good).collect() }
    }

    /// After the factories have computed a tick: the bell, and what their machines made.
    pub(crate) fn tick_market(&mut self) {
        let tick = self.tick();
        let Some(market) = &mut self.market else { return };
        // Time never goes back in a world.
        let _ = market.advance_to(tick);
        let bell = market.bell();
        for (site, (team, _)) in &self.sites.held {
            for (_, recipe, runs) in self.factory.finished(*site) {
                let Some(recipe) = self.content.recipe(recipe) else { continue };
                for (item, amount) in &recipe.outputs {
                    // Refused only for a team without a seat, which has no price to move.
                    let _ = market.made(bell, *team, *item, u64::from(*amount) * u64::from(runs));
                }
            }
        }
    }

    /// Pays a team for goods that have left a bag.
    pub(crate) fn sell_at_market(&mut self, team: TeamId, items: &Amounts) -> Result<(), Refusal> {
        let rows: Vec<(ItemId, u64)> = items.iter().map(|(item, n)| (*item, u64::from(*n))).collect();
        let no = |e| match e {
            Error::Overflow => Refusal::NoRoom {},
            _ if items.iter().any(|(_, n)| *n == 0) => Refusal::Invalid {},
            _ => Refusal::NotPossibleHere {},
        };
        let seated = self.market.as_ref().filter(|m| m.full_left(team).is_some());
        let Some(market) = seated else {
            // No market for this content or this team: everything is paid at its value.
            return self.progress.sell(&self.content, team, items).map(|_| ());
        };
        let bell = market.bell();
        let coins = market.quote(bell, team, &rows).map_err(no)?.coins;
        self.progress.earn(team, coins)?;
        let market = self.market.as_mut().expect("seen above");
        market.sell(bell, team, &rows, &mut 0).map_err(no)?;
        Ok(())
    }

    /// The bytes for a save, or `None` while the market is as it would be had nobody ever
    /// made or sold anything.
    pub(crate) fn market_state(&self) -> Option<Vec<u8>> {
        let market = self.market.as_ref()?;
        let mut untouched = new(&self.content, &self.map)?;
        untouched.advance_to(market.tick()).ok()?;
        (untouched != *market).then(|| market.save())
    }

    /// Takes up the market of a save. Without one, or with one from other content or other
    /// tuning, the market starts anew at the world's time.
    pub(crate) fn read_market(&mut self, bytes: Option<&[u8]>) -> Result<(), ff_base::Bad> {
        let tick = if self.expedition.is_some() { 0 } else { self.tick() };
        let Some(market) = &mut self.market else { return Ok(()) };
        let rules = Rules::load(&self.content, DATA).map_err(|_| ff_base::Bad::Value)?;
        match bytes.filter(|b| Market::fits(&rules, b)) {
            Some(bytes) => {
                let loaded = Market::load(rules, bytes)?;
                if loaded.tick() > tick {
                    return Err(ff_base::Bad::Value);
                }
                *market = loaded;
            }
            None => market.advance_to(tick).map_err(|_| ff_base::Bad::Value)?,
        }
        Ok(())
    }
}
