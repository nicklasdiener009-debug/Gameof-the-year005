//! The lesson of now: which tasks are done, and what comes after it.

use crate::{Condition, Lesson, Screens};
use serde_json::{json, Value};
use std::collections::BTreeSet;

impl Screens {
    /// The newest unlock that comes with tasks. None once the last lesson is over.
    pub(crate) fn lesson_now(&self) -> Option<(usize, &Lesson)> {
        let (n, lesson) =
            self.all.lessons.iter().enumerate().rev().find(|(_, l)| self.game.unlocked.contains(&l.unlock))?;
        let stage = |id: &str| self.all.stage_order(id);
        let past = self.all.unlocks.get(&lesson.unlock).is_some_and(|u| stage(&self.game.stage) > stage(&u.stage));
        let over = past || n + 1 == self.all.lessons.len() && (0..lesson.tasks.len()).all(|t| self.is_done(lesson, t));
        (!over).then_some((n, lesson))
    }

    /// How much of a condition there is and how much it takes, and what to draw for it.
    pub(crate) fn measure(&self, c: &Condition) -> (u32, u32, String) {
        let deeds = &self.game.deeds;
        let pair = |a: &String, b: &String| (a.clone(), b.clone());
        match c {
            Condition::Hold { item, amount } => {
                // The server knows what the others of the team carry.
                let have = if deeds.held.contains(item) { *amount } else { self.stock(item) };
                (have, *amount, format!("item.{item}"))
            }
            Condition::Make { item, amount } => {
                (deeds.made.get(item).copied().unwrap_or(0), *amount, format!("item.{item}"))
            }
            Condition::ByHand { item, amount } => {
                (deeds.by_hand.get(item).copied().unwrap_or(0), *amount, format!("item.{item}"))
            }
            Condition::Build { machine, amount } => {
                let stand = self.game.machines.iter().filter(|m| m.machine == *machine).count();
                (stand as u32, *amount, format!("machine.{machine}"))
            }
            Condition::Join { from, to } => {
                let joined = to.iter().any(|t| deeds.joined.contains(&pair(from, t)));
                (u32::from(joined), 1, "ui.belt".to_owned())
            }
            Condition::Run { machine, recipe, runs } => {
                let done = deeds.runs.get(machine).and_then(|r| r.get(recipe)).copied().unwrap_or(0);
                let main = self.all.recipes.get(recipe).and_then(|r| r.outputs.first()).map_or(recipe, |o| &o.item);
                (done, *runs, format!("item.{main}"))
            }
            Condition::Feed { machine, item } => {
                (u32::from(deeds.fed.contains(&pair(machine, item))), 1, format!("item.{item}"))
            }
        }
    }

    fn is_done(&self, lesson: &Lesson, task: usize) -> bool {
        self.game.deeds.ticked.contains(&format!("{}.{}", lesson.unlock, task + 1))
            || lesson.tasks[task].done_when.iter().all(|c| {
                let (have, need, _) = self.measure(c);
                have >= need
            })
    }

    /// Notes the tasks that are done now, so that they stay done.
    pub fn tick(&mut self) {
        let Some((_, lesson)) = self.lesson_now() else { return };
        let done: Vec<String> = (0..lesson.tasks.len())
            .filter(|t| self.is_done(lesson, *t))
            .map(|t| format!("{}.{}", lesson.unlock, t + 1))
            .collect();
        self.game.deeds.ticked.extend(done);
    }

    /// The machines the lesson of now asks for. Empty once the last lesson is over.
    pub fn lesson_machines(&self) -> BTreeSet<String> {
        let tasks = self.lesson_now().into_iter().flat_map(|(_, l)| &l.tasks);
        let mut all = BTreeSet::new();
        for c in tasks.flat_map(|t| &t.done_when) {
            match c {
                Condition::Build { machine, .. } | Condition::Run { machine, .. } | Condition::Feed { machine, .. } => {
                    all.insert(machine.clone());
                }
                Condition::Join { from, to } => all.extend(to.iter().chain([from]).cloned()),
                Condition::Hold { .. } | Condition::Make { .. } | Condition::ByHand { .. } => {}
            }
        }
        all
    }

