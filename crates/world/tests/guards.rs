//! Two players and a guard on an expedition: the guard sees one, goes after them and strikes them down; the other strikes
//! the guard down, though it holds against some strikes, and picks up what their friend left once the ledger has closed that trip.

mod common;

use common::*;
use ff_api::*;
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_combat::{maths, Field, BRACE, POWER, SWING, WIND};
use ff_terrain::{Blocks, Map, Pack, Place, Spot};
use ff_world::World;
use std::sync::Arc;

fn pos(w: &World, player: PlayerId) -> Pos {
    w.players().get(player).unwrap().pos
}

fn act_as(w: &mut World, player: PlayerId, command: PlayerCommand) {
    w.apply(&Command::Player { player, command }).unwrap();
}

fn walk(w: &mut World, player: PlayerId, to: Pos) {
    for _ in 0..60 * STEPS_PER_SECOND {
        let (dx, dz) = (to.x - pos(w, player).x, to.z - pos(w, player).z);
        let most = dx.abs().max(dz.abs());
        if most < 200 {
            act_as(w, player, stand());
            w.advance();
            return;
        }
        let part = |d: i32| Axis::new((i64::from(d) * 127 / i64::from(most)) as i8);
        let command =
            PlayerCommand::Move { right: part(dx), forward: part(dz), turn: 0, jump: false, sprint: most > 2000 };
        act_as(w, player, command);
        w.advance();
    }
    panic!("stuck at {:?}", pos(w, player));
}

/// An open place with the way in, and one guard 25 m to the north of it.
fn open(content: &Arc<ff_content::Content>) -> (Arc<Map>, Pos) {
    let map = Map::test_map(content);
    let from = map.start(TeamId(1));
    let mut pack = Pack::read(&map.to_pack()).unwrap();
    pack.places.push(Place { kind: "entrance".into(), x: from.x, z: from.z });
    let spot = map.land().on_ground(from.x, from.z + 25_000);
    let guard = Spot { kind: "guard".into(), place: "yard".into(), tier: 1, pos: spot };
    pack.blocks = Blocks::new(vec![], vec![], vec![guard]).unwrap();
    (Arc::new(Map::from_pack(content, &pack.write()).unwrap()), spot)
}

