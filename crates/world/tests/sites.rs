//! Whose site it is: the first who builds there has it, until nothing of theirs is left.

mod common;

use common::*;
use ff_api::*;
use ff_base::{Pos, Reader, STEPS_PER_SECOND};
use ff_building::Building;
use ff_terrain::{Land, Map, Pack, Site};
use ff_world::World;
use std::sync::Arc;

/// From the middle of one site to the next.
const WIDE: i32 = 30_000;
const HOUR: u32 = 3600 * STEPS_PER_SECOND as u32;
const THINGS: [&str; 8] = ["oak_log", "plank", "peg", "rope", "iron_bar", "nail", "iron_strap", "timber_beam"];

/// Eight sites in a row. Ada's team 0 and Eve's team 1 begin on the first two, team 2 on
/// the last but nobody is in it. An empty start site is kept for an hour.
fn row() -> (Game, PlayerId) {
    let mut c = easy_content(true);
    c.balance.insert("site_lapse_hours".into(), 1);
    // Its hours are long: no wolf or boar is to move anybody from where they build.
    for id in ["wolf_every_seconds", "boar_charge_mm"] {
        c.balance.insert(id.into(), 0);
    }
    c.transports.iter_mut().filter(|t| t.max_length_mm > 0).for_each(|t| t.max_length_mm = 200_000);
    let mut pack = Pack::bare(Land::made_up(2, |_, _| 0));
    pack.site_kinds = vec!["ore".into()];
    let site = |i: i32| Site { id: format!("s{i}"), kind: 0, region: 0, x: x(i), z: 0, radius_m: 15 };
    pack.sites = (0..8).map(site).collect();
    pack.starts = vec![0, 1, 7];
    let map = Map::new(&c, pack).unwrap();
    let mut w = World::new(Arc::new(c), Arc::new(map), 1).unwrap();
    w.apply(&started(1)).unwrap();
    let [ada, eve] = [("Ada", 0), ("Eve", 1)].map(|(name, team)| w.apply(&join(name, team)).unwrap().unwrap());
    let mut g = Game { w, me: eve };
    g.conjure(&THINGS);
    g.me = ada;
    g.conjure(&THINGS);
    (g, eve)
}
fn x(site: i32) -> i32 {
    site * WIDE - 105_000
}
/// Puts it on this site, `z` north of where everybody walks.
fn on(g: &mut Game, id: &str, site: i32, z: i32) -> Result<EntityId, Refusal> {
    g.walk(x(site), -8000);
    g.try_place(id, x(site), z, 0)
}
fn owners(w: &World) -> Vec<Option<u16>> {
    (0..8).map(|s| w.owner(SiteId(s)).map(|t| t.0)).collect()
}

const NOT_YOURS: Result<EntityId, Refusal> = Err(Refusal::NotYours {});

#[test]
fn the_first_who_builds_has_the_site() {
    let (mut g, eve) = row();
    let ada = g.me;
    assert_eq!(owners(&g.w), [Some(0), Some(1), None, None, None, None, None, Some(2)]);
    let chest = on(&mut g, "chest", 2, 0).unwrap();
    let bench = g.place("shaping_bench", x(2), 8000, 0);
    assert_eq!(g.w.owner(SiteId(2)), Some(TeamId(0)));

    // Machines and junctions of others are refused, also where somebody begins who hasn't
    // built or come yet. A wall is no claim, and nobody's to forbid.
    g.me = eve;
    for site in [2, 0, 7] {
        assert_eq!(on(&mut g, "chest", site, -4000), NOT_YOURS);
        assert_eq!(on(&mut g, "splitter", site, -4000), NOT_YOURS);
    }
    let wall = on(&mut g, "timber_wall", 2, -4000).unwrap();
    on(&mut g, "timber_wall", 3, -4000).unwrap();
    assert_eq!(owners(&g.w)[2..4], [Some(0), None]);

    // The last thing that counts decides, not the one that was there first.
    g.me = ada;
    g.walk(x(2), -8000);
    g.act(PlayerCommand::Remove { entity: chest });
    g.me = eve;
    assert_eq!(on(&mut g, "chest", 2, 0), NOT_YOURS);
    g.me = ada;
    g.act(PlayerCommand::Remove { entity: bench });
    g.me = eve;
    let hers = on(&mut g, "chest", 2, 0).unwrap();
    g.act(PlayerCommand::Remove { entity: wall });
    g.me = ada;
    assert_eq!(on(&mut g, "chest", 2, 8000), NOT_YOURS);
    assert_eq!(g.attempt(PlayerCommand::Remove { entity: hers }), Err(Refusal::NotYours {}));
    g.assert_balanced();
}

