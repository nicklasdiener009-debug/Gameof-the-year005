//! Two players and a guard on an expedition: the guard sees one, goes after them and strikes them down; the other strikes
//! the guard down, though it holds against some strikes, and picks up what their friend left once the ledger has closed that trip.

mod common;

use common::*;
use ff_api::*;
use ff_base::{Pos, STEPS_PER_SECOND};
use ff_combat::{maths, Field, BRACE, POWER, SWING, WIND};
use ff_content::Content;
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

/// Puts the sword away as soon as a blow or a strike lets go.
fn put_away(w: &mut World, player: PlayerId) {
    for _ in 0..5 * STEPS_PER_SECOND {
        if w.apply(&Command::Player { player, command: PlayerCommand::Sheathe {} }).is_ok() {
            return;
        }
        w.advance();
    }
    panic!("never put away");
}

/// An open place with the way in, and one guard of this kind 25 m to the north of it.
fn open(content: &Arc<ff_content::Content>, kind: &str) -> (Arc<Map>, Pos) {
    let map = Map::test_map(content);
    let from = map.start(TeamId(1));
    let mut pack = Pack::read(&map.to_pack()).unwrap();
    pack.places.push(Place { kind: "entrance".into(), x: from.x, z: from.z });
    let spot = map.land().on_ground(from.x, from.z + 25_000);
    let guard = Spot { kind: kind.into(), place: "yard".into(), tier: 1, pos: spot };
    pack.blocks = Blocks::new(vec![], vec![], vec![guard]).unwrap();
    (Arc::new(Map::from_pack(content, &pack.write()).unwrap()), spot)
}

