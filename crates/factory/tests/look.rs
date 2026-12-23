//! What is drawn: the state of machines, what lies at their openings, goods on belts.

mod common;

use common::{content, port};
use ff_api::*;
use ff_content::Content;
use ff_factory::*;

const SITE: SiteId = SiteId(0);

struct Line {
    c: Content,
    f: Factory,
}

impl Line {
    /// Chest 1, belt 2, hearth 3, belt 4, chest 5, and water wheel 6 on shaft 7.
    fn new() -> Self {
        let c = content();
        let mut l = Self { f: Factory::new(&c, 1), c };
        for (e, name) in [(1, "chest"), (3, "hearth"), (5, "chest"), (6, "water_wheel")] {
            let kind = l.c.find_machine(name).unwrap();
            l.change(SiteChange::AddMachine { entity: EntityId(e), kind, deposit: None, team: TeamId(0) });
        }
        let kind = l.c.find_transport("belt_1").unwrap();
        let gap = l.c.transport(kind).unwrap().gap_ticks;
        let mut belt = |e, from, to| {
            l.change(SiteChange::AddBelt { entity: EntityId(e), kind, from, to, travel: gap * 5, gap });
        };
        belt(2, port(1, 1), port(3, 0));
        belt(4, port(3, 1), port(5, 0));
        l
    }
    fn change(&mut self, change: SiteChange) {
        self.f.change(&self.c, SITE, &change).unwrap_or_else(|e| panic!("{change:?}: {e:?}"));
    }
    fn shaft(&mut self) {
        let kind = self.c.find_transport("shaft_1").unwrap();
        self.change(SiteChange::AddShaft { entity: EntityId(7), kind, a: port(3, 2), b: port(6, 0) });
    }
    fn state(&self) -> State {
        self.f.view(&self.c, EntityId(3)).unwrap().state
    }
    fn put(&mut self, e: u32, item: &str, amount: u32) {
        let item = self.c.find_item(item).unwrap();
        self.change(SiteChange::Put { entity: EntityId(e), item, amount });
    }
    fn goods(&self, e: u32) -> Vec<(u32, u32)> {
        let mut out = vec![];
        self.f.look(&self.c, SITE, [EntityId(e)], |_, seen| {
            let Seen::Belt(b) = seen else { panic!("no belt") };
            out = b.each().map(|(_, a, b)| (a, b)).collect();
        });
        out
    }
}

#[test]
fn a_machine_says_why_it_stands_still() {
    let mut l = Line::new();
    let entity = EntityId(3);
    assert_eq!(l.state(), State::NoRecipe);
    l.change(SiteChange::SetRecipe { entity, recipe: l.c.find_recipe("iron_bar") });
    assert_eq!(l.state(), State::NotConnected);
    l.shaft();
    // Shafts are joined at the start of the next tick.
    l.f.tick(&l.c);
    assert_eq!(l.state(), State::WaitsForInput);
    l.put(3, "iron_ore", 100);
    l.f.tick(&l.c);
    assert_eq!(l.state(), State::Runs);
    l.change(SiteChange::SetSwitch { entity, on: false });
    assert_eq!(l.state(), State::SwitchedOff);
    l.change(SiteChange::SetSwitch { entity, on: true });
    // Without its belt the products pile up.
    l.change(SiteChange::Remove { entity: EntityId(4) });
    for _ in 0..40 {
        let have = l.f.view(&l.c, entity).unwrap().inside;
        let ore = l.c.find_item("iron_ore").unwrap();
        let ore = have.iter().find(|s| s.item == ore).map_or(0, |s| s.amount);
        if ore < 100 {
            l.put(3, "iron_ore", 100 - ore);
        }
        (0..1000).for_each(|_| l.f.tick(&l.c));
    }
    assert_eq!(l.state(), State::OutputFull);
    assert_eq!(l.f.view(&l.c, EntityId(1)).unwrap().state, State::Rests);
}

/// Goods start at 0, never jump, and are gone in the tick in which they reach the end.
#[test]
fn goods_move_evenly_from_one_end_to_the_other() {
    let mut l = Line::new();
    l.change(SiteChange::SetRecipe { entity: EntityId(3), recipe: l.c.find_recipe("iron_bar") });
    l.shaft();
    l.put(1, "iron_ore", 40);
    let travel = 5 * l.c.transport(l.c.find_transport("belt_1").unwrap()).unwrap().gap_ticks;
    let mut before: Vec<(u32, u32)> = vec![];
    let (mut left, mut came) = (0, 0);
    for _ in 0..4000 {
        l.f.tick(&l.c);
        let now = l.goods(2);
        // Only the first can have left, and only from the very end.
        let gone = usize::from(!before.is_empty() && (now.is_empty() || now[0].0 < before[0].0));
        if gone == 1 {
            assert_eq!(before[0].1, travel);
            left += 1;
        }
        let stayed = &before[gone..];
        for (was, is) in stayed.iter().zip(&now) {
            assert_eq!(was.1, is.0, "drawn on the way to where it is a tick later");
        }
        for new in &now[stayed.len()..] {
            assert_eq!(new.0, 0);
            came += 1;
        }
        before = now;
    }
    assert_eq!((came, left), (40, 40));
}

#[test]
fn stores_belong_to_openings() {
    let mut l = Line::new();
    l.change(SiteChange::SetRecipe { entity: EntityId(3), recipe: l.c.find_recipe("iron_bar") });
    l.put(3, "iron_ore", 7);
    l.put(1, "plank", 9);
    let mut all = vec![];
    // What is not there or not at this site is left out, a shaft too; places in the list stay.
    let wanted = [1, 3, 5, 6, 99].map(EntityId);
    l.f.look(&l.c, SITE, wanted, |i, seen| {
        if let Seen::Machine(m) = seen {
            m.stores(|s| all.push((i, s.port, s.item, s.amount)));
        }
    });
    let item = |id: &str| l.c.find_item(id).unwrap();
    assert_eq!(all, [(0, 1, item("plank"), 9), (1, 0, item("iron_ore"), 7), (1, 1, item("iron_bar"), 0)]);
    l.f.look(&l.c, SiteId(1), wanted, |_, _| panic!("there is no such site"));
}
