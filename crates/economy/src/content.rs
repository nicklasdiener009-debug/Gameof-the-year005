use super::{prorate, Error, Error::*, Rules};
use ff_base::TICKS_PER_SECOND;
use ff_content::{Amounts, Content, Form, ItemId};
use serde::Deserialize;
use std::collections::{BTreeMap, BTreeSet};

#[derive(Deserialize)]
#[serde(deny_unknown_fields, rename_all = "camelCase")]
struct Data {
    #[serde(default = "default_minutes")]
    bell_minutes: u32,
    low: i128,
    high: i128,
    response: i128,
    step: i128,
    full_coins: i128,
    tail: i128,
    goods: Vec<(String, String, u32)>,
    #[serde(default)]
    weights: Vec<(String, u64)>,
}

fn default_minutes() -> u32 {
    include_str!("../bell_minutes.json").trim().parse().expect("bell minutes")
}

fn id(s: &str) -> bool {
    (1..=63).contains(&s.len())
        && s.as_bytes()[0].is_ascii_lowercase()
        && s.bytes().all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'_')
}

impl Rules {
    /// Load the market subset of the proposal against validated game data.
    /// Weights are [item, hundredths of a coin]. Omitted items use the
    /// maximum bid, or one hundredth for items without a bid.
    pub fn load(content: &Content, json: &str) -> Result<Self, Error> {
        // Derived struct deserialization also accepts positional arrays.
        if !json.trim_start().starts_with('{') {
            return Err(InvalidContent);
        }
        let d: Data = serde_json::from_str(json).map_err(|_| InvalidContent)?;
        let minutes = d.bell_minutes;
        let ticks = u64::from(minutes) * 60 * TICKS_PER_SECOND;
        if !(1..=1_000_000).contains(&minutes)
            || !ticks.is_multiple_of(4)
            || !(1..=100).contains(&d.low)
            || !(100..=200).contains(&d.high)
            || !(1..=100).contains(&d.response)
            || !(1..=100).contains(&d.step)
            || !(1..100).contains(&d.tail)
            || !(1..=1_000_000).contains(&d.full_coins)
            || !(1..=512).contains(&d.goods.len())
        {
            return Err(InvalidContent);
        }
        let mut goods = BTreeMap::new();
        for (name, family, q) in d.goods {
            let item = content.find_item(&name).ok_or(InvalidContent)?;
            if !id(&name)
                || !id(&family)
                || !(1..=1_000_000).contains(&q)
                || prorate(q.into(), minutes, 0) == 0
                || content.item(item).ok_or(InvalidContent)?.value == 0
                || goods.insert(item, q).is_some()
            {
                return Err(InvalidContent);
            }
        }
        let mut weights = BTreeMap::new();
        for (name, w) in d.weights {
            let item = content.find_item(&name).ok_or(InvalidContent)?;
            if w == 0 || weights.insert(item, i128::from(w)).is_some() {
                return Err(InvalidContent);
            }
        }
        let mut values = BTreeMap::new();
        for (i, item) in content.items.iter().enumerate() {
            let key = ItemId(i.try_into().map_err(|_| Overflow)?);
            values.insert(key, item.value);
            let bid = i128::from(item.value) * if goods.contains_key(&key) { d.high } else { 100 };
            if *weights.entry(key).or_insert(bid.max(1)) < bid {
                return Err(UnsafeConversion);
            }
        }
        validate_shop(content, &weights)?;
        let rules = Self {
            minutes,
            ticks,
            goods,
            values,
            low: d.low,
            high: d.high,
            response: d.response,
            step: d.step,
            hourly: d.full_coins * 100,
            tail: d.tail,
            content_hash: content.hash,
            market_hash: ff_base::hash32(json.as_bytes()),
        };
        rules.check_capacity()?;
        Ok(rules)
    }

    // The highest rounded quotas and allowance coincide at the end of
    // a 60-bell cycle. Check that a team can clear a saturated book (2Q
    // of every good at ceiling, including Q fresh units) in one bell.
    // Larger dumps and nonempty wallets are checked at settlement.
    fn check_capacity(&self) -> Result<(), Error> {
        let mut gross = 0i128;
        let mut commands = 0i128;
        for (&item, &hourly) in &self.goods {
            let q = prorate(hourly.into(), self.minutes, 59);
            let units = 2 * q;
            let made = u64::try_from(units).map_err(|_| Overflow)?;
            let flow = super::Flow { made, surrendered: 0 };
            gross = gross.checked_add(flow.gross(self.values[&item], made, self.high, q)).ok_or(Overflow)?;
            // Sell carries one item and a u32 quantity. Even a single
            // command per tick must be enough to reach both clip points.
            commands += (units + i128::from(u32::MAX) - 1) / i128::from(u32::MAX);
        }
        if commands > i128::from(self.ticks) {
            return Err(InvalidContent);
        }
        let paid = self.payable(gross, 59)?;
        u64::try_from((paid + 99) / 100).map_err(|_| Overflow)?;
        Ok(())
    }
}

// Mirror the special shop at every stage, including liquid packaging.
// Only recipes whose inputs can all be acquired from the shop matter.
// Each joint output basket must conserve or decrease accounting value.
fn validate_shop(content: &Content, weights: &BTreeMap<ItemId, i128>) -> Result<(), Error> {
    let mut reachable = BTreeSet::new();
    for r in content.resources.iter().filter(|r| !r.basic) {
        let raw = content.item(r.item).ok_or(InvalidContent)?;
        let item = match raw.form {
            Form::Solid => r.item,
            _ => content.find_item(&format!("barrel_of_{}", raw.id)).ok_or(InvalidContent)?,
        };
        let factor = *content.balance.get("market_special_price_pct").ok_or(InvalidContent)?;
        let value = content.item(item).ok_or(InvalidContent)?.value;
        let product = u64::from(value).checked_mul(factor.try_into().map_err(|_| InvalidContent)?).ok_or(Overflow)?;
        if i128::from(product.div_ceil(100)) * 100 <= weights[&item] {
            return Err(UnsafeConversion);
        }
        reachable.insert(item);
    }
    let total = |rows: &Amounts| {
        rows.iter().try_fold(0i128, |sum, (item, count)| {
            let weight = weights.get(item).ok_or(InvalidContent)?;
            sum.checked_add(weight * i128::from(*count)).ok_or(Overflow)
        })
    };
    loop {
        let before = reachable.len();
        for recipe in &content.recipes {
            // A recipe without inputs is a source of its own, not a conversion of shop goods.
            if !recipe.inputs.is_empty() && recipe.inputs.iter().all(|(item, _)| reachable.contains(item)) {
                if total(&recipe.outputs)? > total(&recipe.inputs)? {
                    return Err(UnsafeConversion);
                }
                reachable.extend(recipe.outputs.iter().map(|(item, _)| *item));
            }
        }
        if before == reachable.len() {
            return Ok(());
        }
    }
}