    pub(crate) fn lesson(&self) -> Value {
        let Some((n, lesson)) = self.lesson_now() else {
            return json!({"unlock": "", "stage": self.game.stage});
        };
        let tasks: Vec<Value> = (0..lesson.tasks.len())
            .map(|t| {
                let done = self.is_done(lesson, t);
                let parts: Vec<Value> = lesson.tasks[t]
                    .done_when
                    .iter()
                    .map(|c| {
                        let (have, need, icon) = self.measure(c);
                        json!({"icon": icon, "have": if done { need } else { have.min(need) }, "need": need})
                    })
                    .collect();
                json!({"done": done, "parts": parts})
            })
            .collect();
        let open = (0..lesson.tasks.len()).find(|t| !self.is_done(lesson, *t));
        let mut hint = open.map_or(Value::Null, |t| {
            let unmet = |c: &&Condition| {
                let (have, need, _) = self.measure(c);
                have < need
            };
            let mut hint = lesson.tasks[t].done_when.iter().find(unmet).map_or(Value::Null, |c| self.hint(c));
            hint["task"] = json!(t);
            hint
        });
        let next = self.all.lessons.get(n + 1).and_then(|l| self.all.unlocks.get(&l.unlock)).map(|u| {
            let (cost, can_pay) = self.price(&u.cost);
            if open.is_none() {
                hint = self.towards(&u.cost);
            }
            json!({"unlock": u.id, "cost": cost, "can_pay": can_pay})
        });
        json!({"unlock": lesson.unlock, "stage": self.game.stage, "order": n + 1, "of": self.all.lessons.len(),
            "tasks": tasks, "done": tasks.iter().all(|t| t["done"] == true), "next": next, "hint": hint})
    }

    /// The pages of the notebook the team has found, in the order of the path.
    pub(crate) fn notebook(&self) -> Value {
        let mut pages: Vec<_> = self
            .all
            .unlocks
            .values()
            .filter(|u| {
                self.game.unlocked.contains(&u.id) && !self.all.text(&format!("unlock.{}.story", u.id)).is_empty()
            })
            .collect();
        pages.sort_by_key(|u| (self.all.stage_order(&u.stage), u.how == "found", u.order, &u.id));
        json!({"stage": self.game.stage,
            "pages": pages.iter().map(|u| json!({"unlock": u.id, "stage": u.stage})).collect::<Vec<_>>()})
    }
}

#[cfg(test)]
mod tests {
    use crate::{Catalogue, Game, Screens};
    use serde_json::{json, Value};
    use std::path::Path;

    fn screens(deeds: Value, unlocked: Value) -> Screens {
        let content = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content");
        let game: Game = serde_json::from_value(json!({"stage": "settlement", "unlocked": unlocked, "bag_slots": 32,
            "bag": [{"item": "oak_log", "amount": 60}, {"item": "iron_ore", "amount": 30}], "deeds": deeds}))
        .unwrap();
        Screens::new(Catalogue::load(&content, "en").unwrap(), game)
    }

    #[test]
    fn a_task_needs_all_its_conditions() {
        let half = screens(json!({"by_hand": {"plank": 20, "iron_bar": 9}}), json!(["first_camp"])).lesson();
        assert_eq!(half["tasks"][0]["done"], true);
        assert_eq!(half["tasks"][1]["done"], false);
        assert_eq!(half["done"], false);
        let all = screens(json!({"by_hand": {"plank": 20, "iron_bar": 10}}), json!(["first_camp"])).lesson();
        assert_eq!(all["done"], true);
        assert_eq!(all["next"]["unlock"], "first_tools");
    }

    #[test]
    fn a_done_task_stays_done_when_the_goods_are_spent() {
        let mut s = screens(json!({}), json!(["first_camp"]));
        s.tick();
        s.game.bag.clear();
        assert_eq!(s.lesson()["tasks"][0]["done"], true);
        assert_eq!(s.lesson()["tasks"][1]["done"], false);
    }

    #[test]
    fn making_by_hand_counts_and_the_next_lesson_follows_the_unlock() {
        let mut s = screens(json!({}), json!(["first_camp"]));
        assert_eq!(s.send(&json!({"do": "craft_by_hand", "recipe": "plank", "times": 1})), json!({"ok": true}));
        assert!(s.lesson()["tasks"][1]["parts"][0]["have"].as_u64().unwrap() > 0);
        s.game.unlocked.insert("first_tools".to_owned());
        assert_eq!(s.lesson()["unlock"], "first_tools");
        assert_eq!(s.lesson()["order"], 2);
    }

    #[test]
    fn either_of_two_joins_is_enough_and_the_lessons_end() {
        let every: Vec<String> = screens(json!({}), json!([])).all.lessons.iter().map(|l| l.unlock.clone()).collect();
        assert_eq!(every.last().unwrap(), "great_foundations");
        let flax = json!(every[..7]);
        let task = |to: &str| screens(json!({"joined": [["mill", to]]}), flax.clone()).lesson()["tasks"][1].clone();
        assert_eq!(task("chest")["done"], true);
        assert_eq!(task("horse_mill")["done"], true);
        assert_eq!(task("kiln")["done"], false);
        let ticked = screens(json!({}), json!([]))
            .all
            .lessons
            .iter()
            .flat_map(|l| (1..=l.tasks.len()).map(move |n| format!("{}.{n}", l.unlock)))
            .collect::<Vec<_>>();
        let over = screens(json!({ "ticked": ticked }), json!(every)).lesson();
        assert_eq!(over["unlock"], "");
    }
}
