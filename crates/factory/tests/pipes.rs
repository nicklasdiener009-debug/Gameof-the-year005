//! Pipes and liquids, each rule in a factory small enough to check by hand.

mod common;

use common::{assert_conserved, bytes, content, lab::Lab, port, with_wide_tanks};
use ff_api::*;
use ff_base::Reader;
use ff_content::*;
use ff_factory::{Factory, State};

const REFUSED: Result<Vec<Stack>, Refusal> = Err(Refusal::NotPossibleHere {});

/// The first port of this kind.
fn at(l: &Lab, e: u32, machine: &str, kind: PortKind, flow: Flow) -> (u32, u8) {
    let ports = &l.c.machine(l.c.find_machine(machine).unwrap()).unwrap().ports;
    (e, ports.iter().position(|p| p.kind == kind && p.flow == flow).unwrap() as u8)
}
fn out(l: &Lab, e: u32, machine: &str) -> (u32, u8) {
    at(l, e, machine, PortKind::Pipe, Flow::Out)
}
fn into(l: &Lab, e: u32, machine: &str) -> (u32, u8) {
    at(l, e, machine, PortKind::Pipe, Flow::In)
}
fn drive(l: &Lab, e: u32, machine: &str) -> (u32, u8) {
    at(l, e, machine, PortKind::Shaft, Flow::In)
}

/// A machine on a wheel of its own: entities `e` to `e + 2`.
fn driven(l: &mut Lab, e: u32, machine: &str, recipe: &str) {
    l.machine(e, machine);
    l.recipe(e, recipe).unwrap();
    wheel(l, e, machine);
}
fn wheel(l: &mut Lab, e: u32, machine: &str) {
    l.machine(e + 1, "water_wheel");
    let end = drive(l, e, machine);
    l.shaft(e + 2, (e + 1, 0), end).unwrap();
}
fn state(l: &Lab, e: u32) -> State {
    l.f.view(&l.c, EntityId(e)).unwrap().state
}
/// Litres for each run.
fn litres(l: &Lab, recipe: &str, item: &str) -> u32 {
    let (r, item) = (l.c.recipe(l.c.find_recipe(recipe).unwrap()).unwrap(), l.item(item));
    r.inputs.iter().chain(&r.outputs).find(|i| i.0 == item).unwrap().1
}

#[test]
fn every_recipe_with_a_liquid_can_be_chosen() {
    let mut l = Lab::new();
    let c = l.c.clone();
    let liquid = |list: &Amounts| list.iter().any(|(i, _)| c.item(*i).unwrap().form == Form::Liquid);
    let mut tried = 0;
    for r in c.recipes.iter().filter(|r| liquid(&r.inputs) || liquid(&r.outputs)) {
        tried += 1;
        let kind = r.machines[0];
        l.change(SiteChange::AddMachine { entity: EntityId(tried), kind, deposit: None, team: TeamId(0) });
        assert_eq!(l.recipe(tried, &r.id), Ok(vec![]), "{}", r.id);
    }
    assert!(tried > 50);
}

#[test]
fn a_kiln_stops_when_its_tar_has_nowhere_to_go() {
    let mut l = Lab::new();
    driven(&mut l, 1, "kiln", "coke");
    let (coal, ticks) = {
        let r = l.c.recipe(l.c.find_recipe("coke").unwrap()).unwrap();
        (r.inputs[0].1, r.ticks)
    };
    let tar = litres(&l, "coke", "coal_tar");
    let stoke = |l: &mut Lab, runs: u32| {
        for _ in 0..runs {
            // Coke is carried away all the time, tar is not.
            let _ = l.put(1, "coal", coal);
            l.run(ticks);
            let coke = l.count(1, "coke");
            if coke > 0 {
                l.take(1, "coke", coke).unwrap();
            }
        }
    };
    // Without a pipe the kiln fills up and stops, and nobody can scoop tar out by hand.
    stoke(&mut l, 60);
    assert_eq!(state(&l, 1), State::OutputFull);
    let full = l.count(1, "coal_tar");
    assert!(full >= 2 * tar, "{full}");
    assert_eq!(l.take(1, "coal_tar", 1), REFUSED);
    assert_eq!(l.put(1, "coal_tar", 1), REFUSED);

    // A cistern takes it, and the kiln goes on.
    l.machine(10, "cistern");
    let (from, to) = (out(&l, 1, "kiln"), into(&l, 10, "cistern"));
    l.pipe(11, from, to).unwrap();
    l.run(40);
    assert_eq!(state(&l, 1), State::Runs);
    assert!(l.count(10, "coal_tar") >= full);
    let seen = l.f.pipe_view(EntityId(11)).unwrap();
    assert_eq!((seen.liquid, seen.network), (Some(l.item("coal_tar")), EntityId(1)));

    // Until that is full too.
    let room = l.c.machine(l.c.find_machine("cistern").unwrap()).unwrap().tank_l;
    stoke(&mut l, room / tar + 60);
    assert_eq!(state(&l, 1), State::OutputFull);
    assert_eq!(l.count(10, "coal_tar"), room);
    assert_conserved(&l.f, "kiln and cistern full");
    // Taking the cistern down loses the tar. The player gets nothing.
    l.change(SiteChange::Remove { entity: EntityId(11) });
    assert_eq!(l.f.contents(&l.c, EntityId(10)), []);
    assert_eq!(l.change(SiteChange::Remove { entity: EntityId(10) }), []);
    assert_conserved(&l.f, "cistern gone");
}

