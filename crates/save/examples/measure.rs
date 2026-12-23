//! How long a save takes: `cargo run --release -p ff-save --example measure [folder] [MB]`.

use ff_base::{Rng, Section, Wire};
use ff_save::{decode, encode, hash_sections, read_log, Head, LogHead, LogWriter, Store};
use std::path::PathBuf;
use std::time::Instant;

/// Sites as a factory would write them: many small numbers, few kinds, some chance.
fn sections(megabytes: usize) -> Vec<Section> {
    let mut rng = Rng::new(1, "measure");
    (0..megabytes * 4)
        .map(|i| {
            let mut bytes = Vec::with_capacity(1 << 18);
            while bytes.len() < 1 << 18 {
                let machine = (rng.below(40) as u16, rng.below(100_000) as u32, rng.below(200) as u16);
                machine.put(&mut bytes);
                (rng.below(4) as u8, rng.next_u64() as u32 >> rng.below(32)).put(&mut bytes);
            }
            bytes.truncate(1 << 18);
            Section { id: 1007, instance: i as u32, version: 1, bytes }
        })
        .collect()
}

fn measure<T>(what: &str, mut work: impl FnMut() -> T) {
    let mut times: Vec<f64> = (0..21)
        .map(|_| {
            let start = Instant::now();
            std::hint::black_box(work());
            start.elapsed().as_secs_f64() * 1000.0
        })
        .collect();
    times.sort_by(f64::total_cmp);
    println!("{what:<40} middle {:8.2} ms   worst of 21 {:8.2} ms", times[10], times[20]);
}

fn main() {
    let mut args = std::env::args().skip(1);
    let folder = args.next().map_or_else(|| std::env::temp_dir().join("ff-save-measure"), PathBuf::from);
    let sections = sections(args.next().map_or(5, |n| n.parse().expect("a number of MB")));
    let bytes: usize = sections.iter().map(|s| s.bytes.len()).sum();
    let head = Head::new(3, 1, [0; 32], &sections);
    let file = encode(&head, &sections);
    println!("state {bytes} bytes in {} sections, file {} bytes", sections.len(), file.len());
    measure("state hash", || hash_sections(&sections));
    measure("encode", || encode(&head, &sections));
    measure("decode", || decode(&file).unwrap());

    let _ = std::fs::remove_dir_all(&folder);
    let mut store = Store::create(&folder, [0; 20], &head, &sections).unwrap();
    let mut blocked = Vec::new();
    measure("begin_save until the save is on disk", || {
        let copy = sections.clone();
        let start = Instant::now();
        store.begin_save(head.clone(), copy).unwrap();
        blocked.push(start.elapsed().as_secs_f64() * 1000.0);
        while let Some(result) = store.wait_save() {
            result.unwrap();
        }
    });
    blocked.sort_by(f64::total_cmp);
    println!("  of this, play waits: middle {:.2} ms, worst {:.2} ms", blocked[10], blocked[20]);
    drop(store);
    let log_head = LogHead { build: [0; 20], content: [0; 32], state: head.hash };
    let mut log = LogWriter::create(&folder.join("measure"), &log_head, 0).unwrap();
    let mut step = 0;
    measure("flush after 40 commands of 10 bytes", || {
        step += 1;
        (0..40).for_each(|player| log.command(step, player, &[7; 10]).unwrap());
        log.flush(step).unwrap();
    });
    let written = std::fs::metadata(folder.join("measure")).unwrap().len() as usize;
    for (what, bytes) in [("batch marks", *b"FFLB"), ("commands", [1, 12, 0, 0])] {
        let evil = bytes.repeat(1 << 18);
        let path = folder.join(what);
        let mut log = LogWriter::create(&path, &log_head, 0).unwrap();
        (0..2).for_each(|_| log.command(1, 1, &evil).unwrap());
        log.flush(1).unwrap();
        let mut file = std::fs::read(path).unwrap();
        measure(&format!("reading 2 MB full of {what}"), || read_log(&file).unwrap());
        // The length of the batch is lost, so the reader looks at every byte of it.
        let start = file.len() - 2 * (evil.len() + 17) - 20;
        file[start + 4] ^= 1;
        assert_eq!(read_log(&file).unwrap().records.len(), 1);
        measure(&format!("the same, damaged at byte {start}"), || read_log(&file).unwrap());
    }
    println!("log after 840 commands of 10 bytes: {written} bytes");
    let _ = std::fs::remove_dir_all(&folder);
}
