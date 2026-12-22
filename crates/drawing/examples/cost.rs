//! What a huge factory costs per tick and per picture: `cargo run --release -p ff-drawing --example cost`.
//! 40,000 machines and 80,000 belts; those within 80 m of the player carry goods.

use ff_drawing::*;
use std::time::Instant;

const SIDE: u32 = 200;

fn main() {
    let models = read(
        "model hearth\nport_belt_in_1 0 1 -2.5\nport_belt_out_1 0 1 2.5\nfire_1 0 1 0\nsmoke_1 0 6 0\nmodel belt_1\n",
    );
    let mut scene = Scene::new(models.expect("a good text"));
    let place = |i: u32| Vec3::new((i % SIDE) as f32 * 12.0, 0.0, (i / SIDE) as f32 * 16.0);
    let start = Instant::now();
    for i in 0..SIDE * SIDE {
        let at = place(i);
        scene.build_machine(i, Machine { model: 0, at, turn: 0.0, speed: 0.5 });
        for (n, x) in [(1, 0.0), (2, 4.0)] {
            let points = [Vec3::new(x, 1.0, 2.5), Vec3::new(x, 1.0, 13.5)].map(|p| at + p);
            scene.build_line(i + n * SIDE * SIDE, 1, &points, 1.2);
        }
    }
    let mut table = Table::default();
    table.fill(&mut scene, 0.0);
    println!("everything new: {:.0} ms, {} batches", start.elapsed().as_secs_f64() * 1e3, table.batches.len());

    let eye = place(SIDE * SIDE / 2 + SIDE / 2);
    let near: Vec<u32> = (0..SIDE * SIDE).filter(|&i| (place(i) - eye).length() < 80.0).collect();
    let (mut ticks, mut frames, mut batches) = (vec![], vec![], 0);
    for t in 1..400u32 {
        let now = t as f64 * TICK;
        let begin = Instant::now();
        scene.tick(now);
        // One machine in a hundred switches every second.
        for i in (0..20).map(|n| (t * 20 + n) * 7919 % (SIDE * SIDE)) {
            scene.machine_state(i, if t % 2 == 0 { State::Waiting } else { State::Running });
            scene.line_state(i + SIDE * SIDE, t % 2 == 0);
        }
        let progress = (t % 80) as f32 / 80.0;
        let store = |good, count| vec![Store { good, count, per_work: 1 }];
        let work = Work { busy: true, progress, takes: store(1, 3), gives: store(2, 1) };
        for &i in &near {
            scene.machine_work(i, &work);
            for n in 1..=2 {
                let shift = (t as f32 * 0.06) % 0.5;
                let goods: Vec<_> = (0..21).rev().map(|g| OnBelt { good: n, at: g as f32 * 0.5 + shift }).collect();
                scene.line_goods(i + n * SIDE * SIDE, &goods);
            }
        }
        ticks.push(begin.elapsed().as_secs_f64() * 1e3);
        for part in 0..3 {
            let begin = Instant::now();
            table.fill(&mut scene, now + part as f64 * TICK / 3.0);
            frames.push(begin.elapsed().as_secs_f64() * 1e3);
            batches += table.batches.len();
        }
    }
    println!(
        "{} machines near, {} goods, {:.0} batches a second",
        near.len(),
        table.goods.len(),
        batches as f64 / 20.0
    );
    for (name, mut times) in [("tick", ticks), ("picture", frames)] {
        times.sort_by(f64::total_cmp);
        println!("{name}: middle {:.3} ms, worst {:.3} ms", times[times.len() / 2], times[times.len() - 1]);
    }
}
