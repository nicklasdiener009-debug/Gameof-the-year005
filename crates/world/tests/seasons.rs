//! The year goes round for everybody at once: fields and sails change their pace, and a
//! client's copy, a late joiner and a loaded save all stay the same as the server.

mod common;
use common::*;
use ff_base::STEPS_PER_TICK;
use ff_content::Season;

/// One minute, in world steps.
const SEASON: u32 = 1200 * STEPS_PER_TICK as u32;

#[test]
fn two_players_see_the_same_year() {
    let mut c = easy_content(true);
    c.balance.insert("season_minutes".into(), 1);
    // Every machine may be built here without a horse.
    c.machines.iter_mut().for_each(|m| m.power_w = 0);
    let mut g = Game::new(c);
    g.join("Bea", 0);
    let c = g.w.content().clone();
    let flax = g.item("flax");
    let farm = c.machines.iter().find(|m| m.extracts.iter().any(|r| c.resource(*r).unwrap().item == flax));
    let farm = farm.expect("something harvests flax").id.clone();
    for id in [farm.as_str(), "windmill"] {
        let cost = &c.machine(c.find_machine(id).unwrap()).unwrap().build_cost;
        cost.iter().for_each(|(item, _)| g.conjure(&[&c.item(*item).unwrap().id]));
    }
    let start = g.pos();
    let mill = g.place("windmill", start.x + 1000, start.z + 9_000, 0);
    let (_, ore) = g.deposit(flax).expect("flax on the test map");
    g.walk(ore.x - 10_000, ore.z);
    let field = g.place(&farm, ore.x, ore.z, 0);
    let mut mirror = Mirror::new(&g.w);
    mirror.start(&g.w);
    g.w.take_changes();

    let first_end = (g.w.tick() / 1200 + 1) * 1200;
    assert_eq!(c.season(g.w.tick()), Season::Spring);
    let run_to = |g: &mut Game, tick: u64| {
        while g.w.tick() < tick {
            g.run(1);
        }
    };
    // What the field brings in ten seconds less than a whole season, and the force of the sails.
    let mut seen = vec![];
    run_to(&mut g, first_end);
    for season in 0..4u64 {
        let begins = first_end + season * 1200;
        run_to(&mut g, begins);
        // Emptied, so that a full store never stands in the way.
        let amount = g.inside(field, "flax");
        let command = ff_api::PlayerCommand::Take { entity: field, item: flax, amount };
        // Not by `act`, which would keep the change from the copy.
        g.w.apply(&ff_api::Command::Player { player: g.me, command }).unwrap();
        g.run(1);
        let before = g.inside(field, "flax");
        run_to(&mut g, begins + 1190);
        let supply = g.w.factory().power(mill).map_or(0, |p| p.supply);
        seen.push((c.season(g.w.tick()), g.inside(field, "flax") - before, supply));
    }
    assert_eq!(
        seen.iter().map(|s| s.0).collect::<Vec<_>>(),
        [Season::Summer, Season::Autumn, Season::Winter, Season::Spring]
    );
    let grown: Vec<u32> = seen.iter().map(|s| s.1).collect();
    assert!(grown[0] > grown[1] && grown[1] > grown[3] && grown[3] > grown[2], "{grown:?}");
    let changes = g.w.take_changes();
    mirror.follow(&g.w, changes);
    // Somebody who joins late, and a server that loads its save, see the same.
    Mirror::new(&g.w).start(&g.w);
    let saved = g.w.sections();
    let mut back = loaded(&g.w, &saved).unwrap();
    (0..SEASON).for_each(|_| back.advance());
    g.run(SEASON);
    assert!(back.sections() == g.w.sections(), "a loaded world runs on differently");
}
