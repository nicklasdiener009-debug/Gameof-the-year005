//! Stops the computer at every single file operation, restarts, recovers, compares.

use crate::common::{Toy, BUILD, CONTENT};
use crate::sim::{Crash, Sim};
use crate::store::recover_on;
use crate::{Error, State, Store, KEPT_SAVES};
use ff_base::Rng;
use std::sync::Arc;

const CRASHES: [Crash; 3] = [Crash::Killed, Crash::PowerCut, Crash::PowerCutMixed];

fn toy() -> Toy {
    Toy::new(3, 8)
}

/// One world and what must be true of it.
struct Life {
    disk: Sim,
    /// All commands that count: those a recovery brought back, and those given since.
    commands: Vec<(u64, Vec<u8>)>,
    /// How many commands, and which step, a flush has promised.
    promised: (usize, u64),
    epochs: Vec<u32>,
    rng: Rng,
    /// Saves are written by a real thread instead of at a chosen step.
    threads: bool,
}

/// How far a session comes, and what it does at the end.
struct Session {
    steps: u64,
    save_every: u64,
    finish: bool,
}

impl Life {
    fn new(seed: u64) -> Self {
        let rng = Rng::new(seed, "life");
        Self { disk: Sim::new(), commands: vec![], promised: (0, 0), epochs: vec![], rng, threads: false }
    }

    fn new_epoch(&mut self, epoch: u32) {
        assert!(self.epochs.last().is_none_or(|&last| epoch > last), "epoch {epoch} after {:?}", self.epochs);
        self.epochs.push(epoch);
    }

    /// Recovers and checks all promises.
    fn recover(&mut self) -> Result<Option<(Toy, Store)>, Error> {
        let recovered = match recover_on(Arc::new(self.disk.clone()), Toy::load) {
            Err(Error::NoSave) => {
                assert_eq!(self.promised, (0, 0), "the world is gone");
                return Ok(None);
            }
            other => other?,
        };
        self.new_epoch(recovered.epoch());
        let state = recovered.state();
        let applied = state.applied as usize;
        assert!(applied >= self.promised.0 && state.step >= self.promised.1, "a flushed step is lost");
        assert!(recovered.report().differs.is_none(), "{:?}", recovered.report());
        assert_eq!(*state, toy().straight(&self.commands[..applied], state.step));
        self.commands.truncate(applied);
        self.promised = (applied, state.step);
        recovered.start(BUILD, CONTENT).map(Some)
    }

    /// Opens the world and plays. An error is only allowed when the computer is off.
    fn play(&mut self, session: &Session) {
        match self.try_play(session) {
            Ok(()) => {}
            Err(e) => assert!(self.disk.is_off(), "{e}"),
        }
    }

    fn try_play(&mut self, session: &Session) -> Result<(), Error> {
        let (mut world, mut store) = match self.recover()? {
            Some(open) => open,
            None => {
                let (world, disk) = (toy(), Arc::new(self.disk.clone()));
                let store = Store::create_on(disk, BUILD, &world.head(), &world.sections())?;
                self.new_epoch(store.epoch());
                (world, store)
            }
        };
        store.hold_saves = !self.threads;
        let mut write_at = None;
        let end = world.step + session.steps;
        while world.step < end {
            if world.step.is_multiple_of(session.save_every) && !store.is_saving() {
                store.begin_save(world.head(), world.sections())?;
                self.promised = (self.commands.len(), world.step);
                write_at = Some(world.step + self.rng.below(session.save_every));
            }
            for _ in 0..self.rng.below(3) {
                let command: Vec<u8> = (0..1 + self.rng.below(4)).map(|_| self.rng.next_u64() as u8).collect();
                store.command(world.step, 1, &command)?;
                world.apply(&command);
                self.commands.push((world.step, command));
            }
            world.advance();
            if self.rng.below(12) == 0 {
                store.hash(world.step, world.head().hash)?;
            }
            if self.rng.below(5) == 0 {
                store.flush(world.step)?;
                assert!(store.may_leave(world.step - 1) && !store.may_leave(world.step));
                self.promised = (self.commands.len(), world.step);
            }
            if !self.threads && write_at.is_some_and(|at| at <= world.step) {
                write_at = None;
                while let Some(result) = store.wait_save() {
                    if let Some(e) = result?.cleaning {
                        return Err(e);
                    }
                }
            }
        }
        if session.finish {
            store.finish(world.step, world.head().hash)?;
            self.promised = (self.commands.len(), world.step);
        }
        Ok(())
    }

    /// Every way of falling back to an older save ends in the same state.
    fn check_older_saves(&self) {
        let saves: Vec<String> = self.disk.names().into_iter().filter(|n| n.ends_with(".save")).collect();
        assert!(saves.len() <= KEPT_SAVES + 1, "{saves:?}");
        let mut expected = None;
        for bad in 0..saves.len() {
            let disk = self.disk.copy();
            for name in saves.iter().rev().take(bad) {
                disk.change(name, |f| f[100] ^= 1);
            }
            let r = recover_on(Arc::new(disk), Toy::load).unwrap();
            assert_eq!(r.report().refused.len(), bad);
            assert!(r.report().differs.is_none(), "{bad} of {saves:?} bad: {:?}", r.report());
            assert_eq!(expected.get_or_insert_with(|| r.state().clone()), r.state(), "{bad} of {saves:?} bad");
        }
    }
}

