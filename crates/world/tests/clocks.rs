//! Guild clocks with two players of one team and one of another: mend, choose a bonus,
//! keep a drawing and switch a machine to the recipe it gives.

mod common;

use common::*;
use ff_api::{Event, PlayerCommand, Refusal, TeamId};
use ff_content::ClockId;
use ff_factory::Aid;

fn afford(g: &mut Game, machine: &str) {
    let id = g.w.content().find_machine(machine).unwrap();
    let cost = g.w.content().machine(id).unwrap().build_cost.clone();
    let cost: Vec<String> = cost.iter().map(|(i, _)| g.w.content().item(*i).unwrap().id.clone()).collect();
    g.conjure(&cost.iter().map(String::as_str).collect::<Vec<_>>());
}

#[test]
fn a_mended_clock_gives_an_alternate_recipe_that_a_machine_can_run() {
    let clock = ClockId(0);
    let mut c = easy_content(false);
    for u in &mut c.unlocks {
        // Everything but the drawings from the start, so that their machines can be built.
        if u.how == ff_content::How::Milestone {
            u.how = ff_content::How::Start;
        }
    }
    let spawn = Game::new(c.clone()).pos();
    (c.clocks[0].x, c.clocks[0].z) = (spawn.x, spawn.z);
    c.clocks[0].goods.iter_mut().for_each(|(_, n)| *n = 1);
    let mut g = Game::new(c);
    let bo = g.join("Bo", 0);
    let eve = g.join("Eve", 1);
    let goods = g.w.content().clocks[0].goods.clone();
    let names: Vec<String> = goods.iter().map(|(i, _)| g.w.content().item(*i).unwrap().id.clone()).collect();
    g.conjure(&names.iter().map(String::as_str).collect::<Vec<_>>());
    g.w.take_events();

    let (item, amount) = goods[0];
    let give = PlayerCommand::GiveForClock { clock, bonus: 0, item, amount };
    let far = PlayerCommand::GiveForClock { clock: ClockId(1), bonus: 0, item, amount };
    assert_eq!(g.attempt(far), Err(Refusal::TooFar {}));
    assert_eq!(g.try_as(bo, give.clone()), Err(Refusal::NotEnoughItems {}));
    for &(item, amount) in &goods {
        g.act(PlayerCommand::GiveForClock { clock, bonus: 0, item, amount });
    }
    assert!(g.w.take_events().contains(&Event::ClockChanged { clock }));
    let choices = g.w.progress().drawings(ff_api::TeamId(0), clock).to_vec();
    assert!(!choices.is_empty());
    let keep = PlayerCommand::KeepDrawing { clock, unlock: choices[0] };
    assert_eq!(g.try_as(eve, keep.clone()), Err(Refusal::TooFar {}));
    // The teammate chooses; the recipe is the whole team's.
    g.try_as(bo, keep.clone()).unwrap();
    assert_eq!(g.try_as(bo, keep), Err(Refusal::NotPossibleHere {}));

    let recipe = g.w.content().unlock(choices[0]).unwrap().recipes[0];
    let machine = g.w.content().recipe(recipe).unwrap().machines[0];
    let team = |g: &Game, t| g.w.progress().team(ff_api::TeamId(t)).unwrap().may_make(recipe);
    assert!(team(&g, 0) && !team(&g, 1));
    let name = g.w.content().machine(machine).unwrap().id.clone();
    afford(&mut g, &name);
    let built = g.place(&name, spawn.x + 5000, spawn.z + 5000, 0);
    g.act(PlayerCommand::SetRecipe { entity: built, recipe: Some(recipe) });

    g.act(PlayerCommand::GiveForClock { clock, bonus: 2, item, amount: 0 });
    let news = g.w.progress().clock_looks(g.w.content(), ff_api::TeamId(0));
    assert_eq!((news.len(), news[0].mended, news[0].bonus, news[0].drawings.len()), (1, true, 2, 0));

    // It is all in the save.
    let again = loaded(&g.w, &g.w.sections()).unwrap();
    assert_eq!(again.progress(), g.w.progress());
}

/// Another bonus is paid for, and each does what it says to what stands nearby. A copy of the
/// factories that gets only the changes stays the same.
#[test]
fn each_bonus_acts_on_what_stands_near_the_clock() {
    let clock = ClockId(0);
    let mut c = easy_content(true);
    let spawn = Game::new(c.clone()).pos();
    (c.clocks[0].x, c.clocks[0].z, c.clocks[0].reach_mm) = (spawn.x, spawn.z, 1_000_000);
    c.clocks[0].strength_pct = 20;
    c.balance.insert("clock_new_bonus_pct".into(), 100);
    let paid: Vec<_> = c.clocks[0].goods.clone();
    let mut g = Game::new(c);
    let names: Vec<String> = paid.iter().map(|(i, _)| g.w.content().item(*i).unwrap().id.clone()).collect();
    let fill = |g: &mut Game, bonus: u8| {
        for ((item, amount), name) in paid.iter().zip(&names) {
            let mut left = *amount;
            while left > 0 {
                g.conjure(&[name]);
                let n = left.min(g.has(name));
                let give = PlayerCommand::GiveForClock { clock, bonus, item: *item, amount: n };
                g.act(give);
                left -= n;
            }
        }
    };
    let bonus = |g: &Game| g.w.progress().clock_looks(g.w.content(), TeamId(0))[0].bonus;
    fill(&mut g, 0);

    afford(&mut g, "joiner_bench");
    let bench = g.place("joiner_bench", spawn.x + 5000, spawn.z + 6000, 0);
    let aid = |g: &Game, entity| g.w.factory().aid(entity).unwrap();
    let mut mirror = Mirror::new(&g.w);
    mirror.start(&g.w);
    g.w.take_changes();
    let after = |g: &mut Game| {
        g.run(61);
        aid(g, bench)
    };
    assert_eq!(after(&mut g), Aid::default());
    let first = (paid[0].0, 0);
    g.act(PlayerCommand::GiveForClock { clock, bonus: 2, item: first.0, amount: first.1 });
    assert_eq!((bonus(&g), after(&mut g)), (2, Aid { speed: 0, force: 20 }));

    // it is all in the save, and loading changes nothing
    let mut again = loaded(&g.w, &g.w.sections()).unwrap();
    (0..61).for_each(|_| again.advance());
    assert_eq!(again.take_changes(), []);

    // for a bench there is nothing to dig up
    fill(&mut g, 1);
    assert_eq!((bonus(&g), after(&mut g)), (1, Aid::default()));
    let (deposit, at) = g.deposit(g.item("iron_ore")).unwrap();
    assert!(at.distance(spawn) < 1_000_000, "{deposit:?} is out of reach");
    g.walk(at.x + 6000, at.z + 6000);
    afford(&mut g, "mine_head_1");
    let mine = g.place("mine_head_1", at.x, at.z, 0);
    after(&mut g);
    assert_eq!(aid(&g, mine), Aid { speed: 20, force: 0 });
    let changes = g.w.take_changes();
    mirror.follow(&g.w, changes);
    g.assert_balanced();
}
