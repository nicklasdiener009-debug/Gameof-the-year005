//! Single rules, each in a factory small enough to check by hand.

mod common;

use common::{assert_conserved, content, port};
use ff_api::*;
use ff_content::*;
use ff_factory::Factory;

struct Lab {
    c: Content,
    f: Factory,
}

impl Lab {
    fn new() -> Self {
        let c = content();
        Self { f: Factory::new(&c, 1), c }
    }
    fn item(&self, name: &str) -> ItemId {
        self.c.find_item(name).unwrap()
    }
    fn try_change(&mut self, change: SiteChange) -> Result<Vec<Stack>, Refusal> {
        self.f.change(&self.c, SiteId(0), &change)
    }
    fn change(&mut self, change: SiteChange) -> Vec<Stack> {
        self.try_change(change.clone()).unwrap_or_else(|e| panic!("{change:?}: {e:?}"))
    }
    fn machine(&mut self, e: u32, name: &str) {
        let kind = self.c.find_machine(name).unwrap();
        self.change(SiteChange::AddMachine { entity: EntityId(e), kind, deposit: None });
    }
    fn extractor(&mut self, e: u32, name: &str, item: &str, purity_pct: u16) -> Result<Vec<Stack>, Refusal> {
        let deposit = Some(Deposit { item: self.item(item), purity_pct });
        self.try_change(SiteChange::AddMachine {
            entity: EntityId(e),
            kind: self.c.find_machine(name).unwrap(),
            deposit,
        })
    }
    fn junction(&mut self, e: u32, name: &str) -> Result<Vec<Stack>, Refusal> {
        self.try_change(SiteChange::AddJunction { entity: EntityId(e), kind: self.c.find_transport(name).unwrap() })
    }
    fn recipe(&mut self, e: u32, name: &str) -> Result<Vec<Stack>, Refusal> {
        let recipe = Some(self.c.find_recipe(name).unwrap());
        self.try_change(SiteChange::SetRecipe { entity: EntityId(e), recipe })
    }
    fn belt(&mut self, e: u32, from: (u32, u8), to: (u32, u8), travel: u32, gap: u32) -> Result<Vec<Stack>, Refusal> {
        let kind = self.c.find_transport("belt_1").unwrap();
        let (from, to) = (port(from.0, from.1), port(to.0, to.1));
        self.try_change(SiteChange::AddBelt { entity: EntityId(e), kind, from, to, travel, gap })
    }
    fn shaft(&mut self, e: u32, a: (u32, u8), b: (u32, u8)) -> Result<Vec<Stack>, Refusal> {
        let kind = self.c.find_transport("shaft_1").unwrap();
        let (a, b) = (port(a.0, a.1), port(b.0, b.1));
        self.try_change(SiteChange::AddShaft { entity: EntityId(e), kind, a, b })
    }
    fn put(&mut self, e: u32, item: &str, amount: u32) -> Result<Vec<Stack>, Refusal> {
        let item = self.item(item);
        self.try_change(SiteChange::Put { entity: EntityId(e), item, amount })
    }
    fn take(&mut self, e: u32, item: &str, amount: u32) -> Result<Vec<Stack>, Refusal> {
        let item = self.item(item);
        self.try_change(SiteChange::Take { entity: EntityId(e), item, amount })
    }
    fn run(&mut self, ticks: u32) {
        (0..ticks).for_each(|_| self.f.tick(&self.c));
    }
    fn count(&self, e: u32, item: &str) -> u32 {
        let item = self.item(item);
        self.f.view(&self.c, EntityId(e)).unwrap().inside.iter().find(|s| s.item == item).map_or(0, |s| s.amount)
    }
    fn pct(&self, e: u32) -> u8 {
        self.f.view(&self.c, EntityId(e)).unwrap().power_pct
    }
    fn progress(&self, e: u32) -> Option<u16> {
        self.f.view(&self.c, EntityId(e)).unwrap().progress
    }
}

