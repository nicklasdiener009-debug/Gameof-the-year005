//! Whoever is struck down wakes beside the bedroll they chose, and where their team began without one.

mod common;

use common::*;
use ff_api::*;
use ff_base::{Pos, STEPS_PER_SECOND};

/// Ada and Bo of one team. A stray strikes down whoever stands there.
fn game() -> (Game, PlayerId) {
    let mut c = easy_content(true);
    for (id, value) in
        [("stray_dark_permille", 0), ("stray_first_played_minutes", 0), ("stray_every_seconds", 1), ("fight_lie_s", 2)]
    {
        assert!(c.balance.insert(id.into(), value).is_some(), "{id}");
    }
    let mut g = Game::new(c);
    let bo = g.join("Bo", 0);
    g.conjure(&["linen_thread", "flax_fibre"]);
    (g, bo)
}

fn flat(a: Pos, b: Pos) -> f64 {
    f64::from(a.x - b.x).hypot(f64::from(a.z - b.z))
}

fn middle(g: &Game, bed: EntityId) -> Pos {
    let space = g.w.building().solid(bed).unwrap();
    Pos::new(space.low.x.midpoint(space.high.x), space.low.y, space.low.z.midpoint(space.high.z))
}

/// She is struck down; where she stands again.
fn wakes(g: &mut Game) -> Pos {
    let me = g.me;
    for down in [true, false] {
        let mut steps = 0;
        while g.w.fights().has_fallen(me) != down {
            g.run(1);
            steps += 1;
            assert!(steps < 300 * STEPS_PER_SECOND, "nobody strikes her down, or she stays there");
        }
    }
    g.pos()
}

#[test]
fn one_wakes_beside_the_chosen_bedroll() {
    let (mut g, bo) = game();
    let start = g.pos();
    let first = g.place("bedroll", start.x + 5000, start.z, 0);
    let second = g.place("bedroll", start.x, start.z + 6000, 1);
    assert_eq!((g.w.wakes_at(g.me), g.w.wakes_at(bo)), (Some(first), None), "one's own first bedroll, without asking");
    assert_eq!(g.w.bedrolls(TeamId(0)).count(), 2);
    let at = wakes(&mut g);
    assert!(flat(at, middle(&g, first)) < 2500.0, "{at:?}");

    // Chosen while lying there, and it holds over a save.
    while !g.w.fights().has_fallen(g.me) {
        g.run(1);
    }
    g.act(PlayerCommand::WakeAt { bed: Some(second) });
    g.w = loaded(&g.w, &g.w.sections()).unwrap();
    let at = wakes(&mut g);
    assert!(flat(at, middle(&g, second)) < 2500.0, "{at:?}");

    // The bedroll is gone: back to where the team began.
    g.act(PlayerCommand::Remove { entity: second });
    assert_eq!(g.w.wakes_at(g.me), None);
    let sections = g.w.sections();
    assert_eq!(loaded(&g.w, &sections).unwrap().sections(), sections);
    let at = wakes(&mut g);
    assert!(flat(at, g.w.map().start(TeamId(0))) < 2500.0, "{at:?}");
}

#[test]
fn four_bedrolls_for_a_team_and_none_of_others() {
    let (mut g, _) = game();
    let cy = g.join("Cy", 1);
    let start = g.pos();
    let beds: Vec<EntityId> = (0..4).map(|n| g.place("bedroll", start.x + 3000, start.z + n * 3000, 0)).collect();
    assert_eq!(g.try_place("bedroll", start.x - 3000, start.z, 0), Err(Refusal::NoRoom {}));
    assert_eq!(g.try_as(cy, PlayerCommand::WakeAt { bed: Some(beds[0]) }), Err(Refusal::NoSuchThing {}));
    assert_eq!(g.attempt(PlayerCommand::WakeAt { bed: Some(EntityId(9999)) }), Err(Refusal::NoSuchThing {}));
    g.act(PlayerCommand::WakeAt { bed: None });
    assert_eq!(g.w.wakes_at(g.me), None);
}

#[test]
fn nobody_wakes_on_the_land_of_others_nor_behind_a_wall() {
    let (mut g, _) = game();
    let cy = g.join("Cy", 1);
    // Where another team began is their land.
    let home = g.w.players().get(cy).unwrap().pos;
    let theirs = g.w.map().site_at(home.x, home.z);
    assert_eq!(g.w.owner(theirs), Some(TeamId(1)));
    g.walk(home.x - 4000, home.z);
    assert_eq!(g.try_place("bedroll", home.x + 2000, home.z, 0), Err(Refusal::NotYours {}));

    // A wall close to one side of her own: she wakes on the side where she can walk to it.
    let start = g.w.map().start(TeamId(0));
    g.walk(start.x, start.z);
    g.conjure(&["plank", "timber_beam", "nail", "peg", "iron_strap"]);
    let bed = g.place("bedroll", start.x + 6000, start.z, 0);
    g.place("palisade", start.x + 6000 + 850, start.z, 1);
    let at = wakes(&mut g);
    assert!(flat(at, middle(&g, bed)) < 2500.0 && at.x < start.x + 6000 + 850, "{at:?}");
}
