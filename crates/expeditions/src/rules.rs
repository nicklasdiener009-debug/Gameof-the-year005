use ff_base::TICKS_PER_SECOND;
use ff_content::{Content, ItemId};
use std::collections::BTreeSet;

/// The numbers of a round, from the balance files. Times are in ticks.
#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Rules {
    pub length: u64,
    pub arrive: u64,
    pub most_players: usize,
    pub first_exit: u64,
    pub exit: u64,
    pub pocket_slots: u64,
    pub pocket_after_hit: u64,
    pub body_stays: u64,
    /// Key parts are never safe.
    pub not_in_pocket: BTreeSet<ItemId>,
}

/// Longest time a number may stand for: a day.
const LONGEST: u64 = 86_400;

impl Rules {
    /// `Err` names the number that is missing or makes no sense.
    pub fn read(content: &Content) -> Result<Self, String> {
        let get = |name: &str| {
            let name = format!("expedition_{name}");
            let value = content.balance.get(&name).and_then(|v| u64::try_from(*v).ok());
            value.filter(|v| *v <= LONGEST).ok_or(name)
        };
        let time = |name: &str| get(name).map(|v| v * TICKS_PER_SECOND);
        let rules = Self {
            length: time("length_seconds")?,
            arrive: time("arrive_seconds")?,
            most_players: get("most_players")? as usize,
            first_exit: time("first_exit_seconds")?,
            exit: time("exit_seconds")?,
            pocket_slots: get("pocket_slots")?,
            pocket_after_hit: time("pocket_after_hit_seconds")?,
            body_stays: time("body_stays_seconds")?,
            not_in_pocket: content.machines.iter().flat_map(|m| &m.tiers).filter_map(|t| t.key_part).collect(),
        };
        if rules.arrive.max(rules.first_exit) + rules.exit >= rules.length {
            return Err("expedition_length_seconds".into());
        }
        Ok(rules)
    }
}