#[test]
fn extraction_is_exact_over_time() {
    // 50 per minute at 77%: 38.5 items in 1200 ticks, one every 31.17 ticks.
    let mut l = Lab::new();
    l.extractor(1, "mine_head_1", "iron_ore", 77).unwrap();
    l.machine(2, "water_wheel");
    l.shaft(3, (1, 1), (2, 0)).unwrap();
    let mut got = 0;
    for minutes in 1..=40 {
        l.run(1200);
        let n = l.count(1, "iron_ore");
        l.take(1, "iron_ore", n).unwrap();
        got += n;
        // The first tick only starts the machine.
        assert_eq!(u64::from(got), (minutes * 1200 - 1) * 50 * 77 / 120_000, "after {minutes} minutes");
    }
    // The output is limited, and the machine starts again when somebody empties it.
    l.run(20_000);
    let stack = l.c.item(l.item("iron_ore")).unwrap().stack;
    assert_eq!(l.count(1, "iron_ore"), stack);
    assert_eq!(l.progress(1), Some(1000));
    l.take(1, "iron_ore", stack).unwrap();
    l.run(100);
    assert!((3..=5).contains(&l.count(1, "iron_ore")));
    assert_conserved(&l.f, "at the end");
}

#[test]
fn a_crafter_works_at_the_speed_of_its_recipe() {
    let mut l = Lab::new();
    l.machine(1, "hearth");
    l.machine(2, "water_wheel");
    l.recipe(1, "iron_bar").unwrap();
    l.put(1, "iron_ore", 7).unwrap();
    // No network: nothing starts.
    l.run(100);
    assert_eq!((l.progress(1), l.pct(1), l.count(1, "iron_ore")), (None, 0, 7));
    l.shaft(3, (1, 2), (2, 0)).unwrap();
    l.run(1);
    assert_eq!((l.progress(1), l.pct(1), l.count(1, "iron_ore")), (Some(0), 100, 4));
    l.run(40);
    assert_eq!(l.progress(1), Some(500));
    // The run being worked on is in `contents`, not in `view`.
    let iron = l.item("iron_ore");
    assert_eq!(l.f.contents(&l.c, EntityId(1)), [Stack { item: iron, amount: 7 }]);
    l.run(39);
    assert_eq!(l.count(1, "iron_bar"), 0);
    l.run(1);
    assert_eq!((l.count(1, "iron_bar"), l.count(1, "iron_ore")), (2, 1));
    l.run(80);
    assert_eq!((l.count(1, "iron_bar"), l.count(1, "iron_ore"), l.progress(1)), (4, 1, None));
    let bar = l.item("iron_bar");
    let mut all = vec![Stack { item: iron, amount: 1 }, Stack { item: bar, amount: 4 }];
    all.sort();
    assert_eq!(l.recipe(1, "copper_bar").unwrap(), all);
    assert_conserved(&l.f, "at the end");
}

#[test]
fn too_little_power_slows_down_and_then_stops() {
    // A water wheel gives 40 kW. Joiner's benches draw 12 kW, two gearboxes hold 5 of them.
    let mut l = Lab::new();
    let wheel = l.c.machine(l.c.find_machine("water_wheel").unwrap()).unwrap().generates_w;
    l.machine(1, "water_wheel");
    let mut free = vec![(1, 0)];
    let mut watts = 0;
    let mut slowest = 100;
    for i in 0..20 {
        let (gear, bench, line) = (100 + i, 200 + i, 300 + 2 * i);
        l.junction(gear, "gearbox_1").unwrap();
        l.shaft(line, free.pop().unwrap(), (gear, 0)).unwrap();
        free.push((gear, 1));
        l.machine(bench, "joiner_bench");
        l.recipe(bench, "mortar").unwrap();
        l.put(bench, "quicklime", 40).unwrap();
        l.put(bench, "sand", 50).unwrap();
        l.shaft(line + 1, (gear, 2), (bench, 3)).unwrap();
        watts += 12_000;
        l.run(21);
        let pct = wheel * 100 / watts;
        let pct = if pct < 20 { 0 } else { pct.min(100) } as u8;
        assert_eq!(l.pct(bench), pct, "{} benches", i + 1);
        slowest = slowest.min(pct);
    }
    assert_eq!(slowest, 0);
    // At a standstill nothing moves, but what was begun is not lost.
    let before = l.progress(200);
    l.run(500);
    assert_eq!((l.progress(200), before.is_some()), (before, true));
    // Switching off 17 benches gives the others full power again.
    for i in 3..20 {
        l.change(SiteChange::SetSwitch { entity: EntityId(200 + i), on: false });
    }
    let stopped = l.progress(219);
    l.run(60);
    assert_eq!((l.pct(200), l.progress(219)), (100, stopped));
    assert_ne!(l.progress(200), before);
}

