//! What players of factory games take for granted. The reasons are in
//! docs/plan/FACTORY-RULES.md. A change that breaks one of these changes how the game feels.

mod common;

use common::{assert_conserved, content, port};
use ff_api::*;
use ff_content::*;
use ff_factory::{Factory, Seen, State};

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
        self.change(SiteChange::AddMachine { entity: EntityId(e), kind, deposit: None, team: TeamId(0) });
    }
    fn junction(&mut self, e: u32, name: &str) {
        let kind = self.c.find_transport(name).unwrap();
        self.change(SiteChange::AddJunction { entity: EntityId(e), kind, team: TeamId(0) });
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
    let (slow, fast) = (y.per_min("belt_1"), y.per_min("belt_3"));
    assert_eq!((y.count(2, "plank"), y.count(3, "plank")), (2 * slow, 2 * (fast - slow)));
}

/// Every mix of belts at a splitter or sorter whose entrance brings enough for all exits, and
/// at a merger whose entrances bring a little more than its exit takes.
#[test]
fn junctions_make_full_use_of_every_belt() {
    let belts = ["belt_1", "belt_2", "belt_3", "belt_4", "belt_5", "belt_6"];
    let mut tried = 0;
    for mix in 0..6usize.pow(4) {
        let [one, a, b, c] = [1, 6, 36, 216].map(|n| belts[mix / n % 6]);
        // The sides are alike.
        if a > b || b > c {
            continue;
        }
        let mut y = Yard::new();
        let sum = [a, b, c].map(|t| y.per_min(t)).iter().sum::<u32>();
        let all = y.per_min(one);
        if sum <= all {
            for (kind, first, filter) in [("splitter", 1, None), ("sorter", 2, None), ("sorter", 1, Some(OVERFLOW))] {
                tried += 1;
                let mut y = Yard::new();
                y.junction(10, kind);
                y.machine(1, "storehouse");
                y.put(1, "plank", 4800);
                y.belt(one, (1, 2), (10, 0), 5);
                for (i, exit) in [a, b, c].iter().enumerate() {
                    let port = (i as u32 + first) % 3 + 1;
                    y.machine(20 + i as u32, "storehouse");
                    y.belt(exit, (10, port as u8), (20 + i as u32, 0), 5);
                    if let Some(filter) = &filter {
                        y.set_filter(port as u8, filter.clone());
                    }
                }
                y.run(MINUTE);
                for e in 20..23 {
                    y.take_all(e, "plank");
                }
                y.run(2 * MINUTE);
                for (e, exit) in (20..).zip([a, b, c]) {
                    assert_eq!(
                        y.count(e, "plank"),
                        2 * y.per_min(exit),
                        "{one} into {kind} {filter:?} with {a}, {b}, {c}"
                    );
                }
            }
        }
        // Entrances lose a little while they wait for their turn, so they need 5% to spare.
        if sum * 20 >= all * 21 {
            tried += 1;
            y.junction(10, "merger");
            y.machine(20, "storehouse");
            y.belt(one, (10, 0), (20, 0), 5);
            for (e, entrance) in (1..).zip([a, b, c]) {
                y.machine(e, "storehouse");
                y.put(e, "plank", 4800);
                y.belt(entrance, (e, 2), (10, e as u8), 5);
            }
            y.run(MINUTE);
            y.take_all(20, "plank");
            y.run(2 * MINUTE);
            assert_eq!(y.count(20, "plank"), 2 * all, "{a}, {b}, {c} into {one}");
        }
    }
    assert!(tried > 300, "{tried}");
}

/// A chest, 1, with planks, clay and sand leads to a sorter, 10, with a chest at each exit:
/// 21, 22 and 23.
fn sorting(kind: &str, filters: [Filter; 3]) -> Yard {
    let mut y = Yard::new();
    y.junction(10, kind);
    // The chest gives one kind after the other. A merger mixes them.
    y.junction(9, "merger");
    for (e, item) in (1..).zip(GOODS) {
        y.machine(e, "chest");
        y.put(e, item, 500);
        y.belt("belt_1", (e, 1), (9, e as u8), 5);
    }
    y.belt("belt_4", (9, 0), (10, 0), 5);
    for (port, filter) in (1..).zip(filters) {
        y.machine(20 + u32::from(port), "storehouse");
        y.belt("belt_4", (10, port), (20 + u32::from(port), 0), 5);
        y.change(SiteChange::SetFilter { entity: EntityId(10), port, filter });
    }
    y
}