const LONG: Session = Session { steps: 75, save_every: 12, finish: true };
const SHORT: Session = Session { steps: 10, save_every: 6, finish: false };

#[test]
fn stopped_at_every_operation() {
    let mut whole = Life::new(1);
    whole.play(&LONG);
    let all = whole.disk.changes();
    assert!(all > 100, "{all}");
    for at in 1..=all {
        for crash in CRASHES {
            let mut life = Life::new(1);
            life.disk.stop_in(at, at);
            life.play(&LONG);
            assert!(life.disk.is_off());
            life.disk.restart(crash);
            life.play(&SHORT);
            // `SHORT` leaves without a word, like a killed server.
            life.disk.restart(crash);
            life.check_older_saves();
            life.play(&SHORT);
            assert!(life.epochs.len() >= 2);
        }
    }
}

#[test]
fn stopped_again_during_every_operation_of_the_recovery() {
    // The first crash: long ago, right after a new log, in the middle of a save.
    let mut whole = Life::new(2);
    whole.play(&LONG);
    let all = whole.disk.changes();
    for first in (1..=all).step_by(7) {
        for second in 1..=22 {
            for crash in CRASHES {
                let mut life = Life::new(2);
                for at in [first, second, second] {
                    life.disk.stop_in(at, at * 3 + second);
                    life.play(&LONG);
                    assert!(life.disk.is_off());
                    life.disk.restart(crash);
                }
                life.play(&SHORT);
            }
        }
    }
}

#[test]
fn many_random_lives() {
    for seed in 0..400 {
        let mut life = Life::new(seed);
        // Every fourth with real threads, so that log and save are written at once.
        life.threads = seed % 4 == 0;
        for _ in 0..6 {
            let at = 1 + life.rng.below(150);
            life.disk.stop_in(at, seed);
            let session = Session {
                steps: 20 + life.rng.below(80),
                save_every: 3 * (1 + life.rng.below(8)),
                finish: life.rng.below(3) == 0,
            };
            life.play(&session);
            life.disk.restart(CRASHES[life.rng.below(3) as usize]);
        }
        life.check_older_saves();
        life.play(&SHORT);
    }
}

#[test]
fn after_a_failed_flush_nothing_is_accepted() {
    let world = toy();
    let disk = Sim::new();
    let mut store = Store::create_on(Arc::new(disk.clone()), BUILD, &world.head(), &world.sections()).unwrap();
    store.command(0, 1, &[1]).unwrap();
    disk.stop_in(1, 1);
    assert!(matches!(store.flush(1), Err(Error::File { .. })));
    // The disk works again, but what it holds is unknown.
    disk.restart(Crash::Killed);
    assert!(matches!(store.flush(1), Err(Error::Broken)));
    assert!(matches!(store.command(1, 1, &[1]), Err(Error::Broken)));
    assert!(matches!(store.begin_save(world.head(), world.sections()), Err(Error::Broken)));
    assert_eq!(store.flushed_up_to(), 0);
}

#[test]
fn a_failed_save_loses_nothing() {
    let mut world = toy();
    let disk = Sim::new();
    let mut store = Store::create_on(Arc::new(disk.clone()), BUILD, &world.head(), &world.sections()).unwrap();
    store.wait_save().unwrap().unwrap();
    store.hold_saves = true;
    store.begin_save(world.head(), world.sections()).unwrap();
    assert!(matches!(store.begin_save(world.head(), world.sections()), Err(Error::SaveRunning)));
    disk.stop_in(2, 1);
    assert!(store.wait_save().unwrap().is_err());
    disk.restart(Crash::Killed);
    store.command(0, 1, &[1, 2]).unwrap();
    world.apply(&[1, 2]);
    (0..6).for_each(|_| world.advance());
    store.begin_save(world.head(), world.sections()).unwrap();
    assert_eq!(store.wait_save().unwrap().unwrap().number, 3);
    store.finish(world.step, world.head().hash).unwrap();
    disk.change("0000000003.save", |f| f.clear());
    let r = recover_on(Arc::new(disk), Toy::load).unwrap();
    assert_eq!((r.state(), r.report().save, r.report().logs.len()), (&world, 1, 3));
}

#[test]
fn a_missing_log_is_noticed() {
    let mut life = Life::new(3);
    life.play(&LONG);
    let disk = life.disk;
    let saves: Vec<String> = disk.names().into_iter().filter(|n| n.ends_with(".save")).collect();
    let newest = saves.last().unwrap();
    disk.change(newest, |f| f.clear());
    crate::disk::Disk::remove(&disk, &saves[saves.len() - 2].replace("save", "log")).unwrap();
    let r = recover_on(Arc::new(disk), Toy::load).unwrap();
    let step = r.report().differs.unwrap().step;
    assert!(step > r.report().save_step, "{:?}", r.report());
    assert!(matches!(r.start(BUILD, CONTENT), Err(Error::Differs(_))));
}
