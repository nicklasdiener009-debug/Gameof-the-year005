//! The book on two disks.
//!
//! Both copies are the same file, byte for byte: a head, and then one entry per change. Each
//! entry carries a hash over everything before it, so nothing can be missing, swapped or
//! altered in the middle without notice. An answer leaves only when its entry is on both
//! disks. So after a crash the copies differ by the last entry at most, and nobody has heard
//! of that one yet.

use crate::{Asker, Book, Change};
use ff_base::{hash32, Wire};
use ff_protocol::{LedgerAnswer, LedgerRequest};
use std::fmt;
use std::fs::{self, File, OpenOptions};
use std::io::{self, Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};

const MAGIC: &[u8; 8] = b"FFLEDGER";
const VERSION: u32 = 1;
/// Magic, version, the number of this ledger.
const HEAD: usize = 8 + 4 + 8;
/// Its length and four bytes that prove the length.
const ENTRY_HEAD: usize = 8;
const HASH: usize = 32;
const NAME: &str = "ledger.log";

#[derive(Debug)]
pub enum OpenError {
    Io(io::Error),
    /// Nothing is there, or only one of the two copies.
    Missing(PathBuf),
    /// There is a ledger already.
    Exists(PathBuf),
    /// Another process has it open.
    InUse(PathBuf),
    NotALedger(PathBuf),
    /// Made by a newer version.
    TooNew(u32),
    /// Both copies are sound but tell different stories.
    CopiesDiffer,
    /// More is unreadable than a crash can explain, and no copy has it whole.
    Damaged {
        good_entries: u64,
    },
}

impl fmt::Display for OpenError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Io(e) => write!(f, "{e}"),
            Self::Missing(p) => write!(f, "{} is missing", p.display()),
            Self::Exists(p) => write!(f, "{} exists already", p.display()),
            Self::InUse(p) => write!(f, "{} is in use by another process", p.display()),
            Self::NotALedger(p) => write!(f, "{} is not a ledger", p.display()),
            Self::TooNew(v) => write!(f, "written by a newer version (format {v}, this one knows {VERSION})"),
            Self::CopiesDiffer => write!(f, "the two copies belong to different ledgers or were both written to alone"),
            Self::Damaged { good_entries } => {
                write!(f, "both copies are damaged after entry {good_entries}, and more than a crash can explain")
            }
        }
    }
}

impl std::error::Error for OpenError {}

impl From<io::Error> for OpenError {
    fn from(e: io::Error) -> Self {
        Self::Io(e)
    }
}

/// What opening had to mend.
#[derive(Clone, Copy, PartialEq, Eq, Debug, Default)]
pub struct Repaired {
    /// Entries that one copy lacked and got from the other.
    pub copied: u64,
    /// An entry that nobody had heard of was cut off.
    pub cut: bool,
}

/// Where a copy goes. Everything given to it is on disk when it returns.
trait Copied {
    fn append(&mut self, bytes: &[u8]) -> io::Result<()>;
}

impl Copied for File {
    fn append(&mut self, bytes: &[u8]) -> io::Result<()> {
        self.write_all(bytes)?;
        self.sync_data()
    }
}

/// The book, with every change on two disks before its answer leaves.
pub struct Ledger {
    book: Book,
    copies: [Box<dyn Copied + Send>; 2],
    /// Hash of the last entry.
    end: [u8; HASH],
    broken: bool,
}

impl Ledger {
    /// Starts an empty ledger. `number` is its own, so that copies of two ledgers can't be
    /// mixed up. The folders must be on different disks, better on different machines.
    pub fn create(folders: [&Path; 2], number: u64) -> Result<(), OpenError> {
        for folder in folders {
            let path = folder.join(NAME);
            if path.exists() {
                return Err(OpenError::Exists(path));
            }
        }
        folders.into_iter().try_for_each(|folder| put(folder, &head(number)))
    }

    /// Reads both copies, mends the one that a crash or a bad disk left behind, and goes on.
    pub fn open(folders: [&Path; 2]) -> Result<(Self, Repaired), OpenError> {
        let mut files = [take(folders[0])?, take(folders[1])?];
        let bytes = [read(&mut files[0])?, read(&mut files[1])?];
        let sound = [check(&bytes[0], folders[0])?, check(&bytes[1], folders[1])?];
        let best = usize::from(sound[1].len > sound[0].len);
        let (good, other) = (&sound[best], &sound[1 - best]);
        if bytes[best][..other.len] != bytes[1 - best][..other.len] {
            return Err(OpenError::CopiesDiffer);
        }
        // Past the best copy there may be one entry that a crash cut short, and no more.
        if bytes.iter().any(|b| !may_be_cut(b.get(good.len..).unwrap_or_default(), &good.end)) {
            return Err(OpenError::Damaged { good_entries: good.changes.len() as u64 });
        }
        let cut = bytes.iter().any(|b| b.len() > good.len);
        for ((file, own), was) in files.iter_mut().zip(&sound).zip(&bytes) {
            if was.len() != good.len || own.len != good.len {
                file.set_len(own.len as u64)?;
                file.seek(SeekFrom::End(0))?;
                file.write_all(&bytes[best][own.len..good.len])?;
                file.sync_all()?;
            }
        }
        let repaired = Repaired { copied: (good.changes.len() - other.changes.len()) as u64, cut };
        let mut book = Book::default();
        good.changes.iter().for_each(|c| book.apply(c.clone()));
        let end = good.end;
        let copies = files.map(|f| Box::new(f) as Box<dyn Copied + Send>);
        Ok((Self { book, copies, end, broken: false }, repaired))
    }

