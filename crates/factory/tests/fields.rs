//! What a player gets out of living fields: crops that take turns or stand side by side, animals beside them, crops
//! that learn, and saves from before the ground counted.

mod common;

use common::{bytes, content};
use ff_api::*;
use ff_base::Reader;
use ff_content::*;
use ff_factory::Factory;

const DAY: u32 = 240 * 20;

struct Farm {
    c: Content,
    f: Factory,
}

impl Farm {
    /// Machines side by side, each with a recipe. Nothing here needs water or drive.
    fn new(machines: &[(&str, &str)]) -> Farm {
        let mut c = content();
        c.machines.iter_mut().for_each(|m| m.power_w = 0);
        let water = c.find_item("water").unwrap();
        c.recipes.iter_mut().for_each(|r| r.inputs.retain(|i| i.0 != water));
        let mut farm = Farm { f: Factory::new(&c, 1), c };
        for (i, (kind, recipe)) in machines.iter().enumerate() {
            let (entity, kind) = (EntityId(i as u32), farm.c.find_machine(kind).unwrap());
            farm.change(&SiteChange::AddMachine { entity, kind, deposit: None, team: TeamId(0) });
            farm.sow(i, recipe);
        }
        farm
    }
    fn change(&mut self, change: &SiteChange) -> Vec<Stack> {
        self.f.change(&self.c, SiteId(0), change).unwrap_or_else(|e| panic!("{change:?}: {e:?}"))
    }
    fn sow(&mut self, i: usize, recipe: &str) {
        let recipe = self.c.find_recipe(recipe);
        self.change(&SiteChange::SetRecipe { entity: EntityId(i as u32), recipe });
    }
    fn bed(&self, i: usize) -> ff_factory::BedView {
        self.f.view(&self.c, EntityId(i as u32)).unwrap().bed.unwrap()
    }
    /// So many days in which everything has what it needs. How much was harvested everywhere.
    fn days(&mut self, machines: usize, days: u32) -> u32 {
        let mut got = 0;
        for tick in 0..days * DAY {
            if tick % 200 == 0 {
                for entity in (0..machines as u32).map(EntityId) {
                    let v = self.f.view(&self.c, entity).unwrap();
                    let recipe = self.c.recipe(v.recipe.unwrap()).unwrap().clone();
                    for s in v.inside.iter().filter(|s| recipe.outputs.iter().any(|o| o.0 == s.item)) {
                        self.change(&SiteChange::Take { entity, item: s.item, amount: s.amount });
                        got += s.amount;
                    }
                    for (item, per) in recipe.inputs {
                        _ = self.f.change(&self.c, SiteId(0), &SiteChange::Put { entity, item, amount: per });
                    }
                }
            }
            self.f.tick(&self.c);
        }
        got
    }
}

#[test]
fn crops_that_take_turns_beat_the_same_crop_every_day() {
    let farms = [["pea"; 3], ["pea", "squash", "turnip"]].map(|crops| {
        let mut farm = Farm::new(&[("seed_field", "pea")]);
        for crop in crops.iter().cycle().take(12) {
            farm.sow(0, crop);
            farm.days(1, 1);
        }
        farm.bed(0).soil
    });
    // Peas alone empty the ground of what they need; in turn each leaves what the next one draws.
    assert!(farms[0][2] < 200, "{farms:?}");
    assert!(farms[1].iter().all(|s| *s > 400), "{farms:?}");
}

#[test]
fn beds_side_by_side_feed_each_other() {
    let crops = [("seed_field", "pea"), ("seed_field", "squash"), ("seed_field", "turnip")];
    let [apart, together] = [false, true].map(|together| {
        let mut farm = Farm::new(&crops);
        if together {
            farm.change(&SiteChange::Beside { entity: EntityId(0), others: vec![EntityId(1), EntityId(2)] });
            farm.change(&SiteChange::Beside { entity: EntityId(1), others: vec![EntityId(2)] });
        }
        farm.days(3, 12)
    });
    assert!(together * 100 > apart * 108, "{together} side by side, {apart} apart");
}

