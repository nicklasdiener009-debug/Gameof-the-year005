//! Every recipe of the workshop machines that asks for its own drive power or handles a liquid, run with the
//! liquid coming through pipes and the power through a shaft.

mod common;

use common::lab::Lab;
use common::port;
use ff_api::*;
use ff_content::*;
use ff_factory::State;

const WORKSHOPS: [&str; 8] =
    ["mill", "kiln", "joiner_bench", "weaving_shed", "crucible", "boiling_vat", "cooperage", "grand_workshop"];

/// The number of the machine's first opening of this kind, either way round for a shaft.
fn opening(c: &Content, machine: MachineId, kind: PortKind, flow: Option<Flow>) -> u8 {
    let ports = &c.machine(machine).unwrap().ports;
    ports.iter().position(|p| p.kind == kind && flow.is_none_or(|f| p.flow == f)).unwrap() as u8
}

fn liquid(c: &Content, goods: &(ItemId, u32)) -> bool {
    c.item(goods.0).unwrap().form != Form::Solid
}

fn inside(lab: &Lab, entity: u32, item: ItemId) -> u32 {
    let view = lab.f.view(&lab.c, EntityId(entity)).unwrap();
    view.inside.iter().filter(|s| s.item == item).map(|s| s.amount).sum()
}

/// Puts the machine up with all it needs and waits for one run of the recipe.
fn run(workshop: &str, recipe: usize) -> Result<(), String> {
    let mut lab = Lab::new();
    let r = lab.c.recipes[recipe].clone();
    let target = lab.c.find_machine(workshop).unwrap();
    let vat = lab.c.find_machine("boiling_vat").unwrap();
    let wheel = lab.c.find_machine("water_wheel").unwrap();
    // One wheel that is strong enough for anything.
    lab.c.machines[usize::from(wheel.0)].generates_w = 200_000;
    let (liquids, solids): (Vec<_>, Vec<_>) = r.inputs.iter().copied().partition(|g| liquid(&lab.c, g));
    // A vat that makes each liquid out of nothing.
    for (n, &(item, amount)) in liquids.iter().enumerate() {
        lab.c.recipes.push(Recipe {
            id: format!("~{n}"),
            machines: vec![vat],
            inputs: vec![],
            outputs: vec![(item, amount)],
            ticks: 1,
            power_w: Some(0),
            ..r.clone()
        });
    }

    lab.machine(1, workshop);
    let set = Some(RecipeId(recipe as u16));
    lab.change(SiteChange::SetRecipe { entity: EntityId(1), recipe: set });

    let mut next = 10;
    for source in (0..liquids.len()).map(|n| format!("~{n}")) {
        lab.machine(next, "boiling_vat");
        lab.recipe(next, &source).unwrap();
        let (from, to) = (
            opening(&lab.c, vat, PortKind::Pipe, Some(Flow::Out)),
            opening(&lab.c, target, PortKind::Pipe, Some(Flow::In)),
        );
        let (kind, from, to) = (lab.c.find_transport("pipe_1").unwrap(), port(next, from), port(1, to));
        lab.change(SiteChange::AddPipe { entity: EntityId(next + 1), kind, from, to, heights: (0, 0) });
        next += 2;
    }
    for (item, amount) in solids {
        lab.try_change(SiteChange::Put { entity: EntityId(1), item, amount }).map_err(|e| format!("put: {e:?}"))?;
    }
    // Without a shaft nothing turns.
    lab.run(200);
    let state = lab.f.view(&lab.c, EntityId(1)).unwrap().state;
    if state != State::NotConnected {
        return Err(format!("without a shaft it is {state:?}"));
    }
    lab.machine(2, "water_wheel");
    let (from, to) = (opening(&lab.c, wheel, PortKind::Shaft, None), opening(&lab.c, target, PortKind::Shaft, None));
    lab.shaft(3, (2, from), (1, to)).map_err(|e| format!("shaft: {e:?}"))?;

    let made = |lab: &Lab| r.outputs.iter().all(|&(item, amount)| inside(lab, 1, item) >= amount);
    for _ in 0..200 {
        lab.run(100);
        if made(&lab) {
            return Ok(());
        }
    }
    let view = lab.f.view(&lab.c, EntityId(1)).unwrap();
    Err(format!("nothing made: {:?} {:?}", view.state, view.inside))
}

#[test]
fn workshop_recipes_with_liquids_and_drive_shafts_run() {
    let c = common::content();
    let (mut tried, mut failed) = (0, vec![]);
    for workshop in WORKSHOPS {
        let machine = c.find_machine(workshop).unwrap();
        for (n, r) in c.recipes.iter().enumerate().filter(|(_, r)| r.machines.contains(&machine)) {
            if r.power_w.is_none() && !r.inputs.iter().chain(&r.outputs).any(|g| liquid(&c, g)) {
                continue;
            }
            tried += 1;
            if let Err(why) = run(workshop, n) {
                failed.push(format!("{workshop} {}: {why}", r.id));
            }
        }
    }
    assert!(tried > 90, "only {tried} recipes");
    assert!(failed.is_empty(), "{} of {tried}:\n{}", failed.len(), failed.join("\n"));
}
