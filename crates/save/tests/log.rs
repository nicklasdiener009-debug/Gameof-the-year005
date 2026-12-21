//! The action log: it comes back, damage is told from a cut, the layout stays as it is.

mod common;

use common::Toy;
use ff_base::{Rng, StateHash};
use ff_save::{read_log, replay, Ending, Error, Head, Log, LogHead, LogWriter, Record, State, MAX_COMMAND};
use std::path::PathBuf;

fn head() -> LogHead {
    LogHead { build: std::array::from_fn(|i| i as u8), content: [4; 32], state: StateHash([5; 16]) }
}

/// Writes a log through the real file and gives back its bytes.
fn written(name: &str, step: u64, head: &LogHead, fill: impl FnOnce(LogWriter)) -> Vec<u8> {
    let path = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(name);
    fill(LogWriter::create(&path, head, step).unwrap());
    std::fs::read(path).unwrap()
}

fn small(name: &str) -> Vec<u8> {
    written(name, 600, &head(), |mut log| {
        log.command(600, 7, &[1, 2, 3]).unwrap();
        log.flush(603).unwrap();
        log.finish(660, StateHash([6; 16])).unwrap();
    })
}

#[test]
fn golden_log() {
    let bytes = small("small.log");
    let recorded = std::fs::read("tests/data/small.log").unwrap_or_default();
    assert!(bytes == recorded, "another layout; today's is in {}/small.log", env!("CARGO_TARGET_TMPDIR"));
    let log = read_log(&bytes).unwrap();
    let records = vec![
        Record::Hash { step: 600, hash: StateHash([5; 16]) },
        Record::Command { step: 600, player: 7, bytes: &[1, 2, 3] },
        Record::Command { step: 603, player: 0, bytes: &[] },
        Record::Hash { step: 660, hash: StateHash([6; 16]) },
        Record::End,
    ];
    assert_eq!(log, Log { head: head(), records, ending: Ending::Closed });
}

/// Where each record of `small` ends.
fn ends(bytes: &[u8]) -> Vec<usize> {
    let mut ends = vec![78];
    while ends[ends.len() - 1] < bytes.len() {
        let at = ends[ends.len() - 1];
        ends.push(at + 9 + bytes[at + 1] as usize);
    }
    ends
}

#[test]
fn a_cut_ends_reading_at_the_last_whole_record() {
    let bytes = small("cut.log");
    let (whole, ends) = (read_log(&bytes).unwrap(), ends(&bytes));
    for at in 0..bytes.len() {
        let read = read_log(&bytes[..at]);
        if at < 78 {
            assert!(matches!(read, Err(Error::LogNeverStarted)), "{at}");
            continue;
        }
        let count = ends.iter().filter(|&&e| e <= at).count() - 1;
        let log = read.unwrap();
        assert_eq!(log.records, whole.records[..count]);
        assert_eq!(log.ending, Ending::Cut { at: ends[count] as u64 });
    }
}

#[test]
fn every_change_of_a_byte_is_noticed() {
    let bytes = small("changed.log");
    let (whole, ends) = (read_log(&bytes).unwrap(), ends(&bytes));
    let last = ends[ends.len() - 2];
    for at in 0..bytes.len() {
        for change in 1..=255 {
            let mut bad = bytes.clone();
            bad[at] ^= change;
            match read_log(&bad) {
                Err(Error::LogDamaged { at: place, next }) => {
                    assert!(at < last && place as usize <= at && next as usize > at, "{at}: {place} {next}")
                }
                Err(e) => panic!("{at}: {e}"),
                Ok(log) => {
                    assert!(at >= last, "{at}");
                    assert_eq!(log.records, whole.records[..whole.records.len() - 1]);
                    assert_eq!(log.ending, Ending::Cut { at: last as u64 });
                }
            }
        }
    }
}

#[test]
fn more_after_the_end_is_not_overlooked() {
    let bytes = small("after.log");
    let last = ends(&bytes)[4];
    let rubbish = [&bytes[..], &[1, 2, 3]].concat();
    assert_eq!(read_log(&rubbish).unwrap().ending, Ending::Cut { at: bytes.len() as u64 });
    let twice = [&bytes[..], &bytes[last..]].concat();
    assert!(matches!(read_log(&twice), Err(Error::LogDamaged { .. })));
}