/// A water intake on a wheel, from entity `e`.
fn intake(l: &mut Lab, e: u32) {
    l.extractor(e, "water_intake", "water", 100).unwrap();
    wheel(l, e, "water_intake");
}

#[test]
fn an_intake_gives_exactly_its_water() {
    let mut l = Lab::new();
    intake(&mut l, 1);
    let per_min = l.c.machine(l.c.find_machine("water_intake").unwrap()).unwrap().extract_per_min;
    let tanks = 3;
    // Tanks in a row stand equally high, whatever way they were joined.
    let from = out(&l, 1, "water_intake");
    for t in 0..tanks {
        l.machine(10 + t, "cistern");
    }
    let (first, second, third) = (into(&l, 10, "cistern"), into(&l, 11, "cistern"), into(&l, 12, "cistern"));
    let (after_second, after_first) = (out(&l, 11, "cistern"), out(&l, 10, "cistern"));
    l.pipe(22, after_second, third).unwrap();
    l.pipe(20, from, first).unwrap();
    l.pipe(21, after_first, second).unwrap();
    for minutes in 1..=5 {
        l.run(1200);
        let levels = [10, 11, 12].map(|t| l.count(t, "water"));
        let all = levels.iter().sum::<u32>() + l.count(1, "water");
        let due = minutes * per_min;
        assert!((due - due / 100 - 2..=due).contains(&all), "{all} of {due}");
        assert!(levels.iter().max().unwrap() - levels.iter().min().unwrap() <= 1, "{levels:?}");
    }
    assert_conserved(&l.f, "tanks filled");
}

#[test]
fn liquids_never_mix() {
    let mut l = Lab::new();
    intake(&mut l, 1);
    l.machine(10, "cistern");
    l.machine(11, "cistern");
    driven(&mut l, 20, "cooperage", "empty_coal_tar");
    let goods = l.c.recipe(l.c.find_recipe("empty_coal_tar").unwrap()).unwrap().inputs.clone();
    for (item, amount) in goods {
        l.change(SiteChange::Put { entity: EntityId(20), item, amount });
    }
    let (a, b) = (out(&l, 1, "water_intake"), into(&l, 10, "cistern"));
    l.pipe(30, a, b).unwrap();
    let (a, b) = (out(&l, 20, "cooperage"), into(&l, 11, "cistern"));
    l.pipe(31, a, b).unwrap();
    l.run(1200);
    let (water, tar) = (l.count(10, "water"), l.count(11, "coal_tar"));
    assert!(water > 0 && tar > 0);
    // Not even through a third cistern in between.
    l.machine(12, "cistern");
    let (a, b) = (out(&l, 10, "cistern"), into(&l, 12, "cistern"));
    l.pipe(32, a, b).unwrap();
    l.change(SiteChange::Remove { entity: EntityId(31) });
    let (a, b) = (out(&l, 12, "cistern"), into(&l, 11, "cistern"));
    assert_eq!(l.pipe(33, a, b), REFUSED);
    // Tar that comes to a cistern with water waits where it is.
    l.change(SiteChange::Remove { entity: EntityId(30) });
    let (a, b) = (out(&l, 20, "cooperage"), into(&l, 10, "cistern"));
    l.pipe(34, a, b).unwrap();
    let goods = l.c.recipe(l.c.find_recipe("empty_coal_tar").unwrap()).unwrap().inputs.clone();
    for (item, amount) in goods {
        l.change(SiteChange::Put { entity: EntityId(20), item, amount });
    }
    l.run(1200);
    assert_eq!(l.count(20, "coal_tar"), litres(&l, "empty_coal_tar", "coal_tar"));
    assert_eq!((l.count(10, "coal_tar"), l.count(12, "coal_tar")), (0, 0));
    assert_conserved(&l.f, "both liquids");
}

