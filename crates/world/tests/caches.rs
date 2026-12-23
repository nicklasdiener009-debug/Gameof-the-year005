//! Chests at the places of the big map, on the test map, which has one between the sites.

mod common;

use common::*;
use ff_api::*;
use ff_base::STEPS_PER_SECOND;
use ff_content::ItemId;

fn goods(g: &Game, player: PlayerId) -> u32 {
    let bag = &g.w.players().get(player).unwrap().bag;
    (0..g.w.content().items.len() as u16).map(|n| bag.count(ItemId(n))).sum()
}

#[test]
fn the_first_of_two_players_gets_the_goods_and_the_chest_fills_again() {
    let mut g = Game::new(real_content());
    let ada = g.me;
    let bo = g.join("Bo", 0);
    let at = g.w.map().blocks().spots[0].pos;
    let before = [goods(&g, ada), goods(&g, bo)];

    g.walk(at.x, at.z);
    g.run(STEPS_PER_SECOND as u32);
    assert!(goods(&g, ada) > before[0], "Ada stands at the chest");
    assert!(g.w.cache_is_empty(at));
    let had = goods(&g, ada);

    // Bo comes too late, also after the world was saved and loaded.
    g.me = bo;
    g.walk(at.x, at.z);
    g.w = loaded(&g.w, &g.w.sections()).unwrap();
    g.run(STEPS_PER_SECOND as u32 * 5);
    assert_eq!((goods(&g, ada), goods(&g, bo)), (had, before[1]));

    // After the time it takes, it is full again for whoever stands there.
    let refill = g.w.content().cache_refill_minutes() * 60 * STEPS_PER_SECOND as u32;
    g.run(refill);
    assert!(goods(&g, ada) + goods(&g, bo) > had + before[1], "it filled again");
}
