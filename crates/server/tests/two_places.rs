//! One player, two programs: each hears only of its own wishes.

mod common;

use common::*;
use ff_api::PlayerCommand;
use ff_client_core::{Note, State};
use ff_server::Options;
use std::time::Duration;

/// Ada wishes for a chest, and the server dies before it hears of it. Before her game comes back, she gives
/// `others` commands from another computer.
fn meanwhile(name: &str, others: u32) -> (Stage, u32) {
    let mut s = Stage::new(name, FAST);
    let ada = s.join("Ada", 0);
    s.conjure(ada, &["plank", "peg"]);
    s.run(100);
    let at = s.players[ada].client.me().pos;
    let place = s.players[ada].placing("chest", at.x + 4000, at.z);
    let listen = s.server().address();
    // Numbered and sent, but the server is killed before it reads it.
    let wish = s.players[ada].client.send(place);
    s.players[ada].client.update(STEP_US);
    s.server.take();
    std::thread::sleep(Duration::from_millis(300));
    s.start(Options { listen, ..open() });

    let sleeping = s.players.remove(0);
    let other = s.join("Ada", 0);
    (0..others).for_each(|_| s.act(other, PlayerCommand::StopCrafting {}));
    let theirs = s.players.pop().unwrap();
    assert!(!theirs.notes.iter().any(|n| matches!(n, Note::NotKnown { .. })));
    s.players.push(sleeping);
    (s, wish)
}

/// Ada's first game hears that nobody knows, does not build, and plays on as usual.
fn not_known(name: &str, others: u32) {
    let (mut s, wish) = meanwhile(name, others);
    s.until(40, "note", |s| s.players[0].notes.contains(&Note::NotKnown { number: wish }));
    s.run(60);
    assert_eq!(s.players[0].answer(wish), None, "an answer to somebody else's wish");
    assert_eq!(s.server().game().world.building().all().count(), 0);
    for id in ["rope", "timber_beam", "iron_bar"] {
        let more = s.players[0].conjuring(id);
        s.act(0, more);
    }
    let at = s.players[0].client.me().pos;
    let place = s.players[0].placing("chest", at.x + 4000, at.z);
    s.build(0, place);
    assert_eq!(s.server().game().person("Ada").unwrap().done, 2 + others + 4);
}

#[test]
fn a_few_commands_from_another_place() {
    not_known("places-few", 3);
}

/// The server keeps 128 answers.
#[test]
fn more_commands_than_answers_are_kept() {
    not_known("places-many", 140);
}

/// Then the numbers are still free: the wish was certainly not carried out.
#[test]
fn only_a_look_from_another_place() {
    let (mut s, wish) = meanwhile("places-look", 0);
    s.until(40, "broken line", |s| *s.players[0].client.state() == State::Connecting);
    s.until(40, "welcome", |s| *s.players[0].client.state() == State::Playing);
    let back = s.server().game().world.step();
    s.until(40, "answer", |s| s.players[0].answer(wish).is_some());
    // It doesn't wait for a movement that was counted on the old connection.
    let waited = s.server().game().world.step() - back;
    assert!(waited < 20, "{waited} steps");
    assert_eq!(s.players[0].answer(wish), Some(Ok(())));
    assert_eq!(s.server().game().world.building().all().count(), 1);
}