#[test]
fn a_line_stays_off_the_sites_of_others() {
    let (mut g, eve) = row();
    let ada = g.me;
    let chest = on(&mut g, "chest", 3, 0).unwrap();
    let bench = g.place("shaping_bench", x(3), 8000, 0);
    let ends = (port(chest, 1), port(bench, 0));
    let straight = way(&g.w, g.line("belt_1"), ends.0, ends.1);
    let [out, into] = [ends.0, ends.1].map(|p| g.w.building().port(g.w.content(), p).unwrap().pos);
    let (first, last) = (out.plus(Pos::new(0, 0, 1000)), into.plus(Pos::new(0, 0, -1000)));
    let aside = |far: i32| vec![first, Pos { x: far, ..first }, Pos { x: far, ..last }, last];
    let via = |via| PlayerCommand::PlaceLine { kind: g.line("belt_1"), from: ends.0, to: ends.1, via };
    let (straight, aside, beyond) = (via(straight), via(aside(x(4) - 14_000)), via(aside(x(5) - 14_000)));
    g.me = eve;
    let hers = on(&mut g, "chest", 4, 8000).unwrap();
    g.me = ada;
    assert_eq!(g.attempt(aside.clone()), Err(Refusal::NotYours {}));
    // Nor right over it, with all its corners elsewhere.
    assert_eq!(g.attempt(beyond), Err(Refusal::NotYours {}));
    g.act(straight);
    let belt = g.newest();
    g.act(PlayerCommand::Remove { entity: belt });
    // The same way is good while nobody has the other site.
    g.me = eve;
    g.act(PlayerCommand::Remove { entity: hers });
    g.me = ada;
    g.act(aside);
}

#[test]
fn a_team_has_at_most_five_sites() {
    let (mut g, eve) = row();
    let ada = g.me;
    // The empty one where they begin counts.
    let chests: Vec<EntityId> = [2, 3, 4, 5].map(|s| on(&mut g, "chest", s, 0).unwrap()).into();
    assert_eq!(on(&mut g, "chest", 6, 0), Err(Refusal::TooManySites {}));
    assert_eq!(g.w.sites_of(TeamId(0)).map(|s| s.0).collect::<Vec<_>>(), [0, 2, 3, 4, 5]);
    on(&mut g, "timber_wall", 6, -4000).unwrap();
    g.conjure(&THINGS);
    on(&mut g, "shaping_bench", 5, 8000).expect("more on an own site");
    on(&mut g, "chest", 0, 0).expect("the start site is one of the five");
    g.me = eve;
    let hers = on(&mut g, "chest", 6, 0).unwrap();
    g.act(PlayerCommand::Remove { entity: hers });
    g.me = ada;
    g.walk(x(2), -8000);
    g.act(PlayerCommand::Remove { entity: chests[0] });
    on(&mut g, "chest", 6, 0).unwrap();
}

#[test]
fn the_market_counts_what_is_made_on_every_claimed_site() {
    let (mut g, _) = row();
    // Not the site where the team began.
    let bench = on(&mut g, "shaping_bench", 2, 0).unwrap();
    g.act(PlayerCommand::SetRecipe { entity: bench, recipe: Some(g.recipe("plank")) });
    g.walk(x(2), -4000);
    let logs = PlayerCommand::Put { entity: bench, item: g.item("oak_log"), amount: 20 };
    g.act(logs);
    g.run(HOUR / 60);
    let plank = g.item("plank");
    let fresh = |team| g.w.market_view(TeamId(team)).goods.iter().find(|good| good.item == plank).unwrap().fresh;
    assert!(fresh(0) > 0, "{:?}", g.w.market_view(TeamId(0)));
    assert_eq!(fresh(1), 0);
}

