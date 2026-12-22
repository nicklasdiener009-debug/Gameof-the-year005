//! What players of factory games take for granted. The reasons are in
//! docs/plan/FACTORY-RULES.md. A change that breaks one of these changes how the game feels.

mod common;

use common::{assert_conserved, content, port};
use ff_api::*;
use ff_content::*;
use ff_factory::Factory;

const MINUTE: u32 = 1200;

struct Yard {
    c: Content,
    f: Factory,
    lines: u32,
}

impl Yard {
    fn new() -> Self {
        let c = content();
        Self { f: Factory::new(&c, 1), c, lines: 1000 }
    }
    fn change(&mut self, change: SiteChange) {
        self.f.change(&self.c, SiteId(0), &change).unwrap_or_else(|e| panic!("{change:?}: {e:?}"));
    }
    fn item(&self, name: &str) -> ItemId {
        self.c.find_item(name).unwrap()
    }
    fn machine(&mut self, e: u32, name: &str) {
        let kind = self.c.find_machine(name).unwrap();
        self.change(SiteChange::AddMachine { entity: EntityId(e), kind, deposit: None });
    }
    fn junction(&mut self, e: u32, name: &str) {
        let kind = self.c.find_transport(name).unwrap();
        self.change(SiteChange::AddJunction { entity: EntityId(e), kind });
    }
    /// A crafter with its own water wheel.
    fn crafter(&mut self, e: u32, machine: &str, recipe: &str) {
        self.machine(e, machine);
        self.machine(e + 500, "water_wheel");
        let recipe = Some(self.c.find_recipe(recipe).unwrap());
        self.change(SiteChange::SetRecipe { entity: EntityId(e), recipe });
        let ports = &self.c.machine(self.c.find_machine(machine).unwrap()).unwrap().ports;
        let drive = ports.iter().position(|p| p.kind == PortKind::Shaft).unwrap();
        let kind = self.c.find_transport("shaft_1").unwrap();
        self.lines += 1;
        let (a, b) = (port(e + 500, 0), port(e, drive as u8));
        self.change(SiteChange::AddShaft { entity: EntityId(self.lines), kind, a, b });
    }
    /// A belt of this kind at its own speed, `places` items long.
    fn belt(&mut self, name: &str, from: (u32, u8), to: (u32, u8), places: u32) -> u32 {
        let kind = self.c.find_transport(name).unwrap();
        let gap = self.c.transport(kind).unwrap().gap_ticks;
        self.lines += 1;
        let (from, to) = (port(from.0, from.1), port(to.0, to.1));
        self.change(SiteChange::AddBelt { entity: EntityId(self.lines), kind, from, to, travel: places * gap, gap });
        self.lines
    }
    fn gap(&self, transport: &str) -> u32 {
        self.c.transport(self.c.find_transport(transport).unwrap()).unwrap().gap_ticks
    }
    fn per_min(&self, transport: &str) -> u32 {
        MINUTE / self.gap(transport)
    }
    fn put(&mut self, e: u32, item: &str, amount: u32) {
        let item = self.item(item);
        self.change(SiteChange::Put { entity: EntityId(e), item, amount });
    }
    fn take_all(&mut self, e: u32, item: &str) -> u32 {
        let (amount, item) = (self.count(e, item), self.item(item));
        if amount > 0 {
            self.change(SiteChange::Take { entity: EntityId(e), item, amount });
        }
        amount
    }
    /// A chest that never takes anything: every place holds something else.
    fn full_chest(&mut self, e: u32) {
        self.machine(e, "chest");
        self.put(e, "clay", 20 * self.c.item(self.item("clay")).unwrap().stack);
    }
    fn run(&mut self, ticks: u32) {
        (0..ticks).for_each(|_| self.f.tick(&self.c));
    }
    fn count(&self, e: u32, item: &str) -> u32 {
        let item = self.item(item);
        self.f.view(&self.c, EntityId(e)).unwrap().inside.iter().find(|s| s.item == item).map_or(0, |s| s.amount)
    }
    fn made(&self, item: &str) -> u64 {
        self.f.flows().get(&self.item(item)).map_or(0, |f| f.made)
    }
    fn places(&self, belt: u32) -> Vec<u32> {
        self.f.belt_items(EntityId(belt)).iter().map(|i| i.1).collect()
    }
}

