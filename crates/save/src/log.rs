//! The action log: everything that came from outside, in the order it was carried out.

use crate::disk::{doing, Disk, DiskFile, Folder};
use crate::file::array;
use crate::Error;
use ff_base::StateHash;
use std::path::Path;

pub const LOG_VERSION: u16 = 1;
/// The longest command, in bytes. A longer length in a file is damage.
pub const MAX_COMMAND: usize = 1 << 20;

const MAGIC: &[u8; 4] = b"FFLG";
const HEADER: usize = 78;
const COMMAND: u8 = 1;
const HASH: u8 = 2;
const END: u8 = 3;
/// Kind and length before a body, checksum behind it.
const FRAME: usize = 9;
/// Step and player before the bytes of a command.
const COMMAND_HEAD: usize = 12;

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct LogHead {
    pub build: [u8; 20],
    pub content: [u8; 32],
    /// The state hash of the save this log starts from.
    pub state: StateHash,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Record<'a> {
    /// `player` repeats who gave the command, for tools; 0 is the server. No bytes at all
    /// is no command: the server only noted that it had come to this step.
    Command {
        step: u64,
        player: u32,
        bytes: &'a [u8],
    },
    /// The state hash after everything before this record, at the start of `step`.
    Hash {
        step: u64,
        hash: StateHash,
    },
    End,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Ending {
    /// The server closed the log itself.
    Closed,
    /// The server was stopped. The last good record ends at byte `at`.
    Cut { at: u64 },
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Log<'a> {
    pub head: LogHead,
    pub records: Vec<Record<'a>>,
    pub ending: Ending,
}

fn head_bytes(head: &LogHead) -> Vec<u8> {
    let mut out = Vec::with_capacity(HEADER);
    out.extend_from_slice(MAGIC);
    out.extend_from_slice(&LOG_VERSION.to_le_bytes());
    out.extend_from_slice(&head.build);
    out.extend_from_slice(&head.content);
    out.extend_from_slice(&head.state.0);
    let crc = crc32fast::hash(&out);
    out.extend_from_slice(&crc.to_le_bytes());
    out
}

fn put_record(out: &mut Vec<u8>, record: &Record) {
    let start = out.len();
    let (kind, length) = match record {
        Record::Command { bytes, .. } => (COMMAND, COMMAND_HEAD + bytes.len()),
        Record::Hash { .. } => (HASH, 24),
        Record::End => (END, 0),
    };
    out.push(kind);
    out.extend_from_slice(&(length as u32).to_le_bytes());
    match record {
        Record::Command { step, player, bytes } => {
            out.extend_from_slice(&step.to_le_bytes());
            out.extend_from_slice(&player.to_le_bytes());
            out.extend_from_slice(bytes);
        }
        Record::Hash { step, hash } => {
            out.extend_from_slice(&step.to_le_bytes());
            out.extend_from_slice(&hash.0);
        }
        Record::End => {}
    }
    let crc = crc32fast::hash(&out[start..]);
    out.extend_from_slice(&crc.to_le_bytes());
}

/// The record at `at` and where the next one starts, or nothing if it is cut off, damaged
/// or belongs to a step before `from`. The cheap questions come first, because `next_good`
/// asks this for every byte of a damaged log.
fn record_at(bytes: &[u8], at: usize, from: u64) -> Option<(Record<'_>, usize)> {
    let rest = &bytes[at..];
    if rest.len() < FRAME {
        return None;
    }
    let (kind, length) = (rest[0], u32::from_le_bytes(array(rest, 1)) as usize);
    let fits = match kind {
        COMMAND => (COMMAND_HEAD..=COMMAND_HEAD + MAX_COMMAND).contains(&length),
        HASH => length == 24,
        END => length == 0,
        _ => false,
    };
    if !fits || rest.len() < FRAME + length {
        return None;
    }
    let body = &rest[5..5 + length];
    if kind != END && u64::from_le_bytes(array(body, 0)) < from {
        return None;
    }
    if crc32fast::hash(&rest[..5 + length]) != u32::from_le_bytes(array(rest, 5 + length)) {
        return None;
    }
    let step = || u64::from_le_bytes(array(body, 0));
    let record = match kind {
        COMMAND => {
            Record::Command { step: step(), player: u32::from_le_bytes(array(body, 8)), bytes: &body[COMMAND_HEAD..] }
        }
        HASH => Record::Hash { step: step(), hash: StateHash(array(body, 8)) },
        _ => Record::End,
    };
    Some((record, at + FRAME + length))
}

fn next_good(bytes: &[u8], after: usize, from: u64) -> Option<usize> {
    (after..bytes.len()).find(|&at| record_at(bytes, at, from).is_some())
}

/// Reads a log. A last record that is cut off or damaged ends it quietly; damage with a
/// good record behind it is an error.
pub fn read_log(bytes: &[u8]) -> Result<Log<'_>, Error> {
    if bytes.len() < HEADER {
        return Err(Error::LogNeverStarted);
    }
    if u32::from_le_bytes(array(bytes, HEADER - 4)) != crc32fast::hash(&bytes[..HEADER - 4]) {
        return Err(match next_good(bytes, 1, 0) {
            Some(next) => Error::LogDamaged { at: 0, next: next as u64 },
            None => Error::LogNeverStarted,
        });
    }
    if !bytes.starts_with(MAGIC) {
        return Err(Error::NotOurs { what: "log" });
    }
    let version = u16::from_le_bytes(array(bytes, 4));
    if version != LOG_VERSION {
        return Err(Error::Newer { what: "the log".into(), found: version, known: LOG_VERSION });
    }
    let head = LogHead { build: array(bytes, 6), content: array(bytes, 26), state: StateHash(array(bytes, 58)) };
    let (mut at, mut from, mut records, mut closed) = (HEADER, 0, Vec::new(), false);
    while let Some((record, next)) = record_at(bytes, at, from).filter(|_| !closed) {
        match record {
            Record::Command { step, .. } | Record::Hash { step, .. } => from = step,
            Record::End => closed = true,
        }
        records.push(record);
        at = next;
    }
    if at < bytes.len() {
        // `at` itself is asked again: a good record behind the end is damage, too.
        if let Some(next) = next_good(bytes, at, from) {
            return Err(Error::LogDamaged { at: at as u64, next: next as u64 });
        }
        closed = false;
    }
    let ending = if closed { Ending::Closed } else { Ending::Cut { at: at as u64 } };
    Ok(Log { head, records, ending })
}

