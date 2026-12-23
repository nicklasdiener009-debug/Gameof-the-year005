//! Machines that ask for care: parts that eat goods, trays for what is left over, ovens that warm up, and parts
//! for engines.

mod common;
use common::lab::Lab;
use ff_api::*;
use ff_base::Reader;
use ff_factory::{Factory, State};

const MINUTE: u32 = 20 * 60;

/// With one wheel (1) that turns everything, and a machine (2) on it.
fn lab(machine: impl Fn(&mut Lab), shaft: u8) -> Lab {
    let mut l = Lab::new();
    let wheel = l.c.find_machine("water_wheel").unwrap();
    l.c.machines[usize::from(wheel.0)].generates_w = 2_000_000;
    l.machine(1, "water_wheel");
    machine(&mut l);
    l.shaft(3, (1, 0), (2, shaft)).unwrap();
    l
}

fn part(l: &mut Lab, item: &str) -> Vec<Stack> {
    let item = Some(l.item(item));
    l.change(SiteChange::SetPart { entity: EntityId(2), slot: 0, item })
}

fn made(l: &Lab, item: &str) -> u64 {
    l.f.flows().get(&l.item(item)).map_or(0, |f| f.made)
}

fn saved(l: &Lab) -> Vec<u8> {
    let mut bytes = vec![];
    l.f.write_site(SiteId(0), &mut bytes);
    bytes
}

/// Saved and read back it is the same, and goes on alike.
fn goes_on_alike(l: &mut Lab, ticks: u32) {
    let bytes = saved(l);
    let mut again = Factory::new(&l.c, 1);
    again.read_site(&l.c, SiteId(0), &mut Reader::new(&bytes)).unwrap();
    for _ in 0..ticks {
        l.f.tick(&l.c);
        again.tick(&l.c);
    }
    let mut after = vec![];
    again.write_site(SiteId(0), &mut after);
    assert_eq!(saved(l), after);
}

fn mine(fodder: u32, yoke: bool) -> u64 {
    let build = |l: &mut Lab| drop(l.extractor(2, "mine_head_1", "iron_ore", 100).unwrap());
    let mut l = lab(build, 1);
    if yoke {
        part(&mut l, "strong_yoke");
    }
    let item = l.item("iron_ore");
    let mut out = 0;
    for second in 0..60 {
        if fodder > 0 && second % 10 == 0 {
            let _ = l.put(2, "fodder", 1);
        }
        l.run(20);
        let lies = l.count(2, "iron_ore");
        if lies > 0 {
            l.change(SiteChange::Take { entity: EntityId(2), item, amount: lies });
            out += u64::from(lies);
        }
    }
    let hungry = l.f.view(&l.c, EntityId(2)).unwrap().hungry;
    assert_eq!(hungry, (yoke && fodder == 0).then(|| l.item("fodder")));
    out
}

#[test]
fn a_part_that_eats_gives_its_speed_only_while_it_is_fed() {
    let (plain, fed, starved) = (mine(0, false), mine(1, true), mine(0, true));
    assert!((49..=50).contains(&plain), "{plain}");
    assert!((66..=68).contains(&fed), "{fed}");
    assert_eq!(starved, plain);
}

#[test]
fn it_eats_what_it_says_and_gives_the_rest_back() {
    let build = |l: &mut Lab| drop(l.extractor(2, "mine_head_1", "iron_ore", 100).unwrap());
    let mut l = lab(build, 1);
    // Nothing eats fodder yet.
    assert!(l.put(2, "fodder", 1).is_err());
    part(&mut l, "strong_yoke");
    l.put(2, "fodder", 6).unwrap();
    let ore = l.item("iron_ore");
    for _ in 0..60 {
        l.run(20);
        let amount = l.count(2, "iron_ore");
        if amount > 0 {
            l.change(SiteChange::Take { entity: EntityId(2), item: ore, amount });
        }
    }
    let left = l.count(2, "fodder");
    // Three a minute at the plain speed, so four at this one.
    assert!((1..=3).contains(&left), "{left}");
    goes_on_alike(&mut l, 500);
    let left = l.count(2, "fodder");
    let before = made(&l, "fodder");
    // Without the part the goods wait to be taken out, and nothing more goes in.
    l.change(SiteChange::SetPart { entity: EntityId(2), slot: 0, item: None });
    assert_eq!(l.count(2, "fodder"), left);
    assert!(l.put(2, "fodder", 1).is_err());
    goes_on_alike(&mut l, 100);
    if left > 0 {
        l.take(2, "fodder", left).unwrap();
    }
    assert_eq!(l.count(2, "fodder"), 0);
    assert_eq!(made(&l, "fodder"), before);
}