#[test]
fn every_belt_and_lift_carries_what_the_content_says() {
    let c = content();
    let mut seen = vec![];
    for t in c.transports.iter().filter(|t| matches!(t.kind, TransportKind::Belt | TransportKind::Lift)) {
        let per_min = MINUTE / t.gap_ticks;
        seen.push(per_min);
        // Straight from chest to chest, and through a splitter and a merger.
        for through in [false, true] {
            let mut y = Yard::new();
            y.machine(1, "storehouse");
            y.machine(2, "storehouse");
            y.put(1, "plank", 5000);
            if through {
                y.junction(3, "splitter");
                y.junction(4, "merger");
                y.belt(&t.id, (1, 2), (3, 0), 7);
                for i in 1..=3 {
                    y.belt(&t.id, (3, i), (4, i), 4);
                }
                y.belt(&t.id, (4, 0), (2, 0), 5);
            } else {
                y.belt(&t.id, (1, 2), (2, 0), 7);
            }
            y.run(40 * t.gap_ticks);
            y.take_all(2, "plank");
            for minute in 0..3 {
                y.run(MINUTE);
                assert_eq!(y.take_all(2, "plank"), per_min, "{} minute {minute}, junctions {through}", t.id);
            }
        }
    }
    seen.sort_unstable();
    seen.dedup();
    assert_eq!(seen.len(), 6, "{seen:?}");
}

#[test]
fn a_blocked_belt_fills_up_with_items_touching() {
    let mut y = Yard::new();
    y.machine(1, "chest");
    y.full_chest(2);
    y.put(1, "plank", 100);
    let gap = y.gap("belt_2");
    let belt = y.belt("belt_2", (1, 1), (2, 0), 12);
    y.run(MINUTE);
    let standing: Vec<u32> = (0..=12).rev().map(|i| i * gap).collect();
    assert_eq!(y.places(belt), standing);
    assert_eq!(y.count(1, "plank"), 100 - 13);
    y.run(MINUTE);
    assert_eq!(y.places(belt), standing);
    // Once there is room, the whole queue moves on at the speed of the belt.
    y.take_all(2, "clay");
    y.run(1 + 30 * gap);
    assert!(y.count(2, "plank").abs_diff(30) <= 1, "{}", y.count(2, "plank"));
    let moving = y.places(belt);
    assert!(moving.windows(2).all(|p| p[0] - p[1] == gap), "{moving:?}");
}

#[test]
fn a_splitter_shares_evenly_and_passes_over_a_blocked_exit() {
    // Exits in use, of those the blocked ones.
    for (exits, blocked) in [(1..=2, 0), (1..=3, 0), (1..=3, 1), (1..=3, 2), (1..=3, 3)] {
        let mut y = Yard::new();
        y.machine(1, "storehouse");
        y.junction(10, "splitter");
        y.put(1, "plank", 3000);
        y.belt("belt_3", (1, 2), (10, 0), 10);
        let open: Vec<u32> = exits.clone().filter(|e| e != &blocked).collect();
        for e in exits {
            if e == blocked {
                y.full_chest(20 + e);
            } else {
                y.machine(20 + e, "chest");
            }
            y.belt("belt_3", (10, e as u8), (20 + e, 0), 5);
        }
        // Until the blocked exit has filled up; then two minutes.
        y.run(MINUTE);
        for e in &open {
            y.take_all(20 + e, "plank");
        }
        y.run(2 * MINUTE);
        let got: Vec<u32> = open.iter().map(|e| y.count(20 + e, "plank")).collect();
        assert_eq!(got.iter().sum::<u32>(), 2 * y.per_min("belt_3"), "blocked {blocked}: {got:?}");
        assert!(got.iter().max().unwrap() - got.iter().min().unwrap() <= 1, "blocked {blocked}: {got:?}");
    }
}

#[test]
fn what_a_slow_exit_leaves_goes_to_the_others() {
    let mut y = Yard::new();
    for e in [1, 2, 3] {
        y.machine(e, "storehouse");
    }
    y.junction(10, "splitter");
    y.put(1, "plank", 3000);
    y.belt("belt_3", (1, 2), (10, 0), 10);
    y.belt("belt_1", (10, 1), (2, 0), 5);
    y.belt("belt_3", (10, 2), (3, 0), 5);
    y.run(MINUTE);
    y.take_all(2, "plank");
    y.take_all(3, "plank");
    y.run(2 * MINUTE);
    // A splitter holds nothing, so the slow exit gets the first plank that arrives once
    // it is free again.
    let (slow, fast) = (y.gap("belt_1"), y.gap("belt_3"));
    let every = slow.next_multiple_of(fast);
    assert!(every > fast);
    let (all, few) = (2 * MINUTE / fast, 2 * MINUTE / every);
    assert_eq!((y.count(2, "plank"), y.count(3, "plank")), (few, all - few));
}

