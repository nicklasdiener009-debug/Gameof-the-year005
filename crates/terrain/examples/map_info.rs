//! Prints what a map pack holds, checks that it is written the one right way, and
//! measures reading it and asking it.
//!
//!     cargo run --release -p ff-terrain --example map_info -- FILE

use ff_api::Box3;
use ff_base::{Pos, Rng, StateHash};
use ff_terrain::Pack;
use std::time::Instant;

fn main() {
    let file = std::env::args().nth(1).expect("name a map pack");
    let bytes = std::fs::read(&file).expect("can't read the file");
    let start = Instant::now();
    let pack = Pack::read(&bytes).expect("not a good map pack");
    println!("read in {} ms, hash {}", start.elapsed().as_millis(), StateHash::of(&bytes));
    assert!(pack.write() == bytes, "written again, the bytes differ");
    let land = &pack.land;
    let things: usize = (0..land.side().pow(2)).map(|i| land.things(i % land.side(), i / land.side()).len()).sum();
    println!(
        "{0} x {0} tiles, {1} sites, {2} ore places, {3} places, {4} trees and rocks",
        land.side(),
        pack.sites.len(),
        pack.deposits.len(),
        pack.places.len(),
        things
    );
    let mut rng = Rng::new(1, "map info");
    let mut at = || rng.below(8_190_000) as i32 - 4_096_000;
    let spots: Vec<_> = (0..1_000_000).map(|_| (at(), at())).collect();
    let start = Instant::now();
    let sum: i64 = spots.iter().map(|&(x, z)| i64::from(land.height(x, z))).sum();
    println!("height: {} ns each (middle height {} mm)", start.elapsed().as_nanos() / 1_000_000, sum / 1_000_000);
    let start = Instant::now();
    let mut hits = 0;
    for &(x, z) in &spots {
        let body = Box3::standing(land.on_ground(x, z), Pos::new(600, 1800, 600), 0);
        land.solids(&body, &mut |_| hits += 1);
    }
    println!("solids around a body: {} ns each ({hits} hits)", start.elapsed().as_nanos() / 1_000_000);
}