/// How much tar is left over, and by how many runs of coke.
fn tar(tray: Option<&str>) -> (u64, u64) {
    let build = |l: &mut Lab| {
        l.machine(2, "kiln");
        l.recipe(2, "coke").unwrap();
    };
    let mut l = lab(build, 4);
    if let Some(tray) = tray {
        part(&mut l, tray);
    }
    let coke = l.item("coke");
    // Until the tar, which has no pipe, finds no more room.
    while made(&l, "coke") < 72 {
        let _ = l.put(2, "coal", 4);
        l.run(10);
        let amount = l.count(2, "coke");
        if amount > 0 {
            l.change(SiteChange::Take { entity: EntityId(2), item: coke, amount });
        }
        if l.f.view(&l.c, EntityId(2)).unwrap().state == State::OutputFull {
            break;
        }
    }
    goes_on_alike(&mut l, 50);
    (made(&l, "coal_tar"), made(&l, "coke") / 3)
}

#[test]
fn trays_change_what_is_left_over_and_not_the_goods() {
    let (plain, runs) = tar(None);
    let one = plain / runs;
    assert!(runs > 1 && one > 1 && plain == runs * one);
    let (more, runs) = tar(Some("catch_tray"));
    assert_eq!(more, runs * one * 2);
    let (less, runs) = tar(Some("lean_tray"));
    assert_eq!(less, runs * one / 2);
}

#[test]
fn an_oven_warms_up_while_it_works_and_cools_when_it_rests() {
    let build = |l: &mut Lab| {
        l.machine(2, "tunnel_oven");
        l.recipe(2, "oven_brick").unwrap();
    };
    let mut l = lab(build, 4);
    let warm = |l: &Lab| l.f.view(&l.c, EntityId(2)).unwrap().warm_pct.unwrap();
    let brick = l.item("brick");
    let work = |l: &mut Lab, minutes: u32| {
        let before = made(l, "brick");
        for _ in 0..minutes * 60 {
            let _ = l.put(2, "wet_brick", 16);
            let _ = l.put(2, "charcoal", 1);
            l.run(20);
            let amount = l.count(2, "brick");
            if amount > 0 {
                l.change(SiteChange::Take { entity: EntityId(2), item: brick, amount });
            }
        }
        made(l, "brick") - before
    };
    assert_eq!(warm(&l), 0);
    let first = work(&mut l, 2);
    assert!((45..=52).contains(&warm(&l)), "{}", warm(&l));
    goes_on_alike(&mut l, 700);
    work(&mut l, 3);
    assert_eq!(warm(&l), 100);
    let hot = work(&mut l, 2);
    assert!(hot > first * 3 / 2, "{first} cold, {hot} hot");
    // Two minutes at three times the pace of the recipe.
    assert!((180..=196).contains(&hot), "{hot}");
    l.change(SiteChange::SetSwitch { entity: EntityId(2), on: false });
    l.run(2 * MINUTE);
    assert!((45..=55).contains(&warm(&l)), "{}", warm(&l));
    goes_on_alike(&mut l, 700);
    l.run(3 * MINUTE);
    assert_eq!(warm(&l), 0);
}

#[test]
fn a_clamp_works_without_any_force() {
    let mut l = Lab::new();
    l.machine(2, "charcoal_clamp");
    l.recipe(2, "clamp_charcoal").unwrap();
    l.put(2, "oak_log", 30).unwrap();
    l.put(2, "clay", 4).unwrap();
    l.run(2 * MINUTE + 5);
    assert_eq!(l.count(2, "charcoal"), 44);
}

