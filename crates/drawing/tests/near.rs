//! A factory spread over 2 by 2 km, as large as the big extraction map: only what is near is given to the engine.
//! To see the numbers: `cargo test --release -p ff-drawing --test near -- --nocapture`.

use ff_drawing::*;
use std::collections::BTreeMap;

/// What the engine holds of machines and of belts.
fn engine(scene: &mut Scene, held: &mut BTreeMap<(u32, u32, i32, i32), u32>) -> (u32, u32) {
    let mut table = Table::default();
    loop {
        table.fill(scene, 0.0);
        if table.batches.is_empty() {
            break;
        }
        for b in &table.batches {
            held.insert((b.kind, b.model, b.east, b.north), b.count);
        }
    }
    let of = |kind: Kind| held.iter().filter(|b| b.0 .0 == kind as u32).map(|b| b.1).sum();
    (of(Kind::Machine), of(Kind::Belt))
}

#[test]
fn only_what_is_near_is_drawn() {
    let mut scene = Scene::new(read("model hearth\nmodel belt_1\nmodel belt_1_x8\n").expect("a good text"));
    let mut held = BTreeMap::new();
    let corner = Vec3::new(0.0, 2.0, 0.0);
    scene.look(corner);
    // 10,000 machines, each with a belt of 10 m, 20 m apart.
    for i in 0..10_000u32 {
        let at = Vec3::new((i % 100) as f32 * 20.0, 0.0, (i / 100) as f32 * 20.0);
        scene.build_machine(i, Machine { model: 0, at, turn: 0.0, speed: 0.5 });
        let points = [Vec3::new(0.0, 1.0, 3.0), Vec3::new(10.0, 1.0, 3.0)].map(|p| at + p);
        scene.build_line(i + 10_000, 1, &points, 1.2);
    }
    let from_corner = engine(&mut scene, &mut held);
    println!("from a corner, machines and belt copies: {from_corner:?}");
    // About a quarter circle of 1,200 m and of 600 m, with room for whole squares.
    assert!(from_corner.0 < 4_000 && from_corner.0 > 2_000, "{from_corner:?}");
    assert!(from_corner.1 < 12_000, "{from_corner:?}");

    // Walking to the middle brings what is there and lets go of what is left behind.
    for metre in (0..=1000).step_by(8) {
        scene.look(Vec3::new(metre as f32, 2.0, metre as f32));
        engine(&mut scene, &mut held);
    }
    for _ in 0..2000 {
        scene.look(Vec3::new(1000.0, 2.0, 1000.0));
    }
    let middle = engine(&mut scene, &mut held);
    println!("from the middle: {middle:?}");
    assert!(middle.0 > 9_000, "{middle:?}");
}
