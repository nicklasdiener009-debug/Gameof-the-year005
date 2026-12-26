//! Damaged saves are refused. Whatever is in them: no panic, and no large amount of memory.

use crate::{keep, MOST};
use ff_base::{Rng, Section, Wire};
use ff_save::{Head, State};
use ff_server::Game;
use ff_terrain::Map;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};
use std::sync::{Arc, Mutex};

/// Much more than any real request here, and much less than a forged length could ask for.
const MOST_BYTES: usize = 64 << 20;
const FORGED: usize = 2000;

#[test]
fn a_damaged_file_is_refused() {
    for kept in keep::all() {
        let good = &kept.bytes;
        // Every length near the header and the table, and then some.
        for n in (0..good.len()).filter(|n| *n < 1000 || n % 37 == 0) {
            assert!(ff_save::decode(&good[..n]).is_err(), "cut off after {n} bytes");
        }
        let mut bad = good.clone();
        for at in 0..good.len() {
            bad[at] ^= 1 << (at % 8);
            assert!(ff_save::decode(&bad).is_err(), "byte {at}");
            bad[at] = good[at];
        }
    }
    assert!(MOST.load(Relaxed) < MOST_BYTES, "asked for {} bytes at once", MOST.load(Relaxed));
}

/// Damages one section in one of several ways.
fn forge(rng: &mut Rng, sections: &mut Vec<Section>) -> String {
    let n = rng.below(sections.len() as u64) as usize;
    let s = &mut sections[n];
    let at = rng.below(s.bytes.len() as u64 + 1) as usize;
    let what = rng.below(8);
    let huge = [u64::MAX, u64::MAX >> 1, 1 << 40, 1 << 31, u64::from(u32::MAX), 65_535, 1000][rng.below(7) as usize];
    let text = format!("section {}/{}, way {what}, byte {at}", s.id, s.instance);
    match what {
        0 => s.bytes.truncate(at),
        1 => {
            s.bytes.splice(at..at, huge.to_bytes());
        }
        // In place of a number that takes one byte: everything behind it stays in step.
        2 | 3 if at < s.bytes.len() => {
            s.bytes.splice(at..=at, huge.to_bytes());
        }
        4 if at < s.bytes.len() => {
            s.bytes.remove(at);
        }
        5 => {
            sections.remove(n);
        }
        6 => s.version = rng.below(4) as u16,
        _ if at < s.bytes.len() => s.bytes[at] ^= 1 << rng.below(8),
        _ => s.bytes.push(0),
    }
    text
}

/// With good checksums, so that the damage gets to those who read the sections. Another
/// number can still be a good one; then the world must also stand a few steps.
#[test]
fn a_forged_save_is_refused_or_plays() {
    let content = Arc::new(keep::today());
    // Drawing the land would take most of the time.
    let map = Arc::new(Map::test_map(&content));
    let mut rng = Rng::new(7, "forged saves");
    for kept in keep::all() {
        let (head, good) = kept.decode();
        let (refused, played) = (AtomicUsize::new(0), AtomicUsize::new(0));
        // One after the other draws from `rng`, so that the same damage is tried every time.
        let source = Mutex::new(&mut rng);
        crate::side_by_side(&[(); FORGED], |()| {
            let mut sections = good.clone();
            let what = forge(&mut source.lock().unwrap(), &mut sections);
            let result = std::panic::catch_unwind(|| {
                let head = Head::new(head.step, head.world, head.content, &sections);
                let Ok((_, sections)) = ff_save::decode(&ff_save::encode(&head, &sections)) else { return false };
                let Ok(mut game) = Game::from_sections(content.clone(), map.clone(), sections) else { return false };
                (0..6).for_each(|_| game.advance());
                game.sections();
                true
            });
            match result {
                Ok(true) => played.fetch_add(1, Relaxed),
                Ok(false) => refused.fetch_add(1, Relaxed),
                Err(_) => panic!("{}.save, {what}: it panicked, see above", kept.number),
            };
        });
        let (refused, played) = (refused.into_inner(), played.into_inner());
        println!("{}.save: {refused} refused, {played} played", kept.number);
        assert!(refused > FORGED / 3 && played > 0);
    }
    assert!(MOST.load(Relaxed) < MOST_BYTES, "asked for {} bytes at once", MOST.load(Relaxed));
}