#[test]
fn engine_parts_trade_force_for_fuel() {
    let mut l = Lab::new();
    l.machine(2, "coal_engine");
    let engine = l.f.view(&l.c, EntityId(2)).unwrap().watts;
    part(&mut l, "choke_plate");
    assert_eq!(l.f.parts(EntityId(2))[0], Some(l.item("choke_plate")));
    let gears = Some(l.item("brisk_gears"));
    let wrong = SiteChange::SetPart { entity: EntityId(2), slot: 1, item: gears };
    assert_eq!(l.try_change(wrong), Err(Refusal::NotPossibleHere {}));
    goes_on_alike(&mut l, 20);
    assert_eq!(l.f.view(&l.c, EntityId(2)).unwrap().watts, engine);
    let taken = l.f.built_in(&l.c, EntityId(2));
    assert_eq!(taken, vec![(l.item("choke_plate"), 1)]);
}

#[test]
fn a_site_from_before_there_was_any_care_reads_as_it_was() {
    let mut l = Lab::new();
    l.machine(2, "tunnel_oven");
    let new = saved(&l);
    l.c.machines.iter_mut().for_each(|m| m.warms = None);
    let mut plain = Lab::new();
    plain.c = l.c;
    plain.machine(2, "tunnel_oven");
    // Nothing is written for a machine that asks for nothing, so old sites have no such list at all.
    let old = saved(&plain);
    assert!(old.len() <= new.len());
    let c = Lab::new().c;
    let mut f = Factory::new(&c, 1);
    f.read_site(&c, SiteId(0), &mut Reader::new(&old)).unwrap();
    assert_eq!(f.view(&c, EntityId(2)).unwrap().warm_pct, Some(0));
}

#[test]
fn a_bell_and_a_hub_guard_the_key_part() {
    let mut l = Lab::new();
    l.machine(2, "hearth");
    let (bell, hub) = (l.item("hub_bell"), l.item("locked_hub"));
    let entity = EntityId(2);
    for _ in 0..2 {
        l.change(SiteChange::Upgrade { entity });
        l.change(SiteChange::KeyPart { entity, inside: true });
    }
    assert_eq!(l.f.guard(&l.c, entity), (100, false));
    l.change(SiteChange::SetPart { entity, slot: 2, item: Some(bell) });
    assert_eq!(l.f.guard(&l.c, entity), (100, true));
    l.change(SiteChange::SetPart { entity, slot: 2, item: Some(hub) });
    assert_eq!(l.f.guard(&l.c, entity), (200, false));
    // A part whose tier sleeps guards nothing.
    l.change(SiteChange::KeyPart { entity, inside: false });
    assert_eq!(l.f.guard(&l.c, entity), (100, false));
}

#[test]
fn a_hungry_part_that_goes_in_the_middle_of_a_run_no_longer_holds_it_up() {
    let build = |l: &mut Lab| drop(l.extractor(2, "mine_head_1", "iron_ore", 20).unwrap());
    let mut l = lab(build, 1);
    part(&mut l, "strong_yoke");
    l.run(30);
    l.change(SiteChange::SetPart { entity: EntityId(2), slot: 0, item: None });
    goes_on_alike(&mut l, 300);
}

#[test]
fn a_better_mine_keeps_what_lies_ready_for_its_parts() {
    let build = |l: &mut Lab| drop(l.extractor(2, "mine_head_1", "iron_ore", 100).unwrap());
    let mut l = lab(build, 1);
    part(&mut l, "strong_yoke");
    l.put(2, "fodder", 6).unwrap();
    let kind = l.c.find_machine("mine_head_2").unwrap();
    let out = l.change(SiteChange::Refit { entity: EntityId(2), kind });
    assert_eq!((out, l.count(2, "fodder")), (vec![], 6));
    goes_on_alike(&mut l, 300);
}
