use crate::*;
use ff_base::{hash32, Pos, TICK_MS};
use serde::de::DeserializeOwned;
use serde::Deserialize;
use std::collections::{BTreeMap, BTreeSet};
use std::path::Path;

const TICKS_PER_MINUTE: u32 = 1200;
/// Splitters and mergers are cubes of this size unless the data says otherwise.
const JUNCTION_MM: i32 = 2000;
/// Solid parts of one structure.
const MOST_BOXES: usize = 32;

/// What the files say, field by field. Unknown fields are errors.
mod raw {
    use super::*;

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct Amount {
        pub item: String,
        pub amount: u32,
        #[serde(default, rename = "by_product")]
        _by_product: bool,
    }

    impl Amount {
        pub fn of(item: String, amount: u32) -> Self {
            Self { item, amount, _by_product: false }
        }
    }

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct Upkeep {
        pub item: String,
        pub per_day: u32,
    }

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct Port {
        #[serde(rename = "id")]
        _id: String,
        pub kind: String,
        pub flow: String,
        pub pos_cm: [i32; 3],
        pub facing: String,
    }

    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    pub struct Solid {
        pub from: [i32; 3],
        pub to: [i32; 3],
    }

    #[derive(Deserialize)]
    #[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
    pub enum Condition {
        Hold { item: String, amount: u32 },
        Make { item: String, amount: u32 },
        ByHand { item: String, amount: u32 },
        Build { machine: String, amount: u32 },
        Join { from: String, to: Vec<String> },
        Run { machine: String, recipe: String, runs: u32 },
        Feed { machine: String, item: String },
    }
}

type Json = serde_json::Map<String, serde_json::Value>;

/// One entry on its way in: takes fields out and complains about what is left.
struct Entry {
    at: String,
    fields: Json,
}

impl Entry {
    fn maybe<T: DeserializeOwned>(&mut self, field: &str) -> Result<Option<T>, String> {
        self.fields
            .remove(field)
            .map(|v| serde_json::from_value(v).map_err(|e| format!("{}: {field}: {e}", self.at)))
            .transpose()
    }
    fn need<T: DeserializeOwned>(&mut self, field: &str) -> Result<T, String> {
        let at = self.at.clone();
        self.maybe(field)?.ok_or(format!("{at}: {field} is missing"))
    }
    fn or<T: DeserializeOwned + Default>(&mut self, field: &str) -> Result<T, String> {
        Ok(self.maybe(field)?.unwrap_or_default())
    }
    /// Fields the simulation doesn't use yet. The full check looks at them.
    fn skip(&mut self, fields: &[&str]) {
        for f in fields {
            self.fields.remove(*f);
        }
    }
    fn done(self) -> Result<(), String> {
        match self.fields.keys().next() {
            Some(f) => Err(format!("{}: {f} is not a field of format 1", self.at)),
            None => Ok(()),
        }
    }
    fn wrong<T>(&self, what: &str) -> Result<T, String> {
        Err(format!("{}: {what}", self.at))
    }
}