const GOODS: [&str; 3] = ["plank", "clay", "sand"];

impl Yard {
    fn named(&self, names: &[&str]) -> Filter {
        Filter::Items { items: names.iter().map(|n| self.item(n)).collect() }
    }
    /// Planks, clay and sand in the chest behind each exit.
    fn sorted(&self) -> [[u32; 3]; 3] {
        [21, 22, 23].map(|e| GOODS.map(|item| self.count(e, item)))
    }
    fn set_filter(&mut self, port: u8, filter: Filter) {
        self.change(SiteChange::SetFilter { entity: EntityId(10), port, filter });
    }
    fn state(&self, e: u32) -> State {
        self.f.view(&self.c, EntityId(e)).unwrap().state
    }
}

const NOTHING: Filter = Filter::Nothing {};
const ANYTHING: Filter = Filter::Anything {};
const UNNAMED: Filter = Filter::Unnamed {};
const OVERFLOW: Filter = Filter::Overflow {};

#[test]
fn a_sorter_sends_goods_where_they_belong() {
    let y = Yard::new();
    let (plank, clay, both) = (y.named(&["plank"]), y.named(&["clay"]), y.named(&["plank", "clay"]));
    // Which exits may get planks, clay and sand.
    for (kind, filters, wanted) in [
        ("sorter", [ANYTHING, ANYTHING, ANYTHING], [&[0, 1, 2][..], &[0, 1, 2], &[0, 1, 2]]),
        ("sorter", [plank.clone(), clay.clone(), UNNAMED], [&[0], &[1], &[2]]),
        ("sorter", [plank.clone(), clay.clone(), OVERFLOW], [&[0], &[1], &[2]]),
        ("sorter", [NOTHING, clay.clone(), UNNAMED], [&[2], &[1], &[2]]),
        ("sorter", [plank.clone(), plank.clone(), UNNAMED], [&[0, 1], &[2], &[2]]),
        ("sorter", [UNNAMED, plank.clone(), UNNAMED], [&[1], &[0, 2], &[0, 2]]),
        ("sorter", [NOTHING, ANYTHING, OVERFLOW], [&[1], &[1], &[1]]),
        ("programmable_sorter", [both.clone(), NOTHING, UNNAMED], [&[0], &[0], &[2]]),
        ("programmable_sorter", [both, NOTHING, ANYTHING], [&[0, 2], &[0, 2], &[2]]),
    ] {
        let when = format!("{kind} with {filters:?}");
        let mut y = sorting(kind, filters);
        y.run(4 * MINUTE);
        let got = y.sorted();
        for (item, exits) in wanted.iter().enumerate() {
            let astray = (0..3).any(|exit| got[exit][item] > 0 && !exits.contains(&exit));
            assert!(!astray, "{when}: {got:?}");
            // Nothing holds the goods up: 60 of each kind a minute.
            let all: u32 = got.iter().map(|g| g[item]).sum();
            assert!((230..=240).contains(&all), "{when}: {got:?}");
        }
        assert_conserved(&y.f, &when);
    }
    // Two kinds for two exits and one for the third: still equal shares.
    let mut y = sorting("sorter", [plank.clone(), plank, UNNAMED]);
    y.run(4 * MINUTE);
    let got = y.sorted();
    assert!(got[0][0].abs_diff(got[1][0]) <= 1, "{got:?}");
}

#[test]
fn overflow_gets_only_what_finds_no_room_elsewhere() {
    let mut y = Yard::new();
    y.junction(10, "sorter");
    y.machine(1, "storehouse");
    y.put(1, "plank", 2000);
    y.belt("belt_3", (1, 2), (10, 0), 5);
    for (port, belt) in (1..).zip(["belt_3", "belt_1"]) {
        y.machine(20 + u32::from(port), "storehouse");
        y.belt(belt, (10, port), (20 + u32::from(port), 0), 5);
    }
    y.set_filter(1, OVERFLOW);
    y.run(MINUTE);
    y.take_all(21, "plank");
    y.take_all(22, "plank");
    y.run(2 * MINUTE);
    let (all, slow) = (2 * y.per_min("belt_3"), 2 * y.per_min("belt_1"));
    assert_eq!([21, 22].map(|e| y.count(e, "plank")), [all - slow, slow]);
    // Overflow behind the faster belt gets nothing, but keeps the line going once it is full.
    y.set_filter(1, ANYTHING);
    y.set_filter(2, OVERFLOW);
    y.run(MINUTE);
    y.take_all(22, "plank");
    y.run(MINUTE);
    assert_eq!(y.count(22, "plank"), 0);
}

