//! The villages make some goods for a small team and bring them to its chests.

mod common;

use common::*;
use ff_api::{EntityId, PlayerCommand, Refusal, TeamId};
use ff_base::STEPS_PER_TICK;
use ff_content::How;

const TEAM: TeamId = TeamId(0);
/// Ticks between two loads.
const LOAD: u64 = 200;

fn steps(ticks: u64) -> u32 {
    (ticks * STEPS_PER_TICK) as u32
}

/// A player alone who has done nothing yet but may make everything. Only `goods` places are open.
fn small(goods: i64) -> Game {
    let mut c = easy_content(false);
    let all = c.unlocks.iter().flat_map(|u| u.recipes.clone()).collect::<Vec<_>>();
    let machines = c.unlocks.iter().flat_map(|u| u.machines.clone()).collect::<Vec<_>>();
    for u in c.unlocks.iter_mut().filter(|u| u.how == How::Start) {
        (u.recipes, u.machines) = (all.clone(), machines.clone());
    }
    for (key, value) in [("village_goods_start_1", goods), ("village_goods_pct_1", 0), ("village_goods_pct_2", 0)] {
        assert!(c.balance.insert(key.into(), value).is_some(), "{key}");
    }
    let mut g = Game::new(c);
    g.conjure(&["plank", "nail", "iron_strap", "peg", "timber_beam"]);
    g
}

fn chest(g: &mut Game, n: i32) -> EntityId {
    let at = g.pos();
    g.place("chest", at.x - 4_000 + 3_000 * n, at.z + 3_000, 0)
}

fn ask(g: &Game, store: EntityId, item: &str) -> PlayerCommand {
    PlayerCommand::AskVillage { store, item: (!item.is_empty()).then(|| g.item(item)) }
}

/// Two goods that the villages make and that stack.
fn goods(g: &Game) -> [String; 3] {
    let c = g.w.content();
    let mut fit = (0..c.items.len() as u16)
        .map(ff_content::ItemId)
        .filter(|i| c.village_recipe(*i).is_some())
        .map(|i| c.item(i).unwrap().id.clone());
    [fit.next().unwrap(), fit.next().unwrap(), fit.next().unwrap()]
}

#[test]
fn a_player_alone_gets_goods_until_the_chest_has_enough() {
    let mut g = small(1);
    let store = chest(&mut g, 0);
    let [good, other, _] = goods(&g);
    g.act(ask(&g, store, &good));
    assert_eq!(g.attempt(ask(&g, store, &other)), Err(Refusal::Busy {}), "one good to a chest");
    let second = chest(&mut g, 1);
    assert_eq!(g.attempt(ask(&g, second, &other)), Err(Refusal::NoRoom {}), "the only place is taken");

    // As fast as the content says, to the piece.
    let (from, before) = (g.w.tick() / LOAD * LOAD, g.inside(store, &good));
    let item = g.item(&good);
    let (pieces, ticks) = g.w.content().village_rate(item, g.w.progress().team(TEAM).unwrap().stage()).unwrap();
    g.run(steps(LOAD * 3));
    let till = g.w.tick() / LOAD * LOAD;
    let due = till * pieces / ticks - from * pieces / ticks;
    let stack = g.w.content().item(item).unwrap().stack;
    let most = stack * g.w.content().balance["village_stacks"] as u32;
    assert_eq!(u64::from(g.inside(store, &good) - before), due.min(most.into()));

    // It ends at so many stacks, and begins again when there is room.
    for _ in 0..200 {
        if g.inside(store, &good) >= most {
            break;
        }
        g.run(steps(LOAD * 10));
    }
    assert_eq!(g.inside(store, &good), most);
    g.run(steps(LOAD * 2));
    assert_eq!(g.inside(store, &good), most);
    g.act(PlayerCommand::Take { entity: store, item, amount: 5 });
    g.run(steps(LOAD * 40));
    assert_eq!(g.inside(store, &good), most);
    g.assert_balanced();
}

#[test]
fn a_nearly_full_chest_gets_what_fits() {
    let mut g = small(1);
    let store = chest(&mut g, 0);
    let good = goods(&g)[0].clone();
    g.act(ask(&g, store, &good));
    let slots = u32::from(g.w.content().machine(g.w.content().find_machine("chest").unwrap()).unwrap().slots);
    let (nail, stack) = (g.item("nail"), g.w.content().item(g.item("nail")).unwrap().stack);
    while g.inside(store, "nail") < (slots - 1) * stack {
        g.conjure(&["nail"]);
        let amount = g.has("nail").min((slots - 1) * stack - g.inside(store, "nail"));
        g.act(PlayerCommand::Put { entity: store, item: nail, amount });
    }
    let one = g.w.content().item(g.item(&good)).unwrap().stack;
    for _ in 0..200 {
        g.run(steps(LOAD * 10));
        if g.inside(store, &good) == one {
            return g.assert_balanced();
        }
    }
    panic!("only {} of {one}", g.inside(store, &good));
}

#[test]
fn the_number_of_goods_grows_with_the_steps() {
    let c = easy_content(true);
    let g = Game::new(c);
    let team = g.w.progress().team(TEAM).unwrap();
    let (done, view) = (team.steps_done(g.w.content()), g.w.village_view(TEAM));
    let balance = |key: &str| g.w.content().balance[key] as u64;
    let most = |steps: u64| balance("village_goods_start_1") + steps * balance("village_goods_pct_1") / 100;
    assert_eq!(u64::from(view.most), most(done));
    let next = (1..=team.steps_left(g.w.content())).find(|n| most(done + n) > most(done)).unwrap_or(0);
    assert_eq!(u64::from(view.next_in), next);
}