    /// Only for an operator, when the disk of one copy is lost for good: makes that copy
    /// again. The one that is left has to be whole, because nothing can prove it any more.
    pub fn replace_copy(left: &Path, lost: &Path) -> Result<(), OpenError> {
        if lost.join(NAME).exists() {
            return Err(OpenError::Exists(lost.join(NAME)));
        }
        let bytes = read(&mut take(left)?)?;
        let sound = check(&bytes, left)?;
        let rest = &bytes[sound.len..];
        let cut_short = entry_size(rest, &sound.end).map_or(rest.len() < ENTRY_HEAD, |size| rest.len() < size);
        if !cut_short {
            return Err(OpenError::Damaged { good_entries: sound.changes.len() as u64 });
        }
        put(lost, &bytes[..sound.len])
    }

    pub fn book(&self) -> &Book {
        &self.book
    }

    /// Answers one request. After an error nothing can be said about what is on the disks:
    /// the ledger then answers nobody until it is opened again.
    pub fn handle(&mut self, asker: Asker, request: &LedgerRequest) -> io::Result<LedgerAnswer> {
        if self.broken {
            return Err(io::Error::other("an earlier write failed, open the ledger again"));
        }
        let (answer, change) = self.book.judge(asker, request);
        if let Some(change) = change {
            let (entry, end) = entry(&self.end, &change);
            self.broken = true;
            self.copies.iter_mut().try_for_each(|copy| copy.append(&entry))?;
            self.broken = false;
            self.end = end;
            self.book.apply(change);
        }
        Ok(answer)
    }
}

fn head(number: u64) -> Vec<u8> {
    [&MAGIC[..], &VERSION.to_le_bytes(), &number.to_le_bytes()].concat()
}

/// Puts a whole file in place at once, so a crash leaves all of it or nothing.
fn put(folder: &Path, bytes: &[u8]) -> Result<(), OpenError> {
    let new = folder.join("ledger.new");
    let mut file = File::create(&new)?;
    file.write_all(bytes)?;
    file.sync_all()?;
    fs::rename(&new, folder.join(NAME))?;
    Ok(File::open(folder)?.sync_all()?)
}

fn take(folder: &Path) -> Result<File, OpenError> {
    let path = folder.join(NAME);
    let file = match OpenOptions::new().read(true).append(true).open(&path) {
        Err(e) if e.kind() == io::ErrorKind::NotFound => return Err(OpenError::Missing(path)),
        other => other?,
    };
    match file.try_lock() {
        Ok(()) => Ok(file),
        Err(fs::TryLockError::WouldBlock) => Err(OpenError::InUse(path)),
        Err(fs::TryLockError::Error(e)) => Err(e.into()),
    }
}

fn read(file: &mut File) -> io::Result<Vec<u8>> {
    let mut bytes = Vec::new();
    file.read_to_end(&mut bytes)?;
    Ok(bytes)
}

/// The part of a copy that is proven.
struct Sound {
    /// In bytes.
    len: usize,
    end: [u8; HASH],
    changes: Vec<Change>,
}

fn check(bytes: &[u8], folder: &Path) -> Result<Sound, OpenError> {
    let not = || OpenError::NotALedger(folder.join(NAME));
    let first = bytes.get(..HEAD).filter(|h| h.starts_with(MAGIC)).ok_or_else(not)?;
    let version = u32::from_le_bytes([first[8], first[9], first[10], first[11]]);
    if version > VERSION {
        return Err(OpenError::TooNew(version));
    }
    let mut sound = Sound { len: HEAD, end: hash32(first), changes: Vec::new() };
    while let Some(size) = entry_size(&bytes[sound.len..], &sound.end) {
        let Some(whole) = bytes.get(sound.len..sound.len + size) else { break };
        let (body, hash) = whole.split_at(size - HASH);
        let end = hash32(&[&sound.end[..], body].concat());
        if end != hash {
            break;
        }
        // The hash is right, so it was written like this: a fault of ours, no damage.
        let change = Change::from_bytes(&body[ENTRY_HEAD..]).map_err(|_| not())?;
        sound.changes.push(change);
        sound.end = end;
        sound.len += size;
    }
    Ok(sound)
}

fn proof(before: &[u8; HASH], length: [u8; 4]) -> [u8; 4] {
    let h = hash32(&[&before[..], &length].concat());
    [h[0], h[1], h[2], h[3]]
}

/// How long the entry at the start of these bytes is, if its head is there and right.
fn entry_size(bytes: &[u8], before: &[u8; HASH]) -> Option<usize> {
    let (length, rest) = bytes.split_first_chunk::<4>()?;
    let right = *rest.first_chunk::<4>()? == proof(before, *length);
    right.then(|| ENTRY_HEAD + u32::from_le_bytes(*length) as usize + HASH)
}

/// Whether these bytes after the last good entry can come from a single write that a crash
/// interrupted. Some disks leave zeros there.
fn may_be_cut(rest: &[u8], before: &[u8; HASH]) -> bool {
    rest.len() < ENTRY_HEAD
        || entry_size(rest, before).is_some_and(|size| rest.len() <= size)
        || rest.iter().all(|b| *b == 0)
}

fn entry(before: &[u8; HASH], change: &Change) -> (Vec<u8>, [u8; HASH]) {
    let body = change.to_bytes();
    let length = u32::try_from(body.len()).expect("goods and lines have limits").to_le_bytes();
    let mut entry = [&length[..], &proof(before, length), &body].concat();
    let end = hash32(&[&before[..], &entry].concat());
    entry.extend(end);
    (entry, end)
}

#[cfg(test)]
impl Ledger {
    /// Lets the second copy fail from now on.
    pub(crate) fn break_second_disk(&mut self) {
        struct Full;
        impl Copied for Full {
            fn append(&mut self, _: &[u8]) -> io::Result<()> {
                Err(io::Error::other("no space left"))
            }
        }
        self.copies[1] = Box::new(Full);
    }
}