/// Alone a spring fills a tank. Where a machine gives water back it leaves half of it free,
/// or the machine would stop and with it everything that waits for its goods.
#[test]
fn a_spring_never_blocks_what_comes_back() {
    let room = |l: &Lab| l.c.machine(l.c.find_machine("cistern").unwrap()).unwrap().tank_l;
    let mut l = Lab::new();
    l.c = with_wide_tanks();
    l.f = Factory::new(&l.c, 1);
    intake(&mut l, 1);
    l.machine(10, "cistern");
    let (a, b) = (out(&l, 1, "water_intake"), into(&l, 10, "cistern"));
    l.pipe(30, a, b).unwrap();
    l.run(20 * 1200);
    assert_eq!(l.count(10, "water"), room(&l));

    l.change(SiteChange::Remove { entity: EntityId(30) });
    l.change(SiteChange::Remove { entity: EntityId(10) });
    l.machine(10, "cistern");
    l.pipe(30, a, b).unwrap();
    driven(&mut l, 20, "cooperage", "empty_water");
    let back = out(&l, 20, "cooperage");
    assert_eq!(l.pipe(31, back, b), Err(Refusal::PortTaken {}), "one pipe at each opening");
    let ports = &l.c.machine(l.c.find_machine("cistern").unwrap()).unwrap().ports;
    let second = ports.iter().rposition(|p| p.flow == Flow::In).unwrap() as u8;
    l.pipe(31, back, (10, second)).unwrap();
    l.run(20 * 1200);
    assert_eq!(l.count(10, "water"), room(&l) / 2);
    let r = l.c.recipe(l.c.find_recipe("empty_water").unwrap()).unwrap().clone();
    let per_run = litres(&l, "empty_water", "water");
    for (item, n) in &r.inputs {
        l.change(SiteChange::Put { entity: EntityId(20), item: *item, amount: 2 * n });
    }
    l.run(4 * r.ticks);
    assert_eq!(l.count(10, "water"), room(&l) / 2 + 2 * per_run);
    assert_conserved(&l.f, "spring and barrels");
}

/// The second entrance of a wide cistern.
fn second_way_in(l: &Lab, e: u32) -> (u32, u8) {
    let ports = &l.c.machine(l.c.find_machine("cistern").unwrap()).unwrap().ports;
    (e, ports.iter().rposition(|p| p.flow == Flow::In).unwrap() as u8)
}
fn wide() -> Lab {
    let mut l = Lab::new();
    l.c = with_wide_tanks();
    l.f = Factory::new(&l.c, 1);
    l
}

/// The tank was full before the machine that gives water back was joined to it.
#[test]
fn a_full_tank_makes_room_for_what_comes_back() {
    let mut l = wide();
    intake(&mut l, 1);
    l.machine(10, "cistern");
    let (a, b) = (out(&l, 1, "water_intake"), into(&l, 10, "cistern"));
    l.pipe(30, a, b).unwrap();
    l.run(20 * 1200);
    let full = l.count(10, "water");
    driven(&mut l, 20, "cooperage", "empty_water");
    let (a, b) = (out(&l, 20, "cooperage"), second_way_in(&l, 10));
    l.pipe(31, a, b).unwrap();
    driven(&mut l, 40, "boiling_vat", "tannin");
    let (a, b) = (out(&l, 10, "cistern"), into(&l, 40, "boiling_vat"));
    l.pipe(32, a, b).unwrap();
    let r = l.c.recipe(l.c.find_recipe("tannin").unwrap()).unwrap().clone();
    l.machine(51, "cistern");
    let (a, b) = (out(&l, 40, "boiling_vat"), into(&l, 51, "cistern"));
    l.pipe(33, a, b).unwrap();
    for _ in 0..full / 2 / litres(&l, "tannin", "water") + 5 {
        let _ = l.put(40, "oak_bark", r.inputs[0].1);
        l.run(r.ticks);
    }
    assert_eq!(l.count(10, "water"), full / 2);
    assert_conserved(&l.f, "half empty");
}

/// Who could make a liquid but doesn't, keeps nobody else waiting.
#[test]
fn an_idle_machine_blocks_nobody() {
    let mut l = wide();
    l.machine(1, "kiln");
    l.recipe(1, "coke").unwrap();
    intake(&mut l, 5);
    l.machine(10, "cistern");
    let (a, b) = (out(&l, 1, "kiln"), into(&l, 10, "cistern"));
    l.pipe(30, a, b).unwrap();
    let (a, b) = (out(&l, 5, "water_intake"), second_way_in(&l, 10));
    l.pipe(31, a, b).unwrap();
    l.run(1200);
    assert!(l.count(10, "water") > 0);
}

