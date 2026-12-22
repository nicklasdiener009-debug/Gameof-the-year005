//! A disk in memory that forgets what was not flushed and can be full, and a computer that
//! stops at any chosen operation. For tests.

use crate::disk::{Disk, DiskFile};
use ff_base::Rng;
use std::collections::BTreeMap;
use std::io;
use std::sync::{Arc, Mutex, MutexGuard};

/// Smaller than on real disks, so that even small batches lie on several of them.
const SECTOR: usize = 32;

#[derive(Clone, Default)]
struct Stored {
    durable: Vec<u8>,
    /// Written, but not flushed: place and bytes.
    waiting: Vec<(usize, Vec<u8>)>,
}

fn lay(over: &mut Vec<u8>, at: usize, bytes: &[u8]) {
    over.resize(over.len().max(at + bytes.len()), 0);
    over[at..at + bytes.len()].copy_from_slice(bytes);
}

impl Stored {
    fn now(&self) -> Vec<u8> {
        let mut all = self.durable.clone();
        self.waiting.iter().for_each(|(at, b)| lay(&mut all, *at, b));
        all
    }
}

#[derive(Clone)]
enum Naming {
    Link(String, usize),
    Unlink(String),
}

fn name(names: &mut BTreeMap<String, usize>, change: &Naming) {
    match change {
        Naming::Link(n, file) => names.insert(n.clone(), *file),
        Naming::Unlink(n) => names.remove(n),
    };
}

#[derive(Clone)]
struct Inner {
    files: Vec<Stored>,
    names: BTreeMap<String, usize>,
    durable_names: BTreeMap<String, usize>,
    waiting_names: Vec<Vec<Naming>>,
    rng: Rng,
    done: u64,
    stop_at: Option<u64>,
    fail_at: Option<u64>,
    off: bool,
    /// Bytes that all files together may have, and whether that was ever too little.
    space: usize,
    was_full: bool,
    /// This file can't be deleted.
    stuck: Option<String>,
    lock: Option<u64>,
    locks: u64,
}

#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Crash {
    /// The process is gone, the operating system goes on.
    Killed,
    /// Nothing survives that was not flushed.
    PowerCut,
    /// Some of it survives, some half, some as rubbish.
    PowerCutMixed,
    /// Each sector arrives or not, whatever came before it.
    PowerCutSectors,
}

#[derive(Clone)]
pub struct Sim(Arc<Mutex<Inner>>);

fn off() -> io::Error {
    io::Error::other("the computer is off")
}

impl Sim {
    pub fn new() -> Self {
        Self(Arc::new(Mutex::new(Inner {
            files: Vec::new(),
            names: BTreeMap::new(),
            durable_names: BTreeMap::new(),
            waiting_names: Vec::new(),
            rng: Rng::new(1, "sim"),
            done: 0,
            stop_at: None,
            fail_at: None,
            off: false,
            space: usize::MAX,
            was_full: false,
            stuck: None,
            lock: None,
            locks: 0,
        })))
    }

