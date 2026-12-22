//! Save files: they come back, damaged ones are refused, the layout stays as it is.

mod common;

use common::Toy;
use ff_base::{Rng, Section};
use ff_save::{decode, encode, Error, Head, State};
use std::path::Path;

fn section(id: u32, instance: u32, bytes: Vec<u8>) -> Section {
    Section { id, instance, version: 1, bytes }
}

fn small() -> (Head, Vec<Section>) {
    let sections = vec![section(1, 0, b"core".to_vec()), section(7, 3, vec![]), section(7, 4, vec![1, 2, 3])];
    (Head::new(600, 0x1122_3344_5566_7788, std::array::from_fn(|i| i as u8), &sections), sections)
}

/// The recorded bytes; on a difference, today's bytes are left beside the build.
fn golden(name: &str, today: &[u8]) {
    let recorded = std::fs::read(Path::new("tests/data").join(name)).unwrap_or_default();
    if recorded != today {
        let new = Path::new(env!("CARGO_TARGET_TMPDIR")).join(name);
        std::fs::write(&new, today).unwrap();
        panic!("{name} would be written differently today, see {}. A new layout needs a new version.", new.display());
    }
}

/// These sections are too short to be packed, so another zstd version doesn't matter.
#[test]
fn golden_save() {
    let (head, sections) = small();
    golden("small.save", &encode(&head, &sections));
    assert_eq!(decode(&std::fs::read("tests/data/small.save").unwrap()).unwrap(), (head, sections));
}

/// One file for every file version ever released. Its contents are the stand-in's.
#[test]
fn every_released_file_version_loads() {
    let mut count = 0;
    for file in std::fs::read_dir("../../tests/saves/container").unwrap() {
        let path = file.unwrap().path();
        let (head, sections) = decode(&std::fs::read(&path).unwrap()).unwrap_or_else(|e| panic!("{path:?}: {e}"));
        let mut world = Toy::load(head.clone(), sections).unwrap();
        assert_eq!((world.step, world.applied, &world.head()), (600, 200, &head));
        world.advance();
        count += 1;
    }
    assert_eq!(count, usize::from(ff_save::SAVE_VERSION));
}

#[test]
fn random_saves_come_back() {
    let mut rng = Rng::new(1, "saves");
    for _ in 0..200 {
        let sections: Vec<Section> = (0..rng.below(6))
            .map(|i| {
                let (n, kinds) = (rng.below(5000), 1 + rng.below(256));
                section(rng.below(4) as u32, i as u32, (0..n).map(|_| rng.below(kinds) as u8).collect())
            })
            .collect();
        let head = Head::new(rng.below(1 << 60) * 3, rng.next_u64(), [rng.below(256) as u8; 32], &sections);
        assert_eq!(decode(&encode(&head, &sections)).unwrap(), (head, sections));
    }
}

#[test]
fn every_change_of_a_byte_and_every_cut_is_refused() {
    let (head, sections) = small();
    let good = encode(&head, &sections);
    for at in 0..good.len() {
        assert!(decode(&good[..at]).is_err(), "cut at {at}");
        let mut bad = good.clone();
        for change in 1..=255 {
            bad[at] = good[at] ^ change;
            let error = decode(&bad).expect_err("a changed file was read");
            assert!(!matches!(error, Error::Newer { .. }), "damage taken for a newer version");
            assert!(!error.to_string().is_empty());
        }
    }
    let mut longer = good.clone();
    longer.push(0);
    assert!(decode(&longer).is_err());
}

#[test]
fn random_bytes_never_panic() {
    let mut rng = Rng::new(2, "saves");
    let (head, sections) = small();
    let good = encode(&head, &sections);
    for i in 0..100_000 {
        let mut bytes: Vec<u8> = (0..rng.below(300)).map(|_| rng.next_u64() as u8).collect();
        if i % 2 == 0 {
            // A good start, so that more than the first check is reached; its checksums
            // are made good again for some.
            let n = bytes.len().min(rng.below(88) as usize + 1);
            let mut mixed = good.clone();
            mixed[..n].copy_from_slice(&bytes[..n]);
            mixed[..4].copy_from_slice(b"FFSV");
            mixed[4..8].copy_from_slice(&good[4..8]);
            let crc = crc32fast::hash(&mixed[..84]);
            mixed[84..88].copy_from_slice(&crc.to_le_bytes());
            bytes = mixed;
        }
        let _ = decode(&bytes);
    }
}