/// A save with more in the tanks than fits, as after an update that makes them smaller, and
/// one in which the tank has become a chest.
#[test]
fn tanks_change_with_the_content() {
    let mut l = Lab::new();
    intake(&mut l, 1);
    l.machine(10, "cistern");
    let (a, b) = (out(&l, 1, "water_intake"), into(&l, 10, "cistern"));
    l.pipe(30, a, b).unwrap();
    l.run(1200);
    let saved = bytes(&l.f, 0);
    let cistern = usize::from(l.c.find_machine("cistern").unwrap().0);
    let load = |c: &Content| {
        let mut f = Factory::new(c, 1);
        f.read_site(c, SiteId(0), &mut Reader::new(&saved)).unwrap();
        assert_conserved(&f, "after an update");
        f.view(c, EntityId(10)).unwrap().inside
    };
    let mut small = l.c.clone();
    small.machines[cistern].tank_l = 100;
    assert_eq!(load(&small), [Stack { item: l.item("water"), amount: 100 }]);
    let mut chest = l.c.clone();
    (chest.machines[cistern].tank_l, chest.machines[cistern].slots) = (0, 10);
    assert_eq!(load(&chest), []);
}

#[test]
fn what_hangs_together_follows_from_the_pipes() {
    let mut l = Lab::new();
    intake(&mut l, 1);
    for t in 10..16 {
        l.machine(t, "cistern");
    }
    let (a, b) = (out(&l, 1, "water_intake"), into(&l, 10, "cistern"));
    l.pipe(30, a, b).unwrap();
    for t in 10..15 {
        let (a, b) = (out(&l, t, "cistern"), into(&l, t + 1, "cistern"));
        l.pipe(21 + t, a, b).unwrap();
    }
    l.run(1200);
    // Cut in the middle: only the near half goes on filling.
    l.change(SiteChange::Remove { entity: EntityId(33) });
    let before: Vec<u32> = (10..16).map(|t| l.count(t, "water")).collect();
    l.run(600);
    let after: Vec<u32> = (10..16).map(|t| l.count(t, "water")).collect();
    assert!((0..3).all(|t| after[t] > before[t]), "{before:?} {after:?}");
    assert_eq!(after[3..], before[3..]);
    // A round of pipes is no problem either, and one cut leaves it whole.
    let (a, b) = (out(&l, 15, "cistern"), into(&l, 13, "cistern"));
    l.pipe(40, a, b).unwrap();
    l.change(SiteChange::Remove { entity: EntityId(34) });
    l.run(40);
    let far = [13, 14, 15].map(|t| l.count(t, "water"));
    assert_eq!(far.iter().sum::<u32>(), before[3..].iter().sum::<u32>());
    assert_conserved(&l.f, "cut and joined");
    // The same after loading.
    let mut g = Factory::new(&l.c, 1);
    g.read_site(&l.c, SiteId(0), &mut Reader::new(&bytes(&l.f, 0))).unwrap();
    for _ in 0..200 {
        g.tick(&l.c);
        l.run(1);
        assert_eq!(bytes(&g, 0), bytes(&l.f, 0));
    }
    // A pipe that is in use blocks taking the cistern down.
    assert_eq!(l.try_change(SiteChange::Remove { entity: EntityId(10) }), Err(Refusal::PortTaken {}));
}

#[test]
fn only_pipes_carry_liquids() {
    let c = content();
    let mut l = Lab::new();
    l.machine(1, "kiln");
    l.machine(2, "cistern");
    l.machine(3, "chest");
    let (a, b) = (out(&l, 1, "kiln"), into(&l, 2, "cistern"));
    let add = |kind: &str, from: (u32, u8), to: (u32, u8)| SiteChange::AddPipe {
        entity: EntityId(9),
        kind: c.find_transport(kind).unwrap(),
        from: port(from.0, from.1),
        to: port(to.0, to.1),
        heights: (0, 0),
    };
    assert_eq!(l.try_change(add("belt_1", a, b)), REFUSED);
    assert!(l.try_change(add("pipe_1", b, a)).is_err(), "from an entrance to an exit");
    assert!(l.try_change(add("pipe_1", a, (3, 0))).is_err(), "to the opening of a chest");
    assert!(l.belt(9, a, b, 3).is_err(), "a belt between openings for pipes");
    assert_eq!(l.put(3, "water", 1), REFUSED, "water in a chest");
    l.try_change(add("pipe_1", a, b)).unwrap();
}

