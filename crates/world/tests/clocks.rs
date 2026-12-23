//! Guild clocks with two players of one team and one of another: mend, choose a bonus,
//! keep a drawing and switch a machine to the recipe it gives.

mod common;

use common::*;
use ff_api::{Event, PlayerCommand, Refusal};
use ff_content::ClockId;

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
    let cost = g.w.content().machine(machine).unwrap().build_cost.clone();
    let cost: Vec<String> = cost.iter().map(|(i, _)| g.w.content().item(*i).unwrap().id.clone()).collect();
    g.conjure(&cost.iter().map(String::as_str).collect::<Vec<_>>());
    let built = g.place(&name, spawn.x + 5000, spawn.z + 5000, 0);
    g.act(PlayerCommand::SetRecipe { entity: built, recipe: Some(recipe) });

    let paid = PlayerCommand::GiveForClock { clock, bonus: 2, item, amount };
    assert_eq!(g.attempt(paid), Err(Refusal::NotPossibleHere {}));
    g.act(PlayerCommand::GiveForClock { clock, bonus: 2, item, amount: 0 });
    let news = g.w.progress().clock_looks(g.w.content(), ff_api::TeamId(0));
    assert_eq!((news.len(), news[0].mended, news[0].bonus, news[0].drawings.len()), (1, true, 2, 0));

    // It is all in the save.
    let again = loaded(&g.w, &g.w.sections()).unwrap();
    assert_eq!(again.progress(), g.w.progress());
}
