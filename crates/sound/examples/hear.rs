//! Writes a walk through a small yard as a sound file: `cargo run --release -p ff-sound --example hear -- out.wav`.
//! After it, how much time the ear and the mixer need with 40,000 machines.

use ff_sound::*;
use std::io::Write;
use std::sync::Arc;
use std::time::Instant;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let start = Instant::now();
    let book = Arc::new(Book::new()?);
    let bytes: usize = book.sounds.iter().flat_map(|s| &s.takes).map(|t| t.len() * 4).sum();
    println!("{} sounds made in {:?}, {} MB", book.sounds.len(), start.elapsed(), bytes / 1_000_000);
    if let Some(out) = std::env::args().nth(1) {
        std::fs::write(out, wave(&walk(&book)?))?;
    }
    cost(&book)
}

fn put(ear: &mut Ear, key: u64, kind: usize, at: Place, state: State) {
    ear.machine(
        key,
        Some(Machine { kind, at, phase: key as f32 * 0.618 % 1.0, rate: 0.5 / ff_sound::TURNS as f32, state }),
    );
}

/// 40 seconds: from the meadow into the yard, past hearths and hammers; one stops, one gets no goods.
fn walk(book: &Arc<Book>) -> Result<Vec<f32>, String> {
    let (mut ear, (post, mut speaker)) = (Ear::new(Arc::clone(book))?, desk(Arc::clone(book)));
    let kind = |name: &str| book.find_kind(name).ok_or_else(|| format!("no machine {name}"));
    let row = ["water_wheel", "mill", "hearth", "hearth", "mill", "joiner_bench", "weaving_shed", "horse_mill"];
    for (n, name) in row.into_iter().enumerate() {
        let at = [if n % 2 == 0 { -6.0 } else { 6.0 }, 1.5, 22.0 + n as f32 * 6.0];
        put(&mut ear, n as u64, kind(name)?, at, State::Running);
        ear.belts((n as i32, 0), (0..8).map(|m| [0.5 * at[0], 1.0, at[2] + m as f32]));
    }
    ear.air(Air { wind: 0.4, trees: 0.6, night: 0.0, room: Room::Open, water: Some([-14.0, 0.0, 24.0]) });
    let (mut all, mut z, mut runner) = (vec![], 0.0, 0.0f32);
    for f in 0..40 * 60 {
        let t = f as f32 / 60.0;
        z += if t < 30.0 { 1.9 / 60.0 } else { 0.0 };
        let head = Head { at: [0.0, 1.7, z], turn: if t > 30.0 { (t - 30.0) * 0.5 } else { 0.0 } };
        let me = Walker {
            key: 0,
            at: [0.0, 0.0, z],
            ground: if z > 18.0 { 5 } else { 0 },
            in_air: false,
            armour: 0.3,
            own: true,
            friend: false,
        };
        let mut near = vec![me];
        if t > 33.0 {
            runner += 5.4 / 60.0;
            near.push(Walker { key: 1, at: [runner - 15.0, 0.0, z + 9.0], own: false, armour: 0.0, ground: 12, ..me });
        }
        match f {
            1200 => put(&mut ear, 3, kind("hearth")?, [6.0, 1.5, 40.0], State::Blocked),
            1560 => put(&mut ear, 4, kind("mill")?, [-6.0, 1.5, 46.0], State::NoPower),
            _ => {}
        }
        ear.head(head);
        ear.walkers(&near, 1.0 / 60.0);
        ear.look(f64::from(t), post.played());
        post.hand_over(&mut ear, head, Room::Open, Volumes::default());
        let from = all.len();
        all.resize(from + 1600, 0.0);
        speaker.fill(&mut all[from..]);
    }
    Ok(all)
}

fn cost(book: &Arc<Book>) -> Result<(), Box<dyn std::error::Error>> {
    let (mut ear, (post, mut speaker)) = (Ear::new(Arc::clone(book))?, desk(Arc::clone(book)));
    let start = Instant::now();
    for n in 0..40_000u64 {
        let at = [(n % 200) as f32 * 8.0 - 800.0, 1.0, (n / 200) as f32 * 8.0 - 800.0];
        put(&mut ear, n, n as usize % book.kinds.len(), at, State::Running);
    }
    println!("40,000 machines new: {:?}", start.elapsed());
    let (mut looks, mut fills, mut out) = (vec![], vec![], vec![0.0; 1600]);
    for f in 0..3000u32 {
        let start = Instant::now();
        ear.look(f64::from(f) / 60.0, post.played());
        post.hand_over(&mut ear, Head::default(), Room::Open, Volumes::default());
        looks.push(start.elapsed());
        let start = Instant::now();
        speaker.fill(&mut out);
        fills.push(start.elapsed());
    }
    for (what, times) in [("the game's thread, per picture", &mut looks), ("the sound card's, per 16.7 ms", &mut fills)]
    {
        times.sort();
        println!("{what}: middle {:?}, 99% {:?}, worst {:?}", times[1500], times[2970], times[2999]);
    }
    Ok(())
}

fn wave(all: &[f32]) -> Vec<u8> {
    let bytes = all.len() as u32 * 2;
    let mut out = vec![];
    let mut head = |part: &[u8]| out.write_all(part).expect("memory");
    head(b"RIFF");
    head(&(bytes + 36).to_le_bytes());
    head(b"WAVEfmt \x10\0\0\0\x01\0\x02\0");
    head(&(RATE as u32).to_le_bytes());
    head(&(RATE as u32 * 4).to_le_bytes());
    head(b"\x04\0\x10\0data");
    head(&bytes.to_le_bytes());
    all.iter().for_each(|x| out.extend(((x * 32767.0) as i16).to_le_bytes()));
    out
}
