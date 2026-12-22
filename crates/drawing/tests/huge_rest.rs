//! The rest of a huge factory besides machines and belts: 20,000 pipes, 5,000 tanks, 2,000 lifts and 5,000 doors,
//! with limits, while the player rides through. To see the numbers:
//! `cargo test --release -p ff-drawing --test huge_rest -- --nocapture`.

use ff_drawing::*;
use std::collections::BTreeMap;
use std::time::Instant;

const SIDE: u32 = 100;
const BLOCKS: u32 = SIDE * SIDE / 2;

fn place(i: u32) -> Vec3 {
    Vec3::new((i % SIDE) as f32 * 14.0, 0.0, (i / SIDE) as f32 * 20.0)
}

fn ms(since: Instant) -> f64 {
    since.elapsed().as_secs_f64() * 1000.0
}

#[test]
fn pipes_tanks_lifts_and_doors_stay_cheap() {
    let marks = "model pipe_1\nmodel pipe_1_x8\nmodel pipe_1_joint\nmodel cistern\ngauge_1 2 0.5 -3 high 4\n\
        model gauge\nmodel lift_1\nmodel lift_1_foot\nmodel lift_1_head\nmodel timber_door\nstates open shut wedged\n";
    let mut scene = Scene::new(read(marks).expect("a good text"));
    let mut eye = place(BLOCKS / 2);
    scene.look(eye);
    for i in 0..BLOCKS {
        let at = place(i);
        // Four pipes with a bend, and a tank.
        for n in 0..4u32 {
            let x = n as f32 * 1.5;
            let points =
                [Vec3::new(x, 2.5, 0.0), Vec3::new(x, 2.5, 8.0), Vec3::new(x + 1.0, 2.5, 10.0)].map(|p| at + p);
            scene.build_pipe(i * 16 + n, 0, &points);
        }
        scene.build_machine(i * 16 + 4, Machine { model: 3, at: at + Vec3::new(8.0, 0.0, 0.0), turn: 0.0, speed: 0.5 });
        if i % 5 < 2 {
            let points = [Vec3::new(10.0, 1.0, 2.0), Vec3::new(10.0, 7.0, 10.0)].map(|p| at + p);
            scene.build_lift(i * 16 + 5, 6, &points, 1.2);
        }
        scene.build_structure(i * 16 + 6, 9, at + Vec3::new(12.0, 0.0, 0.0), 0.0);
    }
    let (mut table, mut batches) = (Table::default(), BTreeMap::new());
    let take = |table: &Table, batches: &mut BTreeMap<_, u32>| {
        for b in &table.batches {
            let key = (b.kind, b.model, b.east, b.north);
            match b.count {
                0 => _ = batches.remove(&key),
                n => _ = batches.insert(key, n),
            }
        }
    };
    loop {
        table.fill(&mut scene, 0.0);
        take(&table, &mut batches);
        if table.batches.is_empty() {
            break;
        }
    }
    let rows: u32 = batches.values().sum();
    let (mut ticks, mut frames, mut copied) = (vec![], vec![], 0);
    for t in 1..400u32 {
        let now = t as f64 * TICK;
        eye.x += 12.0 * TICK as f32;
        let begin = Instant::now();
        scene.tick(now);
        for i in (0..50).map(|n| (t * 50 + n) * 7919 % BLOCKS) {
            scene.pipe_state(i * 16, 0x3f_6f8f, if t % 2 == 0 { 0.4 } else { 1.6 });
            scene.tank_level(i * 16 + 4, (t % 100) as f32 / 100.0, 0x3f_6f8f);
            scene.door(i * 16 + 6, t % 2 == 0, false);
        }
        ticks.push(ms(begin));
        for part in 0..3 {
            let begin = Instant::now();
            scene.look(eye);
            table.fill(&mut scene, now + part as f64 * TICK / 3.0);
            frames.push(ms(begin));
            copied += table.rows.len();
            take(&table, &mut batches);
        }
    }
    ticks.sort_by(f64::total_cmp);
    frames.sort_by(f64::total_cmp);
    let (tick, picture) = (ticks[ticks.len() / 2], frames[frames.len() / 2]);
    let second = copied / 20;
    println!(
        "{rows} rows in {} batches; tick {tick:.3} ms; picture {picture:.3} ms, worst {:.3} ms; {second} rows a second",
        batches.len(),
        frames[frames.len() - 1]
    );
    for (what, is, limit) in [
        ("copies", f64::from(rows), 260_000.0),
        ("batches", batches.len() as f64, 1_800.0),
        ("copies a second", second as f64, 40_000.0),
        // Milliseconds, middle values and far above what they are, because computers differ.
        ("ms a tick", tick, 10.0),
        ("ms a picture", picture, 2.0),
    ] {
        assert!(is <= limit, "{is:.3} {what}, the limit is {limit}");
    }
}