#[test]
fn a_guard_fights_and_what_the_fallen_leave_is_picked_up() {
    let content = Arc::new(real_content());
    let (map, spot) = open(&content);
    let mut w = World::new(content.clone(), map.clone(), 7).unwrap();
    let server = |command| Command::Server { command };
    w.apply(&started(1)).unwrap();
    w.apply(&server(ServerCommand::OpenRound { size: Size::Duo {} })).unwrap();
    let plank = content.find_item("plank").unwrap();
    let group: Vec<Arrival> = ["Ada", "Bo"]
        .iter()
        .enumerate()
        .map(|(n, name)| {
            let player = w.apply(&join(name, n as u16)).unwrap().unwrap();
            let trip = TripId { home: 1, epoch: 1, counter: n as u32 + 1 };
            Arrival { player, trip, goods: [(plank, 3)].into() }
        })
        .collect();
    let (ada, bo) = (group[0].player, group[1].player);
    let lost = group[0].trip;
    w.apply(&server(ServerCommand::Admit { group })).unwrap();
    assert_eq!(w.guards().count(), 1);

    // Ada walks up to the guard and only stands there.
    walk(&mut w, ada, Pos::new(spot.x, spot.y, spot.z - 9000));
    let mut moved = false;
    for n in 0.. {
        assert!(n < 120 * STEPS_PER_SECOND, "the guard never won: {:?}", w.guards().next());
        w.advance();
        moved |= w.guards().any(|(_, at, _)| at.distance(spot) > 3000);
        if w.round().unwrap().pocket(ada).is_none() {
            break;
        }
        // Halfway through, what a fight and a guard are doing comes through a save.
        if n == 3 * STEPS_PER_SECOND {
            let again = World::from_sections(content.clone(), map.clone(), &w.sections()).unwrap();
            assert_eq!(again.sections(), w.sections());
        }
    }
    assert!(moved, "it went after her");
    let (entity, pile) = w.dropped().next().expect("what Ada carried lies there");
    let (entity, item, amount, at) = (entity, pile.item, pile.amount, pile.pos);
    assert_eq!((item, amount), (plank, 3));

    // Bo draws and strikes the guard until it falls.
    let guard_at = |w: &World| w.guards().next().map(|(_, at, _)| at);
    // It has seen him by now, so he draws where he is.
    act_as(&mut w, bo, PlayerCommand::Draw {});
    w.take_events();
    let mut held = false;
    for n in 0.. {
        assert!(n < 120 * STEPS_PER_SECOND, "the guard still stands");
        let Some(there) = guard_at(&w) else { break };
        let (dx, dz) = (there.x - pos(&w, bo).x, there.z - pos(&w, bo).z);
        // a fight counts to the left
        let turn = Field::looks(maths::atan2(i64::from(-dx), i64::from(dz)));
        // He holds against the guard's strikes, as a player would, and strikes in between.
        let guard = w.guards().next().map(|(id, ..)| id).unwrap();
        let comes = w.fights().fighter(guard).filter(|f| matches!(f.phase, WIND | SWING)).map(|f| f.side);
        let own = w.fights().fighter(bo).map_or((0, 0, 0), |f| (f.phase, f.t, f.spent));
        let ((yaw, pitch), buttons) = match comes {
            // where on the clock the blow comes from, seen by him
            Some(side) => {
                let out = |n: i64| ((n * 40_000) >> 20) as i32;
                ((out(maths::sin(side)), 30_000 + out(maths::cos(side))), BRACE)
            }
            // held until the arm is back
            None if own.0 == WIND => ((-70_000, 30_000), if own.1 < -own.2 { POWER } else { 0 }),
            None => ((-70_000, 30_000), if n % 80 < 20 { POWER } else { 0 }),
        };
        let command = PlayerCommand::Fight {
            seen: w.step() + 1,
            yaw,
            pitch,
            turn,
            reach: 0,
            buttons,
            right: Axis::new(0),
            forward: Axis::new(if dx.abs().max(dz.abs()) > 1500 { 127 } else { 0 }),
        };
        act_as(&mut w, bo, command);
        w.advance();
        held |= w.take_events().iter().any(|e| matches!(e, Event::Blocked { by, .. } if *by == bo));
    }
    assert!(held, "the guard held against some of his strikes");
    // his hands and feet come to rest before he puts the sword away
    let still = Axis::new(0);
    let (seen, pitch) = (w.step() + 1, 50_000);
    let rest =
        PlayerCommand::Fight { seen, yaw: 0, pitch, turn: 0, reach: 0, buttons: 0, right: still, forward: still };
    act_as(&mut w, bo, rest);
    for _ in 0..3 * STEPS_PER_SECOND {
        w.advance();
    }
    act_as(&mut w, bo, PlayerCommand::Sheathe {});
    for _ in 0..3 * STEPS_PER_SECOND {
        w.advance();
    }

    // Until the ledger has closed Ada's trip, her goods stay hers.
    walk(&mut w, bo, at);
    let take = Command::Player { player: bo, command: PlayerCommand::Take { entity, item, amount } };
    assert_eq!(w.apply(&take), Err(Refusal::Busy {}));
    w.apply(&server(ServerCommand::Settled { trip: lost })).unwrap();
    w.apply(&take).unwrap();
    assert_eq!(w.players().get(bo).unwrap().bag.count(plank), 6);
    assert_eq!(w.dropped().count(), 0);
    assert_eq!(w.apply(&take), Err(Refusal::NoSuchThing {}));
    assert!(w.imbalance().is_empty());
    let again = World::from_sections(content, map, &w.sections()).unwrap();
    assert_eq!(again.sections(), w.sections());
}