struct Names(BTreeMap<&'static str, BTreeMap<String, u16>>);

impl Names {
    fn find(&self, at: &str, kind: &str, id: &str) -> Result<u16, String> {
        let found = self.0.get(kind).and_then(|k| k.get(id));
        found.copied().ok_or(format!("{at}: {id} is not in {kind}"))
    }
    fn amounts(&self, at: &str, list: Vec<raw::Amount>) -> Result<Amounts, String> {
        let mut seen = BTreeSet::new();
        list.into_iter()
            .map(|a| {
                if !seen.insert(a.item.clone()) {
                    return Err(format!("{at}: {} is named twice", a.item));
                }
                if a.amount == 0 || a.amount > 1_000_000 {
                    return Err(format!("{at}: amount of {} is out of range", a.item));
                }
                Ok((ItemId(self.find(at, "items", &a.item)?), a.amount))
            })
            .collect()
    }
    fn condition(&self, at: &str, c: raw::Condition) -> Result<Condition, String> {
        use raw::Condition as Raw;
        let item = |id: &str| self.find(at, "items", id).map(ItemId);
        let machine = |id: &str| self.find(at, "machines", id).map(MachineId);
        let some = |n: u32| match n {
            1..=1_000_000 => Ok(n),
            _ => Err(format!("{at}: tasks: {n} is out of range")),
        };
        Ok(match c {
            Raw::Hold { item: i, amount } => Condition::Hold { item: item(&i)?, amount: some(amount)? },
            Raw::Make { item: i, amount } => Condition::Make { item: item(&i)?, amount: some(amount)? },
            Raw::ByHand { item: i, amount } => Condition::ByHand { item: item(&i)?, amount: some(amount)? },
            Raw::Build { machine: m, amount } => Condition::Build { machine: machine(&m)?, amount: some(amount)? },
            Raw::Join { from, to } => {
                if to.is_empty() || to.iter().collect::<BTreeSet<_>>().len() < to.len() {
                    return Err(format!("{at}: tasks: to is empty or names a machine twice"));
                }
                Condition::Join { from: machine(&from)?, to: self.all(at, "machines", to, MachineId)? }
            }
            Raw::Run { machine: m, recipe, runs } => Condition::Run {
                machine: machine(&m)?,
                recipe: RecipeId(self.find(at, "recipes", &recipe)?),
                runs: some(runs)?,
            },
            Raw::Feed { machine: m, item: i } => Condition::Feed { machine: machine(&m)?, item: item(&i)? },
        })
    }
    fn all<T>(&self, at: &str, kind: &str, ids: Vec<String>, make: fn(u16) -> T) -> Result<Vec<T>, String> {
        let mut found = ids.iter().map(|id| self.find(at, kind, id)).collect::<Result<Vec<_>, _>>()?;
        found.sort_unstable();
        Ok(found.into_iter().map(make).collect())
    }
}

fn mm(cm: [i32; 3], at: &str) -> Result<Pos, String> {
    if cm.iter().any(|v| v.abs() > 10_000) {
        return Err(format!("{at}: a measure is over 100 m"));
    }
    Ok(Pos::new(cm[0] * 10, cm[1] * 10, cm[2] * 10))
}

fn ticks(ms: u64, at: &str) -> Result<u32, String> {
    if ms == 0 || !ms.is_multiple_of(TICK_MS) || ms > 86_400_000 {
        return Err(format!("{at}: {ms} ms is not a multiple of {TICK_MS} ms"));
    }
    Ok((ms / TICK_MS) as u32)
}

fn ports(list: Vec<raw::Port>, at: &str) -> Result<Vec<Port>, String> {
    list.into_iter()
        .map(|p| {
            Ok(Port {
                kind: match p.kind.as_str() {
                    "belt" => PortKind::Belt,
                    "pipe" => PortKind::Pipe,
                    "shaft" => PortKind::Shaft,
                    k => return Err(format!("{at}: port kind {k}")),
                },
                flow: match p.flow.as_str() {
                    "in" => Flow::In,
                    "out" => Flow::Out,
                    f => return Err(format!("{at}: port flow {f}")),
                },
                pos: mm(p.pos_cm, at)?,
                out: match p.facing.as_str() {
                    "north" => Pos::new(0, 0, 1),
                    "east" => Pos::new(1, 0, 0),
                    "south" => Pos::new(0, 0, -1),
                    "west" => Pos::new(-1, 0, 0),
                    "up" => Pos::new(0, 1, 0),
                    "down" => Pos::new(0, -1, 0),
                    f => return Err(format!("{at}: port facing {f}")),
                },
            })
        })
        .collect()
}

/// The solid parts of a structure. Each has some room, and none reaches out of its size.
fn boxes(list: Vec<raw::Solid>, size: Pos, at: &str) -> Result<Vec<(Pos, Pos)>, String> {
    if list.len() > MOST_BOXES {
        return Err(format!("{at}: more than {MOST_BOXES} boxes"));
    }
    let good = |low: Pos, high: Pos| {
        let inside = |low: i32, high: i32, size: i32| low < high && low >= -(size / 2) && high <= size - size / 2;
        inside(low.x, high.x, size.x)
            && inside(low.z, high.z, size.z)
            && 0 <= low.y
            && low.y < high.y
            && high.y <= size.y
    };
    list.into_iter()
        .map(|b| match (mm(b.from, at)?, mm(b.to, at)?) {
            (low, high) if good(low, high) => Ok((low, high)),
            _ => Err(format!("{at}: a box is empty or reaches out of the size")),
        })
        .collect()
}

/// A splitter has its entrance south (port 0) and exits west, north, east (1 to 3).
/// A merger is the same the other way round: exit north (0), entrances west, south,
/// east (1 to 3). A gearbox joins shafts on all four sides.
fn junction_ports(kind: TransportKind) -> Vec<Port> {
    let side = |x: i32, z: i32, kind, flow| Port {
        kind,
        flow,
        pos: Pos::new(x * JUNCTION_MM / 2, 1000, z * JUNCTION_MM / 2),
        out: Pos::new(x, 0, z),
    };
    let (b, s) = (PortKind::Belt, PortKind::Shaft);
    match kind {
        TransportKind::Splitter | TransportKind::Sorter => {
            vec![
                side(0, -1, b, Flow::In),
                side(-1, 0, b, Flow::Out),
                side(0, 1, b, Flow::Out),
                side(1, 0, b, Flow::Out),
            ]
        }
        TransportKind::Merger => {
            vec![side(0, 1, b, Flow::Out), side(-1, 0, b, Flow::In), side(0, -1, b, Flow::In), side(1, 0, b, Flow::In)]
        }
        TransportKind::Gearbox => [(0, -1), (-1, 0), (0, 1), (1, 0)].map(|(x, z)| side(x, z, s, Flow::Out)).to_vec(),
        _ => vec![],
    }
}

/// All entries of one kind, in the order of their ids.
fn entries(files: &BTreeMap<String, Vec<u8>>, kind: &str) -> Result<Vec<(String, Entry)>, String> {
    let mut all = BTreeMap::new();
    for (name, bytes) in files.iter().filter(|(n, _)| n.split('/').next() == Some(kind)) {
        let list: Vec<Json> = serde_json::from_slice(bytes).map_err(|e| format!("{name}: {e}"))?;
        for mut fields in list {
            let Some(serde_json::Value::String(id)) = fields.remove("id") else {
                return Err(format!("{name}: an entry has no id"));
            };
            let at = format!("{kind}/{id}");
            fields.remove("note");
            if all.insert(id, Entry { at: at.clone(), fields }).is_some() {
                return Err(format!("{at}: this id exists twice"));
            }
        }
    }
    if all.len() > usize::from(u16::MAX) {
        return Err(format!("too many {kind}"));
    }
    Ok(all.into_iter().collect())
}

const KINDS: [&str; 12] = [
    "items",
    "recipes",
    "machines",
    "transports",
    "structures",
    "resources",
    "regions",
    "stages",
    "unlocks",
    "clocks",
    "rarities",
    "balance",
];

impl Content {
    /// Reads a content folder, for example `content/data`.
    pub fn load(folder: &Path) -> Result<Self, String> {
        let mut files = BTreeMap::new();
        let read = |path: &Path| std::fs::read(path).map_err(|e| format!("{}: {e}", path.display()));
        let list = |path: &Path| -> Result<Vec<std::path::PathBuf>, String> {
            let dir = std::fs::read_dir(path).map_err(|e| format!("{}: {e}", path.display()))?;
            dir.map(|e| e.map(|e| e.path()).map_err(|e| e.to_string())).collect()
        };
        files.insert("format.json".to_string(), read(&folder.join("format.json"))?);
        for path in list(folder)?.into_iter().filter(|p| p.is_dir()) {
            let kind = path.file_name().unwrap_or_default().to_string_lossy().into_owned();
            for file in list(&path)?.into_iter().filter(|f| f.extension().is_some_and(|e| e == "json")) {
                let name = file.file_name().unwrap_or_default().to_string_lossy().into_owned();
                files.insert(format!("{kind}/{name}"), read(&file)?);
            }
        }
        Self::from_files(&files)
    }

    /// Reads content from memory: file name with folder, and bytes.
    pub fn from_files(files: &BTreeMap<String, Vec<u8>>) -> Result<Self, String> {
        let format: serde_json::Value = files
            .get("format.json")
            .and_then(|b| serde_json::from_slice(b).ok())
            .ok_or("format.json is missing or not JSON")?;
        if format != serde_json::json!({"format": 1}) {
            return Err("format.json: this program reads format 1".into());
        }
        let mut hashed = Vec::new();
        for (name, bytes) in files {
            for part in [name.as_bytes(), bytes] {
                hashed.extend_from_slice(&(part.len() as u64).to_le_bytes());
                hashed.extend_from_slice(part);
            }
            let kind = name.split('/').next().unwrap_or_default();
            if name != "format.json" && !KINDS.contains(&kind) {
                return Err(format!("{name}: {kind} is not a kind of format 1"));
            }
        }
        let mut raw = BTreeMap::new();
        let mut names = Names(BTreeMap::new());
        let mut titles = BTreeMap::new();
        for kind in KINDS {
            let list = entries(files, kind)?;
            let title = |(id, e): &(String, Entry)| e.fields.get("name").and_then(|n| n.as_str()).unwrap_or(id).into();
            titles.insert(kind, list.iter().map(title).collect());
            names.0.insert(kind, list.iter().enumerate().map(|(i, (id, _))| (id.clone(), i as u16)).collect());
            raw.insert(kind, list);
        }
        let mut each = |kind: &str| raw.remove(kind).unwrap_or_default();
        let n = &names;
        let stage = |e: &mut Entry| -> Result<StageId, String> {
            let id: String = e.need("stage")?;
            Ok(StageId(n.find(&e.at, "stages", &id)?))
        };
        let amounts = |e: &mut Entry, field: &str| -> Result<Amounts, String> {
            let list = e.maybe::<Vec<raw::Amount>>(field)?.unwrap_or_default();
            n.amounts(&e.at, list)
        };

        let mut items = Vec::new();
        for (id, mut e) in each("items") {
            let item = Item {
                id,
                name: e.need("name")?,
                form: match e.need::<String>("form")?.as_str() {
                    "solid" => Form::Solid,
                    "liquid" => Form::Liquid,
                    "gas" => Form::Gas,
                    f => return e.wrong(&format!("form {f}")),
                },
                stack: e.or("stack")?,
                stage: stage(&mut e)?,
                raw: e.or("raw")?,
                value: e.or("value")?,
            };
            if (item.form == Form::Solid) != (item.stack > 0) {
                return e.wrong("solid items need a stack, others have none");
            }
            e.skip(&["category", "description", "tags", "rarity", "disposable"]);
            e.done()?;
            items.push(item);
        }

        let mut recipes = Vec::new();
        for (id, mut e) in each("recipes") {
            let machines = e.need("machines")?;
            let recipe = Recipe {
                id,
                stage: stage(&mut e)?,
                machines: n.all(&e.at, "machines", machines, MachineId)?,
                inputs: amounts(&mut e, "inputs")?,
                outputs: amounts(&mut e, "outputs")?,
                ticks: ticks(e.need("duration_ms")?, &e.at)?,
                by_hand: e.or("by_hand")?,
                power_w: e.maybe("power_w")?,
            };
            if recipe.inputs.is_empty() || recipe.outputs.is_empty() || recipe.machines.is_empty() {
                return e.wrong("needs machines, inputs and outputs");
            }
            e.skip(&["name", "alternate"]);
            e.done()?;
            recipes.push(recipe);
        }

        let mut machines = Vec::new();
        for (id, mut e) in each("machines") {
            #[derive(Deserialize)]
            struct RawFuel {
                item: String,
                duration_ms: u64,
            }
            let mut fuels = Vec::new();
            for f in e.or::<Vec<RawFuel>>("fuels")? {
                let item = ItemId(n.find(&e.at, "items", &f.item)?);
                fuels.push(Fuel { item, ticks: ticks(f.duration_ms, &e.at)? });
            }
            #[derive(Deserialize)]
            #[serde(deny_unknown_fields)]
            struct RawNeed {
                item: String,
                per_min: u32,
            }
            let mut needs = Vec::new();
            for f in e.or::<Vec<RawNeed>>("needs")? {
                needs.push((ItemId(n.find(&e.at, "items", &f.item)?), f.per_min));
            }
            let extracts = e.or("extracts")?;
            let machine = Machine {
                id,
                kind: match e.need::<String>("kind")?.as_str() {
                    "extractor" => MachineKind::Extractor,
                    "crafter" => MachineKind::Crafter,
                    "generator" => MachineKind::Generator,
                    "storage" => MachineKind::Storage,
                    "power_storage" => MachineKind::PowerStorage,
                    "special" => MachineKind::Special,
                    k => return e.wrong(&format!("kind {k}")),
                },
                stage: stage(&mut e)?,
                size: mm(e.need("size_cm")?, &e.at)?,
                ports: ports(e.need("ports")?, &e.at)?,
                build_cost: amounts(&mut e, "build_cost")?,
                power_w: e.or("power_w")?,
                generates_w: e.or("generates_w")?,
                source: match e.maybe::<String>("source")?.as_deref() {
                    None => None,
                    Some("fuel") => Some(Source::Fuel),
                    Some("water") => Some(Source::Water),
                    Some("wind") => Some(Source::Wind),
                    Some("animal") => Some(Source::Animal),
                    Some(s) => return e.wrong(&format!("source {s}")),
                },
                fuels,
                needs,
                extracts: n.all(&e.at, "resources", extracts, ResourceId)?,
                extract_per_min: e.or("extract_per_min")?,
                slots: e.or("slots")?,
            };
            if machine.ports.len() > 255 || machine.size.x <= 0 || machine.size.y <= 0 || machine.size.z <= 0 {
                return e.wrong("size or number of ports is out of range");
            }
            if machine.kind == MachineKind::Extractor && machine.extract_per_min == 0 {
                return e.wrong("an extractor needs extract_per_min");
            }
            e.skip(&[
                "name",
                "description",
                "speed_curve",
                "tiers",
                "min_w",
                "max_w",
                "stores_kj",
                "max_in_w",
                "max_out_w",
                "tank_l",
                "upkeep_range_cm",
            ]);
            e.done()?;
            machines.push(machine);
        }

        let mut transports = Vec::new();
        for (id, mut e) in each("transports") {
            let kind = match e.need::<String>("kind")?.as_str() {
                "belt" => TransportKind::Belt,
                "lift" => TransportKind::Lift,
                "splitter" => TransportKind::Splitter,
                "merger" => TransportKind::Merger,
                "sorter" => TransportKind::Sorter,
                "pipe" => TransportKind::Pipe,
                "pump" => TransportKind::Pump,
                "shaft" => TransportKind::Shaft,
                "gearbox" => TransportKind::Gearbox,
                "cart" => TransportKind::Cart,
                "rail" => TransportKind::Rail,
                "boat" => TransportKind::Boat,
                "mount" => TransportKind::Mount,
                k => return e.wrong(&format!("kind {k}")),
            };
            let per_min: u32 = e.or("per_min")?;
            if per_min > 0 && !TICKS_PER_MINUTE.is_multiple_of(per_min) {
                return e.wrong("per_min must divide 1200");
            }
            let own = ports(e.or("ports")?, &e.at)?;
            let small = |cm: Option<u32>| cm.unwrap_or(0).min(1_000_000) * 10;
            let transport = Transport {
                id,
                kind,
                stage: stage(&mut e)?,
                build_cost: amounts(&mut e, "build_cost")?,
                cost_per_mm: small(e.maybe("cost_per_cm")?),
                max_length_mm: small(e.maybe("max_length_cm")?),
                max_slope_pct: e.or("max_slope_pct")?,
                gap_ticks: TICKS_PER_MINUTE.checked_div(per_min).unwrap_or(0),
                max_power_w: e.or("max_power_w")?,
                priority: e.or("priority")?,
                ports: if own.is_empty() { junction_ports(kind) } else { own },
                size: Pos::new(JUNCTION_MM, JUNCTION_MM, JUNCTION_MM),
            };
            e.skip(&[
                "name",
                "description",
                "litres_per_min",
                "power_w",
                "slots",
                "tank_l",
                "speed_cm_per_s",
                "lift_cm",
                "rules_per_exit",
            ]);
            e.done()?;
            transports.push(transport);
        }

        let mut structures = Vec::new();
        for (id, mut e) in each("structures") {
            let size = mm(e.need("size_cm")?, &e.at)?;
            let upkeep: Vec<raw::Upkeep> = e.or("upkeep")?;
            let upkeep = upkeep.into_iter().map(|u| raw::Amount::of(u.item, u.per_day)).collect();
            structures.push(Structure {
                id,
                stage: stage(&mut e)?,
                size,
                boxes: boxes(e.or("boxes_cm")?, size, &e.at)?,
                build_cost: amounts(&mut e, "build_cost")?,
                health: e.or("health")?,
                upkeep: n.amounts(&e.at, upkeep)?,
            });
            e.skip(&["name", "description", "kind"]);
            e.done()?;
        }

        let mut resources = Vec::new();
        for (id, mut e) in each("resources") {
            let item: String = e.need("item")?;
            resources.push(Resource {
                id,
                item: ItemId(n.find(&e.at, "items", &item)?),
                basic: e.need("basic")?,
                purity_pct: e.need("purity_pct")?,
            });
            e.skip(&["name"]);
            e.done()?;
        }

        let mut stages = Vec::new();
        for (id, mut e) in each("stages") {
            stages.push(Stage { id, order: e.need("order")?, delivery: amounts(&mut e, "delivery")? });
            e.skip(&["name", "description", "planned_hours"]);
            e.done()?;
        }

        let mut unlocks = Vec::new();
        for (id, mut e) in each("unlocks") {
            let mut gives: BTreeMap<String, Vec<String>> = e.need("gives")?;
            let mut take = |kind: &str| gives.remove(kind).unwrap_or_default();
            let (r, m, t, s) = (take("recipes"), take("machines"), take("transports"), take("structures"));
            let needs = e.or("needs")?;
            let tasks: Vec<Vec<raw::Condition>> = e.or("tasks")?;
            if tasks.len() > 32 || tasks.iter().any(Vec::is_empty) {
                return e.wrong("tasks: at most 32, each with a condition");
            }
            let task = |t: Vec<_>| t.into_iter().map(|c| n.condition(&e.at, c)).collect::<Result<Vec<_>, _>>();
            let tasks = tasks.into_iter().map(task).collect::<Result<Vec<_>, _>>()?;
            unlocks.push(Unlock {
                id,
                stage: stage(&mut e)?,
                how: match e.need::<String>("how")?.as_str() {
                    "start" => How::Start,
                    "milestone" => How::Milestone,
                    "research" => How::Research,
                    "found" => How::Found,
                    h => return e.wrong(&format!("how {h}")),
                },
                order: e.or("order")?,
                cost: amounts(&mut e, "cost")?,
                needs: n.all(&e.at, "unlocks", needs, UnlockId)?,
                recipes: n.all(&e.at, "recipes", r, RecipeId)?,
                machines: n.all(&e.at, "machines", m, MachineId)?,
                transports: n.all(&e.at, "transports", t, TransportId)?,
                structures: n.all(&e.at, "structures", s, StructureId)?,
                tasks,
            });
            if let Some(kind) = gives.keys().next() {
                return e.wrong(&format!("gives: {kind} is not a kind it can give"));
            }
            e.skip(&["name", "description"]);
            e.done()?;
        }

        let mut clocks = Vec::new();
        for (id, mut e) in each("clocks") {
            let [x, z]: [i32; 2] = e.need("at_m")?;
            let clock = Clock {
                id,
                stage: stage(&mut e)?,
                x: x.saturating_mul(1000),
                z: z.saturating_mul(1000),
                reach_mm: e.need::<u32>("reach_m")?.saturating_mul(1000),
                strength_pct: e.need("strength_pct")?,
                goods: amounts(&mut e, "goods")?,
            };
            if x.unsigned_abs().max(z.unsigned_abs()) > 100_000 || clock.goods.is_empty() {
                return e.wrong("needs goods and a place in the world");
            }
            if !(1..=1000).contains(&clock.strength_pct) || !(1000..=10_000_000).contains(&clock.reach_mm) {
                return e.wrong("reach or strength is out of range");
            }
            let region: String = e.need("region")?;
            n.find(&e.at, "regions", &region)?;
            e.skip(&["name"]);
            e.done()?;
            clocks.push(clock);
        }

        let mut balance = BTreeMap::new();
        for (id, mut e) in each("balance") {
            let (value, low, high): (i64, i64, i64) = (e.need("value")?, e.need("min")?, e.need("max")?);
            if value < low || value > high {
                return e.wrong("value lies outside min and max");
            }
            e.skip(&["unit"]);
            e.done()?;
            balance.insert(id, value);
        }

        let hash = hash32(&hashed);
        Ok(Self {
            items,
            recipes,
            machines,
            transports,
            structures,
            resources,
            stages,
            unlocks,
            clocks,
            titles,
            balance,
            hash,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn folder(path: &str) -> std::path::PathBuf {
        Path::new(env!("CARGO_MANIFEST_DIR")).join("../..").join(path)
    }

    fn example() -> BTreeMap<String, Vec<u8>> {
        let mut files = BTreeMap::new();
        let root = folder("tools/content-format/example");
        files.insert("format.json".into(), std::fs::read(root.join("format.json")).unwrap());
        for kind in KINDS {
            for f in std::fs::read_dir(root.join(kind)).unwrap() {
                let f = f.unwrap();
                files.insert(format!("{kind}/{}", f.file_name().to_string_lossy()), std::fs::read(f.path()).unwrap());
            }
        }
        files
    }

    #[test]
    fn real_content_loads() {
        let c = Content::load(&folder("content/data")).unwrap();
        let bar = c.recipe(c.find_recipe("iron_bar").unwrap()).unwrap();
        assert_eq!(bar.ticks, 80);
        assert_eq!(bar.inputs, [(c.find_item("iron_ore").unwrap(), 3)]);
        assert!(c.machine(bar.machines[0]).unwrap().power_w > 0);
        assert_eq!(c.title("machines", bar.machines[0].0), "Smelting Hearth");
        assert_eq!(c.title("machines", u16::MAX), "");
        assert_eq!(c.item(ItemId(u16::MAX)).map(|i| &i.id), None);
        let engine = c.machine(c.find_machine("coal_engine").unwrap()).unwrap();
        assert!(engine.needs.iter().any(|(i, per_min)| *i == c.find_item("water").unwrap() && *per_min > 0));
        let merger = |id| c.transport(c.find_transport(id).unwrap()).unwrap().priority;
        assert_eq!((merger("merger"), merger("priority_merger")), (false, true));
        let first = &c.unlock(c.find_unlock("first_camp").unwrap()).unwrap().tasks;
        assert_eq!(first[0][0], Condition::Hold { item: c.find_item("oak_log").unwrap(), amount: 20 });
        assert_eq!(first.len(), 2);
        let clock = c.clock(c.find_clock("beacon_clock").unwrap()).unwrap();
        assert_eq!((c.clocks.len(), clock.x, clock.z, clock.reach_mm), (30, -544_000, 2_285_000, 350_000));
        let wall = c.structure(c.find_structure("palisade").unwrap()).unwrap();
        assert_eq!((wall.health, &wall.upkeep[..]), (1200, &[(c.find_item("timber_beam").unwrap(), 2)][..]));
        assert_eq!((c.balance["raid_pull_seconds"], c.balance["weapon_dealt_pct_royal"]), (90, 116));
        let splitter = c.transport(c.find_transport("splitter").unwrap()).unwrap();
        assert_eq!(splitter.ports.iter().filter(|p| p.flow == Flow::Out).count(), 3);
    }

    #[test]
    fn structures_have_solid_parts() {
        let c = Content::load(&folder("content/data")).unwrap();
        let get = |id| c.structure(c.find_structure(id).unwrap()).unwrap();
        assert!(get("timber_wall").boxes.is_empty());
        assert_eq!(get("timber_stairs").boxes.len(), 16);
        assert_eq!(get("timber_stairs").boxes[0], (Pos::new(-2000, 0, -2000), Pos::new(2000, 250, -1750)));
        assert_eq!(get("timber_door").boxes[1], (Pos::new(600, 0, -300), Pos::new(2000, 4000, 300)));
    }

    #[test]
    fn numbers_of_other_content_are_translated() {
        use ff_base::{Bad, Reader, Wire};
        let old = Content::from_files(&example()).unwrap();
        let mut files = example();
        let new_item = br#"[{"id": "apple", "name": "Apple", "form": "solid", "stack": 9, "stage": "settlement", "category": "x"}]"#;
        files.insert("items/more.json".into(), new_item.to_vec());
        let new = Content::from_files(&files).unwrap();
        let mut names = old.names();
        names.get_mut(&ItemId::KIND).unwrap().push("gone".into());
        let table = new.renumber(&names);
        let bar = old.find_item("iron_bar").unwrap();
        let read = |id: ItemId| ItemId::get(&mut Reader::renumbered(&id.to_bytes(), &table));
        assert_eq!(read(bar).ok(), new.find_item("iron_bar"));
        assert_ne!(read(bar), Ok(bar));
        assert_eq!(read(ItemId(old.items.len() as u16)), Err(Bad::Value));
        assert_eq!(read(ItemId(999)), Err(Bad::Value));
    }

    #[test]
    fn hash_depends_on_every_file() {
        let mut files = example();
        let before = Content::from_files(&files).unwrap().hash;
        files.get_mut("items/basics.json").unwrap().push(b'\n');
        assert_ne!(Content::from_files(&files).unwrap().hash, before);
    }

    #[test]
    fn a_lesson_has_at_most_32_tasks() {
        let with = |n: usize| {
            let mut files = example();
            let list = files.get_mut("unlocks/basics.json").unwrap();
            let task = r#"[{"kind": "hold", "item": "log", "amount": 1}]"#;
            let text = String::from_utf8(list.clone()).unwrap();
            let start = text.find("\"tasks\": [").unwrap();
            *list = format!("{}\"tasks\": [{}]}}]", &text[..start], vec![task; n].join(",")).into_bytes();
            Content::from_files(&files)
        };
        assert_eq!(with(32).unwrap().unlocks.iter().map(|u| u.tasks.len()).max(), Some(32));
        assert!(with(33).unwrap_err().contains("at most 32"));
    }

    #[test]
    fn mistakes_are_refused() {
        for (file, from, to, expected) in [
            ("recipes", "\"duration_ms\": 6000", "\"duration_ms\": 6010", "multiple of 50"),
            ("recipes", "\"duration_ms\": 6000", "\"duration_ms\": 6000.5", "duration_ms"),
            ("recipes", "\"name\"", "\"nam\"", "not a field"),
            ("recipes", "\"item\": \"log\"", "\"item\": \"logg\"", "logg is not in items"),
            (
                "recipes",
                "\"inputs\": [",
                "\"inputs\": [{\"item\": \"log\", \"amount\": 1}, {\"item\": \"log\", \"amount\": 1}, ",
                "log is named twice",
            ),
            ("recipes", "\"smelter\"", "\"smeltr\"", "smeltr is not in machines"),
            ("items", "\"id\": \"log\"", "\"id\": \"iron_ore\"", "exists twice"),
            ("items", "\"stack\": 100, ", "", "need a stack"),
            ("transports", "\"per_min\": 60", "\"per_min\": 70", "divide 1200"),
            ("machines", "\"kind\": \"crafter\"", "\"kind\": \"carfter\"", "carfter"),
            ("balance", "900000", "1", "outside"),
            ("structures", "\"to\": [-60, 400, 30]", "\"to\": [-60, 401, 30]", "reaches out"),
            ("structures", "\"to\": [-60, 400, 30]", "\"to\": [-200, 400, 30]", "empty"),
            ("structures", "\"to\": [-60, 400, 30]", "\"to\": [-60, 400, 30], \"turn\": 1", "turn"),
            ("unlocks", "\"kind\": \"hold\"", "\"kind\": \"own\"", "tasks"),
            ("unlocks", "\"amount\": 5}", "\"amount\": 0}", "0 is out of range"),
            ("unlocks", "\"from\": \"smelter\"", "\"from\": \"smeltr\"", "smeltr is not in machines"),
            ("unlocks", "[\"water_hammer\", \"chest\"]", "[]", "to is empty"),
            ("unlocks", "[\"water_hammer\", \"chest\"]", "[\"chest\", \"chest\"]", "twice"),
            ("unlocks", "\"amount\": 5}", "\"amount\": 1000001}", "1000001 is out of range"),
            ("unlocks", "\"tasks\": [", "\"tasks\": [[], ", "at most 32"),
            ("clocks", "\"strength_pct\": 10", "\"strength_pct\": 1001", "reach or strength"),
            ("clocks", "\"reach_m\": 300", "\"reach_m\": 10001", "reach or strength"),
            ("clocks", "[120, -40]", "[200000, -40]", "a place in the world"),
            ("clocks", "{\"item\": \"iron_bar\", \"amount\": 20}", "", "needs goods"),
            ("clocks", "\"reach_m\": 300", "\"reach_m\": 0", "reach or strength"),
            ("clocks", "[120, -40]", "[120, -400000]", "a place in the world"),
            ("clocks", "\"woodland\"", "\"moon\"", "moon is not in regions"),
        ] {
            let mut files = example();
            let (_, bytes) = files.iter_mut().find(|(n, _)| n.starts_with(file)).unwrap();
            let text = String::from_utf8(bytes.clone()).unwrap();
            assert!(text.contains(from), "{from}");
            *bytes = text.replacen(from, to, 1).into_bytes();
            let error = Content::from_files(&files).unwrap_err();
            assert!(error.contains(expected), "{expected}: {error}");
        }
    }
}
