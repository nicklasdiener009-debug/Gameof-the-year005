//! Everything drawable around a place in one call.

use ff_api::{BuildKind, EntityId, Ground, PlayerCommand, PortRef};
use ff_base::Pos;
use ff_client_core::*;
use std::sync::Arc;

const FRAME: u64 = 16_667;

/// Places something and gives its number.
fn build(c: &mut Client, command: PlayerCommand) -> EntityId {
    c.notes();
    c.send(command);
    c.update(FRAME);
    let new = |n: Note| if let Note::Built { entity, .. } = n { Some(entity) } else { None };
    c.notes().into_iter().find_map(new).expect("it is built")
}

fn chest(c: &mut Client, east: i32, north: i32) -> EntityId {
    let (me, id) = (c.me().pos, c.content().find_machine("chest").unwrap());
    let (x, z) = (me.x + east, me.z + north);
    let pos = Pos::new(x, c.land().height(x, z), z);
    build(c, PlayerCommand::Place { kind: BuildKind::Machine { id }, pos, turn: ff_api::QuarterTurn::new(0) })
}

fn belt(c: &mut Client, from: EntityId, to: EntityId) -> EntityId {
    let kind = c.content().find_transport("belt_1").unwrap();
    let (from, to) = (PortRef { entity: from, port: 1 }, PortRef { entity: to, port: 0 });
    build(c, PlayerCommand::PlaceLine { kind, from, to, via: vec![] })
}

fn metres(points: &[Pos]) -> f32 {
    let long = |w: &[Pos]| {
        let d = [w[0].x - w[1].x, w[0].y - w[1].y, w[0].z - w[1].z].map(|v| f64::from(v) / 1000.0);
        d.iter().map(|v| v * v).sum::<f64>().sqrt()
    };
    points.windows(2).map(long).sum::<f64>() as f32
}

/// At every frame the goods stand where they stood before or a little farther, they start
/// at 0, and none disappears before the end of its belt.
#[test]
fn goods_are_drawn_smoothly_over_the_whole_belt() {
    let mut c = Client::offline(Arc::new(content().unwrap()));
    let (a, b) = (chest(&mut c, 0, 4000), chest(&mut c, 0, 14_000));
    let line = belt(&mut c, a, b);
    let Some(Shape::Line { points, .. }) = c.building().get(line).map(|l| l.shape.clone()) else { panic!() };
    let item = c.content().find_item("plank").unwrap();
    c.send(PlayerCommand::Put { entity: a, item, amount: 12 });
    let middle = c.me().feet;

    let (mut before, mut left, mut came): (Vec<f32>, _, _) = (vec![], 0, 0);
    let mut moment = 0.0;
    for frame in 0..3000u64 {
        // Uneven frames, from 144 a second to 20.
        c.update([7_000, 16_667, 33_000, 50_000][frame as usize % 4]);
        let near = c.near(middle, 100_000.0);
        assert_eq!((near.tick, near.part), c.moment());
        let now = near.tick as f64 + f64::from(near.part);
        assert!(now >= moment && (0.0..=1.0).contains(&near.part));
        // 60 cm between two goods, and 20 ticks.
        let step = ((now - moment) * 0.03) as f32 + 0.0001;
        moment = now;

        assert_eq!((near.machines.len(), near.belts.len()), (2, 1));
        let [shown] = near.belts[..] else { panic!() };
        assert_eq!((shown.entity, shown.good_count as usize), (line.0, near.goods.len()));
        assert!((shown.length - metres(&points)).abs() < 0.001, "{} {}", shown.length, metres(&points));
        let places: Vec<f32> = near.goods.iter().map(|g| g.along + (g.along_next - g.along) * near.part).collect();
        assert!(places.iter().all(|p| (0.0..=shown.length).contains(p)));
        // Goods follow each other by far more than a frame, so one at most has left.
        let gone = usize::from(!before.is_empty() && places.first().is_none_or(|p| *p < before[0] - 0.001));
        assert!(gone == 0 || before[0] + step > shown.length - 0.001, "{before:?} to {places:?}");
        for (was, is) in before[gone..].iter().zip(&places) {
            assert!(*is >= was - 0.001 && *is <= was + step + 0.001, "{was} to {is} in {step}");
        }
        let new = &places[before.len() - gone..];
        assert!(new.iter().all(|p| *p <= step + 0.001), "{new:?} in {step}");
        (left, came) = (left + gone, came + new.len());
        before = places;
    }
    assert_eq!((came, left), (12, 12));
    let near = c.near(middle, 100_000.0);
    assert_eq!(near.stores.len(), 1, "one chest is empty");
    let there = NearStore { port: 1, item: item.0.into(), amount: 12, most: 0 };
    assert_eq!((near.stores[0], near.machines[1].store_count), (there, 1));
    assert_eq!(near.machines[1].state, MachineState::Rests as u32);
}

#[test]
fn only_what_reaches_into_the_ball() {
    let mut c = Client::offline(Arc::new(content().unwrap()));
    let (a, b) = (chest(&mut c, 0, 4000), chest(&mut c, 0, 16_000));
    let line = belt(&mut c, a, b);
    let me = c.me().feet;
    let seen = |c: &Client, at: [f64; 3], radius: f64| {
        let near = c.near(at, radius);
        let all = near.machines.iter().map(|m| m.entity).chain(near.belts.iter().map(|b| b.entity));
        all.map(EntityId).collect::<Vec<_>>()
    };
    assert_eq!(seen(&c, me, 1000.0), []);
    assert_eq!(seen(&c, me, 3900.0), [a]);
    assert_eq!(seen(&c, me, 8000.0), [a, line], "the belt begins in it");
    assert_eq!(seen(&c, me, 1e30), [a, b, line]);
    assert_eq!(seen(&c, [me[0], me[1], me[2] + 20_000.0], 5000.0), [b]);
    for bad in [f64::NAN, -1.0] {
        assert_eq!(seen(&c, me, bad), []);
        assert_eq!(seen(&c, [bad, f64::NAN, 0.0], 9000.0), []);
    }
    c.send(PlayerCommand::Remove { entity: a });
    c.update(FRAME);
    assert_eq!(seen(&c, me, 1e30), [b]);
}
