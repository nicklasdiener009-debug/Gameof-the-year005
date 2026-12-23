//! The whole factory on one page: what is made and used a minute, and which machines stand.

use crate::{process, Screens};
use serde_json::{json, Value};
use std::collections::BTreeMap;

/// Of one item, a minute: by the machines that run now, and if all that are switched on ran.
#[derive(Default)]
struct Flow {
    made: f64,
    used: f64,
    could_make: f64,
    could_use: f64,
}

impl Screens {
    pub(crate) fn factory(&self) -> Value {
        let (mut flows, mut troubles) = (BTreeMap::<String, Flow>::new(), BTreeMap::new());
        let (mut all, mut working) = (0u32, 0u32);
        for at in &self.game.machines {
            let Some(machine) = self.all.machines.get(&at.machine) else { continue };
            if machine.kind == "storage" {
                continue;
            }
            all += 1;
            let runs = at.state == "working";
            if runs {
                working += 1;
            } else {
                *troubles.entry((&at.machine, &at.state, &at.about)).or_insert(0u32) += 1;
            }
            let Some(p) = process(&self.all, &at.work, &at.machine, &at.works_as(&self.all)) else { continue };
            if at.state == "off" {
                continue;
            }
            // A rich vein gives more.
            let rich = if machine.kind == "extractor" { at.richness_pct / 100.0 } else { 1.0 };
            for out in &p.outputs {
                let flow = flows.entry(out.item.clone()).or_default();
                flow.could_make += out.per_min * rich;
                flow.made += if runs { out.per_min * rich } else { 0.0 };
            }
            for input in &p.inputs {
                let flow = flows.entry(input.item.clone()).or_default();
                flow.could_use += input.per_min;
                flow.used += if runs { input.per_min } else { 0.0 };
            }
        }
        // What is missing most comes first. Something that is only used comes from elsewhere.
        let short = |f: &Flow| if f.could_make > 0.0 { (f.could_use - f.could_make).max(0.0) } else { 0.0 };
        let mut flows: Vec<_> = flows.into_iter().collect();
        flows.sort_by(|a, b| short(&b.1).total_cmp(&short(&a.1)).then(a.0.cmp(&b.0)));
        let items: Vec<Value> = flows
            .iter()
            .map(|(item, f)| {
                json!({"item": item, "made": f.made, "used": f.used, "short": short(f) > 1e-6,
                "could_make": f.could_make, "could_use": f.could_use})
            })
            .collect();
        let mut troubles: Vec<_> = troubles.into_iter().collect();
        troubles.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
        let troubles: Vec<Value> = troubles
            .into_iter()
            .map(|((machine, state, about), count)| json!({"machine": machine, "state": state, "about": about, "count": count}))
            .collect();
        json!({"machines": all, "working": working, "items": items, "troubles": troubles})
    }
}

#[cfg(test)]
mod tests {
    use crate::{Catalogue, Game, Screens};
    use serde_json::json;
    use std::path::Path;

    #[test]
    fn the_page_sums_the_machines_and_names_what_stands() {
        let content = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content");
        let bench = |entity: u32, state: &str, about: &str| json!({"entity": entity, "machine": "shaping_bench", "work": "peg", "state": state, "about": about});
        let game: Game = serde_json::from_value(json!({"stage": "settlement", "machines": [
            bench(1, "working", ""), bench(2, "waiting", "plank"), bench(3, "waiting", "plank"), bench(4, "off", ""),
        ]}))
        .unwrap();
        let shown = Screens::new(Catalogue::load(&content, "en").unwrap(), game).ask(&json!({"ask": "factory"}));
        assert_eq!((&shown["machines"], &shown["working"]), (&json!(4), &json!(1)), "{shown}");
        assert_eq!(
            shown["troubles"][0],
            json!({"machine": "shaping_bench", "state": "waiting", "about": "plank", "count": 2})
        );
        let items = shown["items"].as_array().unwrap();
        let of = |id: &str| items.iter().find(|i| i["item"] == id).unwrap();
        // One of the three benches that are on runs.
        assert!(of("peg")["made"].as_f64().unwrap() > 0.0);
        assert_eq!(of("peg")["short"], false);
        assert!(of("plank")["used"].as_f64().unwrap() > 0.0);
        // Nobody here makes planks: they come from elsewhere.
        assert_eq!(of("plank")["short"], false);
    }
}
