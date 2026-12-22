//! What to do next for the open task of the lesson: one step at a time, worked out from what the
//! player carries and what stands there. The words are in `crates/menus/text/hud.json`.

use crate::{Amount, Condition, Screens, Standing};
use serde_json::{json, Value};

/// A thing made of a thing made of a thing: no chain that is made by hand is longer.
const DEEP: usize = 6;

impl Screens {
    /// The next step towards a condition that isn't met yet.
    pub(crate) fn hint(&self, c: &Condition) -> Value {
        match c {
            Condition::Hold { item, amount } => self.get(item, amount.saturating_sub(self.stock(item)), DEEP),
            Condition::ByHand { item, amount } => {
                self.get_by_hand(item, amount.saturating_sub(self.measure(c).0), DEEP)
            }
            Condition::Make { item, amount } => {
                let makes = |m: &&Standing| self.all.recipes.get(&m.work).is_some_and(|r| r.main() == item);
                match self.game.machines.iter().find(makes) {
                    Some(m) => self.at_work(&m.machine, &m.work),
                    None => self.get(item, amount.saturating_sub(self.measure(c).0), DEEP),
                }
            }
            Condition::Build { machine, .. } => self.build(machine),
            Condition::Join { from, to } => {
                let (Some(first), true) = (to.iter().find(|t| self.stands(t)).or(to.first()), self.stands(from)) else {
                    return self.build(from);
                };
                if !self.stands(first) {
                    return self.build(first);
                }
                let force = self.all.machines.get(from).is_some_and(|m| m.kind == "generator");
                json!({"say": "hint.join", "machine": from, "to": first, "tool": self.tool(if force { "shaft" } else { "belt" })})
            }
            Condition::Run { machine, recipe, .. } if self.stands(machine) => self.at_work(machine, recipe),
            Condition::Run { machine, .. } => self.build(machine),
            Condition::Feed { machine, item } if self.stands(machine) => self.feed(machine, item),
            Condition::Feed { machine, .. } => self.build(machine),
        }
    }

    /// What is still to be brought together for a price. Null when all of it is in the bag.
    pub(crate) fn towards(&self, cost: &[Amount]) -> Value {
        let missing = |a: &&Amount| f64::from(self.game.carries(&a.item)) < a.amount;
        cost.iter()
            .find(missing)
            .map_or(Value::Null, |a| self.get(&a.item, a.amount as u32 - self.game.carries(&a.item), DEEP))
    }

    fn stands(&self, machine: &str) -> bool {
        self.game.machines.iter().any(|m| m.machine == machine)
    }

    /// The first belt or shaft the team may lay.
    fn tool(&self, kind: &str) -> String {
        let open = self.all.open(&self.game.unlocked).transports;
        let mut may = self.all.transports.values().filter(|t| t.kind == kind);
        may.find(|t| open.contains(&t.id)).map(|t| t.id.clone()).unwrap_or_default()
    }

    fn build(&self, machine: &str) -> Value {
        let cost = self.all.machines.get(machine).map_or(&[][..], |m| &m.build_cost);
        match self.towards(cost) {
            Value::Null => json!({"say": "hint.build", "machine": machine}),
            mut first => {
                first["for"] = json!(machine);
                first
            }
        }
    }

    /// `n` more of an item: from a chest, from a machine, by hand or from the land.
    fn get(&self, item: &str, n: u32, deep: usize) -> Value {
        if self.stock(item) - self.game.carries(item) >= n.max(1) {
            return json!({"say": "hint.fetch", "item": item, "n": n});
        }
        self.get_by_hand(item, n, deep)
    }

    fn get_by_hand(&self, item: &str, n: u32, deep: usize) -> Value {
        let raw = self.all.items.get(item).is_some_and(|i| i.raw);
        let open = self.all.open(&self.game.unlocked).recipes;
        let recipe = self.all.recipes.values().find(|r| r.by_hand && r.main() == item && open.contains(&r.id));
        let (Some(recipe), false, true) = (recipe, raw, deep > 0) else {
            return json!({"say": if raw { "hint.gather" } else { "hint.missing" }, "item": item, "n": n});
        };
        let each = recipe.outputs.iter().find(|o| o.item == item).map_or(1.0, |o| o.amount.max(1.0));
        let times = (f64::from(n) / each).ceil();
        for i in &recipe.inputs {
            let (need, have) = ((i.amount * times) as u32, self.game.carries(&i.item));
            if have < need {
                return self.get(&i.item, need - have, deep - 1);
            }
        }
        json!({"say": "hint.by_hand", "item": item, "n": n})
    }

    fn feed(&self, machine: &str, item: &str) -> Value {
        if self.game.carries(item) == 0 {
            return self.get(item, 1, DEEP);
        }
        json!({"say": "hint.feed", "machine": machine, "item": item})
    }

    /// What keeps a machine from a recipe, or that it runs.
    fn at_work(&self, machine: &str, recipe: &str) -> Value {
        let mut set: Vec<_> = self.game.machines.iter().filter(|m| m.machine == machine && m.work == recipe).collect();
        // The one that runs already says most, then the one that needs least.
        let order = ["working", "blocked", "waiting", "off", "no_power"];
        set.sort_by_key(|m| order.iter().position(|o| *o == m.state));
        let Some(m) = set.first() else {
            return json!({"say": "hint.choose", "machine": machine, "recipe": recipe});
        };
        match m.state.as_str() {
            "waiting" if !m.about.is_empty() => self.feed(machine, &m.about),
            "blocked" => json!({"say": "hint.full", "machine": machine, "item": m.about}),
            "no_power" => json!({"say": "hint.no_power", "machine": machine, "tool": self.tool("shaft")}),
            "off" => json!({"say": "hint.off", "machine": machine}),
            _ => json!({"say": "hint.runs", "machine": machine}),
        }
    }
}

