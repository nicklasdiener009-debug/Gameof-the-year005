//! The great clock with two players of two teams: what one team delivers, both see built.

mod common;

use common::*;
use ff_api::PlayerCommand;

#[test]
fn both_teams_see_the_house_grow_and_the_clock_run() {
    let mut content = easy_content();
    let log = content.find_item("oak_log").unwrap();
    content.stages.iter_mut().for_each(|s| s.delivery = vec![(log, 10)]);
    let mut g = Stage::with("great-clock", FAST, content);
    let (ada, bob) = (g.join("Ada", 0), g.join("Bob", 1));
    g.conjure(ada, &["oak_log"]);
    g.conjure(bob, &["oak_log"]);
    g.run(30);
    let seen = |g: &Stage, who: usize| {
        let news = g.players[who].client.progress();
        (news.great_clock, news.great_shares.iter().map(|s| s.pct).collect::<Vec<_>>())
    };
    assert_eq!(seen(&g, ada), (0, vec![0, 0]));
    // A team of one delivers its share of the ten.
    let deliver = |g: &mut Stage, who: usize| {
        let amount = g.players[who].client.progress().delivery[0].missing;
        g.act(who, PlayerCommand::GiveForStage { item: log, amount });
        g.run(30);
    };
    deliver(&mut g, ada);
    assert_eq!(seen(&g, bob), (1, vec![100, 0]));
    deliver(&mut g, bob);
    assert_eq!(seen(&g, ada), (1, vec![50, 50]));
    (0..4).for_each(|_| deliver(&mut g, ada));
    for who in [ada, bob] {
        assert_eq!(seen(&g, who), (5, vec![83, 16]));
    }
    assert!(g.players[ada].client.progress().finished);
    assert!(!g.players[bob].client.progress().finished);
}