#[test]
fn random_bytes_never_panic() {
    let mut rng = Rng::new(3, "logs");
    let good = small("random.log");
    for _ in 0..50_000 {
        let start = rng.below(good.len() as u64 + 1) as usize;
        let tail = (0..rng.below(200)).map(|_| [0, 1, 2, 3, 12, 24, 255][rng.below(7) as usize]);
        let _ = read_log(&good[..start].iter().copied().chain(tail).collect::<Vec<u8>>());
    }
}

#[test]
fn the_writer_refuses_what_could_not_be_read() {
    written("refused.log", 10, &head(), |mut log| {
        assert!(matches!(log.command(10, 1, &[]), Err(Error::CommandSize { bytes: 0 })));
        assert!(matches!(log.command(10, 1, &vec![0; MAX_COMMAND + 1]), Err(Error::CommandSize { .. })));
        assert!(matches!(log.command(9, 1, &[1]), Err(Error::StepBack { step: 9, last: 10 })));
        log.command(12, 1, &vec![0; MAX_COMMAND]).unwrap();
        assert!(matches!(log.flush(11), Err(Error::StepBack { .. })));
        assert_eq!(log.flushed_up_to(), 10);
        log.flush(12).unwrap();
        assert_eq!(log.flushed_up_to(), 12);
    });
}

/// What `flushed_up_to` says is really in the file, and what waits is not.
#[test]
fn a_flush_is_in_the_file_and_the_rest_is_not() {
    let path = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join("flush.log");
    let mut log = LogWriter::create(&path, &head(), 0).unwrap();
    let last_step = || match read_log(&std::fs::read(&path).unwrap()).unwrap().records.last() {
        Some(Record::Command { step, .. } | Record::Hash { step, .. }) => *step,
        _ => panic!(),
    };
    log.command(5, 1, &[1]).unwrap();
    assert_eq!((log.flushed_up_to(), last_step()), (0, 0));
    log.flush(8).unwrap();
    assert_eq!((log.flushed_up_to(), last_step()), (8, 8));
}

/// A played world and its log: 300 steps, a hash every 20.
fn played(name: &str) -> (Toy, Toy, Vec<u8>) {
    let start = Toy::new(2, 5);
    let mut world = start.clone();
    let head = LogHead { state: world.head().hash, ..head() };
    let bytes = written(name, 0, &head, |mut log| {
        for step in 0..300u64 {
            if step % 20 == 0 {
                log.hash(step, world.head().hash).unwrap();
            }
            if step % 3 == 1 {
                log.command(step, 1, &[step as u8, 3]).unwrap();
                world.apply(&[step as u8, 3]);
            }
            world.advance();
        }
        log.finish(300, world.head().hash).unwrap();
    });
    (start, world, bytes)
}

#[test]
fn replay_comes_to_the_same_state_and_finds_the_first_difference() {
    let (start, end, bytes) = played("replay.log");
    let log = read_log(&bytes).unwrap();
    let mut world = start.clone();
    assert_eq!(replay(&mut world, &start.head(), &log, None).unwrap(), None);
    assert_eq!(world, end);

    let mut world = start.clone();
    replay(&mut world, &start.head(), &log, Some(100)).unwrap();
    let commands: Vec<_> = (0..100u64).filter(|s| s % 3 == 1).map(|s| (s, vec![s as u8, 3])).collect();
    assert_eq!(world, start.clone().straight(&commands, 100));

    let mut slips = Toy { slip_at: Some(133), ..start.clone() };
    let found = replay(&mut slips, &start.head(), &log, None).unwrap().unwrap();
    assert_eq!(found.step, 140, "{found}");

    let other = Head { hash: StateHash([1; 16]), ..start.head() };
    assert!(matches!(replay(&mut start.clone(), &other, &log, None), Err(Error::OtherSave { .. })));
}
