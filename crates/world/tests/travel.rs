mod common;
use common::*;
use ff_api::{Command, PlayerCommand, PlayerId, Refusal, ServerCommand::*};
use ff_base::{Wire, STEPS_PER_TICK};
use ff_world::World;

fn replay(w: &mut World, c: Command) -> Result<Option<PlayerId>, Refusal> {
    assert_eq!(Command::from_bytes(&c.to_bytes()), Ok(c.clone()));
    let answer = act(w, &c);
    assert_eq!(w.imbalance(), []);
    let sections = w.sections();
    *w = loaded(w, &sections).unwrap();
    assert!(sections == w.sections());
    answer
}

#[test]
fn two_bags_across_restarts() {
    let w = &mut world(easy_content(true));
    let server = |command| Command::Server { command };
    replay(w, started(1)).unwrap();
    let a = replay(w, join("red", 0)).unwrap().unwrap();
    let b = replay(w, join("blue", 0)).unwrap().unwrap();
    let item = w.content().find_item("plank").unwrap();
    let stack = u64::from(w.content().item(item).unwrap().stack);
    let recipe = w.content().find_recipe("~plank").unwrap();
    for player in [a, b] {
        replay(w, Command::Player { player, command: PlayerCommand::CraftByHand { recipe, times: 2 } }).unwrap();
        for _ in 0..2 * STEPS_PER_TICK {
            w.advance();
        }
        assert!(replay(w, server(Depart { player, home: 1, host: 1 })).is_err());
        replay(w, server(Depart { player, home: 1, host: 2 })).unwrap();
        let away = w.trips().unwrap().away(player).unwrap();
        assert_eq!(away.goods, [(item, 2 * stack)].into());
        assert_eq!(w.players().get(player).unwrap().bag.count(item), 0);
        assert!(replay(w, Command::Player { player, command: stand() }).is_err());
    }
    assert!(replay(w, join("red", 0)).is_err());
    assert_eq!(w.trips().unwrap().to_open().count(), 2);
    replay(w, started(2)).unwrap();
    for (player, name, n) in [(b, "blue", 0), (a, "red", 3 * stack)] {
        let trip = w.trips().unwrap().away(player).unwrap().trip;
        replay(w, server(TripOpened { trip })).unwrap();
        let goods = if n == 0 { Default::default() } else { [(item, n)].into() };
        let end = server(TripEnded { trip, goods });
        replay(w, end.clone()).unwrap();
        replay(w, end).unwrap();
        assert_eq!(replay(w, join(name, 0)).unwrap(), Some(player));
        assert_eq!(u64::from(w.players().get(player).unwrap().bag.count(item)), n);
    }
    assert!(w.sections().iter().any(|s| s.id == 12));
    replay(w, server(Depart { player: a, home: 1, host: 2 })).unwrap();
    let trip = w.trips().unwrap().away(a).unwrap().trip;
    assert_eq!((trip.epoch, trip.counter), (2, 1));
    replay(w, server(TripEnded { trip, goods: [(item, u64::from(u32::MAX))].into() })).unwrap();
    assert!(w.trips().unwrap().parcel(a).is_some());
}