#[cfg(test)]
mod tests {
    use crate::{Catalogue, Condition, Game, Screens};
    use serde_json::{json, Value};
    use std::path::Path;

    fn hint(bag: Value, machines: Value, condition: Value) -> Value {
        let content = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content");
        let game: Game = serde_json::from_value(json!({"stage": "settlement", "bag_slots": 32, "bag": bag,
            "unlocked": ["first_camp", "first_tools"], "machines": machines}))
        .unwrap();
        let condition: Condition = serde_json::from_value(condition).unwrap();
        Screens::new(Catalogue::load(&content, "en").unwrap(), game).hint(&condition)
    }

    fn bench(state: &str, about: &str) -> Value {
        json!([{"entity": 1, "machine": "shaping_bench", "work": "plank", "state": state, "about": about}])
    }

    #[test]
    fn it_goes_back_to_what_has_to_be_gathered() {
        let planks = json!({"kind": "by_hand", "item": "plank", "amount": 20});
        let first = hint(json!([]), json!([]), planks.clone());
        assert_eq!((&first["say"], &first["item"]), (&json!("hint.gather"), &json!("oak_log")));
        let then = hint(json!([{"item": "oak_log", "amount": 60}]), json!([]), planks);
        assert_eq!((&then["say"], &then["item"], &then["n"]), (&json!("hint.by_hand"), &json!("plank"), &json!(20)));
    }

    #[test]
    fn a_building_asks_for_its_materials_first() {
        let mill = json!({"kind": "build", "machine": "horse_mill", "amount": 1});
        let poor = hint(json!([]), json!([]), mill.clone());
        assert_eq!(poor["for"], "horse_mill");
        assert_ne!(poor["say"], "hint.build");
        let content = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content");
        let all = Catalogue::load(&content, "en").unwrap();
        let bag: Vec<Value> = all.machines["horse_mill"]
            .build_cost
            .iter()
            .map(|a| json!({"item": a.item, "amount": a.amount as u32}))
            .collect();
        assert_eq!(hint(json!(bag), json!([]), mill), json!({"say": "hint.build", "machine": "horse_mill"}));
    }

    #[test]
    fn it_fetches_from_a_chest_what_lies_there() {
        let chest = json!([{"entity": 1, "machine": "chest", "holds": [{"item": "barley", "amount": 9}]},
            {"entity": 2, "machine": "horse_mill"}]);
        let feed = json!({"kind": "feed", "machine": "horse_mill", "item": "barley"});
        assert_eq!(hint(json!([]), chest.clone(), feed.clone())["say"], "hint.fetch");
        assert_eq!(hint(json!([{"item": "barley", "amount": 1}]), chest, feed)["say"], "hint.feed");
    }

    #[test]
    fn it_says_what_keeps_a_machine_from_working() {
        let logs = json!([{"item": "oak_log", "amount": 5}]);
        let say = |machines: Value| {
            let run = json!({"kind": "run", "machine": "shaping_bench", "recipe": "plank", "runs": 5});
            hint(logs.clone(), machines, run)["say"].as_str().unwrap().to_owned()
        };
        assert_eq!(say(json!([{"entity": 1, "machine": "shaping_bench", "state": "no_recipe"}])), "hint.choose");
        assert_eq!(say(bench("no_power", "")), "hint.no_power");
        assert_eq!(say(bench("waiting", "oak_log")), "hint.feed");
        assert_eq!(say(bench("blocked", "plank")), "hint.full");
        assert_eq!(say(bench("off", "")), "hint.off");
        assert_eq!(say(bench("working", "")), "hint.runs");
    }

    #[test]
    fn a_mill_is_joined_by_a_shaft_once_both_stand() {
        let join = json!({"kind": "join", "from": "horse_mill", "to": ["shaping_bench"]});
        let both = json!([{"entity": 1, "machine": "horse_mill"}, {"entity": 2, "machine": "shaping_bench"}]);
        let line = hint(json!([]), both, join.clone());
        assert_eq!(
            (&line["say"], &line["tool"], &line["to"]),
            (&json!("hint.join"), &json!("shaft_1"), &json!("shaping_bench"))
        );
        assert_eq!(hint(json!([]), json!([{"entity": 1, "machine": "horse_mill"}]), join)["for"], "shaping_bench");
    }

    /// Whatever the lessons ask, there is a step for it from the very beginning.
    #[test]
    fn every_condition_of_every_lesson_has_a_hint() {
        let content = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content");
        let s = Screens::new(Catalogue::load(&content, "en").unwrap(), Game::default());
        let words: Value = serde_json::from_str(include_str!("../../menus/text/hud.json")).unwrap();
        for c in s.all.lessons.iter().flat_map(|l| &l.tasks).flat_map(|t| &t.done_when) {
            let say = s.hint(c)["say"].as_str().unwrap().to_owned();
            assert!(words[&say].is_string(), "{say}");
        }
    }
}
