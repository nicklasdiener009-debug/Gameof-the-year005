//! What machines give off: where it is, when it starts and stops, and that sparks fly when the hammer lands.

use ff_drawing::{read, Batch, Kind, Machine, Scene, State, Vec3};

const MODELS: &str = "model hammer\nsparks_1 0.5 1 0 per 12 at 0.84\nsteam_1 0 2 0 size 1.5\ndust_1 0 0 1\n";

fn hammer() -> Scene {
    let mut s = Scene::new(read(MODELS).expect("readable"));
    s.look(Vec3::ZERO);
    s.build_machine(
        1,
        Machine { model: 0, at: Vec3::new(10.0, 0.0, 5.0), turn: std::f32::consts::FRAC_PI_2, speed: 0.5 },
    );
    s
}

fn only(batches: &[Batch], kind: Kind) -> &ff_drawing::Row {
    let of: Vec<_> = batches.iter().filter(|b| b.key.kind == kind).collect();
    assert!(of.len() == 1 && of[0].rows.len() == 1, "{kind:?}");
    &of[0].rows[0]
}

#[test]
fn sparks_fly_when_the_hammer_lands() {
    let mut s = hammer();
    s.tick(1.0);
    s.machine_state(1, State::Running);
    let made = s.changes();
    let (body, sparks) = (only(&made, Kind::Machine).data, only(&made, Kind::Sparks).data);
    // The machine turned by a quarter, so what was east of it is south now.
    assert!((only(&made, Kind::Sparks).at - Vec3::new(10.0, 1.0, 4.5)).length() < 1e-3);
    let near_whole = |x: f64| (x - x.round()).abs();
    let mut landed = 0;
    for step in 0..60_000 {
        let now = f64::from(step) * 0.01;
        let stroke = |d: [f32; 4]| f64::from(d[0]) + f64::from(d[1]) * now;
        // As motion.hlsl counts: the hammer is down at 0.84 of a stroke.
        let hammer = stroke(body) * 12.0 - 0.84;
        assert!((near_whole(hammer) - near_whole(stroke(sparks))).abs() < 0.01, "{now}");
        landed += u32::from(near_whole(stroke(sparks)) < 0.001);
    }
    assert!(landed > 100);
}

#[test]
fn effects_have_their_size_and_vanish_in_the_distance() {
    let mut s = hammer();
    s.tick(1.0);
    let near = s.changes();
    assert_eq!((only(&near, Kind::Steam).length, only(&near, Kind::Dust).length), (1.5, 1.0));
    s.look(Vec3::new(900.0, 0.0, 0.0));
    let far = s.changes();
    for kind in [Kind::Steam, Kind::Dust, Kind::Sparks] {
        assert!(far.iter().filter(|b| b.key.kind == kind).all(|b| b.rows.is_empty()), "{kind:?}");
    }
}
