//! A factory of several storeys: belts stacked on floors. What is high up costs as much as what lies side by side, and
//! there is a limit for it. To see the numbers: `cargo test --release -p ff-drawing --test floors -- --nocapture`.

use ff_drawing::*;
use std::time::Instant;

/// Copies, batches and the middle time of a tick in milliseconds, for 40,000 belts of 10 m in `floors` storeys.
fn factory(floors: u32) -> (u32, usize, f64) {
    let mut scene = Scene::new(read("model belt_1\nmodel belt_1_x8\n").expect("a good text"));
    let side = (40_000 / floors).isqrt();
    let place =
        |i: u32| Vec3::new((i % side) as f32 * 14.0, 4.0 * (i / (side * side)) as f32, (i / side % side) as f32 * 4.0);
    let belts = side * side * floors;
    scene.look(place(belts / 2));
    for i in 0..belts {
        let points = [Vec3::new(0.0, 1.0, 0.0), Vec3::new(10.0, 1.0, 0.0)].map(|p| place(i) + p);
        scene.build_line(i, 0, &points, 1.2);
    }
    let mut table = Table::default();
    let mut batches = std::collections::BTreeMap::new();
    loop {
        table.fill(&mut scene, 0.0);
        if table.batches.is_empty() {
            break;
        }
        for b in &table.batches {
            batches.insert((b.kind, b.model, b.east, b.north), b.count);
        }
    }
    let mut times: Vec<f64> = (1..200u32)
        .map(|t| {
            let begin = Instant::now();
            scene.tick(f64::from(t) * TICK);
            (0..50).for_each(|n| scene.line_state((t * 50 + n) * 7919 % belts, t % 2 == 0));
            table.fill(&mut scene, f64::from(t) * TICK);
            begin.elapsed().as_secs_f64() * 1000.0
        })
        .collect();
    times.sort_by(f64::total_cmp);
    (batches.values().sum(), batches.len(), times[times.len() / 2])
}

#[test]
fn storeys_cost_no_more_than_ground() {
    let (flat, high) = (factory(1), factory(4));
    println!("flat: {flat:?}; four storeys: {high:?}");
    for (copies, batches, tick) in [flat, high] {
        assert!(copies <= 420_000 && batches <= 2_000, "{copies} copies in {batches} batches");
        // Far above what it is, because computers differ.
        assert!(tick <= 10.0, "{tick:.3} ms");
    }
}
