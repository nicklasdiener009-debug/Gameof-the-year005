//! The goods tables for a crate. Other rewards have no representation in a bag yet.
use crate::{Amounts, Content, Form};
use serde::Deserialize;
use std::collections::BTreeMap;

#[derive(Deserialize)]
struct Tables {
    crates: Vec<Crate>,
}

#[derive(Deserialize)]
struct Crate {
    stage: String,
    tier: u8,
    one_of: Vec<Choice>,
}

#[derive(Deserialize)]
struct Choice {
    item: String,
    amount: u32,
}

impl Content {
    /// Resolve the shared table against this world's item numbers once at creation.
    pub fn expedition_loot(&self, stage: &str) -> Option<BTreeMap<u8, Amounts>> {
        let data = include_bytes!("../../../content/extra/loot.json");
        let tables: Tables = serde_json::from_slice(data).ok()?;
        let mut tiers = BTreeMap::new();
        for row in tables.crates.into_iter().filter(|row| row.stage == stage) {
            let mut choices = Vec::new();
            for choice in row.one_of {
                let item = self.find_item(&choice.item)?;
                if self.item(item)?.form != Form::Solid || choice.amount == 0 {
                    return None;
                }
                choices.push((item, choice.amount));
            }
            if choices.is_empty() || tiers.insert(row.tier, choices).is_some() {
                return None;
            }
        }
        Some(tiers)
    }
}
