//! The folder of one world, and how nothing in it gets lost.
//!
//! ```text
//! lock                 held by the one server that has the world open
//! epoch                see epoch.rs
//! 0000000007.save      a save
//! 0000000007.log       everything that happened after it
//! 0000000008.save.tmp  a save that is still being written
//! ```
//!
//! A save and the log that starts from it share a number. Numbers only rise.
//!
//! **Making a save** (`begin_save`), at step S, between two ticks:
//!
//! 1. Log 7 gets the state hash at S and is flushed. It now covers everything up to S.
//! 2. Log 8 is created, with the same hash as its first record, and flushed, name included.
//!    From here on new commands go into log 8.
//! 3. Another thread packs save 8, writes it as `.tmp`, flushes, renames, flushes the
//!    folder. Then it deletes what is older than the 5 newest saves.
//!
//! The game waits for steps 1 and 2 (three flushes) and never for step 3.
//!
//! **Recovery** takes the newest save it can read, say 7, and replays *all* logs from 7
//! on, in order. So it makes no difference how far step 3 came: without save 8, logs 7
//! and 8 are replayed; with it, only log 8. The same rule serves when save 8 turns out to
//! be unreadable. A crash inside step 2 leaves log 8 empty or without a readable start;
//! nothing was accepted into it yet, so skipping it loses nothing. Where one log ends and
//! the next starts, the first hash of the next one proves that nothing is missing.
//!
//! **After recovery** the last log may end in half a record, so it is never written to
//! again. `Recovered::start` writes a new save first and then its log. A crash between the
//! two leaves a save without a log, which is as good as one with an empty log.
//!
//! The recovered state may not be changed between recovery and `start`, because no log
//! would know of the change and falling back to an older save would lose it. Therefore
//! `Recovered` only shows the state. The new epoch enters the world as the first command
//! after `start`.
//!
//! **What waits for what:** `command` only writes into memory. `flush(step)` returns when
//! everything is on disk. A message that the world sent out at step S may leave the server
//! once `may_leave(S)` is true.
//!
//! After a failed write or flush of a log, the store accepts nothing more: what the disk
//! then holds is unknown. The server has to stop and recover. A failed save is harmless:
//! the older saves and all logs are still there.

use crate::disk::{doing, Disk, Folder};
use crate::file::check_writable;
use crate::log::LogWriter;
use crate::replay::{advance_to, belongs_to, Replay};
use crate::{decode, encode, epoch, hash_sections, read_log, Difference, Ending, Error, Head, LogHead, State};
use ff_base::{Section, StateHash, STEPS_PER_TICK};
use std::collections::{BTreeSet, VecDeque};
use std::fmt::Display;
use std::path::Path;
use std::sync::Arc;
use std::thread::JoinHandle;

/// How many saves are kept, with all logs back to the oldest of them.
pub const KEPT_SAVES: usize = 5;

fn save_name(number: u64) -> String {
    format!("{number:010}.save")
}

fn log_name(number: u64) -> String {
    format!("{number:010}.log")
}

/// The numbers of all files that are named by `name`.
fn numbers(files: &[String], name: fn(u64) -> String) -> BTreeSet<u64> {
    let number = |f: &String| f.split('.').next()?.parse().ok().filter(|&n| name(n) == *f);
    files.iter().filter_map(number).collect()
}

/// A finished save.
#[derive(Debug)]
pub struct Saved {
    pub number: u64,
    pub step: u64,
    /// Size of the file.
    pub bytes: u64,
    /// Deleting older files failed. The save itself is good; the next one tries again.
    pub cleaning: Option<Error>,
}

fn write_save(disk: &dyn Disk, number: u64, head: &Head, sections: &[Section]) -> Result<Saved, Error> {
    let found = hash_sections(sections);
    if found != head.hash {
        return Err(Error::WrongHash { stated: head.hash, found });
    }
    let bytes = encode(head, sections);
    let name = save_name(number);
    let new = format!("{name}.tmp");
    let mut file = doing(disk.create(&new), "creating", &new)?;
    doing(file.write(&bytes).and_then(|()| file.sync()), "writing", &new)?;
    drop(file);
    doing(disk.rename(&new, &name), "renaming", &new)?;
    doing(disk.sync_folder(), "flushing the folder of", &name)?;
    Ok(Saved { number, step: head.step, bytes: bytes.len() as u64, cleaning: clean(disk).err() })
}

