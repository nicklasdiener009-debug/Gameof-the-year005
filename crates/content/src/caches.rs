//! What the chests at the places of the big map hold, from `content/source/caches.json`.
use crate::{Content, ItemId};
use serde::Deserialize;
use std::collections::BTreeMap;

#[derive(Deserialize)]
struct Table {
    refill_minutes: u32,
    /// Of the kinds that fill again after another time.
    refill_minutes_of: BTreeMap<String, u32>,
    kinds: BTreeMap<String, Vec<(String, u32)>>,
}

fn table() -> Option<Table> {
    serde_json::from_slice(include_bytes!("../../../content/source/caches.json")).ok()
}

impl Content {
    /// How long an emptied chest or find of this kind stays empty, in minutes of play.
    pub fn cache_refill_minutes(&self, kind: &str) -> u32 {
        table().map_or(120, |t| t.refill_minutes_of.get(kind).copied().unwrap_or(t.refill_minutes).max(1))
    }

    /// What a chest at a place of this kind may hold. Items that this content lacks are left out.
    pub fn cache_goods(&self, kind: &str) -> Vec<(ItemId, u32)> {
        let rows = table().and_then(|mut t| t.kinds.remove(kind)).unwrap_or_default();
        rows.into_iter().filter_map(|(item, amount)| Some((self.find_item(&item)?, amount))).collect()
    }
}

#[cfg(test)]
mod tests {
    use crate::{Content, Form};
    use std::path::Path;

    #[test]
    fn every_item_in_the_chests_is_one_of_the_content() {
        let content = Content::load(&Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data")).unwrap();
        let table = super::table().expect("caches.json can be read");
        assert!(table.refill_minutes_of.keys().all(|kind| table.kinds.contains_key(kind)));
        for (kind, rows) in table.kinds {
            let goods = content.cache_goods(&kind);
            assert_eq!(goods.len(), rows.len(), "an item of {kind} is missing");
            for (item, amount) in goods {
                let item = content.item(item).unwrap();
                assert!(item.form == Form::Solid && item.stack > 0 && amount > 0, "{}", item.id);
            }
        }
    }
}