#[test]
fn a_cut_shaft_stops_at_once() {
    let mut l = Lab::new();
    l.machine(1, "water_wheel");
    l.machine(2, "hearth");
    l.recipe(2, "iron_bar").unwrap();
    l.put(2, "iron_ore", 30).unwrap();
    l.shaft(3, (1, 0), (2, 2)).unwrap();
    l.run(30);
    let progress = l.progress(2);
    l.change(SiteChange::Remove { entity: EntityId(3) });
    l.run(10);
    assert_eq!((l.pct(2), l.progress(2)), (0, progress));
    l.shaft(4, (1, 0), (2, 2)).unwrap();
    l.run(10);
    assert!(l.pct(2) == 100 && l.progress(2) > progress);
}

#[test]
fn fuel_burns_only_while_somebody_draws_power() {
    let mut l = Lab::new();
    l.machine(1, "horse_mill");
    l.machine(2, "hearth");
    l.recipe(2, "iron_bar").unwrap();
    l.shaft(3, (1, 1), (2, 2)).unwrap();
    l.put(1, "barley", 3).unwrap();
    assert_eq!(l.put(1, "iron_ore", 1), Err(Refusal::NotPossibleHere {}));
    l.run(2000);
    assert_eq!((l.count(1, "barley"), l.pct(1)), (3, 100));
    // Ten bars take 5 runs of 80 ticks; a barley lasts 120 ticks.
    l.put(2, "iron_ore", 15).unwrap();
    l.run(2000);
    let burnt = l.f.flows()[&l.item("barley")].burnt;
    assert_eq!(l.count(2, "iron_bar"), if burnt == 3 { 8 } else { 10 }, "{burnt} burnt");
    assert!(burnt == 3 || burnt == 4, "{burnt}");
    assert_conserved(&l.f, "at the end");
}

#[test]
fn outputs_go_to_the_ports_in_turn() {
    // The mill has two ways out: fibre goes to the first, chaff to the second.
    let mut l = Lab::new();
    l.machine(1, "mill");
    l.machine(2, "water_wheel");
    l.shaft(3, (1, 3), (2, 0)).unwrap();
    l.recipe(1, "flax_fibre").unwrap();
    l.put(1, "flax", 50).unwrap();
    for (chest, out) in [(4, 1), (5, 2)] {
        l.machine(chest, "chest");
        l.belt(chest + 10, (1, out), (chest, 0), 10, 10).unwrap();
    }
    l.run(3000);
    assert_eq!((l.count(4, "flax_fibre"), l.count(4, "chaff")), (40, 0));
    assert_eq!((l.count(5, "flax_fibre"), l.count(5, "chaff")), (0, 20));
}