/// One intake gives water to three vats through two crosses, without any tank.
#[test]
fn a_cross_sends_water_several_ways() {
    let mut l = Lab::new();
    let c = l.c.clone();
    let (water, vat) = (l.item("water"), c.find_machine("boiling_vat").unwrap());
    let boil = c.recipes.iter().find(|r| r.machines.contains(&vat) && r.inputs.iter().any(|i| i.0 == water)).unwrap();
    intake(&mut l, 1);
    l.junction(10, "pipe_cross").unwrap();
    l.junction(11, "pipe_cross").unwrap();
    let from = out(&l, 1, "water_intake");
    l.pipe(20, from, (10, 3)).unwrap();
    // It makes no difference which way the pipe between the crosses was drawn.
    l.pipe(21, (11, 0), (10, 0)).unwrap();
    for (vat, cross) in [(30, (10, 1)), (31, (11, 1)), (32, (11, 2))] {
        l.machine(vat, "boiling_vat");
        l.recipe(vat, &boil.id).unwrap();
        let to = into(&l, vat, "boiling_vat");
        l.pipe(vat + 10, cross, to).unwrap();
    }
    l.run(1200);
    let got = [30, 31, 32].map(|v| l.count(v, "water"));
    assert!(got[0] > 0 && got.iter().max().unwrap() - got.iter().min().unwrap() <= 1, "{got:?}");
    // A cross holds nothing, so nothing is poured into it and nothing comes back.
    assert_eq!((l.count(10, "water"), l.count(11, "water")), (0, 0));
    assert_eq!(l.put(10, "water", 1), REFUSED);
    // Pipes go first, and each opening holds one.
    assert_eq!(l.try_change(SiteChange::Remove { entity: EntityId(11) }), Err(Refusal::PortTaken {}));
    assert_eq!(l.pipe(50, from, (10, 2)), Err(Refusal::PortTaken {}));
    assert_eq!(l.pipe(50, (10, 2), (11, 0)), Err(Refusal::PortTaken {}));
    // With nobody who wants more, the water waits in the intake.
    l.run(20 * 1200);
    let full = |l: &Lab| [1, 30, 31, 32].map(|e| l.count(e, "water"));
    let before = full(&l);
    l.run(1200);
    assert!(before[0] > 0);
    assert_eq!(full(&l), before);
    assert_eq!(l.pipe(50, (10, 2), (10, 2)), Err(Refusal::WrongPort {}));
    assert_conserved(&l.f, "crosses");

    // A save holds the crosses, and the half that is cut off gets no more.
    let saved = bytes(&l.f, 0);
    let mut again = Factory::new(&l.c, 1);
    again.read_site(&l.c, SiteId(0), &mut Reader::new(&saved)).unwrap();
    assert_eq!(bytes(&again, 0), saved);
    again.tick(&l.c);
    l.run(1);
    assert_eq!(bytes(&again, 0), bytes(&l.f, 0));
    l.change(SiteChange::Remove { entity: EntityId(21) });
    let views = [40, 41, 42].map(|p| l.f.pipe_view(EntityId(p)).unwrap().network);
    assert!(views[0] != views[1] && views[1] == views[2], "{views:?}");
    // New vats on both sides: one gets water, the other none.
    for (vat, cross) in [(33, (10, 2)), (34, (11, 3))] {
        l.machine(vat, "boiling_vat");
        l.recipe(vat, &boil.id).unwrap();
        let to = into(&l, vat, "boiling_vat");
        l.pipe(vat + 10, cross, to).unwrap();
    }
    l.run(1200);
    assert!(l.count(33, "water") > 0);
    assert_eq!(l.count(34, "water"), 0);
    assert_conserved(&l.f, "cut off");
}

/// Liquids of two makers meet at a cross before a cistern. One flows, the other waits.
#[test]
fn two_liquids_never_mix_in_a_cross() {
    let mut l = Lab::new();
    intake(&mut l, 1);
    driven(&mut l, 20, "cooperage", "empty_coal_tar");
    for (item, amount) in l.c.recipe(l.c.find_recipe("empty_coal_tar").unwrap()).unwrap().inputs.clone() {
        l.change(SiteChange::Put { entity: EntityId(20), item, amount });
    }
    l.junction(10, "pipe_cross").unwrap();
    l.machine(11, "cistern");
    let (water, tar, tank) = (out(&l, 1, "water_intake"), out(&l, 20, "cooperage"), into(&l, 11, "cistern"));
    l.pipe(30, water, (10, 0)).unwrap();
    l.pipe(31, tar, (10, 1)).unwrap();
    l.pipe(32, (10, 2), tank).unwrap();
    l.run(1200);
    assert!(l.count(11, "water") > 0);
    assert_eq!(l.count(11, "coal_tar"), 0);
    assert_eq!(l.count(20, "coal_tar"), litres(&l, "empty_coal_tar", "coal_tar"));
    assert_conserved(&l.f, "two liquids at a cross");
}

