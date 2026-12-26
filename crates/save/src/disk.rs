//! The few file operations the store needs, for one folder. Behind a trait, so that tests
//! can stop the computer before, during and after each of them.

use crate::Error;
use std::fs::{self, File, OpenOptions, TryLockError};
use std::io::{self, Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};

pub(crate) trait DiskFile: Send {
    /// Writes at byte `at`. After an error, the same may be tried again.
    fn write(&mut self, at: u64, bytes: &[u8]) -> io::Result<()>;
    /// Returns when everything written so far survives a power cut.
    fn sync(&mut self) -> io::Result<()>;
}

pub(crate) trait Disk: Send + Sync {
    /// The lock of the folder, held until it is dropped. `None` if somebody else has it.
    fn lock(&self) -> io::Result<Option<Box<dyn Send>>>;
    fn list(&self) -> io::Result<Vec<String>>;
    /// Refuses a file of more than `limit` bytes before reading it.
    fn read(&self, name: &str, limit: u64) -> io::Result<Vec<u8>>;
    /// A new, empty file; an old one of that name is emptied.
    fn create(&self, name: &str) -> io::Result<Box<dyn DiskFile>>;
    /// An existing file, for writing.
    fn open(&self, name: &str) -> io::Result<Box<dyn DiskFile>>;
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
    fn write(&mut self, at: u64, bytes: &[u8]) -> io::Result<()> {
        self.seek(SeekFrom::Start(at))?;
        self.write_all(bytes)
    }
    fn sync(&mut self) -> io::Result<()> {
        self.sync_data()
    }
}

/// Reads a file of at most `limit` bytes. A longer one is refused before it is read.
pub fn read_file(path: &Path, limit: u64) -> io::Result<Vec<u8>> {
    let too_large = || io::Error::new(io::ErrorKind::FileTooLarge, format!("larger than {limit} bytes"));
    let file = File::open(path)?;
    if file.metadata()?.len() > limit {
        return Err(too_large());
    }
    // It may still grow, or be something without a length.
    let mut bytes = Vec::new();
    file.take(limit.saturating_add(1)).read_to_end(&mut bytes)?;
    if bytes.len() as u64 > limit {
        return Err(too_large());
    }
    Ok(bytes)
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
        Self::make_with(path, &mut |folder| sync_names(folder))
    }

    /// `sync` flushes the names in one folder.
    fn make_with(path: &Path, sync: &mut dyn FnMut(&Path) -> io::Result<()>) -> io::Result<Self> {
        let path = std::path::absolute(path)?;
        let made = path.ancestors().take_while(|f| !f.exists()).count();
        fs::create_dir_all(&path)?;
        for (i, parent) in path.canonicalize()?.ancestors().skip(1).enumerate() {
            let result = sync(parent);
            // Somebody else may have made the folders above just before, so all of them are
            // flushed. But not every one that was there already lets us.
            if i < made.max(1) {
                result?;
            }
        }
        Ok(Self::new(&path))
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
    fn read(&self, name: &str, limit: u64) -> io::Result<Vec<u8>> {
        read_file(&self.0.join(name), limit)
    }
    fn create(&self, name: &str) -> io::Result<Box<dyn DiskFile>> {
        Ok(Box::new(File::create(self.0.join(name))?))
    }
    fn open(&self, name: &str) -> io::Result<Box<dyn DiskFile>> {
        Ok(Box::new(OpenOptions::new().write(true).open(self.0.join(name))?))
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

#[cfg(test)]
mod tests {
    use super::*;

    fn empty(name: &str) -> PathBuf {
        let folder = std::env::temp_dir().join(format!("ff-save-{name}-{}", std::process::id()));
        let _ = fs::remove_dir_all(&folder);
        fs::create_dir(&folder).unwrap();
        folder.canonicalize().unwrap()
    }

    #[test]
    fn all_new_folders_are_flushed_into_their_parents() {
        let base = empty("parents");
        let mut flushed = Vec::new();
        let mut sync = |f: &Path| {
            flushed.push(f.to_path_buf());
            // As with folders that belong to somebody else.
            if base.starts_with(f) && f != base {
                Err(io::ErrorKind::PermissionDenied.into())
            } else {
                Ok(())
            }
        };
        Folder::make_with(&base.join("a/b/c"), &mut sync).unwrap();
        assert_eq!(flushed[..3], [base.join("a/b"), base.join("a"), base.clone()]);
        let mut fails = |f: &Path| if f == base { Err(io::Error::other("no")) } else { Ok(()) };
        assert!(Folder::make_with(&base.join("d/e"), &mut fails).is_err());
        fs::remove_dir_all(&base).unwrap();
    }

    #[test]
    fn a_file_over_the_limit_is_not_read() {
        let base = empty("limit");
        fs::write(base.join("file"), [1; 100]).unwrap();
        let folder = Folder::new(&base);
        assert_eq!(folder.read("file", 100).unwrap().len(), 100);
        assert_eq!(folder.read("file", 99).unwrap_err().kind(), io::ErrorKind::FileTooLarge);
        // Reading this one would take all memory.
        // Windows gives a file all its room at once, so there a smaller one.
        let (size, limit) = if cfg!(unix) { (1 << 42, 1 << 30) } else { (1 << 24, 1 << 20) };
        File::create(base.join("huge")).unwrap().set_len(size).unwrap();
        assert_eq!(folder.read("huge", limit).unwrap_err().kind(), io::ErrorKind::FileTooLarge);
        fs::remove_dir_all(&base).unwrap();
    }
}
