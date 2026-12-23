use crate::team::{Counts, TeamProgress};
use ff_api::Refusal;
use ff_base::TICKS_PER_SECOND;
use ff_content::{Amounts, Content, Form, ItemId};

/// The market counts its limits per day of world time. `now` is always in ticks.
pub const TICKS_PER_DAY: u64 = 24 * 60 * 60 * TICKS_PER_SECOND;

/// Something the market sells.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Offer {
    pub item: ItemId,
    /// Coins for one piece.
    pub price: u64,
    /// Pieces left for this team today.
    pub left: u32,
}

impl TeamProgress {
    pub(crate) fn sell(&mut self, content: &Content, items: &Amounts) -> Result<u64, Refusal> {
        let mut sum = 0u64;
        for (item, amount) in items {
            let value = content.item(*item).ok_or(Refusal::NoSuchThing {})?.value;
            if value == 0 {
                return Err(Refusal::NotPossibleHere {});
            }
            let part = u64::from(value) * u64::from(*amount);
            sum = sum.checked_add(part).ok_or(Refusal::Invalid {})?;
        }
        if sum == 0 {
            return Err(Refusal::Invalid {});
        }
        self.coins = self.coins.checked_add(sum).ok_or(Refusal::NoRoom {})?;
        Ok(sum)
    }

    pub(crate) fn earn(&mut self, coins: u64) -> Result<(), Refusal> {
        self.coins = self.coins.checked_add(coins).ok_or(Refusal::NoRoom {})?;
        Ok(())
    }

    pub(crate) fn offers(&self, content: &Content, now: u64) -> Vec<Offer> {
        let balance = |key: &str| content.balance.get(key).and_then(|v| u64::try_from(*v).ok()).unwrap_or(0);
        let Some(order) = content.stage(self.stage).map(|s| s.order) else { return vec![] };
        let limit = balance(&format!("market_special_per_day_stage_{order}")).min(u32::MAX.into()) as u32;
        let factor = balance("market_special_price_pct");
        let bought = |item| if now / TICKS_PER_DAY <= self.day { self.bought.get(&item).copied() } else { None };
        let mut offers = Vec::new();
        for r in content.resources.iter().filter(|r| !r.basic) {
            let Some(raw) = content.item(r.item) else { continue };
            let known = content.stage(raw.stage).is_some_and(|s| s.order <= order);
            // Liquids are sold in barrels.
            let sold = match raw.form {
                Form::Solid => Some(r.item),
                _ => content.find_item(&format!("barrel_of_{}", raw.id)),
            };
            let Some(item) = sold.filter(|_| known && limit > 0) else { continue };
            let value = u64::from(content.item(item).map_or(0, |i| i.value));
            let price = value.saturating_mul(factor).div_ceil(100);
            if price > 0 {
                offers.push(Offer { item, price, left: limit.saturating_sub(bought(item).unwrap_or(0)) });
            }
        }
        offers.sort_by_key(|o| o.item);
        offers.dedup_by_key(|o| o.item);
        offers
    }

    pub(crate) fn buy(&mut self, content: &Content, now: u64, item: ItemId, amount: u32) -> Result<u64, Refusal> {
        if amount == 0 {
            return Err(Refusal::Invalid {});
        }
        let offers = self.offers(content, now);
        let offer = offers.iter().find(|o| o.item == item).ok_or(Refusal::NotPossibleHere {})?;
        if amount > offer.left {
            return Err(Refusal::Busy {}); // sold out for today
        }
        let price = offer.price.checked_mul(amount.into()).ok_or(Refusal::Invalid {})?;
        self.coins = self.coins.checked_sub(price).ok_or(Refusal::NotEnoughItems {})?;
        let day = now / TICKS_PER_DAY;
        if day > self.day {
            self.day = day;
            self.bought = Counts::new();
        }
        *self.bought.entry(item).or_default() += amount;
        Ok(price)
    }
}
