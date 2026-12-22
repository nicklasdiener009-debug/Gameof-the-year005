//! Horses and hand carts on a real server, through real connections: riding feels instant,
//! others see it run smoothly, and no goods are copied or lost, whatever happens to the
//! line.

use crate::common::*;
use ff_api::*;
use ff_client_core::State;
use ff_net::clockwork::Relay;
use ff_net::relay::{Profile, AWFUL, HOME, MOBILE};
use std::sync::atomic::Ordering;

fn far(a: [f64; 3], b: [f64; 3]) -> f64 {
    a.iter().zip(b).map(|(a, b)| (a - b).powi(2)).sum::<f64>().sqrt()
}

fn turn_to(turn: u16) -> PlayerCommand {
    PlayerCommand::Move { right: Axis::new(0), forward: Axis::new(127), turn, jump: false, sprint: true }
}

/// What everybody sees is what the server knows.
fn assert_same(s: &Stage, who: &[usize]) {
    let world = &s.server().game().world;
    for p in who {
        assert_eq!(s.players[*p].client.vehicles().len(), world.animals().all().count());
        for (entity, m) in world.animals().all() {
            let v = vehicle(s, *p, entity).unwrap();
            let inside: Vec<Stack> = m.luggage.items().map(|(item, amount)| Stack { item, amount }).collect();
            assert_eq!((v.pos, v.heading, v.rider), (m.pos, m.gait.heading, m.rider));
            assert_eq!(v.luggage.as_ref(), Some(&inside));
        }
    }
    assert_eq!(world.imbalance(), []);
}