/// Water that nobody on the pipes can use, and no tank can keep, doesn't hold up the tar.
#[test]
fn a_cross_keeps_nothing_so_useless_water_blocks_nobody() {
    let mut l = Lab::new();
    intake(&mut l, 1);
    driven(&mut l, 20, "cooperage", "empty_coal_tar");
    for (item, amount) in l.c.recipe(l.c.find_recipe("empty_coal_tar").unwrap()).unwrap().inputs.clone() {
        l.change(SiteChange::Put { entity: EntityId(20), item, amount });
    }
    l.junction(10, "pipe_cross").unwrap();
    l.machine(11, "boiling_vat");
    l.recipe(11, "pitch").unwrap();
    let (water, tar, vat) = (out(&l, 1, "water_intake"), out(&l, 20, "cooperage"), into(&l, 11, "boiling_vat"));
    l.pipe(30, water, (10, 0)).unwrap();
    l.pipe(31, tar, (10, 1)).unwrap();
    l.pipe(32, (10, 2), vat).unwrap();
    l.run(1200);
    assert!(l.count(1, "water") > 0);
    assert_eq!(l.count(11, "coal_tar"), litres(&l, "empty_coal_tar", "coal_tar"));
    assert_conserved(&l.f, "useless water");
}

/// Force is there only while the engine is on, whenever someone flicks its switch: on for one
/// tick in every second must not drive anything the rest of that second.
#[test]
fn a_flicked_switch_gives_no_free_force() {
    let mut l = Lab::new();
    l.machine(1, "horse_mill");
    l.machine(2, "kiln");
    l.recipe(2, "coke").unwrap();
    l.machine(4, "cistern");
    let power = at(&l, 1, "horse_mill", PortKind::Shaft, Flow::Out);
    let to = drive(&l, 2, "kiln");
    l.shaft(3, power, to).unwrap();
    let (tar, tank) = (out(&l, 2, "kiln"), into(&l, 4, "cistern"));
    l.pipe(5, tar, tank).unwrap();
    l.put(1, "barley", 40).unwrap();
    l.put(2, "coal", 40).unwrap();
    l.run(100);
    assert_eq!(state(&l, 2), State::Runs);
    for flicked in [1, 2] {
        for phase in 0..20 {
            l.run(phase);
            l.change(SiteChange::SetSwitch { entity: EntityId(flicked), on: true });
            l.run(1);
            l.change(SiteChange::SetSwitch { entity: EntityId(flicked), on: false });
            for _ in 0..20 {
                l.run(1);
                let c = l.c.clone();
                let seen = |e| l.f.view(&c, EntityId(e)).unwrap();
                if flicked == 1 {
                    assert_eq!(seen(2).power_pct, 0, "phase {phase}");
                } else {
                    // Nobody draws, so the horses rest and eat nothing.
                    assert_eq!(seen(1).state, State::Rests, "phase {phase}");
                }
            }
        }
        l.change(SiteChange::SetSwitch { entity: EntityId(flicked), on: true });
        l.run(40);
        assert_eq!((state(&l, 1), state(&l, 2)), (State::Runs, State::Runs));
    }
}

/// An engine burns only with water for the whole piece of fuel, and stops without.
#[test]
fn a_coal_engine_needs_water() {
    let mut l = Lab::new();
    let c = l.c.clone();
    let m = c.machine(c.find_machine("coal_engine").unwrap()).unwrap().clone();
    let (water, per_min) = m.needs[0];
    let fuel = m.fuels.iter().find(|f| f.item == l.item("coal")).unwrap();
    let per = (per_min * fuel.ticks).div_ceil(1200);
    // It drives a kiln, alone.
    l.machine(1, "coal_engine");
    l.machine(2, "kiln");
    l.recipe(2, "coke").unwrap();
    let power = at(&l, 1, "coal_engine", PortKind::Shaft, Flow::Out);
    let to = drive(&l, 2, "kiln");
    l.shaft(3, power, to).unwrap();
    l.machine(4, "cistern");
    let (tar, tank) = (out(&l, 2, "kiln"), into(&l, 4, "cistern"));
    l.pipe(5, tar, tank).unwrap();
    l.put(1, "coal", 10).unwrap();
    l.put(2, "coal", 40).unwrap();
    l.run(200);
    assert_eq!((state(&l, 1), state(&l, 2), l.count(1, "coal")), (State::WaitsForInput, State::NoPower, 10));
    assert_eq!(l.put(1, "water", 1), REFUSED);

    // Water from an intake with a wheel of its own.
    intake(&mut l, 10);
    let (from, to) = (out(&l, 10, "water_intake"), into(&l, 1, "coal_engine"));
    l.pipe(20, from, to).unwrap();
    l.run(300);
    assert_eq!((state(&l, 1), state(&l, 2)), (State::Runs, State::Runs));
    l.run(10 * fuel.ticks);
    let flows = l.f.flows();
    let burnt = flows[&l.item("coal")].burnt;
    assert!(burnt >= 5, "{burnt}");
    assert_eq!(flows[&water].used, burnt * u64::from(per));
    assert_conserved(&l.f, "with water");

    // Cut off, it uses what it has and stops with less than one piece needs.
    let _ = l.put(1, "coal", 50);
    l.change(SiteChange::Remove { entity: EntityId(20) });
    for _ in 0..20 {
        let _ = l.put(2, "coal", 20);
        l.run(3 * fuel.ticks);
    }
    assert!(l.count(1, "water") < per && l.count(1, "coal") > 0, "{} {}", l.count(1, "water"), l.count(1, "coal"));
    assert_eq!((state(&l, 1), state(&l, 2)), (State::WaitsForInput, State::NoPower));
    let saved = bytes(&l.f, 0);
    let mut again = Factory::new(&c, 1);
    again.read_site(&c, SiteId(0), &mut Reader::new(&saved)).unwrap();
    assert_eq!(bytes(&again, 0), saved);
}

