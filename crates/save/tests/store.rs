//! The store on a real disk, with real threads and really killed processes.

mod common;

use common::{Toy, BUILD, CONTENT};
use ff_save::{hash_sections, moments, recover, Ending, Error, Recovery, Section, State, Store, KEPT_SAVES};
use std::io::{BufRead, BufReader, Read};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::time::Duration;

fn how() -> Recovery {
    Recovery::new(BUILD, CONTENT)
}

fn empty(name: &str) -> PathBuf {
    let folder = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(name);
    let _ = std::fs::remove_dir_all(&folder);
    folder
}

fn count(folder: &Path, ending: &str) -> usize {
    let names = std::fs::read_dir(folder).unwrap().map(|e| e.unwrap().file_name().into_string().unwrap());
    names.filter(|n| n.ends_with(ending)).count()
}

/// Commands depend only on the step and come only on whole ticks, so any way to a step,
/// with or without crashes, must lead to the same state.
fn commands(step: u64) -> Option<Vec<u8>> {
    step.is_multiple_of(6).then(|| vec![step as u8, (step >> 8) as u8, 9])
}

fn straight(step: u64) -> Toy {
    let all: Vec<_> = (0..step).filter_map(|s| Some((s, commands(s)?))).collect();
    toy().straight(&all, step)
}

fn toy() -> Toy {
    Toy::new(4, 2000)
}

fn tick(world: &mut Toy, store: &mut Store) {
    if let Some(c) = commands(world.step) {
        store.command(world.step, 1, &c).unwrap();
        world.apply(&c);
    }
    (0..3).for_each(|_| world.advance());
}

#[test]
fn a_world_over_several_starts() {
    let folder = empty("starts");
    assert!(matches!(recover(&folder, &how(), Toy::load), Err(Error::NoSave)));
    assert!(!folder.exists(), "asking for a world makes no folder");
    let mut world = toy();
    let mut store = Store::create(&folder, BUILD, &world.head(), &world.sections()).unwrap();
    assert!(matches!(recover(&folder, &how(), Toy::load), Err(Error::Locked)));
    for start in 1..=4u32 {
        assert_eq!(store.epoch(), start);
        assert_eq!(store.wait_save().unwrap().unwrap().step, world.step);
        for i in 0..100 {
            tick(&mut world, &mut store);
            if i % 30 == 0 {
                store.begin_save(world.head(), world.sections()).unwrap();
                assert_eq!(store.flushed_up_to(), world.step);
                // Play goes on while the save is written.
                tick(&mut world, &mut store);
                let saved = store.wait_save().unwrap().unwrap();
                assert!(saved.cleaning.is_none() && saved.step == world.step - 3);
            }
        }
        store.finish(world.step, world.head().hash).unwrap();
        let r = recover(&folder, &how(), Toy::load).unwrap();
        assert_eq!((r.state(), r.report().differs), (&world, None));
        assert_eq!(r.report().logs.last().unwrap().ending, Ending::Closed);
        assert_eq!(r.report().logs[0].head.as_ref().unwrap().build, BUILD);
        (world, store) = r.start().unwrap();
    }
    assert_eq!(world, straight(world.step));
    let moments = moments(&folder);
    assert_eq!((moments.len(), moments[0].step), (KEPT_SAVES + count(&folder, ".older"), world.step));
    for m in &moments {
        assert!(m.written.elapsed().unwrap() < Duration::from_secs(600));
    }
    assert!(moments.is_sorted_by(|a, b| a.step > b.step && a.written >= b.written));
    assert_eq!((count(&folder, ".save"), count(&folder, ".log")), (KEPT_SAVES, KEPT_SAVES));
    assert!(matches!(Store::create(&folder, BUILD, &world.head(), &world.sections()), Err(Error::Locked)));
    drop(store);
    assert!(matches!(Store::create(&folder, BUILD, &world.head(), &world.sections()), Err(Error::NotEmpty)));
}