#[test]
fn hens_dung_the_bed_beside_them_and_bees_teach_its_crop() {
    let grown = |pen: &str| {
        let mut farm = Farm::new(&[("seed_field", "mulch_pea"), ("stock_pen", pen)]);
        farm.change(&SiteChange::Beside { entity: EntityId(1), others: vec![EntityId(0)] });
        farm.days(2, 6);
        farm.bed(0)
    };
    let (hens, bees) = (grown("egg"), grown("honey"));
    assert!(hens.soil[2] > bees.soil[2] + 50, "{hens:?} {bees:?}");
    assert_eq!((hens.pens, hens.beds), (1, 0));
    assert!(hens.pace > bees.pace && bees.line.hardy > 0, "{hens:?} {bees:?}");
    // In good ground it learns to bear more instead.
    let mut farm = Farm::new(&[("seed_field", "mulch_turnip"), ("stock_pen", "egg")]);
    farm.change(&SiteChange::Beside { entity: EntityId(1), others: vec![EntityId(0)] });
    for crop in ["mulch_turnip", "mulch_pea", "mulch_squash"].iter().cycle().take(9) {
        farm.sow(0, crop);
        farm.days(2, 1);
    }
    farm.sow(0, "pea");
    assert!(farm.bed(0).line.bounty > 0, "{:?}", farm.bed(0));
    // The learnt peas are still there after another crop.
    let mut farm = Farm::new(&[("seed_field", "pea")]);
    farm.days(1, 6);
    let line = farm.bed(0).line;
    farm.sow(0, "turnip");
    farm.sow(0, "pea");
    assert!(line.hardy > 0 && farm.bed(0).line == line, "{line:?}");
}

#[test]
fn a_bed_nothing_happened_to_is_saved_as_before_and_a_used_one_goes_on_the_same() {
    let mut farm = Farm::new(&[("seed_field", "pea"), ("seed_field", "squash")]);
    let load = |farm: &Farm, saved: &[u8]| {
        let mut f = Factory::new(&farm.c, 1);
        f.read_site(&farm.c, SiteId(0), &mut Reader::new(saved)).unwrap();
        Farm { f, c: farm.c.clone() }
    };
    let before = bytes(&farm.f, 0);
    assert_eq!(load(&farm, &before).bed(0).soil, [500; 3]);
    farm.change(&SiteChange::Beside { entity: EntityId(0), others: vec![EntityId(1)] });
    let beside = bytes(&farm.f, 0);
    // The beds come last, and only once there is something to tell of them.
    assert!(beside.len() > before.len() && beside.starts_with(&before[..before.len() - 1]), "{before:?} {beside:?}");
    farm.days(2, 2);
    farm.days(1, 1);
    let mut again = load(&farm, &bytes(&farm.f, 0));
    farm.days(2, 3);
    again.days(2, 3);
    assert_eq!(bytes(&farm.f, 0), bytes(&again.f, 0));
}

#[test]
fn damaged_beds_are_refused_or_go_on() {
    let mut farm = Farm::new(&[("seed_field", "pea"), ("seed_field", "pea"), ("stock_pen", "honey")]);
    farm.change(&SiteChange::Beside { entity: EntityId(0), others: vec![EntityId(1), EntityId(2)] });
    farm.days(3, 3);
    let good = bytes(&farm.f, 0);
    let mut accepted = 0;
    // The beds are at the end.
    for at in good.len() - 60..good.len() {
        for with in [&[0][..], &[1], &[2], &[3], &[100], &[255, 255, 255, 255, 15], &[254, 255, 255, 255, 15]] {
            let mut bad = good.clone();
            bad.splice(at..=at, with.iter().copied());
            let mut f = Factory::new(&farm.c, 1);
            if f.read_site(&farm.c, SiteId(0), &mut Reader::new(&bad)).is_ok() {
                accepted += 1;
                (0..DAY + 1).for_each(|_| f.tick(&farm.c));
                for e in (0..3).map(EntityId) {
                    f.view(&farm.c, e);
                    _ = f.change(&farm.c, SiteId(0), &SiteChange::Remove { entity: e });
                }
            }
        }
    }
    assert!(accepted > 20, "{accepted}");
}
