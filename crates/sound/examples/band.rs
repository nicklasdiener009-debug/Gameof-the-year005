//! Writes the music as sound files: `cargo run --release -p ff-sound --example band -- folder`.
//! After it, how much time the band needs.

use ff_sound::{Band, Mood, RATE};
use std::time::Instant;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let folder = std::env::args().nth(1).ok_or("where to?")?;
    std::fs::create_dir_all(&folder)?;
    let regions = ["wild", "greatwood", "tar_marsh", "iron_hills", "stonevale", "dyers_meadow"];
    std::thread::scope(|s| {
        for (n, name) in regions.into_iter().enumerate() {
            let folder = &folder;
            s.spawn(move || {
                let mood = Mood { stage: 4, region: n as u8, ..Mood::default() };
                render(&format!("{folder}/{name}.wav"), 90, |_| mood, |_| false).expect(name);
                // To its end and beyond, with everything that plays in the last stage.
                let mood = Mood { stage: 5, ..mood };
                render(&format!("{folder}/{name}_whole.wav"), 240, |_| mood, |_| false).expect(name);
                // The region's other piece, which comes after the first.
                let other = |band: &Band| band.heard().piece == Some(9 + n);
                render(&format!("{folder}/{name}_second.wav"), 215, |_| mood, other).expect(name);
            });
        }
    });
    let night = Mood { stage: 4, region: 9, night: 1.0, ..Mood::default() };
    render(&format!("{folder}/night.wav"), 90, |_| night, |band| band.heard().piece == Some(6))?;
    // Scene and cue have no pause worth skipping: they are written from the start.
    let embers = |band: &Band| band.heard().piece.is_some_and(|p| band.name(p) == "Embers");
    render(&format!("{folder}/night_second.wav"), 135, |_| night, embers)?;
    let menu = Mood { scene: 1, ..Mood::default() };
    let table = |band: &Band| band.heard().piece.is_some_and(|p| band.name(p) == "The map on the table");
    render(&format!("{folder}/menu_second.wav"), 115, |_| menu, table)?;
    render(&format!("{folder}/menu.wav"), 125, |_| menu, |_| false)?;
    for (region, name) in ["expedition", "expedition_mine", "expedition_road"].into_iter().enumerate() {
        let there = Mood { scene: 2, stage: 3, region: region as u8, ..Mood::default() };
        render(&format!("{folder}/{name}.wav"), 145, |_| there, |_| false)?;
    }
    let cues = ["stage_done", "raid_won", "raid_lost", "home_with_haul", "left_behind", "twelfth_hour", "rare_find"];
    for (n, name) in cues.into_iter().enumerate() {
        let mood = Mood { cue: n as u8 + 1, ..Mood::default() };
        // The band waits before its first piece, so the cue is alone.
        let file = format!("{folder}/cue_{name}.wav");
        render(&file, if n == 5 { 52 } else { 15 }, |_| mood, |_| false)?;
    }
    let raid = |t: f32| Mood { stage: 3, region: 1, tension: ((t - 25.0) / 50.0).clamp(0.0, 1.0), ..Mood::default() };
    render(&format!("{folder}/raid_rising.wav"), 110, raid, |_| false)?;
    let last = Mood { stage: 5, region: 1, ..Mood::default() };
    render(&format!("{folder}/stage_5_ending.wav"), 60, |_| last, |band| band.heard().stroke > 0)?;
    let eleven = Mood { stage: 4, ..last };
    render(&format!("{folder}/stage_4_ending.wav"), 60, |_| eleven, |band| band.heard().stroke > 0)?;

    let start = Instant::now();
    let mut band = Band::new()?;
    println!("a band is ready after {:?}", start.elapsed());
    band.hurry();
    let (mut times, mut out) = (vec![], vec![0.0; 1600]);
    for n in 0..12_000 {
        band.mood(Mood { stage: 5, region: 1, tension: if n > 6000 { 1.0 } else { 0.0 }, ..Mood::default() });
        let start = Instant::now();
        band.add(&mut out, 1.0);
        times.push(start.elapsed());
    }
    times.sort();
    println!("per 16.7 ms: middle {:?}, 99% {:?}, worst {:?}", times[6000], times[11_880], times[11_999]);
    Ok(())
}

/// `from`: nothing is written before this comes true.
fn render(
    file: &str,
    seconds: usize,
    mood: impl Fn(f32) -> Mood,
    from: impl Fn(&Band) -> bool,
) -> Result<(), Box<dyn std::error::Error>> {
    let mut band = Band::new()?;
    // The mood is set before the hurry: entering a scene sets a pause of its own.
    band.mood(mood(0.0));
    if !file.contains("cue_") {
        band.hurry();
    }
    let (mut all, mut writes, mut part, mut most) = (vec![], false, vec![0.0; RATE / 5], 0);
    let waits = ["night", "ending", "second"].iter().any(|w| file.contains(w));
    for n in 0.. {
        band.mood(mood(if waits { 0.0 } else { n as f32 / 10.0 }));
        // Nobody waits for the pause after a first piece.
        if waits && !writes {
            band.hurry();
        }
        part.fill(0.0);
        band.add(&mut part, 1.0);
        most = most.max(band.heard().voices);
        writes |= !waits || from(&band);
        if writes {
            all.extend(part.iter().flat_map(|x| ((x * 32767.0) as i16).to_le_bytes()));
        }
        if all.len() >= seconds * RATE * 4 {
            break;
        }
        if n > 40_000 {
            return Err("it never came".into());
        }
    }
    let heard = band.heard();
    println!("{file}: {} notes, {} missed, at most {most} at once, stroke {}", heard.notes, heard.missed, heard.stroke);
    let bytes = all.len() as u32;
    let mut out = b"RIFF".to_vec();
    out.extend((bytes + 36).to_le_bytes());
    out.extend(b"WAVEfmt \x10\0\0\0\x01\0\x02\0");
    out.extend((RATE as u32).to_le_bytes());
    out.extend((RATE as u32 * 4).to_le_bytes());
    out.extend(b"\x04\0\x10\0data");
    out.extend(bytes.to_le_bytes());
    out.extend(all);
    Ok(std::fs::write(file, out)?)
}
