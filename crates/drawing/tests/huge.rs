//! What a huge factory costs, with limits: 40,000 machines and 80,000 belts, of which those within
//! 80 m of the player carry goods, while the player rides through it. To see the numbers:
//! `cargo test --release -p ff-drawing --test huge -- --nocapture`.
#![allow(unsafe_code)] // Counting memory needs an allocator of our own.

use ff_drawing::*;
use std::alloc::{GlobalAlloc, Layout, System};
use std::collections::BTreeMap;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::time::Instant;

struct Counting;
static BYTES: AtomicUsize = AtomicUsize::new(0);

// SAFETY: it only counts, and leaves the work to the system's allocator.
unsafe impl GlobalAlloc for Counting {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        BYTES.fetch_add(layout.size(), Relaxed);
        System.alloc(layout)
    }
    unsafe fn dealloc(&self, at: *mut u8, layout: Layout) {
        BYTES.fetch_sub(layout.size(), Relaxed);
        System.dealloc(at, layout)
    }
}

#[global_allocator]
static COUNTING: Counting = Counting;

const SIDE: u32 = 200;
const MACHINES: u32 = SIDE * SIDE;
const BELT: u32 = 1;
/// Metres per second, as fast as a horse.
const RIDES: f32 = 12.0;

fn place(i: u32) -> Vec3 {
    Vec3::new((i % SIDE) as f32 * 12.0, 0.0, (i / SIDE) as f32 * 16.0)
}

/// What the engine holds: the rows of every batch.
#[derive(Default)]
struct Engine {
    batches: BTreeMap<(u32, u32, i32, i32), u32>,
}

impl Engine {
    /// Gives how many rows it had to copy.
    fn take(&mut self, table: &Table) -> usize {
        for b in &table.batches {
            let key = (b.kind, b.model, b.east, b.north);
            if b.count == 0 {
                self.batches.remove(&key);
            } else {
                self.batches.insert(key, b.count);
            }
        }
        table.rows.len()
    }

    fn rows(&self) -> u32 {
        self.batches.values().sum()
    }
}

fn middle(times: &mut [f64]) -> f64 {
    times.sort_by(f64::total_cmp);
    times[times.len() / 2]
}

fn ms(since: Instant) -> f64 {
    since.elapsed().as_secs_f64() * 1e3
}

#[test]
fn a_huge_factory_stays_cheap() {
    let marks = "model hearth\nport_belt_in_1 0 1 -2.5\nport_belt_out_1 0 1 2.5\nfire_1 0 1 0\nsmoke_1 0 6 0\nlight_1 0 1 0\nmodel belt_1\nmodel belt_1_x8\nmodel belt_end\n";
    let empty = BYTES.load(Relaxed);
    let mut scene = Scene::new(read(marks).expect("a good text"));
    let mut eye = place(MACHINES / 2 + SIDE / 2);
    scene.look(eye);
    let start = Instant::now();
    for i in 0..MACHINES {
        let at = place(i);
        scene.build_machine(i, Machine { model: 0, at, turn: 0.0, speed: 0.5 });
        for (n, x) in [(1, 0.0), (2, 4.0)] {
            let points = [Vec3::new(x, 1.0, 2.5), Vec3::new(x, 1.0, 13.5)].map(|p| at + p);
            scene.build_line(i + n * MACHINES, BELT, &points, 1.2);
        }
    }
    let built = ms(start);
    let (mut table, mut engine) = (Table::default(), Engine::default());
    let (mut pictures, mut longest, mut most) = (0, 0.0f64, 0);
    while pictures == 0 || !table.batches.is_empty() {
        let begin = Instant::now();
        table.fill(&mut scene, 0.0);
        longest = longest.max(ms(begin));
        most = most.max(engine.take(&table));
        pictures += 1;
    }
    let megabytes = (BYTES.load(Relaxed) - empty) as f64 / 1e6;
    println!("built in {built:.0} ms, shown within {pictures} pictures, the longest {longest:.1} ms and {most} rows");
    println!("memory {megabytes:.0} MB; the engine holds {} batches, {} rows", engine.batches.len(), engine.rows());

    let (mut ticks, mut frames, mut copied, mut goods) = (vec![], vec![], vec![], 0);
    for t in 1..400u32 {
        let now = t as f64 * TICK;
        eye.x += RIDES * TICK as f32;
        let near: Vec<u32> = (0..MACHINES).filter(|&i| (place(i) - eye).length() < 80.0).collect();
        let begin = Instant::now();
        scene.tick(now);
        // One machine in a hundred switches every second.
        for i in (0..20).map(|n| (t * 20 + n) * 7919 % MACHINES) {
            scene.machine_state(i, if t % 2 == 0 { State::Waiting } else { State::Running });
            scene.line_state(i + MACHINES, t % 2 == 0);
        }
        let progress = (t % 80) as f32 / 80.0;
        let store = |good, count| vec![Store { good, count, per_work: 1 }];
        let work = Work { busy: true, progress, takes: store(1, 3), gives: store(2, 1) };
        for &i in &near {
            scene.machine_work(i, &work);
            for n in 1..=2 {
                let shift = (t as f32 * 0.06) % 0.5;
                let on: Vec<_> = (0..21).rev().map(|g| OnBelt { good: n, at: g as f32 * 0.5 + shift }).collect();
                scene.line_goods(i + n * MACHINES, &on);
            }
        }
        ticks.push(ms(begin));
        for part in 0..3 {
            let begin = Instant::now();
            scene.look(eye);
            table.fill(&mut scene, now + part as f64 * TICK / 3.0);
            frames.push(ms(begin));
            copied.push(engine.take(&table));
        }
        goods = goods.max(table.goods.len());
    }
    let start = Instant::now();
    for i in (0..MACHINES).step_by(100) {
        scene.remove(i);
    }
    let removed = ms(start) / 400.0;
    let (tick, picture) = (middle(&mut ticks), middle(&mut frames));
    let rows = copied.iter().sum::<usize>() / 20;
    println!("{goods} goods; tick: middle {tick:.3} ms, worst {:.3} ms", ticks[ticks.len() - 1]);
    println!("picture: middle {picture:.3} ms, worst {:.3} ms; {rows} rows a second", frames[frames.len() - 1]);
    println!("one machine taken away: {removed:.4} ms");

    // These are the same on every computer. What it was before far squares were cheaper is behind them.
    let limits = [
        ("megabytes", megabytes, 65.0),                                  // 180
        ("batches in the engine", engine.batches.len() as f64, 6_500.0), // 9,500
        ("copies in the engine", engine.rows() as f64, 420_000.0),       // 1,040,000
        ("copies in one picture", most as f64, 55_000.0),                // 1,040,000
        ("copies a second", rows as f64, 14_000.0),                      // 115,000
    ];
    for (what, is, limit) in limits {
        assert!(is <= limit, "{is:.0} {what}, the limit is {limit}");
    }
    // Milliseconds, middle values and far above what they are, because computers and builds differ.
    for (what, is, limit) in [("a tick", tick, 10.0), ("a picture", picture, 2.0), ("one taken away", removed, 0.2)] {
        assert!(is <= limit, "{what} took {is:.3} ms, the limit is {limit}");
    }
}