/// A cistern at this height, in millimetres.
fn tank_at(l: &mut Lab, e: u32, high: i32) -> (u32, u8) {
    l.highs.insert(e, high);
    l.machine(e, "cistern");
    into(l, e, "cistern")
}
/// An intake with its wheel from entity `e`, and a pump with one from `e + 10`. Gives back the
/// exits of both.
fn intake_and_pump(l: &mut Lab, e: u32) -> [(u32, u8); 2] {
    intake(l, e);
    l.junction(e + 10, "pump_1").unwrap();
    l.machine(e + 11, "water_wheel");
    l.shaft(e + 12, (e + 11, 0), (e + 10, 2)).unwrap();
    [out(l, e, "water_intake"), (e + 10, 1)]
}

/// Machines and tanks push 6 m above their opening, and no higher.
#[test]
fn liquid_climbs_as_high_as_its_source_pushes() {
    for (high, comes) in [(-20_000, true), (6000, true), (6001, false)] {
        let mut l = Lab::new();
        intake(&mut l, 1);
        let (from, to) = (out(&l, 1, "water_intake"), tank_at(&mut l, 5, high));
        l.pipe(6, from, to).unwrap();
        l.run(400);
        assert_eq!(l.count(5, "water") > 0, comes, "{high} mm");
        assert_conserved(&l.f, "uphill");
    }
}

/// A pump lifts 15 m from where it stands, less with less force. Without any force water only
/// runs through it, to what is no higher.
#[test]
fn a_pump_lifts_as_high_as_its_force_allows() {
    for (wheels, high, comes) in [(1, 15_000, true), (1, 15_001, false), (0, 1, false), (0, 0, true)] {
        let mut l = Lab::new();
        let [spring, pump] = intake_and_pump(&mut l, 1);
        if wheels == 0 {
            l.change(SiteChange::Remove { entity: EntityId(13) });
        }
        let to = tank_at(&mut l, 30, high);
        l.pipe(31, spring, (11, 0)).unwrap();
        l.pipe(32, pump, to).unwrap();
        l.run(400);
        assert_eq!(l.count(30, "water") > 0, comes, "{wheels} wheels, {high} mm");
        let expected = match (wheels, comes) {
            (0, _) => State::NoPower,
            (_, true) => State::Runs,
            _ => State::OutputFull,
        };
        assert_eq!(state(&l, 11), expected, "{wheels} wheels, {high} mm");
    }
    // Two pumps one above the other: each lifts anew from where it stands.
    let mut l = Lab::new();
    let [spring, pump] = intake_and_pump(&mut l, 1);
    l.highs.insert(20, 14_000);
    l.junction(20, "pump_1").unwrap();
    l.machine(21, "water_wheel");
    l.shaft(22, (21, 0), (20, 2)).unwrap();
    let to = tank_at(&mut l, 30, 29_000);
    for (e, from, to) in [(31, spring, (11, 0)), (32, pump, (20, 0)), (33, (20, 1), to)] {
        l.pipe(e, from, to).unwrap();
    }
    l.run(400);
    assert!(l.count(30, "water") > 0);
}

