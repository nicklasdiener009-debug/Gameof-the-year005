//! The action log: it comes back, damage is told from a cut, the layout stays as it is.

mod common;

use common::Toy;
use ff_base::{Rng, StateHash};
use ff_save::{read_log, replay, Ending, Error, Head, LogHead, LogWriter, Record, State, MAX_COMMAND};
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

const HEADER: usize = 88;

/// Where each batch of `small` ends.
fn ends(bytes: &[u8]) -> Vec<usize> {
    let mut ends = vec![HEADER];
    while ends[ends.len() - 1] < bytes.len() {
        let at = ends[ends.len() - 1];
        let length = u64::from_le_bytes(bytes[at + 4..at + 12].try_into().unwrap());
        ends.push(at + 20 + length as usize);
    }
    ends
}

/// How many records of `small` are in its first batches.
const RECORDS: [usize; 4] = [0, 1, 3, 5];

#[test]
fn a_cut_ends_reading_at_the_last_whole_batch() {
    let bytes = small("cut.log");
    let (whole, ends) = (read_log(&bytes).unwrap(), ends(&bytes));
    assert_eq!((ends.len(), whole.records.len(), whole.ending), (4, 5, Ending::Closed));
    for at in 0..bytes.len() {
        let read = read_log(&bytes[..at]);
        if at < HEADER {
            assert!(matches!(read, Err(Error::LogNeverStarted)), "{at}");
            continue;
        }
        let count = ends.iter().filter(|&&e| e <= at).count() - 1;
        let log = read.unwrap();
        assert_eq!(log.records, whole.records[..RECORDS[count]]);
        assert_eq!(log.ending, Ending::Cut { at: ends[count] as u64 });
    }
}

#[test]
fn every_change_of_a_byte_is_noticed() {
    let bytes = small("changed.log");
    let (whole, ends) = (read_log(&bytes).unwrap(), ends(&bytes));
    let last = ends[2];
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
                    assert_eq!(log.records, whole.records[..3]);
                    assert_eq!(log.ending, Ending::Cut { at: last as u64 });
                }
            }
        }
    }
}

/// After a power cut any part of the last batch may be missing, with good bytes behind it.
#[test]
fn a_gap_in_the_last_batch_is_a_cut_off_end() {
    let bytes = written("gap.log", 600, &head(), |mut log| {
        (0..300).for_each(|i| log.command(600 + i, 7, &[i as u8; 10]).unwrap());
        log.flush(900).unwrap();
    });
    let start = ends(&bytes)[1];
    for from in (start..bytes.len()).step_by(512) {
        let mut bad = bytes.clone();
        let to = bytes.len().min(from + 512);
        bad[from..to].fill(0);
        if bad == bytes {
            continue;
        }
        let log = read_log(&bad).unwrap();
        assert_eq!((log.records.len(), log.ending), (1, Ending::Cut { at: start as u64 }));
    }
}

/// A player sends whole batches inside a command, of another log or even of this one.
#[test]
fn a_batch_inside_a_command_is_only_bytes() {
    let other = small("other.log");
    let first = written("first.log", 600, &head(), |mut log| log.flush(700).unwrap());
    let evil = [&other[HEADER..], &first[HEADER..], &other[..]].concat().repeat(20);
    let bytes = written("evil.log", 600, &head(), |mut log| {
        log.command(700, 7, &evil).unwrap();
        log.flush(701).unwrap();
    });
    let start = ends(&bytes)[1];
    assert_eq!(read_log(&bytes).unwrap().records.len(), 3);
    for at in start..start + 60 {
        let mut bad = bytes.clone();
        bad[at] ^= 1;
        assert_eq!(read_log(&bad).unwrap().ending, Ending::Cut { at: start as u64 });
    }
}

#[test]
fn every_log_has_its_own_secret() {
    assert_ne!(small("one.log")[76..84], small("two.log")[76..84]);
}

#[test]
fn a_later_version_is_not_called_damaged() {
    let mut bytes = small("newer.log");
    bytes[4] = 2;
    let crc = crc32fast::hash(&bytes[..84]);
    bytes[84..88].copy_from_slice(&crc.to_le_bytes());
    assert!(matches!(read_log(&bytes), Err(Error::Newer { found: 2, known: 1, .. })));
}

#[test]
fn more_after_the_end_is_not_overlooked() {
    let bytes = small("after.log");
    let rubbish = [&bytes[..], &[1, 2, 3]].concat();
    assert_eq!(read_log(&rubbish).unwrap().ending, Ending::Cut { at: bytes.len() as u64 });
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

/// One log for every log version ever released.
#[test]
fn every_released_log_version_is_read() {
    let mut count = 0;
    for file in std::fs::read_dir("../../tests/saves/log").unwrap() {
        let path = file.unwrap().path();
        let bytes = std::fs::read(&path).unwrap();
        let log = read_log(&bytes).unwrap_or_else(|e| panic!("{path:?}: {e}"));
        assert_eq!((log.head, log.records.len(), log.ending), (head(), 5, Ending::Closed));
        count += 1;
    }
    assert_eq!(count, usize::from(ff_save::LOG_VERSION));
}