    fn inner(&self) -> MutexGuard<'_, Inner> {
        self.0.lock().unwrap()
    }

    /// An independent disk with the same contents.
    pub fn copy(&self) -> Self {
        let mut inner = self.inner().clone();
        inner.lock = None;
        Self(Arc::new(Mutex::new(inner)))
    }

    /// Stops the computer in the middle of the n-th change from now.
    pub fn stop_in(&self, n: u64, seed: u64) {
        let mut inner = self.inner();
        inner.stop_at = Some(inner.done + n);
        inner.rng = Rng::new(seed, "sim");
    }

    /// The n-th change from now is refused, everything after it works again.
    pub fn fail_in(&self, n: u64) {
        let mut inner = self.inner();
        inner.fail_at = Some(inner.done + n);
    }

    /// Whether that has happened.
    pub fn has_failed(&self) -> bool {
        let inner = self.inner();
        inner.fail_at.is_some_and(|at| at <= inner.done)
    }

    pub fn changes(&self) -> u64 {
        self.inner().done
    }

    pub fn is_off(&self) -> bool {
        self.inner().off
    }

    /// From now on only this many more bytes fit.
    pub fn leave_space(&self, bytes: usize) {
        let mut inner = self.inner();
        inner.space = inner.used().saturating_add(bytes);
        inner.was_full = false;
    }

    /// Whether anything has not fitted since `leave_space`.
    pub fn was_full(&self) -> bool {
        self.inner().was_full
    }

    pub fn names(&self) -> Vec<String> {
        self.inner().names.keys().cloned().collect()
    }

    /// Puts a file into all the space that is left.
    pub fn fill(&self, name: &str) {
        let mut file = self.create(name).unwrap();
        let _ = file.write(0, &[1; 100_000]);
    }

    /// From now on this file can't be deleted.
    pub fn stick(&self, name: &str) {
        self.inner().stuck = Some(name.into());
    }

    /// Changes a file behind the store's back.
    pub fn change(&self, name: &str, how: impl Fn(&mut Vec<u8>)) {
        let mut inner = self.inner();
        let file = inner.names[name];
        let mut bytes = inner.files[file].now();
        how(&mut bytes);
        inner.files[file] = Stored { durable: bytes, waiting: Vec::new() };
    }

    pub fn restart(&self, crash: Crash) {
        let mut guard = self.inner();
        let inner = &mut *guard;
        (inner.off, inner.stop_at, inner.lock) = (false, None, None);
        if crash == Crash::Killed {
            return;
        }
        let mixed = crash != Crash::PowerCut;
        for file in &mut inner.files {
            let waiting = std::mem::take(&mut file.waiting);
            if !mixed || waiting.is_empty() {
                continue;
            }
            if crash == Crash::PowerCutSectors {
                // The length of the file may arrive without what is in it.
                for (at, bytes) in &waiting {
                    let end = if inner.rng.below(2) == 0 { at + bytes.len() } else { 0 };
                    file.durable.resize(file.durable.len().max(end), 0);
                    let mut from = 0;
                    while from < bytes.len() {
                        let to = bytes.len().min((at + from) / SECTOR * SECTOR + SECTOR - at);
                        if inner.rng.below(2) == 0 {
                            lay(&mut file.durable, at + from, &bytes[from..to]);
                        }
                        from = to;
                    }
                }
                continue;
            }
            let whole = inner.rng.below(waiting.len() as u64 + 1) as usize;
            for (i, (at, mut bytes)) in waiting.into_iter().enumerate().take(whole + 1) {
                if i == whole {
                    let good = inner.rng.below(bytes.len() as u64 + 1) as usize;
                    if inner.rng.below(2) == 0 {
                        bytes.truncate(good);
                    } else {
                        bytes[good..].iter_mut().for_each(|b| *b = inner.rng.next_u64() as u8);
                    }
                }
                lay(&mut file.durable, at, &bytes);
            }
        }
        for change in std::mem::take(&mut inner.waiting_names) {
            if mixed && inner.rng.below(2) == 0 {
                change.iter().for_each(|c| name(&mut inner.durable_names, c));
            }
        }
        inner.names = inner.durable_names.clone();
    }
}

impl Inner {
    /// Counts one change. `Ok(true)`: it happens. `Ok(false)`: the power goes in the middle.
    fn change(&mut self) -> io::Result<bool> {
        if self.off {
            return Err(off());
        }
        self.done += 1;
        if self.fail_at == Some(self.done) {
            return Err(io::Error::other("this disk is worn out"));
        }
        self.off = self.stop_at == Some(self.done);
        Ok(!self.off)
    }

    fn rename(&mut self, changes: Vec<Naming>) -> io::Result<()> {
        let whole = self.change()?;
        if whole || self.rng.below(2) == 0 {
            changes.iter().for_each(|c| name(&mut self.names, c));
            self.waiting_names.push(changes);
        }
        whole.then_some(()).ok_or_else(off)
    }

    fn used(&self) -> usize {
        self.names.values().map(|&file| self.files[file].now().len()).sum()
    }

    fn find(&self, name: &str) -> io::Result<usize> {
        if self.off {
            return Err(off());
        }
        self.names.get(name).copied().ok_or(io::ErrorKind::NotFound.into())
    }
}