#[test]
fn a_replay_that_differs_must_be_accepted() {
    let folder = empty("differs");
    let mut world = toy();
    let mut store = Store::create(&folder, BUILD, &world.head(), &world.sections()).unwrap();
    for _ in 0..40 {
        tick(&mut world, &mut store);
        store.hash(world.step, world.head().hash).unwrap();
    }
    store.finish(world.step, world.head().hash).unwrap();
    let slips = |head, sections| Toy::load(head, sections).map(|t| Toy { slip_at: Some(61), ..t });
    let r = recover(&folder, &how(), slips).unwrap();
    assert_eq!(r.report().differs.unwrap().step, 63);
    assert!(matches!(r.start(), Err(Error::Differs(d)) if d.step == 63));
    let r = recover(&folder, &Recovery { accept_difference: true, ..how() }, slips).unwrap();
    assert_eq!(r.start().unwrap().1.epoch(), 3);
}

#[test]
fn a_state_that_could_not_be_loaded_is_not_saved() {
    let folder = empty("unloadable");
    let world = toy();
    let mut store = Store::create(&folder, BUILD, &world.head(), &world.sections()).unwrap();
    let newer: Vec<Section> = world.sections().into_iter().map(|s| Section { version: 2, ..s }).collect();
    let head = ff_save::Head { hash: hash_sections(&newer), ..world.head() };
    assert!(matches!(store.begin_save(head, newer), Err(Error::Newer { .. })));
    store.command(0, 1, &[1]).unwrap();
    store.flush(3).unwrap();
}

/// An update: the old build saves and closes, the new one reads the same state in another
/// layout. The hashes in the log are those of the old layout; that is no difference.
#[test]
fn a_clean_stop_lets_another_layout_take_over() {
    let folder = empty("update");
    let mut world = toy();
    let mut store = Store::create(&folder, BUILD, &world.head(), &world.sections()).unwrap();
    (0..5).for_each(|_| tick(&mut world, &mut store));
    let last = world.head().hash;
    let new_layout = |head, sections| Toy::load(head, sections).map(|t| Toy { applied: t.applied + 1000, ..t });
    store.flush(world.step).unwrap();
    drop(store);
    let r = recover(&folder, &how(), new_layout).unwrap();
    assert_eq!(r.report().differs, None, "without hash records nobody can notice");
    drop(r);

    let (_, mut store) = recover(&folder, &how(), Toy::load).unwrap().start().unwrap();
    store.begin_save(world.head(), world.sections()).unwrap();
    store.finish(world.step, last).unwrap();
    let (new, store) = recover(&folder, &Recovery::new([1; 20], [2; 32]), new_layout).unwrap().start().unwrap();
    assert_eq!((new.applied, new.step), (world.applied + 1000, world.step));
    drop(store);
    let r = recover(&folder, &how(), Toy::load).unwrap();
    assert_eq!((r.state(), r.report().differs), (&new, None));
    let head = r.report().logs[0].head.as_ref().unwrap();
    assert_eq!((head.build, head.content), ([1; 20], [2; 32]));
}

#[test]
fn recovery_stops_at_a_newer_save_and_at_damage_inside_a_log() {
    let folder = empty("stops");
    let mut world = toy();
    let mut store = Store::create(&folder, BUILD, &world.head(), &world.sections()).unwrap();
    for _ in 0..50 {
        tick(&mut world, &mut store);
        store.flush(world.step).unwrap();
    }
    store.finish(world.step, world.head().hash).unwrap();

    let log = folder.join("0000000001.log");
    let good = std::fs::read(&log).unwrap();
    let mut bad = good.clone();
    bad[150] ^= 1;
    std::fs::write(&log, bad).unwrap();
    let error = recover(&folder, &how(), Toy::load).map(drop).unwrap_err();
    assert!(matches!(&error, Error::In { error, .. } if matches!(**error, Error::LogDamaged { .. })), "{error}");
    std::fs::write(&log, good).unwrap();

    // Falling back here would throw away what the newer build has done.
    let mut newer = std::fs::read(folder.join("0000000001.save")).unwrap();
    newer[4] = 2;
    let crc = crc32fast::hash(&newer[..84]);
    newer[84..88].copy_from_slice(&crc.to_le_bytes());
    std::fs::write(folder.join("0000000002.save"), newer).unwrap();
    let error = recover(&folder, &how(), Toy::load).map(drop).unwrap_err();
    assert!(matches!(&error, Error::In { error, .. } if matches!(**error, Error::Newer { .. })), "{error}");

    std::fs::remove_file(folder.join("0000000002.save")).unwrap();
    assert_eq!(recover(&folder, &how(), Toy::load).unwrap().state(), &world);
    std::fs::remove_file(folder.join("epoch")).unwrap();
    assert!(matches!(recover(&folder, &how(), Toy::load), Err(Error::EpochLost)));
}

