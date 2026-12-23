//! How players choose to look: checked, saved, and nothing else changes.

mod common;

use common::*;
use ff_api::*;

#[test]
fn a_look_is_checked_saved_and_read_back() {
    let mut w = world(real_content());
    let ada = w.apply(&join("Ada", 0)).unwrap().unwrap();
    let untouched = w.sections().len();
    let choose = |look| Command::Player { player: ada, command: PlayerCommand::SetLook { look } };
    for wrong in [Look { skin: 5, ..Look::default() }, Look { bare: 2, ..Look::default() }] {
        assert_eq!(act(&mut w, &choose(wrong)), Err(Refusal::Invalid {}));
    }
    let look = Look { skin: 4, hair: 5, bare: 1, dye: 2 };
    act(&mut w, &choose(look)).unwrap();
    let again = loaded(&w, &w.sections()).unwrap();
    assert_eq!(again.look(ada), look);
    assert_eq!(again.sections(), w.sections());
    // Back to how everybody starts, and the save is as before.
    act(&mut w, &choose(Look::default())).unwrap();
    assert_eq!(w.sections().len(), untouched);
}