#[test]
fn what_no_exit_is_for_blocks_like_on_a_belt_and_says_so() {
    let y = Yard::new();
    let (plank, clay, sand) = (y.named(&["plank"]), y.named(&["clay"]), y.named(&["sand"]));
    let mut y = sorting("sorter", [plank, clay, NOTHING]);
    y.run(MINUTE);
    assert_eq!(y.state(10), State::NoExit);
    let stuck = y.sorted();
    y.run(MINUTE);
    assert_eq!(y.sorted(), stuck);
    // Another filter helps from the next tick on.
    y.set_filter(3, sand);
    y.run(MINUTE);
    assert_eq!(y.state(10), State::Rests);
    let got = y.sorted();
    assert!((0..3).all(|i| got[i][i] > 50 && got[i].iter().sum::<u32>() == got[i][i]), "{got:?}");
    assert_conserved(&y.f, "at the end");
}

#[test]
fn an_exit_that_is_full_does_not_hold_up_the_others() {
    let y = Yard::new();
    let (plank, clay) = (y.named(&["plank"]), y.named(&["clay"]));
    // Nobody takes the planks. Clay and sand go on until a plank finds the belt full and one
    // waiting at the exit: then it stands in front of them, as on any belt.
    let mut y = sorting("sorter", [plank, clay, UNNAMED]);
    let belt = y.lines - 2;
    y.change(SiteChange::Remove { entity: EntityId(belt) });
    y.full_chest(30);
    let belt = y.belt("belt_4", (10, 1), (30, 0), 5);
    y.run(5 * MINUTE);
    let (got, on_belt) = (y.sorted(), y.places(belt).len() as u32);
    assert_eq!((got[0], on_belt, y.count(10, "plank")), ([0; 3], 6, 1));
    assert!((6..=9).contains(&got[1][1]) && (6..=9).contains(&got[2][2]), "{got:?}");
    // With an exit for what is too much, the others get everything.
    y.set_filter(3, OVERFLOW);
    y.run(2 * MINUTE);
    let got = y.sorted();
    assert!(got[1][1] > 100 && got[1][0] == 0 && got[2][1] == 0 && got[2][0] > 100, "{got:?}");
}

/// Each item on the belts behind a sorter is a different piece only by its kind, so the order
/// is checked by kind: planks first, then clay.
#[test]
fn nothing_overtakes_or_vanishes_at_a_junction() {
    for kind in ["splitter", "sorter", "merger"] {
        let mut y = Yard::new();
        y.junction(10, kind);
        y.machine(1, "storehouse");
        let (inside, outside) = if kind == "merger" { (1, 0) } else { (0, 2) };
        y.belt("belt_4", (1, 2), (10, inside), 40);
        y.machine(2, "storehouse");
        let belt = y.belt("belt_1", (10, outside), (2, 0), 40);
        // The lowest item leaves the chest first, so each has to go before the next comes.
        let mut sent = vec![];
        for n in 0..30 {
            let name = GOODS[n * n % 3];
            sent.push(y.item(name));
            y.put(1, name, 1);
            y.run(5);
        }
        let mut came: Vec<ItemId> = vec![];
        let mut last = 0;
        for _ in 0..2 * MINUTE {
            y.run(1);
            let inside: u32 = y.f.view(&y.c, EntityId(2)).unwrap().inside.iter().map(|s| s.amount).sum();
            let waiting = y.f.belt_items(EntityId(belt));
            came.truncate(inside as usize);
            came.extend(waiting.iter().map(|w| w.0));
            assert_eq!(came[..], sent[..came.len()], "{kind}");
            last = came.len();
        }
        assert_eq!(last, 30, "{kind}");
    }
}