#[test]
fn a_merger_takes_turns_and_skips_empty_entrances() {
    let goods = ["plank", "iron_ore", "limestone"];
    for full in [3, 2] {
        let mut y = Yard::new();
        y.junction(10, "merger");
        y.machine(20, "storehouse");
        for (i, item) in (1..).zip(goods) {
            y.machine(i, "chest");
            if i <= full {
                y.put(i, item, 1000);
            }
            // Belts of different speed have the same right.
            y.belt(["belt_3", "belt_2", "belt_4"][i as usize - 1], (i, 1), (10, i as u8), 5);
        }
        y.belt("belt_2", (10, 0), (20, 0), 5);
        y.run(MINUTE);
        for item in goods {
            y.take_all(20, item);
        }
        y.run(3 * MINUTE);
        let got: Vec<u32> = goods[..full as usize].iter().map(|i| y.count(20, i)).collect();
        assert_eq!(got.iter().sum::<u32>(), 3 * y.per_min("belt_2"), "{got:?}");
        assert!(got.iter().max().unwrap() - got.iter().min().unwrap() <= 1, "{got:?}");
    }
}

#[test]
fn a_machine_stops_when_its_output_is_full_and_starts_again_by_itself() {
    let mut y = Yard::new();
    y.crafter(1, "hearth", "iron_bar");
    y.machine(2, "storehouse");
    y.put(2, "iron_ore", 2000);
    let belt = y.belt("belt_2", (2, 2), (1, 0), 6);
    y.run(6 * MINUTE);
    let stack = y.c.item(y.item("iron_bar")).unwrap().stack;
    let (bars, waiting) = (y.count(1, "iron_bar"), y.places(belt));
    assert!(bars <= stack && bars + 2 > stack, "{bars} of {stack}");
    // The stop reaches back along the belt, and nothing is lost or made meanwhile.
    assert_eq!(waiting.len(), 7);
    let made = y.made("iron_bar");
    y.run(2 * MINUTE);
    assert_eq!((y.made("iron_bar"), y.count(1, "iron_bar")), (made, bars));
    y.take_all(1, "iron_bar");
    y.run(MINUTE);
    // One run was waiting and is handed over at once; 30 bars a minute from there.
    assert!((30..=34).contains(&y.count(1, "iron_bar")), "{}", y.count(1, "iron_bar"));
    assert_conserved(&y.f, "at the end");
}

#[test]
fn uneven_recipes_keep_a_steady_rate() {
    // Amounts that don't divide each other, belts that bring more than enough.
    for (machine, recipe, inputs, output) in [
        ("hearth", "iron_bar", vec!["iron_ore"], "iron_bar"),
        ("kiln", "brick", vec!["wet_brick", "charcoal"], "brick"),
        ("joiner_bench", "mortar", vec!["quicklime", "sand"], "mortar"),
    ] {
        let mut y = Yard::new();
        y.crafter(1, machine, recipe);
        for (i, item) in (0..).zip(&inputs) {
            y.machine(10 + i, "storehouse");
            y.put(10 + i, item, 3000);
            y.belt("belt_2", (10 + i, 2), (1, i as u8), 9);
        }
        y.machine(20, "storehouse");
        y.belt("belt_2", (1, inputs.len() as u8), (20, 0), 3);
        y.run(MINUTE);
        let r = y.c.recipe(y.c.find_recipe(recipe).unwrap()).unwrap();
        let (ticks, per_run) = (r.ticks, r.outputs[0].1);
        // As many runs as fit into the time, to the tick, without a pause between them.
        let start = y.made(output);
        for minutes in 1..=10 {
            y.run(MINUTE);
            let runs = (y.made(output) - start) / u64::from(per_run);
            assert!(runs.abs_diff(u64::from(minutes * MINUTE / ticks)) <= 1, "{recipe}: {runs} in {minutes} minutes");
        }
    }
}

#[test]
fn a_starved_machine_uses_all_that_the_belt_brings() {
    // One slow belt for two hearths that together want more: all of it becomes bars,
    // however it is shared.
    let mut y = Yard::new();
    y.machine(1, "storehouse");
    y.put(1, "iron_ore", 3000);
    y.junction(2, "splitter");
    y.belt("belt_1", (1, 2), (2, 0), 5);
    for (i, e) in [(1, 11), (2, 12)] {
        y.crafter(e, "hearth", "iron_bar");
        y.belt("belt_1", (2, i), (e, 0), 5);
        y.machine(e + 10, "chest");
        y.belt("belt_1", (e, 1), (e + 10, 0), 5);
    }
    let r = y.c.recipe(y.c.find_recipe("iron_bar").unwrap()).unwrap();
    let (ore, bars, ticks) = (r.inputs[0].1, r.outputs[0].1, r.ticks);
    let brought = y.per_min("belt_1");
    assert!(2 * ore * MINUTE / ticks > brought);
    y.run(2 * MINUTE);
    let start = y.made("iron_bar");
    y.run(10 * MINUTE);
    let made = y.made("iron_bar") - start;
    assert!(made.abs_diff(u64::from(10 * brought * bars / ore)) <= 4, "{made}");
}