/// Deletes all but the newest saves, then the logs that no kept save needs.
fn clean(disk: &dyn Disk) -> Result<(), Error> {
    let files = doing(disk.list(), "listing", "the world folder")?;
    let saves = numbers(&files, save_name);
    let Some(&oldest) = saves.iter().rev().nth(KEPT_SAVES - 1) else { return Ok(()) };
    let old_saves: Vec<_> = saves.range(..oldest).map(|&n| save_name(n)).collect();
    let old_logs: Vec<_> = numbers(&files, log_name).range(..oldest).map(|&n| log_name(n)).collect();
    // Saves first, for good, so that no save is ever left without its log.
    for group in [old_saves, old_logs] {
        for name in &group {
            doing(disk.remove(name), "deleting", name)?;
        }
        if !group.is_empty() {
            doing(disk.sync_folder(), "flushing", "the world folder")?;
        }
    }
    Ok(())
}

type Job = Box<dyn FnOnce() -> Result<Saved, Error> + Send>;

enum Saving {
    Thread(JoinHandle<Result<Saved, Error>>),
    /// Tests decide when the work is done.
    #[cfg(test)]
    Held(Job),
}

/// A world folder that is open for playing.
pub struct Store {
    disk: Arc<dyn Disk>,
    _lock: Box<dyn Send>,
    epoch: u32,
    build: [u8; 20],
    /// Number of the log that is being written.
    number: u64,
    log: LogWriter,
    saving: Option<Saving>,
    finished: VecDeque<Result<Saved, Error>>,
    #[cfg(test)]
    pub(crate) hold_saves: bool,
}

/// Takes the lock before anything is read or changed.
fn lock(disk: &dyn Disk) -> Result<Box<dyn Send>, Error> {
    doing(disk.lock(), "locking", "the world folder")?.ok_or(Error::Locked)
}

impl Store {
    /// Starts a new world in a folder that has none, and writes its first save. Try
    /// `recover` first; it says `NoSave` if there is nothing yet.
    pub fn create(folder: &Path, build: [u8; 20], head: &Head, sections: &[Section]) -> Result<Self, Error> {
        let disk = doing(Folder::make(folder), "creating", &folder.to_string_lossy())?;
        Self::create_on(Arc::new(disk), build, head, sections)
    }

    pub(crate) fn create_on(
        disk: Arc<dyn Disk>,
        build: [u8; 20],
        head: &Head,
        sections: &[Section],
    ) -> Result<Self, Error> {
        let lock = lock(&*disk)?;
        let files = doing(disk.list(), "listing", "the world folder")?;
        if !numbers(&files, save_name).is_empty() || !numbers(&files, log_name).is_empty() {
            return Err(Error::NotEmpty);
        }
        check_writable(head, sections)?;
        let epoch = epoch::raise(&*disk, true)?;
        Self::open(disk, lock, epoch, build, 1, head, sections)
    }

    /// Writes save `number`, then its log.
    fn open(
        disk: Arc<dyn Disk>,
        lock: Box<dyn Send>,
        epoch: u32,
        build: [u8; 20],
        number: u64,
        head: &Head,
        sections: &[Section],
    ) -> Result<Self, Error> {
        check_writable(head, sections)?;
        let saved = write_save(&*disk, number, head, sections)?;
        let log_head = LogHead { build, content: head.content, state: head.hash };
        let log = LogWriter::start(&*disk, &log_name(number), &log_head, head.step)?;
        Ok(Self {
            disk,
            _lock: lock,
            epoch,
            build,
            number,
            log,
            saving: None,
            finished: VecDeque::from([Ok(saved)]),
            #[cfg(test)]
            hold_saves: false,
        })
    }

    /// Higher than at every earlier start of this world.
    pub fn epoch(&self) -> u32 {
        self.epoch
    }

    /// Notes a command, before or after the world carries it out at `step`. It is safe
    /// only after the next `flush`. `player` is a note for tools; the bytes alone are what
    /// a recovery gives to `State::apply`.
    pub fn command(&mut self, step: u64, player: u32, bytes: &[u8]) -> Result<(), Error> {
        self.log.command(step, player, bytes)
    }

    /// Notes the state hash at `step`, once a second.
    pub fn hash(&mut self, step: u64, hash: StateHash) -> Result<(), Error> {
        self.log.hash(step, hash)
    }

    /// Puts everything noted so far on disk. `step` is where the world is now. At least
    /// once a second, and whenever a message waits to leave.
    pub fn flush(&mut self, step: u64) -> Result<(), Error> {
        self.log.flush(step)
    }

    /// See `LogWriter::flushed_up_to`.
    pub fn flushed_up_to(&self) -> u64 {
        self.log.flushed_up_to()
    }

    /// Whether a message may leave the server that the world sent out while it was at
    /// `step`, by a command or by computing the step.
    pub fn may_leave(&self, step: u64) -> bool {
        self.flushed_up_to() > step
    }