#[test]
fn chests_hold_their_slots_and_give_the_lowest_item_first() {
    let mut l = Lab::new();
    l.machine(1, "chest");
    let stack = l.c.item(l.item("plank")).unwrap().stack;
    assert_eq!(l.put(1, "plank", 20 * stack + 1), Err(Refusal::NoRoom {}));
    l.put(1, "plank", 19 * stack + 1).unwrap();
    assert_eq!(l.put(1, "iron_ore", 1), Err(Refusal::NoRoom {}));
    l.put(1, "plank", stack - 1).unwrap();
    l.take(1, "plank", 19 * stack).unwrap();
    l.put(1, "iron_ore", 3).unwrap();
    assert_eq!(l.take(1, "iron_ore", 4), Err(Refusal::NotEnoughItems {}));
    l.machine(2, "chest");
    l.belt(3, (1, 1), (2, 0), 200, 5).unwrap();
    l.run(40);
    let mut first = [l.item("plank"), l.item("iron_ore")];
    first.sort();
    let on_belt: Vec<_> = l.f.belt_items(EntityId(3)).iter().map(|i| i.0).collect();
    assert_eq!(on_belt[..3], [first[0]; 3]);
    let back = l.change(SiteChange::Remove { entity: EntityId(3) });
    assert_eq!(back.iter().map(|s| s.amount).sum::<u32>(), 8);
    assert!(!l.f.port_used(port(1, 1)));
}

#[test]
fn splitters_and_mergers_take_turns() {
    let mut l = Lab::new();
    for chest in [1, 2, 3, 4, 5] {
        l.machine(chest, "chest");
    }
    l.junction(10, "splitter").unwrap();
    l.junction(11, "merger").unwrap();
    l.put(1, "plank", 90).unwrap();
    l.belt(20, (1, 1), (10, 0), 5, 1).unwrap();
    l.belt(21, (10, 1), (2, 0), 5, 1).unwrap();
    l.belt(22, (10, 2), (3, 0), 5, 1).unwrap();
    l.belt(23, (10, 3), (4, 0), 5, 1).unwrap();
    l.run(200);
    assert_eq!([2, 3, 4].map(|e| l.count(e, "plank")), [30, 30, 30]);
    l.belt(24, (2, 1), (11, 1), 5, 1).unwrap();
    l.belt(25, (3, 1), (11, 2), 5, 1).unwrap();
    l.belt(26, (4, 1), (11, 3), 5, 1).unwrap();
    l.belt(27, (11, 0), (5, 0), 5, 1).unwrap();
    l.run(50);
    let left = [2, 3, 4].map(|e| l.count(e, "plank"));
    assert!(left[0].abs_diff(left[2]) <= 1 && left[0].abs_diff(left[1]) <= 1, "{left:?}");
    l.run(200);
    assert_eq!(l.count(5, "plank"), 90);
}

#[test]
fn a_belt_waits_with_an_item_nobody_needs() {
    let mut l = Lab::new();
    l.machine(1, "chest");
    l.machine(2, "hearth");
    l.recipe(2, "iron_bar").unwrap();
    l.put(1, "copper_ore", 5).unwrap();
    l.belt(3, (1, 1), (2, 0), 40, 20).unwrap();
    l.run(300);
    assert_eq!(l.f.belt_items(EntityId(3)).iter().map(|i| i.1).collect::<Vec<_>>(), [40, 20, 0]);
    l.recipe(2, "copper_bar").unwrap();
    l.run(300);
    // All arrive: a belt fills up to two runs, 6 pieces.
    assert_eq!(l.count(2, "copper_ore"), 5);
    l.put(1, "copper_ore", 50).unwrap();
    l.run(300);
    assert_eq!(l.count(2, "copper_ore"), 6);
    l.put(2, "copper_ore", 20).unwrap();
    assert_eq!(l.count(2, "copper_ore"), 26);
}