/// Writes one log. Records wait in memory until `flush`.
pub struct LogWriter {
    name: String,
    file: Box<dyn DiskFile>,
    waiting: Vec<u8>,
    /// The step of the last record.
    last: u64,
    flushed: u64,
    broken: bool,
}

impl LogWriter {
    /// A new log in a file of its own. `step` is the step of the save it starts from.
    pub fn create(path: &Path, head: &LogHead, step: u64) -> Result<Self, Error> {
        let name = path.file_name().map(|n| n.to_string_lossy().into_owned()).unwrap_or_default();
        Self::start(&Folder::new(path.parent().unwrap_or(Path::new(""))), &name, head, step)
    }

    /// The log exists on disk, under its name, when this returns. Its first record is the
    /// hash of the save, because the header has no place for the step.
    pub(crate) fn start(disk: &dyn Disk, name: &str, head: &LogHead, step: u64) -> Result<Self, Error> {
        let mut first = head_bytes(head);
        put_record(&mut first, &Record::Hash { step, hash: head.state });
        let mut file = doing(disk.create(name), "creating", name)?;
        doing(file.write(&first).and_then(|()| file.sync()), "writing", name)?;
        doing(disk.sync_folder(), "flushing the folder of", name)?;
        Ok(Self { name: name.into(), file, waiting: Vec::new(), last: step, flushed: step, broken: false })
    }

    fn put(&mut self, step: u64, record: Record) -> Result<(), Error> {
        if self.broken {
            return Err(Error::Broken);
        }
        if step < self.last {
            return Err(Error::StepBack { step, last: self.last });
        }
        put_record(&mut self.waiting, &record);
        self.last = step;
        Ok(())
    }

    /// Notes a command that is carried out at `step`.
    pub fn command(&mut self, step: u64, player: u32, bytes: &[u8]) -> Result<(), Error> {
        if bytes.is_empty() || bytes.len() > MAX_COMMAND {
            return Err(Error::CommandSize { bytes: bytes.len() });
        }
        self.put(step, Record::Command { step, player, bytes })
    }

    /// Notes the state hash at `step`, after everything noted so far.
    pub fn hash(&mut self, step: u64, hash: StateHash) -> Result<(), Error> {
        self.put(step, Record::Hash { step, hash })
    }

    /// The world has come to `step`: everything of earlier steps has been noted. When this
    /// returns, all of it is on disk, and a recovery comes at least to `step`, even if
    /// nobody did anything. After an error nothing is accepted any more, because nobody
    /// can say what a failed flush left on the disk.
    pub fn flush(&mut self, step: u64) -> Result<(), Error> {
        if self.last < step {
            self.put(step, Record::Command { step, player: 0, bytes: &[] })?;
        } else if step < self.last || self.broken {
            // Nothing is written; `put` words the error.
            return self.put(step, Record::End);
        }
        if !self.waiting.is_empty() {
            let written = self.file.write(&self.waiting).and_then(|()| self.file.sync());
            self.broken = written.is_err();
            doing(written, "writing", &self.name)?;
            self.waiting.clear();
        }
        self.flushed = step;
        Ok(())
    }

    /// Everything of the steps before this one is on disk, and a recovery comes at least
    /// this far. What the world sent out while it was at step S (from its commands or from
    /// computing it) may leave once this is greater than S.
    pub fn flushed_up_to(&self) -> u64 {
        self.flushed
    }

    /// Notes the last hash and the end, and flushes.
    pub fn finish(mut self, step: u64, hash: StateHash) -> Result<(), Error> {
        self.end(step, hash)
    }

    pub(crate) fn end(&mut self, step: u64, hash: StateHash) -> Result<(), Error> {
        self.hash(step, hash)?;
        self.put(step, Record::End)?;
        self.flush(step)
    }

    /// Marks a log whose records are all on disk already as closed. Only for readers of
    /// the file; nothing depends on it, so it isn't waited for.
    pub(crate) fn close(mut self) {
        put_record(&mut self.waiting, &Record::End);
        let _ = self.file.write(&self.waiting);
    }

    pub(crate) fn mark_broken(&mut self) {
        self.broken = true;
    }

    pub(crate) fn is_broken(&self) -> bool {
        self.broken
    }
}