/// With half of its force it lifts half as high, and a pump that has nothing to do draws none.
#[test]
fn a_weak_pump_lifts_less_and_an_idle_one_costs_nothing() {
    let mut l = Lab::new();
    let watts = |c: &Content| c.transport(c.find_transport("pump_1").unwrap()).unwrap().power_w;
    let wheel = l.c.find_machine("water_wheel").unwrap();
    l.c.machines[usize::from(wheel.0)].generates_w = watts(&l.c) / 2;
    l.f = Factory::new(&l.c, 1);
    let [spring, pump] = intake_and_pump(&mut l, 1);
    // The intake gets all the force it needs from many wheels.
    let gear = |l: &mut Lab, e: u32| l.junction(e, "gearbox_1").unwrap();
    let mut last = (1, drive(&l, 1, "water_intake").1);
    l.change(SiteChange::Remove { entity: EntityId(3) });
    for e in (100..400).step_by(10) {
        gear(&mut l, e);
        l.machine(e + 1, "water_wheel");
        l.shaft(e + 2, (e, 0), (e + 1, 0)).unwrap();
        l.shaft(e + 3, (e, 1), last).unwrap();
        last = (e, 2);
    }
    let low = tank_at(&mut l, 30, 7000);
    l.pipe(31, spring, (11, 0)).unwrap();
    l.pipe(32, pump, low).unwrap();
    l.run(1000);
    let half = l.f.view(&l.c, EntityId(11)).unwrap();
    assert_eq!((half.state, half.power_pct), (State::Slowed, 50));
    let there = l.count(30, "water");
    assert!(there > 0);
    // Above half of its lift nothing comes, but for the second in which it still had all force.
    l.change(SiteChange::Remove { entity: EntityId(32) });
    let high = tank_at(&mut l, 40, 8000);
    l.pipe(33, pump, high).unwrap();
    l.run(1000);
    let some = l.count(40, "water");
    let all = 1000 / 20 * 50;
    assert!(some < all * 6 / 10, "{some} of {all}");
    // The full tank ends it.
    l.change(SiteChange::Remove { entity: EntityId(33) });
    l.run(40);
    let idle = l.f.view(&l.c, EntityId(11)).unwrap();
    assert_eq!((idle.state, idle.power_pct), (State::OutputFull, 100));
    assert_conserved(&l.f, "half a pump");
}

/// One pump doesn't lift what another spring brings in above it.
#[test]
fn the_weight_of_what_is_above_shuts_out_the_weak() {
    let mut l = Lab::new();
    let [spring, pump] = intake_and_pump(&mut l, 1);
    intake(&mut l, 40);
    l.junction(50, "pipe_cross").unwrap();
    let high = tank_at(&mut l, 30, 12_000);
    let second = out(&l, 40, "water_intake");
    for (e, from, to) in [(31, spring, (11, 0)), (32, pump, (50, 0)), (33, second, (50, 1)), (34, (50, 2), high)] {
        l.pipe(e, from, to).unwrap();
    }
    l.run(1200);
    assert_eq!(state(&l, 40), State::OutputFull);
    // Alone the second one doesn't get there either, and the full tank stays full.
    l.change(SiteChange::Remove { entity: EntityId(32) });
    let there = l.count(30, "water");
    l.run(200);
    assert_eq!((l.count(30, "water"), state(&l, 40)), (there, State::OutputFull));
    assert_conserved(&l.f, "two springs");
}

/// Water runs down into the lower tank until that is full; none of it climbs back.
#[test]
fn water_runs_downhill() {
    let mut l = Lab::new();
    let [spring, pump] = intake_and_pump(&mut l, 1);
    l.junction(50, "pipe_cross").unwrap();
    let (high, low) = (tank_at(&mut l, 30, 12_000), tank_at(&mut l, 60, 0));
    for (e, from, to) in [(31, spring, (11, 0)), (32, pump, (50, 0)), (33, (50, 1), high)] {
        l.pipe(e, from, to).unwrap();
    }
    l.run(1200);
    let there = l.count(30, "water");
    assert!(there > 500 && l.count(60, "water") == 0);
    l.change(SiteChange::Remove { entity: EntityId(32) });
    l.pipe(34, (50, 2), low).unwrap();
    l.run(40);
    assert_eq!((l.count(30, "water"), l.count(60, "water")), (0, there));
    l.run(400);
    assert_eq!(l.count(30, "water"), 0);
}

/// Water that a machine gives back is still that behind a pump: a spring leaves room for it.
#[test]
fn a_pump_knows_what_comes_back() {
    let mut l = Lab::new();
    driven(&mut l, 1, "kiln", "coke");
    l.junction(10, "pump_1").unwrap();
    let from = out(&l, 1, "kiln");
    let to = tank_at(&mut l, 30, 0);
    l.pipe(11, from, (10, 0)).unwrap();
    l.pipe(12, (10, 1), to).unwrap();
    let _ = l.put(1, "coal", 50);
    l.run(2000);
    assert!(l.count(30, "coal_tar") > 0);
    // A loop of a pump with itself through a cross moves nothing, and nothing gets lost.
    let mut l = Lab::new();
    let [_, pump] = intake_and_pump(&mut l, 1);
    l.junction(50, "pipe_cross").unwrap();
    l.pipe(51, pump, (50, 0)).unwrap();
    l.pipe(52, (50, 1), (11, 0)).unwrap();
    l.run(100);
    assert_eq!((l.count(11, "water"), state(&l, 11)), (0, State::WaitsForInput));
}
