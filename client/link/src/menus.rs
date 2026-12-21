//! The menus read and change the world that is played alone: its bag, machines and chests.
//! `ff-screens` answers; this keeps the bag and what was built the same on both sides.

use ff_building::Shape;
use ff_content::{Content, ItemId};
use ff_screens::{Catalogue, Files, Game, Screens, Stack};
use serde_json::{json, Value};
use std::collections::BTreeMap;

include!(concat!(env!("OUT_DIR"), "/menu_files.rs"));

type Bag = BTreeMap<ItemId, u32>;

pub struct Menus {
    screens: Screens,
}

impl Menus {
    /// A team in its first stage with everything of that stage unlocked.
    pub fn new() -> Result<Self, String> {
        let files: Files = FILES.iter().map(|(name, bytes)| (name.to_string(), bytes.to_vec())).collect();
        let all = Catalogue::from_files(&files, "en")?;
        let first = all.stages.values().min_by_key(|s| s.order).map(|s| s.id.clone()).unwrap_or_default();
        let game = Game { unlocked: all.unlocks_until(&first), stage: first, ..Game::default() };
        Ok(Self { screens: Screens::new(all, game) })
    }

    pub fn built(&mut self, content: &Content, entity: u32, shape: &Shape) {
        match shape {
            Shape::Block { kind: ff_api::BuildKind::Machine { id }, .. } => {
                if let Some(m) = content.machine(*id) {
                    self.screens.built(entity.into(), &m.id);
                }
            }
            Shape::Block { .. } => {}
            Shape::Line { kind, from, to, .. } => {
                let shaft = content.transport(*kind).is_some_and(|t| t.kind == ff_content::TransportKind::Shaft);
                self.screens.joined(entity.into(), from.entity.0.into(), to.entity.0.into(), shaft);
            }
        }
    }

    /// What lay in the thing goes back into the bag.
    pub fn gone(&mut self, content: &Content, entity: u32, bag: &mut Bag) {
        for s in self.screens.gone(entity.into()) {
            if let Some(item) = content.find_item(&s.item) {
                *bag.entry(item).or_default() += s.amount;
            }
        }
    }

    pub fn ask(&mut self, content: &Content, bag: &Bag, question: &str) -> String {
        self.fill(content, bag);
        parsed(question, |q| self.screens.ask(q))
    }

    pub fn send(&mut self, content: &Content, bag: &mut Bag, wish: &str) -> String {
        self.fill(content, bag);
        let answer = parsed(wish, |w| self.screens.send(w));
        bag.clear();
        for s in &self.screens.game.bag {
            if let Some(item) = content.find_item(&s.item) {
                *bag.entry(item).or_default() += s.amount;
            }
        }
        answer
    }

    /// The bag of the test world has no slots, so every item takes one here.
    fn fill(&mut self, content: &Content, bag: &Bag) {
        let stack = |(item, n): (&ItemId, &u32)| {
            (*n > 0).then_some(())?;
            Some(Stack { item: content.item(*item)?.id.clone(), amount: *n })
        };
        self.screens.game.bag = bag.iter().filter_map(stack).collect();
        self.screens.game.bag_slots = self.screens.game.bag.len() + 16;
    }
}

fn parsed(text: &str, then: impl FnOnce(&Value) -> Value) -> String {
    match serde_json::from_str(text) {
        Ok(value) => then(&value),
        Err(e) => json!({ "error": e.to_string() }),
    }
    .to_string()
}