/// The store may live on a thread of its own.
#[test]
fn the_store_can_be_sent() {
    fn sent<T: Send>() {}
    sent::<Store>();
}

const CHILD: &str = "FF_SAVE_TEST_FOLDER";

/// Not a test of its own: the server that `killed_at_any_moment` kills.
#[test]
fn child() {
    let Some(folder) = std::env::var_os(CHILD) else { return };
    let folder = PathBuf::from(folder);
    let (mut world, mut store) = match recover(&folder, &how(), Toy::load) {
        Err(Error::NoSave) => {
            let world = toy();
            let store = Store::create(&folder, BUILD, &world.head(), &world.sections()).unwrap();
            (world, store)
        }
        r => {
            let r = r.unwrap();
            assert_eq!((r.state(), r.report().differs), (&straight(r.state().step), None));
            r.start().unwrap()
        }
    };
    println!("\nepoch {}", store.epoch());
    loop {
        tick(&mut world, &mut store);
        if world.step.is_multiple_of(9) {
            store.flush(world.step).unwrap();
            println!("\nflushed {}", store.flushed_up_to());
        }
        if world.step.is_multiple_of(30) && !store.is_saving() {
            while let Some(result) = store.poll_save() {
                assert!(result.unwrap().cleaning.is_none());
            }
            store.begin_save(world.head(), world.sections()).unwrap();
        }
    }
}

#[test]
fn killed_at_any_moment() {
    let folder = empty("killed");
    let (mut last_epoch, mut flushed) = (0, 0);
    for round in 0..15u64 {
        let mut child = Command::new(std::env::current_exe().unwrap())
            .args(["--exact", "child", "--nocapture"])
            .env(CHILD, &folder)
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        let mut lines = BufReader::new(child.stdout.take().unwrap());
        // Early kills hit the start, later ones the play. A first line shows it runs.
        let mut text = String::new();
        if round % 3 > 0 {
            while !text.contains("epoch") {
                assert!(lines.read_line(&mut text).unwrap() > 0, "the child stopped: {text}");
            }
        }
        std::thread::sleep(Duration::from_millis(round * 37 % 120));
        child.kill().unwrap();
        child.wait().unwrap();
        lines.read_to_string(&mut text).unwrap();
        assert!(!text.contains("panicked"), "{text}");
        for line in text.lines() {
            // The last line may be cut off; a shorter number promises less.
            if let Some(epoch) = line.strip_prefix("epoch ").and_then(|n| n.parse::<u32>().ok()) {
                assert!(epoch > last_epoch, "epoch {epoch} after {last_epoch}");
                last_epoch = epoch;
            }
            if let Some(step) = line.strip_prefix("flushed ").and_then(|n| n.parse::<u64>().ok()) {
                flushed = flushed.max(step);
            }
        }
        match recover(&folder, &how(), Toy::load) {
            Err(Error::NoSave) => assert_eq!(flushed, 0),
            r => {
                let r = r.unwrap();
                assert!(r.epoch() > last_epoch && r.state().step >= flushed, "{} {flushed}", r.state().step);
                last_epoch = r.epoch();
                assert_eq!((r.state(), r.report().differs), (&straight(r.state().step), None));
            }
        }
    }
    assert!(flushed > 0);
}
