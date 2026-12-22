use ff_api::{Axis, BuildKind, EntityId, Ground, PlayerCommand, PortRef, QuarterTurn, Refusal};
use ff_base::Pos;
use ff_client_core::*;
use std::sync::Arc;

const FRAME: u64 = 16_667;

fn land() -> Client {
    Client::offline(Arc::new(content().unwrap()))
}

fn walk(c: &mut Client, forward: i8, turn: u16, frames: u32) {
    for _ in 0..frames {
        c.send(PlayerCommand::Move {
            right: Axis::default(),
            forward: Axis::new(forward),
            turn,
            jump: false,
            sprint: false,
        });
        c.update(FRAME);
    }
}

fn chest(c: &Client, east: i32, north: i32) -> PlayerCommand {
    let (me, id) = (c.me().pos, c.content().find_machine("chest").unwrap());
    let (x, z) = (me.x + east, me.z + north);
    let (pos, turn) = (Pos::new(x, c.land().height(x, z), z), QuarterTurn::default());
    PlayerCommand::Place { kind: BuildKind::Machine { id }, pos, turn }
}

fn built(notes: &[Note]) -> Vec<EntityId> {
    let new = |n: &Note| if let Note::Built { entity, .. } = n { Some(*entity) } else { None };
    notes.iter().filter_map(new).collect()
}

#[test]
fn walks_with_the_real_legs() {
    let mut c = land();
    assert_eq!(c.state(), &State::Playing);
    let from = c.me().pos;
    walk(&mut c, 127, 0, 60);
    let far = c.me().pos.z - from.z;
    assert!((3900..=4100).contains(&far), "{far}");
    assert!(c.me().on_ground);
    // Half a step later the feet are drawn half a step further.
    let feet = c.me().feet[2];
    c.update(FRAME / 2);
    assert!(c.me().feet[2] > feet);
    // A short tap on jump counts even if the next frame has let go.
    for jump in [true, false] {
        c.send(PlayerCommand::Move { right: Axis::default(), forward: Axis::default(), turn: 0, jump, sprint: false });
    }
    c.update(FRAME * 3);
    assert!(!c.me().on_ground);
}

#[test]
fn a_line_is_built_carries_and_goes_again() {
    let mut c = land();
    assert!(c.can(&chest(&c, 0, 0)) == Err(Refusal::Blocked {}), "not where I stand");
    assert!(!c.can(&chest(&c, 0, 4000)).unwrap().is_empty());
    let numbers = [chest(&c, 0, 4000), chest(&c, 0, 12_000)].map(|w| c.send(w));
    c.update(FRAME);
    let notes = c.notes();
    let ends = built(&notes);
    assert_eq!(ends.len(), 2);
    assert!(numbers.iter().all(|n| notes.contains(&Note::Done { number: *n })));

    let kind = c.content().find_transport("belt_1").unwrap();
    let port = |i: usize, port| PortRef { entity: ends[i], port };
    let belt = PlayerCommand::PlaceLine { kind, from: port(0, 1), to: port(1, 0), via: vec![] };
    let (first, second) = (c.send(belt.clone()), c.send(belt));
    c.update(FRAME);
    let notes = c.notes();
    assert!(notes.contains(&Note::Done { number: first }));
    assert!(notes.contains(&Note::Refused { number: second, why: Refusal::PortTaken {} }));
    let belt = built(&notes)[0];

    let item = c.content().find_item("plank").unwrap();
    c.send(PlayerCommand::Put { entity: ends[0], item, amount: 5 });
    let (mut last, mut most) = (0.0, 0);
    for _ in 0..240 {
        c.update(FRAME);
        let items = c.belt(belt);
        most = most.max(items.len());
        if let (Some(first), 1) = (items.first(), items.len()) {
            assert!(first.along >= last && first.along <= 1.0);
            last = first.along;
        }
    }
    assert!(most >= 2, "{most}");
    for _ in 0..1200 {
        c.update(FRAME);
    }
    let inside = c.machine(ends[1]).unwrap().inside;
    assert_eq!((inside[0].item, inside[0].amount), (item, 5));

    c.notes();
    c.send(PlayerCommand::Remove { entity: ends[0] });
    c.update(FRAME);
    let gone: Vec<_> = c.notes().into_iter().filter(|n| matches!(n, Note::Gone { .. })).collect();
    assert_eq!(gone, [Note::Gone { entity: belt }, Note::Gone { entity: ends[0] }]);
    assert!(c.machine(ends[0]).is_none() && c.belt(belt).is_empty());
}