    /// Starts a save of the world as it is now, between two ticks. Returns when new
    /// commands can be noted again; the save is written by another thread. Every command
    /// carried out before must have been noted before.
    ///
    /// `SaveRunning` and a refused state leave everything as it was.
    pub fn begin_save(&mut self, head: Head, sections: Vec<Section>) -> Result<(), Error> {
        if self.log.is_broken() {
            return Err(Error::Broken);
        }
        self.collect(false);
        if self.saving.is_some() {
            return Err(Error::SaveRunning);
        }
        check_writable(&head, &sections)?;
        self.log.hash(head.step, head.hash)?;
        self.log.flush(head.step)?;
        let number = self.number + 1;
        let log_head = LogHead { build: self.build, content: head.content, state: head.hash };
        let next = match LogWriter::start(&*self.disk, &log_name(number), &log_head, head.step) {
            Ok(next) => next,
            Err(e) => {
                // The new log may or may not be there after a crash. If the old one went
                // on, the two would contradict each other.
                self.log.mark_broken();
                return Err(e);
            }
        };
        self.number = number;
        std::mem::replace(&mut self.log, next).close();
        let disk = self.disk.clone();
        let job: Job = Box::new(move || write_save(&*disk, number, &head, &sections));
        #[cfg(test)]
        if self.hold_saves {
            self.saving = Some(Saving::Held(job));
            return Ok(());
        }
        match std::thread::Builder::new().name("save".into()).spawn(job) {
            Ok(thread) => self.saving = Some(Saving::Thread(thread)),
            Err(error) => {
                let name = save_name(number);
                self.finished.push_back(Err(Error::File { doing: "starting a thread for", name, error }));
            }
        }
        Ok(())
    }

    /// Takes the result of the running save, if it is done or if `wait` says so.
    fn collect(&mut self, wait: bool) {
        let done = match &self.saving {
            None => false,
            Some(Saving::Thread(thread)) => wait || thread.is_finished(),
            #[cfg(test)]
            Some(Saving::Held(_)) => wait,
        };
        if !done {
            return;
        }
        let result = match self.saving.take() {
            None => return,
            Some(Saving::Thread(thread)) => thread.join().unwrap_or(Err(Error::SaveThread)),
            #[cfg(test)]
            Some(Saving::Held(job)) => job(),
        };
        self.finished.push_back(result);
    }

    /// Whether a save is still being written.
    pub fn is_saving(&self) -> bool {
        match &self.saving {
            None => false,
            Some(Saving::Thread(thread)) => !thread.is_finished(),
            #[cfg(test)]
            Some(Saving::Held(_)) => true,
        }
    }

    /// The next result of a save, without waiting. The first one is the save written when
    /// the store was opened. After a failed one, try again: nothing is lost.
    pub fn poll_save(&mut self) -> Option<Result<Saved, Error>> {
        self.collect(false);
        self.finished.pop_front()
    }

    /// Waits for the running save. Returns the next result, if there is one.
    pub fn wait_save(&mut self) -> Option<Result<Saved, Error>> {
        self.collect(true);
        self.finished.pop_front()
    }

    /// Closes the world in good order: waits for a running save, notes the last hash and
    /// the end. For an update of build or content, make a save at the same step first, so
    /// that the new build has nothing to replay.
    pub fn finish(mut self, step: u64, hash: StateHash) -> Result<(), Error> {
        self.collect(true);
        self.log.end(step, hash)?;
        self.finished.drain(..).try_for_each(|r| r.map(drop))
    }
}

/// The lock must not be free while the thread still writes.
impl Drop for Store {
    fn drop(&mut self) {
        if let Some(Saving::Thread(thread)) = self.saving.take() {
            let _ = thread.join();
        }
    }
}

/// What recovery found.
#[derive(Debug)]
pub struct Report {
    /// Number and step of the save that was loaded.
    pub save: u64,
    pub save_step: u64,
    /// Newer saves that were refused, newest first: file name and reason.
    pub refused: Vec<(String, String)>,
    pub logs: Vec<LogReport>,
    /// The first step at which the replay had another state than the server. The usual
    /// reason is another build or other content than those that wrote the log.
    pub differs: Option<Difference>,
}

#[derive(Debug)]
pub struct LogReport {
    pub number: u64,
    /// Build and content that wrote it. Nothing if its start never reached the disk.
    pub head: Option<LogHead>,
    pub records: usize,
    pub ending: Ending,
}

/// A recovered world that isn't open for playing yet.
pub struct Recovered<S> {
    disk: Arc<dyn Disk>,
    lock: Box<dyn Send>,
    epoch: u32,
    state: S,
    world: u64,
    next: u64,
    report: Report,
    accept_difference: bool,
}

