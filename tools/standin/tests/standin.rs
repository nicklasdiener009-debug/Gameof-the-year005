use ff_api::{BuildKind, PlayerCommand, PortRef, Refusal};
use ff_base::Pos;
use ff_content::{Flow, PortKind};
use ff_standin::*;

fn world() -> Local {
    Local::new(content().unwrap())
}

fn go(w: &mut Local, right: i8, forward: i8, turn: u16, jump: bool, steps: u32) {
    for _ in 0..steps {
        w.send(PlayerCommand::Move { right, forward, turn, jump, sprint: false });
        w.advance();
    }
}

fn floor(w: &Local, id: &str) -> BuildKind {
    BuildKind::Structure { id: w.content.find_structure(id).unwrap() }
}

#[test]
fn walks_5_metres_a_second_and_jumps_over_a_metre() {
    let mut w = world();
    go(&mut w, 0, 127, 0, false, 30);
    let from = w.body.pos;
    go(&mut w, 0, 127, 0, false, 60);
    assert_eq!((w.body.pos.x - from.x, w.body.pos.z - from.z), (0, 5000));
    go(&mut w, 0, 0, 0, false, 30);
    let mut top = 0;
    go(&mut w, 0, 0, 0, true, 1);
    for _ in 0..60 {
        go(&mut w, 0, 0, 0, false, 1);
        top = top.max(w.body.pos.y);
    }
    assert!((1000..1400).contains(&top), "{top}");
    assert!(w.body.on_ground && w.body.pos.y == 0);
}

#[test]
fn climbs_the_gentle_hill_and_not_the_steep_one() {
    let mut w = world();
    go(&mut w, 0, 127, 0, false, 60 * 8);
    assert!(w.body.pos.y > 5000, "{:?}", w.body.pos);
    let mut w = world();
    go(&mut w, 0, 127, 16384, false, 60 * 8);
    assert!(w.body.pos.y < 2500 && w.body.on_ground, "{:?}", w.body.pos);
}

#[test]
fn walls_stop_and_stairs_lead_to_the_upper_floor() {
    let mut w = world();
    let stairs = PlayerCommand::Place { kind: floor(&w, "timber_stairs"), pos: Pos::new(0, 0, 5000), turn: 0 };
    w.send(stairs.clone());
    w.advance();
    assert_eq!(w.notes().len(), 1);
    assert_eq!(w.can(&stairs), Err(Refusal::Blocked {}));
    let up = PlayerCommand::Place { kind: floor(&w, "plank_floor"), pos: Pos::new(0, 3800, 9000), turn: 0 };
    w.send(up);
    w.advance();
    assert!(matches!(w.notes()[..], [Note::Built { .. }]));
    go(&mut w, 0, 127, 0, false, 100);
    assert_eq!(w.body.pos.y, 4000, "{:?}", w.body.pos);
    // Into the side of the stairs from the east: stopped.
    let mut other = world();
    other.send(stairs);
    go(&mut other, 127, 0, 0, false, 40);
    go(&mut other, 0, 127, 0, false, 48);
    go(&mut other, -127, 0, 0, false, 120);
    assert_eq!(other.body.pos.x, 2300);
}

#[test]
fn a_belt_costs_items_and_goes_with_its_machine() {
    let mut w = world();
    let id = w.content.find_machine("hearth").unwrap();
    let before = w.bag.clone();
    for z in [2000, 11_000] {
        w.send(PlayerCommand::Place { kind: BuildKind::Machine { id }, pos: Pos::new(8000, 0, z), turn: 0 });
        w.advance();
    }
    let made: Vec<_> = w
        .notes()
        .into_iter()
        .map(|n| match n {
            Note::Built { entity, .. } => entity,
            n => panic!("{n:?}"),
        })
        .collect();
    let port = |flow| {
        let ports = &w.content.machine(id).unwrap().ports;
        ports.iter().position(|p| p.kind == PortKind::Belt && p.flow == flow).unwrap() as u8
    };
    let kind = w.content.find_transport("belt_1").unwrap();
    let (from, to) =
        (PortRef { entity: made[0], port: port(Flow::Out) }, PortRef { entity: made[1], port: port(Flow::In) });
    let wrong = PlayerCommand::PlaceLine { kind, from: to, to: from, via: vec![] };
    assert_eq!(w.can(&wrong), Err(Refusal::WrongPort {}));
    let belt = PlayerCommand::PlaceLine { kind, from, to, via: vec![] };
    assert!(!w.can(&belt).unwrap().is_empty());
    w.send(belt.clone());
    w.send(belt);
    w.advance();
    let n = w.notes();
    assert!(matches!(n[..], [Note::Built { .. }, Note::Refused { why: Refusal::PortTaken {} }]), "{n:?}");
    for entity in made {
        w.send(PlayerCommand::Remove { entity });
    }
    w.advance();
    assert_eq!(w.notes().len(), 3);
    assert_eq!(w.bag, before);
}