struct Open {
    sim: Sim,
    file: usize,
}

impl DiskFile for Open {
    fn write(&mut self, at: u64, bytes: &[u8]) -> io::Result<()> {
        let (mut inner, at) = (self.sim.inner(), at as usize);
        let whole = inner.change()?;
        let mut n = if whole { bytes.len() } else { inner.rng.below(bytes.len() as u64 + 1) as usize };
        let length = inner.files[self.file].now().len();
        let fits = length.saturating_add(inner.space.saturating_sub(inner.used())).saturating_sub(at);
        let full = n > fits;
        n = n.min(fits);
        inner.files[self.file].waiting.push((at, bytes[..n].to_vec()));
        inner.was_full |= full;
        if full && whole {
            return Err(io::ErrorKind::StorageFull.into());
        }
        whole.then_some(()).ok_or_else(off)
    }
    fn sync(&mut self) -> io::Result<()> {
        let mut inner = self.sim.inner();
        let whole = inner.change()?;
        if whole || inner.rng.below(2) == 0 {
            let now = inner.files[self.file].now();
            inner.files[self.file] = Stored { durable: now, waiting: Vec::new() };
        }
        whole.then_some(()).ok_or_else(off)
    }
}

struct Lock(Sim, u64);

impl Drop for Lock {
    fn drop(&mut self) {
        let mut inner = self.0.inner();
        if inner.lock == Some(self.1) {
            inner.lock = None;
        }
    }
}

impl Disk for Sim {
    fn lock(&self) -> io::Result<Option<Box<dyn Send>>> {
        let mut inner = self.inner();
        if inner.lock.is_some() {
            return Ok(None);
        }
        inner.locks += 1;
        inner.lock = Some(inner.locks);
        Ok(Some(Box::new(Lock(self.clone(), inner.locks))))
    }
    fn list(&self) -> io::Result<Vec<String>> {
        let inner = self.inner();
        if inner.off {
            return Err(off());
        }
        Ok(inner.names.keys().cloned().collect())
    }
    fn read(&self, name: &str, limit: u64) -> io::Result<Vec<u8>> {
        let inner = self.inner();
        let bytes = inner.files[inner.find(name)?].now();
        if bytes.len() as u64 > limit {
            return Err(io::ErrorKind::FileTooLarge.into());
        }
        Ok(bytes)
    }
    fn create(&self, name: &str) -> io::Result<Box<dyn DiskFile>> {
        let mut inner = self.inner();
        if inner.used() >= inner.space {
            inner.was_full = true;
            return Err(io::ErrorKind::StorageFull.into());
        }
        let file = inner.files.len();
        inner.files.push(Stored::default());
        inner.rename(vec![Naming::Link(name.into(), file)])?;
        Ok(Box::new(Open { sim: self.clone(), file }))
    }
    fn open(&self, name: &str) -> io::Result<Box<dyn DiskFile>> {
        let file = self.inner().find(name)?;
        Ok(Box::new(Open { sim: self.clone(), file }))
    }
    fn rename(&self, from: &str, to: &str) -> io::Result<()> {
        let mut inner = self.inner();
        let file = inner.find(from)?;
        inner.rename(vec![Naming::Unlink(from.into()), Naming::Link(to.into(), file)])
    }
    fn remove(&self, name: &str) -> io::Result<()> {
        let mut inner = self.inner();
        inner.find(name)?;
        if inner.stuck.as_deref() == Some(name) {
            return Err(io::ErrorKind::PermissionDenied.into());
        }
        inner.rename(vec![Naming::Unlink(name.into())])
    }
    fn sync_folder(&self) -> io::Result<()> {
        let mut guard = self.inner();
        let inner = &mut *guard;
        let whole = inner.change()?;
        if whole || inner.rng.below(2) == 0 {
            for change in std::mem::take(&mut inner.waiting_names) {
                change.iter().for_each(|c| name(&mut inner.durable_names, c));
            }
        }
        whole.then_some(()).ok_or_else(off)
    }
}