/// `jerk`: how far something may be drawn from one frame to the next, in millimetres.
/// 14 m/s are 233.
fn a_ride(name: &str, line: Profile, jerk: f64) {
    let mut s = Stage::clocked(name);
    let relays = [5, 6].map(|seed| Relay::start(s.server().address(), line, seed));
    let secret = s.server().invitation().split_once('#').unwrap().1.to_string();
    let [ada, ben] = [(0, "Ada"), (1, "Ben")]
        .map(|(n, name): (usize, _)| s.join_at(&format!("{}#{secret}", relays[n].address), name, 0));
    let horse = new_vehicle(&mut s, ada, "riding_horse", 0);
    let cart = new_vehicle(&mut s, ada, "cargo_rope", 2500);
    s.conjure(ada, &["plank", "nail"]);
    let planks = s.players[ada].has("plank");
    for (entity, amount) in [(horse, 40), (cart, 20)] {
        let put = s.players[ada].put(entity, "plank", amount);
        s.act(ada, put);
    }
    let item = s.players[ben].item("plank");
    let have = s.players[ben].has("plank");
    s.act(ben, PlayerCommand::Take { entity: cart, item, amount: 5 });
    s.until(20, "planks", |s| s.players[ben].has("plank") == have + 5 && s.players[ada].has("plank") == planks - 60);

    // Ada rides in wide bends. Ben watches.
    s.act(ada, PlayerCommand::Mount { entity: horse });
    s.until(20, "saddle", |s| s.players[ada].client.me().riding == Some(horse));
    s.run(60);
    let mut last = [0, 1].map(|p| vehicle(&s, p, horse).unwrap().feet);
    let mut most = [0.0_f64; 2];
    let mut way = 0.0;
    for step in 0..360_u32 {
        s.players[ada].client.send(turn_to((step * 60) as u16));
        s.frame();
        for who in [ada, ben] {
            let v = vehicle(&s, who, horse).unwrap();
            let moved = far(v.feet, last[who]);
            (most[who], last[who]) = (most[who].max(moved), v.feet);
            way += if who == ada { moved } else { 0.0 };
        }
        // The rider is drawn on the horse.
        let me = s.players[ada].client.me();
        assert!(far(me.feet, last[ada]) < 1.0);
        // Pressing the key shows at once and doesn't wait for the server.
        assert!(step != 12 || vehicle(&s, ada, horse).unwrap().speed > 500);
    }
    println!("{name}: {:.0} m, at most {most:.0?} mm from one frame to the next", way / 1000.0);
    assert!(way > 40_000.0, "{way}");
    assert!(most[ada] < jerk && most[ben] < jerk, "{most:?}");
    let game = &s.server().game().world;
    let rider = s.players[ada].client.me().player.unwrap();
    assert_eq!(game.animals().held_by(rider), Some(horse));

    // Ada drops out at a gallop, with goods on their way in both directions.
    let nail = s.players[ada].item("nail");
    let mut wishes = vec![];
    for n in 0..12 {
        let command = match n % 3 {
            0 => PlayerCommand::Take { entity: horse, item, amount: 3 },
            _ => PlayerCommand::Put { entity: horse, item: nail, amount: 2 },
        };
        wishes.push(s.players[ada].client.send(command));
        s.run(1);
        relays[0].switches.cut.store(n >= 6, Ordering::Relaxed);
    }
    s.until(40, "dropout", |s| !s.server().game().world.players().get(rider).unwrap().here);
    let the_horse = |s: &Stage| s.server().game().world.animals().get(horse).unwrap().clone();
    s.until(5, "standing horse", |s| the_horse(s).gait.speed == 0);
    assert_eq!(the_horse(&s).rider, Some(rider));

    // Ben runs there and takes it over.
    let to = the_horse(&s).pos;
    for _ in 0..60 * 60 {
        let at = s.players[ben].client.me().pos;
        if at.within(to, 1500) {
            break;
        }
        let (east, north) = (f64::from(to.x - at.x), f64::from(to.z - at.z));
        let turn = (east.atan2(north) / std::f64::consts::TAU * 65536.0) as i64 as u16;
        s.players[ben].client.send(turn_to(turn));
        s.frame();
    }
    s.players[ben].client.send(walk(0, 0));
    s.until(20, "news that she is gone", |s| vehicle(s, ben, horse).unwrap().rider_away);
    let mount = PlayerCommand::Mount { entity: horse };
    assert_eq!(s.players[ben].client.can(&mount), Ok(vec![]));
    s.act(ben, mount.clone());
    s.players[ben].client.send(turn_to(0));
    s.run(60);
    s.players[ben].client.send(walk(0, 0));

    // She comes back on foot. Every wish was carried out once.
    relays[0].switches.cut.store(false, Ordering::Relaxed);
    s.players[ada].client.send(walk(0, 0));
    s.until(60, "Ada", |s| *s.players[ada].client.state() == State::Playing);
    s.until(60, "answers", |s| wishes.iter().all(|w| s.players[ada].answer(*w).is_some()));
    let done = |n: usize| s.players[ada].answer(wishes[n]) == Some(Ok(()));
    let taken = (0..12).filter(|n| n % 3 == 0 && done(*n)).count() as u32 * 3;
    let put = (0..12).filter(|n| n % 3 != 0 && done(*n)).count() as u32 * 2;
    assert!(taken > 0 && put > 0);
    let inside = the_horse(&s).luggage;
    assert_eq!((inside.count(item), inside.count(nail)), (40 - taken, put));
    assert_eq!(s.players[ada].client.me().riding, None);
    assert!(s.attempt(ada, mount).is_err());

    s.until(20, "standing horse", |s| the_horse(s).gait.speed == 0);
    s.run(150);
    let pos = s.server().game().world.players().get(rider).unwrap().pos;
    assert_eq!(s.players[ada].client.me().pos, pos);
    assert_same(&s, &[ada, ben]);

    // Off again, and the cart goes back into the bag with what is in it.
    s.act(ben, PlayerCommand::Dismount {});
    s.until(20, "ground", |s| s.players[ben].client.me().riding.is_none());
    s.run(150);
    assert_same(&s, &[ada, ben]);
}

#[test]
fn over_a_home_line() {
    a_ride("ride-home", HOME, 400.0);
}

#[test]
fn over_a_mobile_line() {
    a_ride("ride-mobile", MOBILE, 600.0);
}

#[test]
fn over_an_awful_line() {
    a_ride("ride-awful", AWFUL, 1500.0);
}
