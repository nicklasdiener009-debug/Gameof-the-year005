//! The few file operations the store needs, for one folder. Behind a trait, so that tests
//! can stop the computer before, during and after each of them.

use crate::Error;
use std::fs::{self, File, OpenOptions, TryLockError};
use std::io::{self, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};

pub(crate) trait DiskFile: Send {
    fn write(&mut self, bytes: &[u8]) -> io::Result<()>;
    /// Returns when everything written so far survives a power cut.
    fn sync(&mut self) -> io::Result<()>;
}

pub(crate) trait Disk: Send + Sync {
    /// The lock of the folder, held until it is dropped. `None` if somebody else has it.
    fn lock(&self) -> io::Result<Option<Box<dyn Send>>>;
    fn list(&self) -> io::Result<Vec<String>>;
    fn read(&self, name: &str) -> io::Result<Vec<u8>>;
    /// A new, empty file; an old one of that name is emptied.
    fn create(&self, name: &str) -> io::Result<Box<dyn DiskFile>>;
    /// An existing file, for writing from byte `at` on.
    fn open(&self, name: &str, at: u64) -> io::Result<Box<dyn DiskFile>>;
    fn rename(&self, from: &str, to: &str) -> io::Result<()>;
    fn remove(&self, name: &str) -> io::Result<()>;
    /// Returns when new, renamed and removed names survive a power cut.
    fn sync_folder(&self) -> io::Result<()>;
}

/// Turns a refusal of the operating system into our error.
pub(crate) fn doing<T>(result: io::Result<T>, doing: &'static str, name: &str) -> Result<T, Error> {
    result.map_err(|error| Error::File { doing, name: name.into(), error })
}

impl DiskFile for File {
    fn write(&mut self, bytes: &[u8]) -> io::Result<()> {
        self.write_all(bytes)
    }
    fn sync(&mut self) -> io::Result<()> {
        self.sync_data()
    }
}

/// Unlocks when dropped. Closing the file is not enough: a program that is being started
/// at this moment holds a copy of every open file for an instant.
struct Lock(File);

impl Drop for Lock {
    fn drop(&mut self) {
        let _ = self.0.unlock();
    }
}

pub(crate) struct Folder(PathBuf);

impl Folder {
    pub fn new(path: &Path) -> Self {
        Self(path.into())
    }

    pub fn make(path: &Path) -> io::Result<Self> {
        fs::create_dir_all(path)?;
        if let Some(parent) = path.canonicalize()?.parent() {
            sync_names(parent)?;
        }
        Ok(Self::new(path))
    }
}

#[cfg(unix)]
fn sync_names(folder: &Path) -> io::Result<()> {
    File::open(folder)?.sync_all()
}

/// Windows has no way to flush a folder. NTFS writes names through its journal; at worst
/// the newest save is missing after a power cut, and the one before it and the logs serve.
/// Logs and the epoch file are never renamed, and flushing them also writes their names.
#[cfg(not(unix))]
fn sync_names(_folder: &Path) -> io::Result<()> {
    Ok(())
}

impl Disk for Folder {
    fn lock(&self) -> io::Result<Option<Box<dyn Send>>> {
        let file = OpenOptions::new().create(true).truncate(false).write(true).open(self.0.join("lock"))?;
        match file.try_lock() {
            Ok(()) => Ok(Some(Box::new(Lock(file)))),
            Err(TryLockError::WouldBlock) => Ok(None),
            Err(TryLockError::Error(e)) => Err(e),
        }
    }
    fn list(&self) -> io::Result<Vec<String>> {
        // Names that are not text are not ours.
        fs::read_dir(&self.0)?.filter_map(|e| e.map(|e| e.file_name().into_string().ok()).transpose()).collect()
    }
    fn read(&self, name: &str) -> io::Result<Vec<u8>> {
        fs::read(self.0.join(name))
    }
    fn create(&self, name: &str) -> io::Result<Box<dyn DiskFile>> {
        Ok(Box::new(File::create(self.0.join(name))?))
    }
    fn open(&self, name: &str, at: u64) -> io::Result<Box<dyn DiskFile>> {
        let mut file = OpenOptions::new().write(true).open(self.0.join(name))?;
        file.seek(SeekFrom::Start(at))?;
        Ok(Box::new(file))
    }
    fn rename(&self, from: &str, to: &str) -> io::Result<()> {
        fs::rename(self.0.join(from), self.0.join(to))
    }
    fn remove(&self, name: &str) -> io::Result<()> {
        fs::remove_file(self.0.join(name))
    }
    fn sync_folder(&self) -> io::Result<()> {
        sync_names(&self.0)
    }
}
