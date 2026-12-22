//! What many horses and carts cost. Apart from huge.rs, which counts the memory of its whole program.

use ff_drawing::*;
use std::time::Instant;

#[test]
fn a_thousand_carts_are_cheap() {
    let mut scene = Scene::new(read("model cart\nmodel riding_horse\n").expect("a good text"));
    let (mut table, mut times) = (Table::default(), vec![]);
    for n in 0..300 {
        let now = n as f64 / 60.0;
        let cart = |id: u32| Mover {
            id,
            what: What::Cart { horse: 1 },
            model: 0,
            at: Vec3::new((id % 32) as f32 * 12.0, 0.0, (id / 32) as f32 * 12.0 + now as f32 * 8.0),
            turn: 0.0,
            speed: 8.0,
            down: false,
            load: Load::Open(vec![(1, 40), (2, 60)], 100),
            beside: None,
        };
        let carts: Vec<Mover> = (0..1000).map(cart).collect();
        let begin = Instant::now();
        scene.moving(now, Vec3::ZERO, &carts, |p| (p.x * 0.1).sin());
        table.fill(&mut scene, now);
        times.push(begin.elapsed().as_secs_f64() * 1e3);
    }
    times.sort_by(f64::total_cmp);
    let time = times[times.len() / 2];
    println!("{} horses and carts, {} goods on them: {time:.3} ms a picture", table.moved.len(), table.goods.len());
    assert!((table.moved.len(), table.goods.len()) == (2000, 40 * 30));
    assert!(time <= 10.0, "{time:.3} ms, the limit is 10");
}