#[test]
fn nonsense_is_refused() {
    use Refusal::*;
    let mut l = Lab::new();
    l.machine(1, "chest");
    l.machine(2, "chest");
    l.machine(3, "hearth");
    l.junction(4, "gearbox_1").unwrap();
    assert_eq!(l.belt(9, (1, 1), (2, 0), 10, 0), Err(Invalid {}));
    assert_eq!(l.belt(9, (1, 1), (2, 0), 9, 10), Err(Invalid {}));
    assert_eq!(l.belt(9, (1, 1), (2, 0), 100_001, 10), Err(Invalid {}));
    assert_eq!(l.belt(9, (1, 0), (2, 0), 10, 10), Err(WrongPort {}));
    assert_eq!(l.belt(9, (1, 1), (2, 1), 10, 10), Err(WrongPort {}));
    assert_eq!(l.belt(9, (1, 7), (2, 0), 10, 10), Err(WrongPort {}));
    assert_eq!(l.belt(9, (1, 1), (3, 2), 10, 10), Err(WrongPort {}));
    assert_eq!(l.belt(9, (1, 1), (77, 0), 10, 10), Err(NoSuchThing {}));
    assert_eq!(l.belt(2, (1, 1), (2, 0), 10, 10), Err(Invalid {}));
    l.belt(5, (1, 1), (2, 0), 100_000, 1).unwrap();
    assert_eq!(l.belt(9, (1, 1), (3, 0), 10, 10), Err(PortTaken {}));
    assert_eq!(l.belt(9, (5, 0), (3, 0), 10, 10), Err(WrongPort {}));
    assert_eq!(l.try_change(SiteChange::Remove { entity: EntityId(1) }), Err(PortTaken {}));
    assert_eq!(l.shaft(9, (4, 0), (4, 0)), Err(WrongPort {}));
    assert_eq!(l.shaft(9, (4, 0), (1, 0)), Err(WrongPort {}));
    l.shaft(6, (4, 0), (3, 2)).unwrap();
    assert_eq!(l.shaft(9, (4, 0), (4, 1)), Err(PortTaken {}));
    assert_eq!(l.try_change(SiteChange::Remove { entity: EntityId(3) }), Err(PortTaken {}));
    assert_eq!(l.put(1, "plank", 0), Err(Invalid {}));
    assert_eq!(l.take(1, "plank", 0), Err(Invalid {}));
    assert_eq!(l.put(1, "water", 1), Err(NotPossibleHere {}));
    assert_eq!(l.put(3, "plank", 1), Err(NotPossibleHere {}));
    assert_eq!(l.put(5, "plank", 1), Err(NotPossibleHere {}));
    assert_eq!(l.recipe(3, "plank"), Err(NotPossibleHere {}));
    assert_eq!(l.recipe(1, "plank"), Err(NotPossibleHere {}));
    assert_eq!(l.recipe(77, "plank"), Err(NoSuchThing {}));
    let unknown = SiteChange::SetRecipe { entity: EntityId(3), recipe: Some(RecipeId(u16::MAX)) };
    assert_eq!(l.try_change(unknown), Err(NoSuchThing {}));
    assert_eq!(l.extractor(9, "mine_head_1", "oak_log", 100), Err(NotPossibleHere {}));
    assert_eq!(l.extractor(9, "mine_head_1", "iron_ore", 0), Err(Invalid {}));
    assert_eq!(l.extractor(9, "mine_head_1", "iron_ore", u16::MAX), Err(Invalid {}));
    assert_eq!(l.extractor(9, "chest", "iron_ore", 100), Err(Invalid {}));
    assert_eq!(l.junction(9, "sorter"), Err(NotPossibleHere {}));
    assert_eq!(l.junction(9, "belt_1"), Err(NotPossibleHere {}));
}

#[test]
fn recipes_with_liquids_have_to_wait() {
    let mut l = Lab::new();
    let c = l.c.clone();
    let liquid = |list: &Amounts| list.iter().any(|(i, _)| c.item(*i).unwrap().form != Form::Solid);
    let mut tried = 0;
    for r in c.recipes.iter().filter(|r| liquid(&r.inputs) || liquid(&r.outputs)) {
        tried += 1;
        let kind = r.machines[0];
        l.change(SiteChange::AddMachine { entity: EntityId(tried), kind, deposit: None });
        assert_eq!(l.recipe(tried, &r.id), Err(Refusal::NotPossibleHere {}), "{}", r.id);
    }
    assert!(tried > 0);
}