#[test]
fn a_guard_fights_and_what_the_fallen_leave_is_picked_up() {
    let content = Arc::new(plain_weapons());
    let (map, spot) = open(&content, "guard");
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

/// At home one guard stands to practise with: it leaves everybody alone until a sword is drawn beside it, strikes
/// without taking life, and goes back to its spot.
#[test]
fn a_sparring_guard_answers_a_drawn_sword_and_hurts_nobody() {
    spar(plain_weapons());
}

/// Players make their weapons, but a guard has its longsword.
#[test]
fn a_sparring_guard_has_a_sword_where_players_have_bare_hands() {
    spar(real_content());
}

fn spar(content: Content) {
    let content = Arc::new(content);
    let bare = content.balance.get("fight_weapons_are_made") == Some(&1);
    let (map, spot) = open(&content, "sparring");
    let mut w = World::new(content.clone(), map.clone(), 7).unwrap();
    w.apply(&started(1)).unwrap();
    let ada = w.apply(&join("Ada", 1)).unwrap().unwrap();
    let bo = w.apply(&join("Bo", 1)).unwrap().unwrap();
    let guard = |w: &World| w.guards().next().map(|(id, at, _)| (id, at)).unwrap();
    walk(&mut w, ada, Pos::new(spot.x, spot.y, spot.z - 4000));
    for _ in 0..5 * STEPS_PER_SECOND {
        w.advance();
    }
    assert_eq!(guard(&w).1, spot, "nobody has drawn a sword");

    act_as(&mut w, ada, PlayerCommand::Draw {});
    w.take_events();
    let (mut struck, mut hits) = (0, 0);
    let mut loaded: Option<World> = None;
    for n in 0..30 * STEPS_PER_SECOND {
        // Ada strikes now and then and never holds against it.
        let command = PlayerCommand::Fight {
            seen: w.step() + 1,
            yaw: -70_000,
            pitch: 30_000,
            turn: 0,
            reach: 0,
            buttons: if n % 100 < 20 { POWER } else { 0 },
            right: Axis::new(0),
            forward: Axis::new(0),
        };
        if let Some(again) = &mut loaded {
            act_as(again, ada, command.clone());
            again.advance();
        }
        act_as(&mut w, ada, command);
        w.advance();
        for e in w.take_events() {
            match e {
                Event::Struck { who, damage, .. } if who == ada => {
                    assert_eq!(damage, 0);
                    struck += 1;
                }
                Event::Struck { by, damage, .. } if by == ada => {
                    assert_eq!(damage, 0);
                    hits += 1;
                }
                Event::Fell { .. } => panic!("somebody fell"),
                _ => {}
            }
        }
        if n == 10 * STEPS_PER_SECOND {
            let again = World::from_sections(content.clone(), map.clone(), &w.sections()).unwrap();
            assert!(again.guards().eq(w.guards()) && guard(&w).1 != spot);
            loaded = Some(again);
        }
        if n == 25 * STEPS_PER_SECOND {
            assert_eq!(loaded.take().unwrap().sections(), w.sections(), "a loaded world goes on in the same way");
        }
    }
    assert_eq!(w.fights().gear(guard(&w).0), ff_combat::Gear::default());
    assert_eq!(w.fights().gear(ada).weapon == ff_combat::FISTS, bare);
    // bare hands don't reach a guard that keeps its distance
    assert!(struck > 0 && (hits > 0 || bare), "it struck her {struck} times and she it {hits}");
    assert!(w.fights().fighter(bo).is_none_or(|f| f.bare), "Bo has nothing to do with it");

    put_away(&mut w, ada);
    for _ in 0..20 * STEPS_PER_SECOND {
        w.advance();
    }
    assert!(guard(&w).1.distance(spot) <= 700, "it went back: {:?}", guard(&w).1);
    assert!(w.fights().fighter(guard(&w).0).is_none_or(|f| f.bare), "and put its sword away");
}

/// Whenever the player puts the sword away, also in the middle of a strike of the guard beside its own spot, it rests.
#[test]
fn a_sparring_guard_always_puts_its_sword_away() {
    let content = Arc::new(real_content());
    let (map, spot) = open(&content, "sparring");
    let mut w = World::new(content.clone(), map.clone(), 7).unwrap();
    w.apply(&started(1)).unwrap();
    let ada = w.apply(&join("Ada", 1)).unwrap().unwrap();
    walk(&mut w, ada, Pos::new(spot.x, spot.y, spot.z - 1200));
    let id = w.guards().next().unwrap().0;
    let start = w.sections();
    for offset in (0..150).step_by(5) {
        let mut w = World::from_sections(content.clone(), map.clone(), &start).unwrap();
        act_as(&mut w, ada, PlayerCommand::Draw {});
        for _ in 0..4 * STEPS_PER_SECOND + offset {
            w.advance();
        }
        put_away(&mut w, ada);
        for _ in 0..10 * STEPS_PER_SECOND {
            w.advance();
        }
        assert!(w.fights().fighter(id).is_none_or(|f| f.bare), "still armed after {offset} steps");
    }
}

/// A world outlives its map: with one more spot before it, the guard is still the same one, at its new home.
#[test]
fn a_changed_map_still_loads_with_its_sparring_guard() {
    let content = Arc::new(real_content());
    let (map, spot) = open(&content, "sparring");
    let mut w = World::new(content.clone(), map.clone(), 7).unwrap();
    w.apply(&started(1)).unwrap();
    let ada = w.apply(&join("Ada", 1)).unwrap().unwrap();
    walk(&mut w, ada, Pos::new(spot.x, spot.y, spot.z - 4000));
    act_as(&mut w, ada, PlayerCommand::Draw {});
    for _ in 0..3 * STEPS_PER_SECOND {
        w.advance();
    }
    assert!(w.guards().any(|(_, at, _)| at != spot));
    let mut pack = Pack::read(&map.to_pack()).unwrap();
    let chest = Spot { kind: "chest".into(), place: "mill".into(), tier: 1, pos: spot };
    let moved = Spot { pos: map.land().on_ground(spot.x + 1000, spot.z), ..pack.blocks.spots[0].clone() };
    pack.blocks = Blocks::new(vec![], vec![], vec![chest, moved.clone()]).unwrap();
    let other = Arc::new(Map::from_pack(&content, &pack.write()).unwrap());
    let mut again = World::from_sections(content, other, &w.sections()).unwrap();
    assert!(again.guards().eq(w.guards()));
    put_away(&mut again, ada);
    for _ in 0..20 * STEPS_PER_SECOND {
        again.advance();
    }
    assert!(again.guards().next().unwrap().1.distance(moved.pos) <= 700);
}
