//! Keeps the known world up to date while the player builds, for a core that says what was
//! built and taken away. Machines don't run here: whoever simulates them fills `Standing`.

use crate::{Screens, Stack, Standing};
use std::collections::{BTreeMap, BTreeSet};

/// A belt, pipe or shaft between two things, by entity.
#[derive(Clone, Debug, Default)]
pub struct Paths {
    /// The other way counts too for a shaft, because force has no direction.
    lines: BTreeMap<u64, (u64, u64, bool)>,
}

impl Screens {
    /// A machine stands now. It has no work and no force yet.
    pub fn built(&mut self, entity: u64, machine: &str) {
        let Some(m) = self.all.machines.get(machine) else { return };
        let resource = m.extracts.first().cloned().unwrap_or_default();
        let state = match m.kind.as_str() {
            "crafter" => "no_recipe",
            "storage" => "working",
            _ if m.power_w > 0.0 => "no_power",
            _ => "waiting",
        };
        self.game.machines.push(Standing {
            entity,
            machine: machine.to_owned(),
            work: m.fuels.first().map_or(resource, |f| f.item.clone()),
            about: m.fuels.first().map(|f| f.item.clone()).unwrap_or_default(),
            state: state.to_owned(),
            ..Standing::default()
        });
        self.tick();
    }

    /// A belt, pipe or shaft lies from one thing to another.
    pub fn joined(&mut self, line: u64, from: u64, to: u64, shaft: bool) {
        self.paths.lines.insert(line, (from, to, shaft));
        self.find_joins();
        self.tick();
    }

    /// Something was taken away. Gives back what lay in it, with its chosen parts.
    pub fn gone(&mut self, entity: u64) -> Vec<Stack> {
        self.paths.lines.remove(&entity);
        let at = self.game.machines.iter().position(|m| m.entity == entity);
        let inside = at.map(|n| self.game.machines.remove(n)).map_or(Vec::new(), |m| {
            let parts = m.setup.parts.into_iter().map(|item| Stack { item, amount: 1 });
            m.holds.into_iter().chain(parts).collect()
        });
        self.find_joins();
        inside
    }

    /// Which kinds of machine reach which, also over splitters and the like in between.
    fn find_joins(&mut self) {
        let kinds: BTreeMap<u64, &String> = self.game.machines.iter().map(|m| (m.entity, &m.machine)).collect();
        let mut ways: BTreeMap<u64, Vec<u64>> = BTreeMap::new();
        for (from, to, shaft) in self.paths.lines.values() {
            ways.entry(*from).or_default().push(*to);
            if *shaft {
                ways.entry(*to).or_default().push(*from);
            }
        }
        let mut joined = BTreeSet::new();
        for (start, kind) in &kinds {
            let (mut seen, mut open) = (BTreeSet::from([*start]), vec![*start]);
            while let Some(next) = open.pop() {
                for to in ways.get(&next).into_iter().flatten().filter(|t| seen.insert(**t)) {
                    match kinds.get(to) {
                        Some(other) => drop(joined.insert(((*kind).clone(), (*other).clone()))),
                        None => open.push(*to),
                    }
                }
            }
        }
        self.game.deeds.joined = joined;
    }
}

#[cfg(test)]
mod tests {
    use crate::{Catalogue, Game, Screens, Stack};
    use serde_json::json;
    use std::path::Path;

    fn screens() -> Screens {
        let content = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content");
        let game: Game = serde_json::from_value(
            json!({"stage": "settlement", "unlocked": ["first_camp", "first_tools"], "bag_slots": 32}),
        )
        .unwrap();
        Screens::new(Catalogue::load(&content, "en").unwrap(), game)
    }

    #[test]
    fn building_and_joining_ticks_the_task() {
        let mut s = screens();
        let done = |s: &Screens| s.ask(&json!({"ask": "lesson"}))["tasks"][1]["done"].clone();
        s.built(1, "shaping_bench");
        s.built(2, "horse_mill");
        assert_eq!(done(&s), false);
        // Over a gearbox, entity 3, and against the direction the shafts were laid in.
        s.joined(4, 1, 3, true);
        assert_eq!(done(&s), false);
        s.joined(5, 3, 2, true);
        assert_eq!(done(&s), true);
        assert_eq!(s.ask(&json!({"ask": "machine", "entity": 1}))["state"], "no_recipe");
    }

    #[test]
    fn a_belt_joins_in_its_own_direction_only() {
        let mut s = screens();
        s.built(1, "hearth");
        s.built(2, "shaping_bench");
        s.joined(3, 1, 2, false);
        let pair = |a: &str, b: &str| (a.to_owned(), b.to_owned());
        assert!(s.game.deeds.joined.contains(&pair("hearth", "shaping_bench")));
        assert!(!s.game.deeds.joined.contains(&pair("shaping_bench", "hearth")));
        s.gone(3);
        assert!(s.game.deeds.joined.is_empty());
    }

    #[test]
    fn a_chest_gives_back_what_lay_in_it() {
        let mut s = screens();
        s.built(1, "chest");
        s.game.bag.push(Stack { item: "plank".into(), amount: 30 });
        assert_eq!(s.send(&json!({"do": "put", "entity": 1, "item": "plank", "amount": 30})), json!({"ok": true}));
        assert_eq!(s.gone(1), vec![Stack { item: "plank".into(), amount: 30 }]);
        assert!(s.ask(&json!({"ask": "chest", "entity": 1}))["error"].is_string());
    }
}