#[test]
fn a_door_lets_through_and_a_wall_does_not() {
    for (id, far) in [("timber_door", true), ("timber_wall", false)] {
        let mut w = world();
        w.send(PlayerCommand::Place { kind: floor(&w, id), pos: Pos::new(0, 0, 3000), turn: 0 });
        go(&mut w, 0, 127, 0, false, 90);
        assert_eq!(w.body.pos.z > 5000, far, "{id}: {:?}", w.body.pos);
    }
}

/// A player can walk from the start around the belt into the yard, and not through a wall.
#[test]
fn the_yard_stands_on_its_place_on_the_map() {
    let mut w = Local::on(content().unwrap(), Land::yard());
    let start = w.body.pos;
    assert_eq!((start.x, start.y), (1_768_000, 114_000));
    go(&mut w, 0, 127, 0, false, 240);
    let far = w.body.pos.z - start.z;
    assert!((6000..8000).contains(&far), "the belt stops him: {far}");
    go(&mut w, 127, 0, 0, false, 175);
    go(&mut w, 0, 127, 0, false, 60);
    assert!(w.body.pos.z - start.z > far + 3000 && w.body.on_ground, "{:?}", w.body.pos);
}

/// Everything of the first line fits, joined as one row, and a player can still take it apart.
#[test]
fn the_first_line_stands_in_the_yard() {
    let mut w = Local::on(content().unwrap(), Land::yard());
    let bag = w.bag.clone();
    w.first_line().unwrap();
    let built = w.notes().iter().filter(|n| matches!(n, Note::Built { .. })).count();
    assert_eq!((built, w.bag == bag), (11, true));
    assert!(w.first_line().is_err() && w.notes().is_empty(), "there is no room for a second one");
}

#[test]
fn jumping_again_and_again_does_not_lead_up_the_steep_hill() {
    let mut w = world();
    let mut top = 0;
    for i in 0..60 * 20 {
        go(&mut w, 0, 127, 16384, i % 10 == 0, 1);
        top = top.max(w.body.pos.y);
    }
    assert!(top < 4000, "{top}");
}

#[test]
fn a_tap_on_jump_survives_a_click_in_the_same_step() {
    let mut w = world();
    let still = |jump| PlayerCommand::Move { right: 0, forward: 0, turn: 0, jump, sprint: false };
    w.send(still(true));
    w.send(PlayerCommand::Remove { entity: ff_api::EntityId(99) });
    w.send(still(false));
    w.advance();
    assert!(!w.body.on_ground);
}

#[test]
fn a_belt_does_not_go_through_a_thin_wall() {
    let mut w = world();
    let hearth = BuildKind::Machine { id: w.content.find_machine("hearth").unwrap() };
    for (kind, z) in [(hearth.clone(), 0), (hearth, 9000)] {
        w.send(PlayerCommand::Place { kind, pos: Pos::new(6000, 0, z), turn: 0 });
        w.advance();
    }
    assert_eq!(w.notes().len(), 2);
    let belt = w.content.find_transport("belt_1").unwrap();
    let port = |entity, port| PortRef { entity: ff_api::EntityId(entity), port };
    let line = PlayerCommand::PlaceLine { kind: belt, from: port(1, 1), to: port(2, 0), via: vec![] };
    assert!(w.can(&line).is_ok(), "{:?}", w.can(&line));
    w.send(PlayerCommand::Place { kind: floor(&w, "timber_wall"), pos: Pos::new(6000, 0, 4500), turn: 0 });
    w.advance();
    assert!(matches!(w.notes()[..], [Note::Built { .. }]));
    assert_eq!(w.can(&line), Err(Refusal::Blocked {}));
}
