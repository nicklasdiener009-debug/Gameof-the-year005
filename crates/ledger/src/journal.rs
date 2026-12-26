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
/// Read from a file at once.
const AT_ONCE: usize = 1 << 16;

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
    /// Made by another version.
    OtherVersion(u32),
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
            Self::OtherVersion(v) => write!(f, "written in format {v}, this version knows {VERSION}"),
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
    /// Entries that one copy lacked or had wrong and got from the other.
    pub mended: u64,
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
    /// Where the journals themselves aren't locked, the files that are.
    _locks: [Option<File>; 2],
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
        folders.into_iter().try_for_each(|folder| put(folder, &mut &head(number)[..]))
    }

    /// Reads both copies, mends what a crash or a bad disk did to one of them, and goes on.
    pub fn open(folders: [&Path; 2]) -> Result<(Self, Repaired), OpenError> {
        let mut book = Book::default();
        let mut copies = [Copy::open(folders[0])?, Copy::open(folders[1])?];
        if copies[0].head != copies[1].head {
            return Err(OpenError::CopiesDiffer);
        }
        let mut at = At::start(&copies[0].head);
        let mut last = Vec::new();
        // What a copy lacks or has wrong: which copy, where, how long.
        let mut wrong: Vec<(usize, u64, usize)> = Vec::new();
        loop {
            let found = [copies[0].entry(&at)?, copies[1].entry(&at)?];
            let entry = match found {
                [Some(a), Some(b)] if a != b => return Err(OpenError::CopiesDiffer),
                [Some(entry), Some(_)] => entry,
                [Some(entry), None] => {
                    wrong.push((1, at.pos, entry.len()));
                    entry
                }
                [None, Some(entry)] => {
                    wrong.push((0, at.pos, entry.len()));
                    entry
                }
                [None, None] => break,
            };
            // The hash is right, so it was written like this: a fault of ours, no damage.
            let change = Change::from_bytes(&entry[ENTRY_HEAD..entry.len() - HASH]);
            book.apply(change.map_err(|_| OpenError::NotALedger(folders[0].join(NAME)))?);
            at.pass(&entry);
            last = entry;
        }
        // An entry goes to the first copy, and only when it is safe there to the second. So
        // one that was cut short is in the first, and the second has all before it.
        let past = copies[0].rest(&at)?;
        if copies[1].len > at.pos || !past.is_empty() && (copies[1].len < at.pos || !may_be_cut(&past, &at.end)) {
            return Err(OpenError::Damaged { good_entries: at.entries });
        }
        let repaired = Repaired { mended: wrong.len() as u64, cut: !past.is_empty() };
        for (copy, pos, size) in wrong {
            let entry = copies[1 - copy].read(pos, size)?;
            copies[copy].write(pos, &entry)?;
        }
        for copy in &mut copies {
            copy.file.set_len(at.pos)?;
            // After a failed write a disk may lack what still looks fine in memory. That can
            // only be the last entry. While one copy writes it again, the other has it.
            copy.write(at.pos - last.len() as u64, &last)?;
            copy.file.sync_all()?;
        }
        let [a, b] = copies;
        let _locks = [a.lock, b.lock];
        let copies = [a.file, b.file].map(|file| Box::new(file) as Box<dyn Copied + Send>);
        Ok((Self { book, copies, _locks, end: at.end, broken: false }, repaired))
    }

    /// Only for an operator, when the disk of one copy is lost for good: makes that copy
    /// again. The one that is left has to be whole, because nothing can prove it any more.
    pub fn replace_copy(left: &Path, lost: &Path) -> Result<(), OpenError> {
        if lost.join(NAME).exists() {
            return Err(OpenError::Exists(lost.join(NAME)));
        }
        let mut copy = Copy::open(left)?;
        let mut at = At::start(&copy.head);
        while let Some(entry) = copy.entry(&at)? {
            at.pass(&entry);
        }
        let rest = copy.rest(&at)?;
        let cut_short = entry_size(&rest, &at.end).map_or(rest.len() < ENTRY_HEAD, |size| rest.len() < size);
        if !cut_short {
            return Err(OpenError::Damaged { good_entries: at.entries });
        }
        copy.file.seek(SeekFrom::Start(0))?;
        put(lost, &mut (&copy.file).take(at.pos))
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
fn put(folder: &Path, from: &mut dyn Read) -> Result<(), OpenError> {
    let new = folder.join("ledger.new");
    let mut file = File::create(&new)?;
    io::copy(from, &mut file)?;
    file.sync_all()?;
    fs::rename(&new, folder.join(NAME))?;
    Ok(sync_names(folder)?)
}

#[cfg(unix)]
fn sync_names(folder: &Path) -> io::Result<()> {
    File::open(folder)?.sync_all()
}

/// Windows has no way to flush a folder; NTFS writes names through its journal (as in `ff-save`).
#[cfg(not(unix))]
fn sync_names(_folder: &Path) -> io::Result<()> {
    Ok(())
}

/// Opens a copy and keeps every other writer out: the copy, and what has to stay open so that
/// the others stay out.
fn take(folder: &Path) -> Result<(File, Option<File>), OpenError> {
    let path = folder.join(NAME);
    let file = match OpenOptions::new().read(true).write(true).open(&path) {
        Err(e) if e.kind() == io::ErrorKind::NotFound => return Err(OpenError::Missing(path)),
        other => other?,
    };
    // Windows lets nobody else even read a locked file, so there a backup of a running server
    // would miss the ledger. A file beside it is locked instead, as in `ff-save`.
    let lock = if cfg!(unix) {
        None
    } else {
        Some(OpenOptions::new().create(true).truncate(false).write(true).open(folder.join(format!("{NAME}.lock")))?)
    };
    match lock.as_ref().unwrap_or(&file).try_lock() {
        Ok(()) => Ok((file, lock)),
        Err(fs::TryLockError::WouldBlock) => Err(OpenError::InUse(path)),
        Err(fs::TryLockError::Error(e)) => Err(e.into()),
    }
}

/// How far both copies have been read.
struct At {
    pos: u64,
    /// Hash of everything before.
    end: [u8; HASH],
    entries: u64,
}

impl At {
    fn start(head: &[u8; HEAD]) -> Self {
        Self { pos: HEAD as u64, end: hash32(head), entries: 0 }
    }

    fn pass(&mut self, entry: &[u8]) {
        self.pos += entry.len() as u64;
        self.end = *entry.last_chunk().expect("an entry ends with its hash");
        self.entries += 1;
    }
}

/// One of the two files while it is read, entry by entry: a year of trips needn't fit in memory twice.
struct Copy {
    file: File,
    lock: Option<File>,
    len: u64,
    head: [u8; HEAD],
    ahead: Vec<u8>,
    /// Where `ahead` begins.
    from: u64,
}

impl Copy {
    fn open(folder: &Path) -> Result<Self, OpenError> {
        let (file, lock) = take(folder)?;
        let len = file.metadata()?.len();
        let mut copy = Self { file, lock, len, head: [0; HEAD], ahead: Vec::new(), from: 0 };
        let first = copy.read(0, HEAD)?;
        let Some(head) = first.first_chunk::<HEAD>().filter(|h| h.starts_with(MAGIC)) else {
            return Err(OpenError::NotALedger(folder.join(NAME)));
        };
        let version = u32::from_le_bytes([head[8], head[9], head[10], head[11]]);
        if version != VERSION {
            return Err(OpenError::OtherVersion(version));
        }
        copy.head = *head;
        Ok(copy)
    }

    /// So many bytes from there, or fewer at the end of the file.
    fn read(&mut self, pos: u64, size: usize) -> io::Result<Vec<u8>> {
        let there = |c: &Self| pos.checked_sub(c.from).and_then(|n| usize::try_from(n).ok());
        let has = there(self).is_some_and(|n| n + size <= self.ahead.len());
        if !has {
            self.ahead.clear();
            self.from = pos;
            self.file.seek(SeekFrom::Start(pos))?;
            (&self.file).take(size.max(AT_ONCE) as u64).read_to_end(&mut self.ahead)?;
        }
        let n = there(self).unwrap_or(0).min(self.ahead.len());
        Ok(self.ahead[n..self.ahead.len().min(n + size)].to_vec())
    }

    fn write(&mut self, pos: u64, bytes: &[u8]) -> io::Result<()> {
        self.ahead.clear();
        self.file.seek(SeekFrom::Start(pos))?;
        self.file.write_all(bytes)
    }

    /// The next entry, if this copy has it whole and right.
    fn entry(&mut self, at: &At) -> io::Result<Option<Vec<u8>>> {
        let head = self.read(at.pos, ENTRY_HEAD)?;
        let Some(size) = entry_size(&head, &at.end) else { return Ok(None) };
        let whole = self.read(at.pos, size)?;
        let right = whole.len() == size && {
            let (body, hash) = whole.split_at(size - HASH);
            hash32(&[&at.end[..], body].concat()) == hash
        };
        Ok(right.then_some(whole))
    }

    /// Everything after that, but no more than it takes to see that it is too much.
    fn rest(&mut self, at: &At) -> io::Result<Vec<u8>> {
        let head = self.read(at.pos, ENTRY_HEAD)?;
        let size = entry_size(&head, &at.end).unwrap_or(AT_ONCE);
        self.read(at.pos, size + 1)
    }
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