#[test]
fn a_good_moves_freely_but_another_one_takes_time() {
    let mut g = small(1);
    let (first, second) = (chest(&mut g, 0), chest(&mut g, 1));
    let [good, other, _] = goods(&g);
    // Before anything came, minds may be changed.
    g.act(ask(&g, first, &good));
    g.act(ask(&g, first, ""));
    g.act(ask(&g, first, &other));
    g.act(ask(&g, first, ""));
    assert_eq!(g.attempt(ask(&g, first, "")), Err(Refusal::NoSuchThing {}));
    g.act(ask(&g, first, &good));
    let come = |g: &mut Game, store| {
        let had = g.inside(store, &good);
        g.run(steps(LOAD * 40));
        g.inside(store, &good) > had
    };
    assert!(come(&mut g, first));
    g.act(ask(&g, second, &good));
    assert!(!come(&mut g, first) && come(&mut g, second));

    // The chest is gone: nothing comes, and it can still be brought elsewhere.
    g.act(PlayerCommand::Remove { entity: second });
    g.run(steps(LOAD * 2));
    g.act(ask(&g, first, &good));
    g.act(ask(&g, first, ""));
    assert_eq!(g.attempt(ask(&g, first, &other)), Err(Refusal::NoRoom {}), "the village rests");

    // Saved and loaded, it still does.
    let again = loaded(&g.w, &g.w.sections()).unwrap();
    assert_eq!(again.village_view(TEAM), g.w.village_view(TEAM));
    assert_eq!((again.village_view(TEAM).goods.len(), again.village_view(TEAM).rest.len()), (0, 1));
    let rest = g.w.content().balance["village_rest_minutes"] as u64;
    g.run(steps(rest * 60 * 20));
    g.act(ask(&g, first, &other));
    g.assert_balanced();
}

#[test]
fn more_players_get_less_and_four_nothing() {
    let mut g = small(3);
    let stores = [chest(&mut g, 0), chest(&mut g, 1), chest(&mut g, 2)];
    let goods = goods(&g);
    for (store, good) in stores.iter().zip(&goods) {
        g.act(ask(&g, *store, good));
    }
    g.run(steps(LOAD * 40));
    let held = |g: &Game| [0, 1, 2].map(|n| g.inside(stores[n], &goods[n]));
    assert!(held(&g).iter().all(|n| *n > 0), "{:?}", held(&g));

    // With a second player the newest good ends. Another team can't send anybody home.
    let empty = |g: &mut Game| {
        for (store, good) in stores.iter().zip(&goods) {
            let (item, amount) = (g.item(good), g.inside(*store, good));
            if amount > 0 {
                g.act(PlayerCommand::Take { entity: *store, item, amount });
            }
        }
    };
    g.join("Bo", 0);
    let eve = g.join("Eve", 1);
    assert_eq!(g.w.village_view(TEAM).most, 2);
    assert_eq!(g.try_as(eve, ask(&g, stores[0], "")), Err(Refusal::NotYours {}));
    empty(&mut g);
    g.run(steps(LOAD * 40));
    let two = held(&g);
    assert!(two[0] > 0 && two[1] > 0 && two[2] == 0, "{two:?}");
    g.join("Cy", 0);
    g.join("Di", 0);
    assert_eq!((g.w.village_view(TEAM).most, g.w.village_view(TEAM).next_in), (0, 0));
    empty(&mut g);
    g.run(steps(LOAD * 40));
    assert_eq!(held(&g), [0, 0, 0]);
    g.assert_balanced();
}

#[test]
fn nothing_comes_while_nobody_is_there() {
    let mut g = small(1);
    let store = chest(&mut g, 0);
    let good = goods(&g)[0].clone();
    g.act(ask(&g, store, &good));
    act(&mut g.w, &leave(g.me)).unwrap();
    let had = g.inside(store, &good);
    g.run(steps(LOAD * 40));
    assert_eq!(g.inside(store, &good), had);
}

#[test]
fn only_what_the_team_may_make_and_no_great_delivery() {
    let mut g = small(1);
    let store = chest(&mut g, 0);
    let at = g.pos();
    g.conjure(&["iron_bar", "rope"]);
    let bench = g.place("shaping_bench", at.x, at.z - 5_000, 0);
    let good = goods(&g)[0].clone();
    assert_eq!(g.attempt(ask(&g, bench, &good)), Err(Refusal::NotPossibleHere {}), "no chest");
    let c = g.w.content().clone();
    let asked = c.item(c.stages[0].delivery[0].0).unwrap().id.clone();
    for no in [asked.as_str(), "iron_ore"] {
        assert_eq!(g.attempt(ask(&g, store, no)), Err(Refusal::NotPossibleHere {}), "{no}");
    }

    // With the real path, a good that comes later is refused.
    let c = easy_content(false);
    let first: Vec<_> = c.unlocks.iter().filter(|u| u.how == How::Start).flat_map(|u| &u.recipes).collect();
    let late = (0..c.items.len() as u16)
        .map(ff_content::ItemId)
        .find(|i| c.village_recipe(*i).is_some_and(|r| !first.contains(&&c.find_recipe(&r.id).unwrap())))
        .unwrap();
    let mut open = easy_content(false);
    let chest_id = open.find_machine("chest").unwrap();
    open.unlocks.iter_mut().filter(|u| u.how == How::Start).for_each(|u| u.machines.push(chest_id));
    let mut g = Game::new(open);
    g.conjure(&["plank", "nail", "peg", "iron_strap"]);
    let store = chest(&mut g, 0);
    let command = PlayerCommand::AskVillage { store, item: Some(late) };
    assert_eq!(g.attempt(command), Err(Refusal::NotUnlocked {}));
}
