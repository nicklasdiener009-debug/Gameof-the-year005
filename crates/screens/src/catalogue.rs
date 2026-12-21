//! The content folder as the screens need it, with names and texts.
//!
//! `ff-content` keeps only what the simulation uses. Screens also show categories, tiers,
//! speed curves and texts, so they read the files themselves. `check_content.py` has already
//! refused a badly formed folder, so whatever is missing here falls back to nothing.

use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
pub struct Amount {
    pub item: String,
    pub amount: f64,
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub by_product: bool,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Item {
    pub id: String,
    pub name: String,
    pub form: String,
    pub category: String,
    pub stage: String,
    #[serde(default)]
    pub stack: u32,
    #[serde(default)]
    pub raw: bool,
    #[serde(default)]
    pub disposable: bool,
    pub value: Option<f64>,
}

impl Item {
    pub fn solid(&self) -> bool {
        self.form == "solid"
    }
    /// Too much of it is no problem: it can be sold or thrown away.
    pub fn may_be_left_over(&self) -> bool {
        self.disposable || self.value.is_some()
    }
}

#[derive(Clone, Debug, Deserialize)]
pub struct Recipe {
    pub id: String,
    pub name: String,
    pub stage: String,
    pub machines: Vec<String>,
    pub inputs: Vec<Amount>,
    pub outputs: Vec<Amount>,
    pub duration_ms: f64,
    pub power_w: Option<f64>,
    #[serde(default)]
    pub by_hand: bool,
    #[serde(default)]
    pub alternate: bool,
}

impl Recipe {
    pub fn main(&self) -> &str {
        self.outputs.iter().find(|o| !o.by_product).or(self.outputs.first()).map_or("", |o| &o.item)
    }
}

#[derive(Clone, Debug, Deserialize)]
pub struct Fuel {
    pub item: String,
    pub duration_ms: f64,
    #[serde(default)]
    pub leaves: Vec<Leaves>,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Leaves {
    pub item: String,
    pub amount: f64,
    pub per_fuel: f64,
}

#[derive(Clone, Debug, Deserialize, Serialize)]
pub struct PerMin {
    pub item: String,
    pub per_min: f64,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Tier {
    pub name: String,
    pub stage: String,
    pub speed_pct: f64,
    pub power_pct: f64,
    #[serde(default)]
    pub build_cost: Vec<Amount>,
    pub key_part: Option<String>,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Machine {
    pub id: String,
    pub name: String,
    pub stage: String,
    pub kind: String,
    pub size_cm: [f64; 3],
    #[serde(default)]
    pub build_cost: Vec<Amount>,
    #[serde(default)]
    pub power_w: f64,
    #[serde(default)]
    pub generates_w: f64,
    #[serde(default)]
    pub fuels: Vec<Fuel>,
    #[serde(default)]
    pub needs: Vec<PerMin>,
    #[serde(default)]
    pub extracts: Vec<String>,
    #[serde(default)]
    pub extract_per_min: f64,
    #[serde(default)]
    pub slots: usize,
    #[serde(default)]
    pub tank_l: f64,
    #[serde(default)]
    pub tiers: Vec<Tier>,
    #[serde(default)]
    pub speed_curve: Vec<[f64; 2]>,
}

impl Machine {
    /// Force in percent at a speed setting. Straight lines between the points of the curve.
    pub fn power_at(&self, speed: f64) -> f64 {
        self.speed_curve
            .windows(2)
            .find(|w| w[0][0] <= speed && speed <= w[1][0])
            .map_or(100.0, |w| w[0][1] + (w[1][1] - w[0][1]) * (speed - w[0][0]) / (w[1][0] - w[0][0]))
    }
    /// Lowest and highest speed setting.
    pub fn speed_range(&self) -> (f64, f64) {
        match (self.speed_curve.first(), self.speed_curve.last()) {
            (Some(a), Some(b)) => (a[0], b[0]),
            _ => (100.0, 100.0),
        }
    }
}

#[derive(Clone, Debug, Deserialize)]
pub struct Transport {
    pub id: String,
    pub name: String,
    pub stage: String,
    pub kind: String,
    #[serde(default)]
    pub build_cost: Vec<Amount>,
    pub cost_per_cm: Option<f64>,
    #[serde(default)]
    pub per_min: f64,
    #[serde(default)]
    pub litres_per_min: f64,
    #[serde(default)]
    pub max_power_w: f64,
    #[serde(default)]
    pub speed_cm_per_s: f64,
    #[serde(default)]
    pub slots: usize,
    #[serde(default)]
    pub max_length_cm: f64,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Structure {
    pub id: String,
    pub name: String,
    pub stage: String,
    pub kind: String,
    pub size_cm: [f64; 3],
    #[serde(default)]
    pub build_cost: Vec<Amount>,
    #[serde(default)]
    pub health: f64,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Resource {
    pub id: String,
    pub name: String,
    pub item: String,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Stage {
    pub id: String,
    pub name: String,
    pub order: u32,
    #[serde(default)]
    pub delivery: Vec<Amount>,
}

#[derive(Clone, Debug, Default, Deserialize)]
#[serde(default)]
pub struct Gives {
    pub recipes: Vec<String>,
    pub machines: Vec<String>,
    pub transports: Vec<String>,
    pub structures: Vec<String>,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Unlock {
    pub id: String,
    pub name: String,
    pub stage: String,
    pub how: String,
    #[serde(default)]
    pub order: u32,
    #[serde(default)]
    pub cost: Vec<Amount>,
    #[serde(default)]
    pub needs: Vec<String>,
    #[serde(default)]
    pub gives: Gives,
}

/// One thing a task of a lesson asks for.
#[derive(Clone, Debug, Deserialize)]
#[serde(tag = "kind", rename_all = "snake_case")]
pub enum Condition {
    /// In the bags and chests of the team.
    Hold {
        item: String,
        amount: u32,
    },
    /// Made since the lesson began, by hand or by a machine.
    Make {
        item: String,
        amount: u32,
    },
    ByHand {
        item: String,
        amount: u32,
    },
    Build {
        machine: String,
        amount: u32,
    },
    /// A path of belts or shafts leads from the one to any of the others.
    Join {
        from: String,
        to: Vec<String>,
    },
    Run {
        machine: String,
        recipe: String,
        runs: u32,
    },
    Feed {
        machine: String,
        item: String,
    },
}

#[derive(Clone, Debug, Deserialize)]
pub struct Task {
    pub done_when: Vec<Condition>,
}

/// The tasks that go with an unlock.
#[derive(Clone, Debug, Deserialize)]
pub struct Lesson {
    pub unlock: String,
    pub tasks: Vec<Task>,
}

/// What a chosen part does to its machine. 100 percent = no change.
#[derive(Clone, Debug, Deserialize)]
#[serde(default)]
pub struct Effects {
    pub speed_pct: f64,
    pub power_pct: f64,
    pub by_product_pct: f64,
    pub output_pct: f64,
    pub fuel_time_pct: f64,
    /// Every so many runs take no inputs; 0 = never.
    pub free_run_every: f64,
    pub max_setting_pct: Option<f64>,
    pub supply: Vec<PerMin>,
}

impl Default for Effects {
    fn default() -> Self {
        Self {
            speed_pct: 100.0,
            power_pct: 100.0,
            by_product_pct: 100.0,
            output_pct: 100.0,
            fuel_time_pct: 100.0,
            free_run_every: 0.0,
            max_setting_pct: None,
            supply: Vec::new(),
        }
    }
}

#[derive(Clone, Debug, Deserialize)]
pub struct Part {
    pub id: String,
    pub slot: String,
    pub fits: Vec<String>,
    pub effects: Effects,
    /// The same effects as written, for the screens to list.
    #[serde(skip)]
    pub listed: BTreeMap<String, Value>,
}

#[derive(Clone, Debug, Deserialize)]
pub struct Slot {
    pub machine: String,
    pub slot: String,
    pub from_tier: usize,
}

#[derive(Clone, Debug, Default)]
pub struct Catalogue {
    pub items: BTreeMap<String, Item>,
    pub recipes: BTreeMap<String, Recipe>,
    pub machines: BTreeMap<String, Machine>,
    pub transports: BTreeMap<String, Transport>,
    pub structures: BTreeMap<String, Structure>,
    pub resources: BTreeMap<String, Resource>,
    pub stages: BTreeMap<String, Stage>,
    pub unlocks: BTreeMap<String, Unlock>,
    pub parts: BTreeMap<String, Part>,
    pub slots: Vec<Slot>,
    pub texts: BTreeMap<String, String>,
    pub lessons: Vec<Lesson>,
}

fn read(file: &Path) -> Result<Value, String> {
    let text = std::fs::read_to_string(file).map_err(|e| format!("{}: {e}", file.display()))?;
    serde_json::from_str(&text).map_err(|e| format!("{}: {e}", file.display()))
}

fn list<T: serde::de::DeserializeOwned>(folder: &Path, kind: &str) -> Result<BTreeMap<String, T>, String> {
    let dir = folder.join("data").join(kind);
    let mut files: Vec<_> = std::fs::read_dir(&dir)
        .map_err(|e| format!("{}: {e}", dir.display()))?
        .filter_map(|f| f.ok().map(|f| f.path()))
        .filter(|p| p.extension().is_some_and(|e| e == "json"))
        .collect();
    files.sort();
    let mut out = BTreeMap::new();
    for file in files {
        for entry in read(&file)?.as_array().into_iter().flatten() {
            let id = entry["id"].as_str().unwrap_or_default().to_owned();
            let one = serde_json::from_value(entry.clone()).map_err(|e| format!("{}: {id}: {e}", file.display()))?;
            out.insert(id, one);
        }
    }
    Ok(out)
}

impl Catalogue {
    /// `folder` holds `data/`, and may hold `extra/` with parts and texts.
    pub fn load(folder: &Path, language: &str) -> Result<Self, String> {
        let mut all = Self {
            items: list(folder, "items")?,
            recipes: list(folder, "recipes")?,
            machines: list(folder, "machines")?,
            transports: list(folder, "transports")?,
            structures: list(folder, "structures")?,
            resources: list(folder, "resources")?,
            stages: list(folder, "stages")?,
            unlocks: list(folder, "unlocks")?,
            ..Self::default()
        };
        let parts = folder.join("extra/machine_parts.json");
        if parts.exists() {
            let file = read(&parts)?;
            all.slots =
                serde_json::from_value(file["slots"].clone()).map_err(|e| format!("machine_parts.json: {e}"))?;
            for entry in file["parts"].as_array().into_iter().flatten() {
                let mut part: Part =
                    serde_json::from_value(entry.clone()).map_err(|e| format!("machine_parts.json: {e}"))?;
                part.listed = serde_json::from_value(entry["effects"].clone()).unwrap_or_default();
                all.parts.insert(part.id.clone(), part);
            }
        }
        let hour = folder.join("extra/first_hour.json");
        if hour.exists() {
            all.lessons =
                serde_json::from_value(read(&hour)?["steps"].take()).map_err(|e| format!("first_hour.json: {e}"))?;
        }
        let texts = folder.join(format!("extra/texts/{language}.json"));
        if texts.exists() {
            all.texts = serde_json::from_value(read(&texts)?).map_err(|e| format!("{}: {e}", texts.display()))?;
        }
        Ok(all)
    }

    pub fn text(&self, key: &str) -> &str {
        self.texts.get(key).map_or("", String::as_str)
    }

    /// The name in the chosen language, or the one in the data.
    pub fn name(&self, kind: &str, id: &str) -> String {
        let text = self.text(&format!("{kind}.{id}.name"));
        let plain = match kind {
            _ if !text.is_empty() => Some(text),
            "item" => self.items.get(id).map(|e| e.name.as_str()),
            "recipe" => self.recipes.get(id).map(|e| e.name.as_str()),
            "machine" => self.machines.get(id).map(|e| e.name.as_str()),
            "transport" => self.transports.get(id).map(|e| e.name.as_str()),
            "structure" => self.structures.get(id).map(|e| e.name.as_str()),
            "stage" => self.stages.get(id).map(|e| e.name.as_str()),
            "unlock" => self.unlocks.get(id).map(|e| e.name.as_str()),
            "resource" => self.resources.get(id).map(|e| e.name.as_str()),
            _ => None,
        };
        plain.unwrap_or(id).to_owned()
    }

    pub fn stage_order(&self, stage: &str) -> u32 {
        self.stages.get(stage).map_or(0, |s| s.order)
    }

    /// Everything the given unlocks open.
    pub fn open(&self, unlocks: &BTreeSet<String>) -> Open {
        let mut open = Open::default();
        for u in unlocks.iter().filter_map(|u| self.unlocks.get(u)) {
            open.recipes.extend(u.gives.recipes.iter().cloned());
            open.machines.extend(u.gives.machines.iter().cloned());
            open.transports.extend(u.gives.transports.iter().cloned());
            open.structures.extend(u.gives.structures.iter().cloned());
        }
        open
    }

    /// Everything that is not a lucky find, up to and including a stage.
    pub fn unlocks_until(&self, stage: &str) -> BTreeSet<String> {
        let last = self.stage_order(stage);
        self.unlocks
            .values()
            .filter(|u| u.how != "found" && self.stage_order(&u.stage) <= last)
            .map(|u| u.id.clone())
            .collect()
    }

    /// The first unlock that gives something: a recipe, machine, transport or structure.
    pub fn given_by(&self, kind: &str, id: &str) -> Option<&Unlock> {
        let gives = |u: &&Unlock| {
            let list = match kind {
                "recipe" => &u.gives.recipes,
                "machine" => &u.gives.machines,
                "transport" => &u.gives.transports,
                _ => &u.gives.structures,
            };
            list.iter().any(|g| g == id)
        };
        self.unlocks.values().filter(gives).min_by_key(|u| (u.how == "found", self.stage_order(&u.stage), u.order))
    }
}

/// What a team may use.
#[derive(Clone, Debug, Default)]
pub struct Open {
    pub recipes: BTreeSet<String>,
    pub machines: BTreeSet<String>,
    pub transports: BTreeSet<String>,
    pub structures: BTreeSet<String>,
}
