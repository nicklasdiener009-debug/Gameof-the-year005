//! Maker's marks: every team has one of its own, and it stays with the save.

mod common;

use common::*;
use ff_api::*;

#[test]
fn a_mark_is_one_teams_and_is_saved() {
    let mut g = Game::new(easy_content(true));
    let other = g.join("Bob", 1);
    let choose = |crest| PlayerCommand::SetCrest { crest };
    let (ours, theirs) = (g.w.players().get(g.me).unwrap().team, TeamId(1));
    let (first, second) = (g.w.crest(ours), g.w.crest(theirs));
    assert_ne!(first, second);
    let plain = g.w.sections().len();

    assert_eq!(g.attempt(choose(0)), Err(Refusal::Invalid {}));
    assert_eq!(g.attempt(choose(CRESTS + 1)), Err(Refusal::Invalid {}));
    assert_eq!(g.attempt(choose(second)), Err(Refusal::NotYours {}));
    g.act(choose(9));
    assert_eq!(g.w.crest(ours), 9);
    assert_eq!(g.try_as(other, choose(9)), Err(Refusal::NotYours {}));
    // What was given up is free.
    assert_eq!(g.try_as(other, choose(first)), Ok(()));
    let second = first;

    // A team that comes late doesn't get a mark that is taken.
    g.act(choose(3));
    let late = g.join("Cy", 2);
    assert!(g.w.crest(TeamId(2)) != 3 && g.w.crest(TeamId(2)) != second);
    assert_eq!(g.try_as(late, choose(3)), Err(Refusal::NotYours {}));

    assert_eq!(g.w.sections().len(), plain + 1);
    let back = loaded(&g.w, &g.w.sections()).unwrap();
    assert_eq!((back.crest(ours), back.crest(theirs)), (3, second));
    assert_eq!(back.sections(), g.w.sections());
}