/// The item that waits at an exit is neither lost nor stuck.
#[test]
fn what_waits_at_an_exit_can_be_had() {
    let y = Yard::new();
    let (plank, clay) = (y.named(&["plank"]), y.named(&["clay"]));
    let mut y = sorting("sorter", [plank, NOTHING, NOTHING]);
    let belt = y.lines - 2;
    y.change(SiteChange::Remove { entity: EntityId(belt) });
    y.full_chest(30);
    let belt = y.belt("belt_1", (10, 1), (30, 0), 1);
    // Only planks, so that nothing else is in the way.
    y.take_all(2, "clay");
    y.take_all(3, "sand");
    y.run(MINUTE);
    assert_eq!(y.count(10, "plank"), 1);
    let mut shown = vec![];
    y.f.look(&y.c, SiteId(0), [EntityId(10)], |_, seen| {
        if let Seen::Machine(m) = seen {
            m.stores(|s| shown.push((s.port, s.amount, s.most)));
        }
    });
    assert_eq!(shown, [(1, 1, 1)]);
    // It stays when the belt goes and when the filter changes, and goes on first.
    y.change(SiteChange::Remove { entity: EntityId(belt) });
    y.set_filter(1, clay);
    y.run(MINUTE);
    assert_eq!(y.count(10, "plank"), 1);
    y.belt("belt_1", (10, 1), (21, 0), 1);
    y.run(MINUTE);
    assert_eq!((y.count(10, "plank"), y.count(21, "plank")), (0, 1));
    // A player can take it, and gets it when the sorter goes.
    y.set_filter(1, y.named(&["plank"]));
    y.full_chest(31);
    let belt = y.lines;
    y.change(SiteChange::Remove { entity: EntityId(belt) });
    let belt = y.belt("belt_1", (10, 1), (31, 0), 1);
    y.run(MINUTE);
    assert_eq!(y.take_all(10, "plank"), 1);
    y.run(MINUTE);
    assert_eq!(y.count(10, "plank"), 1);
    for line in [belt, 1004].into_iter().chain(belt - 4..belt) {
        let _ = y.f.change(&y.c, SiteId(0), &SiteChange::Remove { entity: EntityId(line) });
    }
    let plank = Stack { item: y.item("plank"), amount: 1 };
    assert_eq!(y.f.contents(&y.c, EntityId(10)), [plank]);
    assert_eq!(y.f.change(&y.c, SiteId(0), &SiteChange::Remove { entity: EntityId(10) }), Ok(vec![plank]));
    assert_conserved(&y.f, "at the end");
}

#[test]
fn filters_that_make_no_sense_are_refused() {
    let mut y = Yard::new();
    y.junction(1, "sorter");
    y.junction(2, "programmable_sorter");
    y.junction(3, "splitter");
    y.machine(4, "chest");
    let solid = |n: usize| -> Vec<ItemId> {
        let all = (0..y.c.items.len() as u16).map(ItemId);
        all.filter(|i| y.c.item(*i).unwrap().form == Form::Solid).take(n).collect()
    };
    let items = |list: Vec<ItemId>| Filter::Items { items: list.into_iter().collect() };
    for (entity, port, filter, answer) in [
        (1, 1, NOTHING, Ok(vec![])),
        (1, 1, items(solid(1)), Ok(vec![])),
        (1, 1, items(solid(2)), Err(Refusal::Invalid {})),
        (2, 3, items(solid(24)), Ok(vec![])),
        (2, 3, items(solid(25)), Err(Refusal::Invalid {})),
        (2, 3, items(vec![]), Err(Refusal::Invalid {})),
        (1, 1, y.named(&["water"]), Err(Refusal::Invalid {})),
        (1, 1, items(vec![ItemId(u16::MAX)]), Err(Refusal::NoSuchThing {})),
        (1, 0, ANYTHING, Err(Refusal::WrongPort {})),
        (1, 4, ANYTHING, Err(Refusal::WrongPort {})),
        // A splitter has shares and nothing else, a sorter has none.
        (3, 1, NOTHING, Err(Refusal::Invalid {})),
        (3, 1, Filter::Share { parts: 0 }, Err(Refusal::Invalid {})),
        (3, 1, Filter::Share { parts: 9 }, Err(Refusal::Invalid {})),
        (1, 1, Filter::Share { parts: 2 }, Err(Refusal::Invalid {})),
        (4, 1, ANYTHING, Err(Refusal::NotPossibleHere {})),
        (5, 1, ANYTHING, Err(Refusal::NoSuchThing {})),
    ] {
        let change = SiteChange::SetFilter { entity: EntityId(entity), port, filter };
        assert_eq!(y.f.change(&y.c, SiteId(0), &change), answer, "{change:?}");
    }
    let view = y.f.view(&y.c, EntityId(1)).unwrap();
    assert_eq!((view.filters, view.most_items), (vec![(1, items(solid(1))), (2, ANYTHING), (3, ANYTHING)], 1));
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