/// Loads the newest good save of a world and replays everything after it. `make` builds
/// the state from a save: it reads the sections and translates names.
///
/// Raises the epoch. Fails without changing anything else.
pub fn recover<S: State, E: Display>(
    folder: &Path,
    make: impl Fn(Head, Vec<Section>) -> Result<S, E>,
) -> Result<Recovered<S>, Error> {
    if !folder.is_dir() {
        return Err(Error::NoSave);
    }
    recover_on(Arc::new(Folder::new(folder)), make)
}

pub(crate) fn recover_on<S: State, E: Display>(
    disk: Arc<dyn Disk>,
    make: impl Fn(Head, Vec<Section>) -> Result<S, E>,
) -> Result<Recovered<S>, Error> {
    let lock = lock(&*disk)?;
    let files = doing(disk.list(), "listing", "the world folder")?;
    let (saves, logs) = (numbers(&files, save_name), numbers(&files, log_name));
    let Some(&newest) = saves.last() else { return Err(Error::NoSave) };
    let next = newest.max(logs.last().copied().unwrap_or(0)) + 1;
    let epoch = epoch::raise(&*disk, false)?;

    let mut refused = Vec::new();
    let mut loaded = None;
    for &number in saves.iter().rev() {
        let name = save_name(number);
        let bytes = match disk.read(&name) {
            Ok(bytes) => bytes,
            Err(e) => {
                refused.push((name, e.to_string()));
                continue;
            }
        };
        let why = match decode(&bytes) {
            Ok((head, sections)) => match make(head.clone(), sections) {
                Ok(state) => {
                    loaded = Some((number, head, state));
                    break;
                }
                Err(e) => e.to_string(),
            },
            // Falling back would play on without what the newer build has done.
            Err(e @ Error::Newer { .. }) => return Err(e.within(&name)),
            Err(e) => e.to_string(),
        };
        refused.push((name, why));
    }
    let Some((save, head, mut state)) = loaded else { return Err(Error::NoGoodSave { refused }) };

    let mut run = Replay::new(&head);
    let mut reports = Vec::new();
    for &number in logs.range(save..) {
        let name = log_name(number);
        let bytes = doing(disk.read(&name), "reading", &name)?;
        let log = match read_log(&bytes) {
            Ok(log) => log,
            Err(Error::LogNeverStarted) => {
                reports.push(LogReport { number, head: None, records: 0, ending: Ending::Cut { at: 0 } });
                continue;
            }
            Err(e) => return Err(e.within(&name)),
        };
        if number == save {
            belongs_to(&head, &log).map_err(|e| e.within(&name))?;
        }
        run.log(&mut state, &log, None).map_err(|e| e.within(&name))?;
        // A killed server may have left records that are only in the memory of the
        // operating system. From here on others may rely on them.
        let flushed = disk.open(&name, bytes.len() as u64).and_then(|mut file| file.sync());
        doing(flushed, "flushing", &name)?;
        reports.push(LogReport { number, head: Some(log.head), records: log.records.len(), ending: log.ending });
    }
    // Saves are made between two ticks. The log is at its end, so no command is missed.
    let tick = state.step().next_multiple_of(STEPS_PER_TICK);
    advance_to(&mut state, tick)?;
    let report = Report { save, save_step: head.step, refused, logs: reports, differs: run.differs };
    Ok(Recovered { disk, lock, epoch, state, world: head.world, next, report, accept_difference: false })
}

impl<S: State> Recovered<S> {
    pub fn state(&self) -> &S {
        &self.state
    }

    pub fn world(&self) -> u64 {
        self.world
    }

    pub fn epoch(&self) -> u32 {
        self.epoch
    }

    pub fn report(&self) -> &Report {
        &self.report
    }

    /// An operator decides to play on with the replayed state although it differs from
    /// what the server had.
    pub fn accept_difference(&mut self) {
        self.accept_difference = true;
    }

    /// Opens the world for playing: writes a save of the recovered state and starts its
    /// log. `build` and `content` are those of the running server.
    ///
    /// Refuses if the replay differed, unless that was accepted.
    pub fn start(self, build: [u8; 20], content: [u8; 32]) -> Result<(S, Store), Error> {
        if let (Some(d), false) = (self.report.differs, self.accept_difference) {
            return Err(Error::Differs(d));
        }
        // Left over from saves that were never finished. Only now, with everything read.
        let files = doing(self.disk.list(), "listing", "the world folder")?;
        for name in files.iter().filter(|f| f.ends_with(".save.tmp")) {
            doing(self.disk.remove(name), "deleting", name)?;
        }
        let sections = self.state.sections();
        let head = Head::new(self.state.step(), self.world, content, &sections);
        let store = Store::open(self.disk, self.lock, self.epoch, build, self.next, &head, &sections)?;
        Ok((self.state, store))
    }
}