#[test]
fn an_empty_start_lapses_when_no_machine_works() {
    let (mut g, eve) = row();
    let ada = g.me;
    g.run(HOUR / 60 * 50);
    let bench = on(&mut g, "shaping_bench", 0, 0).unwrap();
    g.act(PlayerCommand::SetRecipe { entity: bench, recipe: Some(g.recipe("nail")) });
    g.walk(x(0), -4000);
    let some = PlayerCommand::Put { entity: bench, item: g.item("iron_bar"), amount: 20 };
    g.act(some);
    g.run(HOUR / 60);
    g.act(PlayerCommand::Remove { entity: bench });

    // An hour counts from when a machine last worked, also through a save.
    g.run(HOUR / 60 * 50);
    g.w = loaded(&g.w, &g.w.sections()).unwrap();
    g.me = eve;
    assert_eq!(on(&mut g, "chest", 0, 0), NOT_YOURS);
    assert_eq!(owners(&g.w)[..2], [Some(0), None], "nothing ever worked at Eve's");
    g.run(HOUR / 60 * 11);
    // The place of a team that has never been here is kept.
    assert_eq!(owners(&g.w), [None, None, None, None, None, None, None, Some(2)]);
    let hers = on(&mut g, "chest", 0, 0).unwrap();
    g.me = ada;
    assert_eq!(on(&mut g, "chest", 0, 8000), NOT_YOURS);

    // Whatever stands holds the site, working or not: nothing is destroyed or shared.
    g.run(HOUR * 2);
    assert_eq!(on(&mut g, "chest", 0, 8000), NOT_YOURS);
    g.me = eve;
    g.walk(x(0), -8000);
    g.act(PlayerCommand::Remove { entity: hers });
    g.me = ada;
    on(&mut g, "chest", 0, 8000).unwrap();
}

#[test]
fn a_save_with_two_teams_on_a_site_is_refused() {
    let (mut g, _) = row();
    let chest = on(&mut g, "chest", 2, 0).unwrap();
    g.place("chest", x(2), 8000, 0);
    let mut saved = g.w.sections();
    assert_eq!(owners(&loaded(&g.w, &saved).unwrap()), owners(&g.w));
    let c = g.w.content().clone();
    let mut own = Vec::new();
    g.w.building().write(&mut own);
    let mut forged = Building::read(&c, &mut Reader::new(&own)).unwrap();
    let mut built = forged.get(chest).unwrap().clone();
    built.team = TeamId(1);
    forged.show(&c, chest, built);
    let part = saved.iter_mut().find(|s| s.bytes == own).unwrap();
    part.bytes.clear();
    forged.write(&mut part.bytes);
    assert!(loaded(&g.w, &saved).err().unwrap().contains("two teams"));
}

/// Whoever rides along on a cart is put off before it drives onto the land of others.
#[test]
fn no_cart_carries_anybody_onto_the_land_of_others() {
    let (mut g, eve) = row();
    let ada = g.me;
    let items = |g: &Game, id: &str| {
        let c = g.w.content();
        let cost = match c.find_machine(id) {
            Some(machine) => &c.machine(machine).unwrap().build_cost,
            None => &c.transport(g.line(id)).unwrap().build_cost,
        };
        cost.iter().map(|(i, _)| c.item(*i).unwrap().id.clone()).collect::<Vec<_>>()
    };
    let yards = [2, 4].map(|site| {
        items(&g, "cart_stop").iter().for_each(|id| g.conjure(&[id]));
        on(&mut g, "cart_stop", site, 6000).unwrap()
    });
    let stop = |yard, load| RouteStop { yard, load, only: None, via: vec![], wait: Some(0) };
    g.act(PlayerCommand::SetRoute { route: None, stops: vec![stop(yards[0], true), stop(yards[1], false)] });
    let route = g.w.carts().routes().next().unwrap().0;
    items(&g, "cart").iter().for_each(|id| g.conjure(&[id]));
    g.walk(x(2), -8000);
    g.walk(x(2), -4000);
    g.act(PlayerCommand::AssignCart { route, kind: g.line("cart") });
    let cart = g.w.carts().all().next().unwrap().0;
    // Ada sits on it at its first stop, and Eve claims the site between the yards.
    g.act(PlayerCommand::Mount { entity: cart });
    g.me = eve;
    on(&mut g, "chest", 3, -4000).unwrap();
    let place = |g: &Game| g.w.players().get(ada).unwrap().pos;
    let mut before = place(&g);
    for step in 0.. {
        assert!(step < 60 * 60, "she still sits there");
        g.run(1);
        if !g.w.animals().carries(ada) {
            break;
        }
        before = place(&g);
    }
    assert!(before.x > x(2) + 5000, "she rode up to the border: {before:?}");
    assert_ne!(g.w.owner(g.w.map().site_at(place(&g).x, place(&g).z)), Some(TeamId(1)));
    // On it goes without her, and nobody gets on there.
    g.run(60);
    let over = place(&g);
    assert!(g.try_as(ada, PlayerCommand::Mount { entity: cart }).is_err(), "{over:?}");
}
