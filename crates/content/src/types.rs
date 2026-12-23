use crate::*;
use ff_base::{wire_enum, Pos};
use std::collections::BTreeMap;

pub type Amounts = Vec<(ItemId, u32)>;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Form {
    Solid,
    Liquid,
    Gas,
}

#[derive(Clone, Debug)]
pub struct Item {
    pub id: String,
    pub name: String,
    pub form: Form,
    /// Pieces in one slot; 0 for liquids and gases.
    pub stack: u32,
    /// Of a liquid, 0xRRGGBB; otherwise 0.
    pub color: u32,
    pub stage: StageId,
    pub raw: bool,
    /// What the market pays for one piece; 0 = it doesn't take this.
    pub value: u32,
}

#[derive(Clone, Debug)]
pub struct Recipe {
    pub id: String,
    pub stage: StageId,
    /// In rising order.
    pub machines: Vec<MachineId>,
    pub inputs: Amounts,
    pub outputs: Amounts,
    pub ticks: u32,
    pub by_hand: bool,
    pub power_w: Option<u32>,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum PortKind {
    Belt,
    Pipe,
    Shaft,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Flow {
    In,
    Out,
    /// Only on what joins pipes.
    Both,
}

impl Flow {
    /// Whether a line from an exit to an entrance can begin or end here.
    pub fn fits(self, side: Self) -> bool {
        self == side || self == Self::Both
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Port {
    pub kind: PortKind,
    pub flow: Flow,
    /// From the middle of the floor, in millimetres, before turning.
    pub pos: Pos,
    /// One unit step out of the machine.
    pub out: Pos,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum MachineKind {
    Extractor,
    Crafter,
    Generator,
    Storage,
    PowerStorage,
    Special,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Source {
    Fuel,
    Water,
    Wind,
    Animal,
}

#[derive(Clone, Debug)]
pub struct Fuel {
    pub item: ItemId,
    pub ticks: u32,
    /// What is left of it. The factory doesn't make it yet.
    pub leaves: Vec<Leftover>,
}

/// `amount` of `item` after every `per_fuel` pieces that burnt.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Leftover {
    pub item: ItemId,
    pub amount: u32,
    pub per_fuel: u32,
}

/// A machine has one slot of each of these: tool, drive and mount.
pub const PART_SLOTS: usize = 3;
/// Then slots for speed parts, each of which raises the highest speed that can be set.
pub const BOOST_SLOTS: usize = 3;

/// A part for a slot. It gives something and takes something.
#[derive(Clone, Debug)]
pub struct SlotPart {
    pub item: ItemId,
    /// Below `PART_SLOTS`, or `PART_SLOTS` itself for a speed part.
    pub slot: u8,
    /// The machines that take it, each from which tier on.
    pub fits: Vec<(MachineId, u8)>,
    /// Of the machine without it.
    pub speed_pct: u32,
    pub power_pct: u32,
    /// Every so many runs one takes nothing. 0: never.
    pub free_run_every: u8,
    /// The speed setting can't go above this. 0: no limit.
    pub max_setting_pct: u32,
}

/// A better version of a machine that stands already. The first one in `Machine::tiers`
/// is the second tier, because the plain machine is the first.
#[derive(Clone, Debug)]
pub struct Tier {
    /// The name for people.
    pub name: String,
    pub stage: StageId,
    /// Of the plain machine; for a generator what it makes. Always more than the tier before.
    pub speed_pct: u32,
    /// Of the plain machine; for a generator the fuel and running supplies it uses.
    pub power_pct: u32,
    pub build_cost: Amounts,
    /// Has to be put in as well. Without it the machine works like one tier less.
    pub key_part: Option<ItemId>,
}

#[derive(Clone, Debug)]
pub struct Machine {
    pub id: String,
    pub kind: MachineKind,
    pub stage: StageId,
    /// Millimetres.
    pub size: Pos,
    pub ports: Vec<Port>,
    pub build_cost: Amounts,
    /// What it draws while working.
    pub power_w: u32,
    pub generates_w: u32,
    pub source: Option<Source>,
    pub fuels: Vec<Fuel>,
    /// A second supply such as water: item and amount per minute.
    pub needs: Amounts,
    pub extracts: Vec<ResourceId>,
    pub extract_per_min: u32,
    /// Speed and the power it takes, both in percent and rising, with 100 and 100 among
    /// them. In between it goes in straight lines. Empty: it has only one speed.
    pub speed_curve: Vec<(u32, u32)>,
    pub slots: u16,
    /// Room for one liquid, in litres.
    pub tank_l: u32,
    pub tiers: Vec<Tier>,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum TransportKind {
    Belt,
    Lift,
    Splitter,
    Merger,
    Sorter,
    Pipe,
    Pump,
    Shaft,
    Gearbox,
    Cart,
    Rail,
    Boat,
    /// An animal that a player rides.
    Mount,
    /// A cart that a player pushes.
    HandCart,
    /// Joins pipes.
    PipeCross,
    /// Carries a belt on: one way in, one way out. Makes a line as long as anybody likes.
    Post,
}

#[derive(Clone, Debug)]
pub struct Transport {
    pub id: String,
    pub kind: TransportKind,
    pub stage: StageId,
    pub build_cost: Amounts,
    /// One `build_cost` for each started piece of this length; 0 = once.
    pub cost_per_mm: u32,
    pub max_length_mm: u32,
    pub max_slope_pct: u32,
    /// Ticks between two items at full speed; 0 when it carries no items.
    pub gap_ticks: u32,
    pub max_power_w: u32,
    /// Of a sorter: how many items can be named for one exit.
    pub rules_per_exit: u32,
    /// Of what moves by itself; 0 for the rest.
    pub speed_mm_per_s: u32,
    /// Room for goods, in stacks.
    pub slots: u16,
    /// Prefers one of its sides.
    pub priority: bool,
    /// Junctions without ports in the data get the usual ones: see `load.rs`.
    pub ports: Vec<Port>,
    /// Millimetres; only junctions have a body of their own.
    pub size: Pos,
}

#[derive(Clone, Debug)]
pub struct Structure {
    pub id: String,
    pub stage: StageId,
    pub size: Pos,
    /// Lowest and highest corner of each solid part, from the middle of the floor and
    /// before turning. Empty: the whole size is one solid box.
    pub boxes: Vec<(Pos, Pos)>,
    /// What fills the opening of a door or gate while it is shut, measured like `boxes`.
    pub leaf: Option<(Pos, Pos)>,
    /// A ladder: who walks against it climbs it.
    pub climb: bool,
    pub build_cost: Amounts,
    pub health: u32,
    /// Pieces a day from the wall store, before the raid rules make them more or fewer.
    pub upkeep: Amounts,
}

#[derive(Clone, Debug)]
pub struct Resource {
    pub id: String,
    pub item: ItemId,
    /// Every region has it. The others lie in some regions only.
    pub basic: bool,
    pub purity_pct: Vec<u16>,
}

#[derive(Clone, Debug)]
pub struct Stage {
    pub id: String,
    pub order: u32,
    pub delivery: Amounts,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum How {
    Start,
    Milestone,
    Research,
    Found,
}

#[derive(Clone, Debug)]
pub struct Unlock {
    pub id: String,
    pub stage: StageId,
    pub how: How,
    pub order: u32,
    pub cost: Amounts,
    pub needs: Vec<UnlockId>,
    pub recipes: Vec<RecipeId>,
    pub machines: Vec<MachineId>,
    pub transports: Vec<TransportId>,
    pub structures: Vec<StructureId>,
    /// The tasks of its lesson, at most 32. Each is done when all its conditions are true
    /// at the same moment. New ones may only be added at the end, see `FORMAT.md`.
    pub tasks: Vec<Vec<Condition>>,
}

impl Unlock {
    /// Paid for with goods. The others are there from the start or found.
    pub fn is_bought(&self) -> bool {
        matches!(self.how, How::Milestone | How::Research)
    }
}

/// Something that has to be true before a task of a lesson counts as done.
#[derive(Clone, PartialEq, Eq, Debug)]
pub enum Condition {
    /// The team has so many in its bags and chests.
    Hold {
        item: ItemId,
        amount: u32,
    },
    /// Made since the lesson began, by hand or by a machine.
    Make {
        item: ItemId,
        amount: u32,
    },
    ByHand {
        item: ItemId,
        amount: u32,
    },
    Build {
        machine: MachineId,
        amount: u32,
    },
    /// Belts or shafts lead from one of these to one of those.
    Join {
        from: MachineId,
        to: Vec<MachineId>,
    },
    /// Runs since the lesson began.
    Run {
        machine: MachineId,
        recipe: RecipeId,
        runs: u32,
    },
    /// The item lies in such a machine.
    Feed {
        machine: MachineId,
        item: ItemId,
    },
}

/// A stopped guild clock in the world. A team mends it with `goods`; then it helps
/// everything within its reach.
#[derive(Clone, Debug)]
pub struct Clock {
    pub id: String,
    /// How far a team usually is when it can make the goods. Not a rule: goods from trade
    /// or an expedition mend it earlier.
    pub stage: StageId,
    /// Millimetres in the world. The height comes from the ground there.
    pub x: i32,
    pub z: i32,
    pub reach_mm: u32,
    pub strength_pct: u16,
    pub goods: Amounts,
}

wire_enum! {
    /// The craft a player has chosen. The numbers are in saves and messages.
    #[derive(Copy, PartialOrd, Ord, Hash)]
    pub enum Guild {
        1 Smiths {},
        2 Weavers {},
        3 Millwrights {},
        4 Carters {},
        5 Alchemists {},
    }
}

impl Guild {
    pub const ALL: [Self; 5] =
        [Self::Smiths {}, Self::Weavers {}, Self::Millwrights {}, Self::Carters {}, Self::Alchemists {}];

    /// The id in the content.
    pub fn id(self) -> &'static str {
        match self {
            Self::Smiths {} => "smiths",
            Self::Weavers {} => "weavers",
            Self::Millwrights {} => "millwrights",
            Self::Carters {} => "carters",
            Self::Alchemists {} => "alchemists",
        }
    }

    pub fn from_id(id: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|g| g.id() == id)
    }
}

/// What a guild gives. Only ever a gain: outside its craft nothing changes.
#[derive(Clone, Debug)]
pub struct GuildRules {
    pub guild: Guild,
    /// The machines of its craft, in rising order. One that such a player builds or tunes
    /// carries the craft.
    pub machines: Vec<MachineId>,
    /// Speed of its machines, in percent. 100: no change.
    pub speed_pct: u32,
    /// Force that its generators give, in percent, for the same fuel.
    pub force_pct: u32,
    /// Every so many runs of its machines one takes nothing. 0: never.
    pub free_run_every: u8,
    /// Every so many runs of a recipe with a by-product one gives its first product twice.
    /// 0: never.
    pub extra_run_every: u8,
    /// Room of the carts and saddlebags that this player builds, in percent.
    pub carry_pct: u32,
    /// Ticks between two goods on belts that this player lays, in percent; never below two.
    pub belt_gap_pct: u32,
    /// What this player makes faster by hand, in rising order, and how fast in percent.
    pub hand: Vec<ItemId>,
    pub hand_speed_pct: u32,
    /// What it takes out of the bag to change over to this guild from another.
    pub change_cost: Amounts,
}

impl GuildRules {
    pub fn has_machine(&self, machine: MachineId) -> bool {
        self.machines.binary_search(&machine).is_ok()
    }

    /// The gap of a belt of this craft, from the gap of its kind.
    pub fn belt_gap(&self, gap: u32) -> u32 {
        let less = u64::from(gap) * u64::from(self.belt_gap_pct) / 100;
        u32::try_from(less).unwrap_or(gap).max(2).min(gap)
    }

    /// The room of a cart of this craft, from the room of its kind.
    pub fn room(&self, slots: u16) -> u16 {
        u16::try_from(u32::from(slots) * self.carry_pct / 100).unwrap_or(u16::MAX).max(slots)
    }
}

/// Everything from the content folder. An id is the place in its list.
#[derive(Clone, Debug)]
pub struct Content {
    pub items: Vec<Item>,
    pub recipes: Vec<Recipe>,
    pub machines: Vec<Machine>,
    pub transports: Vec<Transport>,
    pub structures: Vec<Structure>,
    pub resources: Vec<Resource>,
    pub stages: Vec<Stage>,
    pub unlocks: Vec<Unlock>,
    pub clocks: Vec<Clock>,
    /// What a player can put into the slots of a machine, by item.
    pub parts: Vec<SlotPart>,
    /// What each guild gives, in the order of [`Guild`].
    pub guilds: Vec<GuildRules>,
    /// The names for people of each list, by the name of its folder. See `title`.
    pub titles: BTreeMap<&'static str, Vec<String>>,
    pub balance: BTreeMap<String, i64>,
    /// Over all files. Server and client must agree on it.
    pub hash: [u8; 32],
}

macro_rules! lookup {
    ($($list:ident, $one:ident, $find:ident, $id:ident, $t:ident;)*) => {
        impl Content {$(
            /// `None` for a number that doesn't exist, for example from a forged command.
            pub fn $one(&self, id: $id) -> Option<&$t> { self.$list.get(usize::from(id.0)) }
            pub fn $find(&self, name: &str) -> Option<$id> {
                self.$list.binary_search_by(|e| e.id.as_str().cmp(name)).ok().map(|i| $id(i as u16))
            }
        )*}
    };
}
impl Content {
    pub fn guild(&self, guild: Guild) -> Option<&GuildRules> {
        self.guilds.iter().find(|g| g.guild == guild)
    }

    pub fn part(&self, item: ItemId) -> Option<&SlotPart> {
        self.parts.binary_search_by_key(&item, |p| p.item).ok().map(|i| &self.parts[i])
    }
}
lookup! {
    items, item, find_item, ItemId, Item;
    recipes, recipe, find_recipe, RecipeId, Recipe;
    machines, machine, find_machine, MachineId, Machine;
    transports, transport, find_transport, TransportId, Transport;
    structures, structure, find_structure, StructureId, Structure;
    resources, resource, find_resource, ResourceId, Resource;
    stages, stage, find_stage, StageId, Stage;
    unlocks, unlock, find_unlock, UnlockId, Unlock;
    clocks, clock, find_clock, ClockId, Clock;
}

impl Content {
    /// The name for people of an entry, for example of `machines`. Empty when unknown.
    pub fn title(&self, list: &str, number: u16) -> &str {
        self.titles.get(list).and_then(|l| l.get(usize::from(number))).map_or("", |t| t)
    }

    /// The text ids behind the numbers, for the `names` section of a save.
    pub fn names(&self) -> BTreeMap<u8, Vec<String>> {
        macro_rules! ids {
            ($($id:ident $list:ident),*) => {
                BTreeMap::from([$(($id::KIND, self.$list.iter().map(|e| e.id.clone()).collect())),*])
            };
        }
        ids!(ItemId items, RecipeId recipes, MachineId machines, TransportId transports,
            StructureId structures, ResourceId resources, StageId stages, UnlockId unlocks, ClockId clocks)
    }

    /// How to read numbers that were written with the names `old`.
    pub fn renumber(&self, old: &BTreeMap<u8, Vec<String>>) -> ff_base::Renumber {
        let today = self.names();
        let find = |kind: &u8, name: &String| today.get(kind)?.binary_search(name).ok().map(|i| i as u16);
        ff_base::Renumber(old.iter().map(|(k, list)| (*k, list.iter().map(|n| find(k, n)).collect())).collect())
    }
}
