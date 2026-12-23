//! What the client learns is heard.

use ff_api::{BuildKind, EntityId, Ground, PlayerCommand, QuarterTurn};
use ff_base::Pos;
use ff_client_core::c::{FfDoor, FfNote};
use ff_client_core::{content, Client, Note};
use ff_game::{Hears, Listening};
use std::sync::Arc;

const FRAME: u64 = 100_000;

fn client() -> Client {
    Client::offline(Arc::new(content().unwrap()))
}

/// One picture. Gives what was built and the game events that were heard.
fn frame(client: &mut Client, sound: &mut Listening) -> (Vec<EntityId>, Vec<&'static str>) {
    client.update(FRAME);
    let built: Vec<_> = client
        .notes()
        .into_iter()
        .filter_map(|n| if let Note::Built { entity, .. } = n { Some(entity) } else { None })
        .collect();
    let feet = client.me().feet.map(|mm| (mm / 1000.0) as f32);
    let head = ff_sound::Head { at: feet, turn: 0.0 };
    let now = Hears { seconds: FRAME as f32 / 1e6, head, wind: -1.0, night: -1.0, rain: -1.0, ..Hears::default() };
    sound.hear(client, None, &built, &[], &now);
    (built, sound.events().to_vec())
}

fn note(what: u32) -> FfNote {
    FfNote { what, number: 0, why: 0, player: 0, entity: 0, item: -1, amount: 0, reserved: 0, text: std::ptr::null() }
}

#[test]
fn what_the_frame_tells_is_heard_once() {
    let (mut client, (mut sound, _speaker)) = (client(), Listening::new().unwrap());
    frame(&mut client, &mut sound);
    let notes: Vec<_> = [1, 2, 2, 8, 9, 10, 5].into_iter().map(note).collect();
    sound.told(&client, &notes, &[FfDoor { entity: 999, shut: 1 }], &[]);
    assert_eq!(sound.events(), ["Answer.Refused", "Event.Crafted", "Event.Unlocked", "Event.StageReached"]);
}

#[test]
fn a_changed_machine_is_heard() {
    let (mut client, (mut sound, _speaker)) = (client(), Listening::new().unwrap());
    let (me, id) = (client.me().pos, client.content().find_machine("hearth").unwrap());
    let (x, z) = (me.x + 3000, me.z + 4000);
    let pos = Pos::new(x, client.land().height(x, z), z);
    client.send(PlayerCommand::Place { kind: BuildKind::Machine { id }, pos, turn: QuarterTurn::new(0) });
    let mut hearth = None;
    for _ in 0..20 {
        hearth = hearth.or(frame(&mut client, &mut sound).0.first().copied());
    }
    let entity = hearth.expect("it is built");
    client.send(PlayerCommand::SetSwitch { entity, on: false });
    let heard: Vec<_> = (0..20).flat_map(|_| frame(&mut client, &mut sound).1).collect();
    assert_eq!(heard.iter().filter(|e| **e == "SiteChange.SetSwitch").count(), 1, "{heard:?}");
}
