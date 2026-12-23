//! The action log: everything that came from outside, in the order it was carried out.
//!
//! Each flush writes one batch of records with one frame. So after a power cut only the
//! last batch can be incomplete, whichever of its sectors arrived: a bad batch at the end
//! is a cut-off end, a bad batch with a good one behind it is damage.
//!
//! Commands are bytes that players choose. All checksums start from a random number that
//! only the log's header holds, and from the place in the file, so nobody can put bytes
//! into a command that look like a batch.

use crate::disk::{doing, Disk, DiskFile, Folder};
use crate::file::array;
use crate::Error;
use ff_base::StateHash;
use std::collections::hash_map::RandomState;
use std::hash::{BuildHasher, Hasher};
use std::io::ErrorKind;
use std::path::Path;

pub const LOG_VERSION: u16 = 1;
/// The longest command, in bytes. A longer length in a file is damage.
pub const MAX_COMMAND: usize = 1 << 20;
/// The longest log. Every save starts a new one, so only failing saves can lead here.
pub const MAX_LOG: u64 = 1 << 30;

const MAGIC: &[u8; 4] = b"FFLG";
const HEADER: usize = 88;
const BATCH: &[u8; 4] = b"FFLB";
/// Before the records of a batch: mark, length u64, their checksum, checksum of the frame.
const FRAME: usize = 20;
const COMMAND: u8 = 1;
const HASH: u8 = 2;
const END: u8 = 3;
/// Kind and length before the body of a record.
const RECORD_HEAD: usize = 5;
/// Step and player before the bytes of a command.
const COMMAND_HEAD: usize = 12;
const HASH_BODY: usize = 24;
/// What a new log is started with, in one write: the header and a batch with one hash.
const START: usize = HEADER + FRAME + RECORD_HEAD + HASH_BODY;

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

impl Record<'_> {
    pub fn step(&self) -> Option<u64> {
        match *self {
            Self::Command { step, .. } | Self::Hash { step, .. } => Some(step),
            Self::End => None,
        }
    }
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Ending {
    /// The server closed the log itself.
    Closed,
    /// The server was stopped. The last good batch ends at byte `at`.
    Cut { at: u64 },
}

#[derive(Clone, PartialEq, Eq, Debug)]
pub struct Log<'a> {
    pub head: LogHead,
    pub records: Vec<Record<'a>>,
    pub ending: Ending,
}

fn head_bytes(head: &LogHead, secret: u64) -> Vec<u8> {
    let mut out = Vec::with_capacity(START);
    out.extend_from_slice(MAGIC);
    out.extend_from_slice(&LOG_VERSION.to_le_bytes());
    out.extend_from_slice(&(HEADER as u16).to_le_bytes());
    out.extend_from_slice(&head.build);
    out.extend_from_slice(&head.content);
    out.extend_from_slice(&head.state.0);
    out.extend_from_slice(&secret.to_le_bytes());
    let crc = crc32fast::hash(&out);
    out.extend_from_slice(&crc.to_le_bytes());
    out
}

/// The checksum of bytes in the batch that starts at `at`.
fn checksum(secret: u64, at: u64, bytes: &[u8]) -> u32 {
    let mut crc = crc32fast::Hasher::new();
    crc.update(&secret.to_le_bytes());
    crc.update(&at.to_le_bytes());
    crc.update(bytes);
    crc.finalize()
}

/// Fills in the frame, for which the first bytes of `batch` are left free.
fn seal(batch: &mut [u8], secret: u64, at: u64) {
    let length = (batch.len() - FRAME) as u64;
    let records = checksum(secret, at, &batch[FRAME..]);
    batch[..4].copy_from_slice(BATCH);
    batch[4..12].copy_from_slice(&length.to_le_bytes());
    batch[12..16].copy_from_slice(&records.to_le_bytes());
    let frame = checksum(secret, at, &batch[..16]);
    batch[16..FRAME].copy_from_slice(&frame.to_le_bytes());
}

fn put_record(out: &mut Vec<u8>, record: &Record) {
    let (kind, length) = match record {
        Record::Command { bytes, .. } => (COMMAND, COMMAND_HEAD + bytes.len()),
        Record::Hash { .. } => (HASH, HASH_BODY),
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
}

/// Adds the records of a batch with good checksums. `None` if they make no sense.
fn read_records<'a>(mut rest: &'a [u8], last: &mut u64, records: &mut Vec<Record<'a>>) -> Option<()> {
    while !rest.is_empty() {
        let (head, behind) = rest.split_at_checked(RECORD_HEAD)?;
        let (body, next) = behind.split_at_checked(u32::from_le_bytes(array(head, 1)) as usize)?;
        let record = match (head[0], body.len()) {
            (COMMAND, length) if (COMMAND_HEAD..=COMMAND_HEAD + MAX_COMMAND).contains(&length) => Record::Command {
                step: u64::from_le_bytes(array(body, 0)),
                player: u32::from_le_bytes(array(body, 8)),
                bytes: &body[COMMAND_HEAD..],
            },
            (HASH, HASH_BODY) => {
                Record::Hash { step: u64::from_le_bytes(array(body, 0)), hash: StateHash(array(body, 8)) }
            }
            (END, 0) if next.is_empty() => Record::End,
            _ => return None,
        };
        if let Some(step) = record.step() {
            if step < *last {
                return None;
            }
            *last = step;
        }
        records.push(record);
        rest = next;
    }
    Some(())
}

/// The records and their checksum, if a good frame is at `at`. They may be cut off.
fn frame_at(bytes: &[u8], secret: u64, at: usize) -> Option<(u64, u32)> {
    let frame = bytes[at..].get(..FRAME).filter(|f| f.starts_with(BATCH))?;
    let good = checksum(secret, at as u64, &frame[..16]) == u32::from_le_bytes(array(frame, 16));
    good.then(|| (u64::from_le_bytes(array(frame, 4)), u32::from_le_bytes(array(frame, 12))))
}

/// All that can be read of a log.
pub(crate) struct Parts<'a> {
    /// Everything before the first damage.
    pub log: Log<'a>,
    /// Damage with good batches behind it: where it is, and where they go on.
    pub damage: Option<(u64, u64)>,
    /// The records of those batches.
    pub later: Vec<Record<'a>>,
}

pub(crate) fn read_parts(bytes: &[u8]) -> Result<Parts<'_>, Error> {
    // In every version the last 4 bytes of the header are its checksum, and the version
    // and length are at the same place.
    let length = if bytes.len() < 8 { 0 } else { usize::from(u16::from_le_bytes(array(bytes, 6))) };
    let good = (8 + 4..=bytes.len()).contains(&length)
        && u32::from_le_bytes(array(bytes, length - 4)) == crc32fast::hash(&bytes[..length - 4]);
    if !good {
        // Without the header no batch can be checked. But the header is on disk before
        // anything is accepted, so more than the start means that something was.
        return Err(match bytes.len() {
            0..=START => Error::LogNeverStarted,
            _ => Error::LogDamaged { at: 0, next: START as u64 },
        });
    }
    if !bytes.starts_with(MAGIC) {
        return Err(Error::NotOurs { what: "log" });
    }
    // Once there is a version 2, version 1 keeps its reader here.
    match u16::from_le_bytes(array(bytes, 4)) {
        LOG_VERSION if length == HEADER => Ok(read_batches(bytes)),
        found if found > LOG_VERSION => Err(Error::Newer { what: "the log".into(), found, known: LOG_VERSION }),
        _ => Err(Error::Damaged { what: "header of the log", at: 4 }),
    }
}

fn read_batches(bytes: &[u8]) -> Parts<'_> {
    let head = LogHead { build: array(bytes, 8), content: array(bytes, 28), state: StateHash(array(bytes, 60)) };
    let secret = u64::from_le_bytes(array(bytes, 76));
    let (mut records, mut later, mut damage) = (Vec::new(), Vec::new(), None);
    // Everything before `good` could be read.
    let (mut at, mut good, mut last) = (HEADER, HEADER, 0);
    while at < bytes.len() {
        let Some((length, crc)) = frame_at(bytes, secret, at) else {
            // Its length is unknown, so the next batch has to be searched.
            let next = bytes[at + 1..].windows(BATCH.len()).position(|w| w == BATCH);
            at = next.map_or(bytes.len(), |n| at + 1 + n);
            continue;
        };
        let start = at + FRAME;
        if length > (bytes.len() - start) as u64 {
            break;
        }
        let end = start + length as usize;
        let body = &bytes[start..end];
        if checksum(secret, at as u64, body) == crc {
            // A gap, or something behind the end.
            if damage.is_none() && (at > good || records.last() == Some(&Record::End)) {
                damage = Some((good as u64, at as u64));
            }
            let known = records.len();
            let to = if damage.is_none() { &mut records } else { &mut later };
            if read_records(body, &mut last, to).is_some() {
                if damage.is_none() {
                    good = end;
                }
            } else if damage.is_none() {
                records.truncate(known);
                damage = Some((at as u64, end as u64));
            }
        }
        at = end;
    }
    let closed = good == bytes.len() && records.last() == Some(&Record::End);
    let ending = if closed { Ending::Closed } else { Ending::Cut { at: good as u64 } };
    Parts { log: Log { head, records, ending }, damage, later }
}

/// Reads a log. A last batch that is cut off or damaged ends it quietly; damage with a
/// good batch behind it is an error.
pub fn read_log(bytes: &[u8]) -> Result<Log<'_>, Error> {
    let parts = read_parts(bytes)?;
    match parts.damage {
        Some((at, next)) => Err(Error::LogDamaged { at, next }),
        None => Ok(parts.log),
    }
}

/// The file of a log that is being written. It goes to another thread for a flush and comes back.
pub(crate) struct LogFile {
    name: String,
    file: Box<dyn DiskFile>,
    secret: u64,
    /// Length of the file: where the next batch goes.
    at: u64,
}

impl LogFile {
    /// The log exists on disk, under its name, when this returns. Its first record is the
    /// hash of the save, because the header has no place for the step.
    pub fn create(disk: &dyn Disk, name: &str, head: &LogHead, step: u64) -> Result<Self, Error> {
        // Random keys from the operating system; nothing else in std gives any.
        Self::create_with(disk, name, head, step, RandomState::new().build_hasher().finish())
    }

    fn create_with(disk: &dyn Disk, name: &str, head: &LogHead, step: u64, secret: u64) -> Result<Self, Error> {
        let mut first = head_bytes(head, secret);
        let mut batch = vec![0; FRAME];
        put_record(&mut batch, &Record::Hash { step, hash: head.state });
        seal(&mut batch, secret, HEADER as u64);
        first.extend_from_slice(&batch);
        let mut file = doing(disk.create(name), "creating", name)?;
        doing(file.write(0, &first).and_then(|()| file.sync()), "writing", name)?;
        doing(disk.sync_folder(), "flushing the folder of", name)?;
        Ok(Self { name: name.into(), file, secret, at: first.len() as u64 })
    }

    /// Writes one batch and flushes it. If the disk is full, `make_room` may change that; if it
    /// says so, the same bytes are written to the same place once more.
    pub fn append(&mut self, batch: &mut [u8], make_room: impl FnOnce() -> bool) -> Result<(), Error> {
        seal(batch, self.secret, self.at);
        let end = self.at + batch.len() as u64;
        if end > MAX_LOG {
            return Err(Error::TooLarge { bytes: end, limit: MAX_LOG }.within(&self.name));
        }
        let mut written = self.file.write(self.at, batch);
        if written.as_ref().is_err_and(|e| e.kind() == ErrorKind::StorageFull) && make_room() {
            written = self.file.write(self.at, batch);
        }
        doing(written.and_then(|()| self.file.sync()), "writing", &self.name)?;
        self.at = end;
        Ok(())
    }

    /// Marks a log whose records are all on disk already as closed. Only for readers of
    /// the file; nothing depends on it, so it isn't waited for.
    pub fn close(mut self) {
        let mut batch = vec![0; FRAME];
        put_record(&mut batch, &Record::End);
        seal(&mut batch, self.secret, self.at);
        let _ = self.file.write(self.at, &batch);
    }
}

/// What goes to disk in one flush.
pub(crate) struct Batch {
    /// Its first bytes are kept free for the frame.
    pub bytes: Vec<u8>,
    /// Once it is on disk, all steps before this one are.
    pub step: u64,
}

/// Writes one log. Records wait in memory until `flush`.
pub struct LogWriter {
    /// Away while another thread writes.
    file: Option<LogFile>,
    /// The next batch.
    waiting: Vec<u8>,
    /// Written, and on the way to the disk.
    written: u64,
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

    pub(crate) fn start(disk: &dyn Disk, name: &str, head: &LogHead, step: u64) -> Result<Self, Error> {
        Ok(Self::on(LogFile::create(disk, name, head, step)?, step))
    }

    fn on(file: LogFile, step: u64) -> Self {
        let written = file.at;
        Self { file: Some(file), waiting: vec![0; FRAME], written, last: step, flushed: step, broken: false }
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
        self.reach(step)?;
        let Some((mut file, mut batch)) = self.take() else { return Ok(()) };
        let result = file.append(&mut batch.bytes, || false);
        self.give(file, &batch, result)
    }

    /// Notes that the world has come to `step`, if nothing else says so.
    pub(crate) fn reach(&mut self, step: u64) -> Result<(), Error> {
        if self.last < step {
            return self.put(step, Record::Command { step, player: 0, bytes: &[] });
        }
        match (self.broken, step < self.last) {
            (true, _) => Err(Error::Broken),
            (_, true) => Err(Error::StepBack { step, last: self.last }),
            _ => Ok(()),
        }
    }

    /// Everything that waits, to be written by whoever takes it, and the file for it. It must
    /// come back with `give`; until then more can be noted. `None` if nothing waits.
    pub(crate) fn take(&mut self) -> Option<(LogFile, Batch)> {
        let batch = self.set_aside()?;
        let file = self.file.take()?;
        Some((file, batch))
    }

    /// The batch alone, if the file is still away.
    pub(crate) fn set_aside(&mut self) -> Option<Batch> {
        if self.waiting.len() == FRAME {
            // Every record is on disk or on the way there.
            return None;
        }
        self.written += self.waiting.len() as u64;
        // When the last record was noted, everything of the steps before it had been.
        Some(Batch { bytes: std::mem::replace(&mut self.waiting, vec![0; FRAME]), step: self.last })
    }

    pub(crate) fn take_file(&mut self) -> Option<LogFile> {
        self.file.take()
    }

    /// The batch is on disk, or nobody knows what the file holds.
    pub(crate) fn give(&mut self, file: LogFile, batch: &Batch, result: Result<(), Error>) -> Result<(), Error> {
        self.broken |= result.is_err();
        if result.is_ok() {
            self.flushed = batch.step;
        }
        self.file = Some(file);
        result
    }

    /// Goes on in this new file, of which `give` has just told.
    pub(crate) fn begins_anew(&mut self) {
        self.written = self.file.as_ref().map_or(0, |f| f.at);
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

    /// Written and waiting.
    pub fn bytes(&self) -> u64 {
        self.written + self.waiting.len() as u64
    }

    pub(crate) fn is_broken(&self) -> bool {
        self.broken
    }

    pub(crate) fn give_up(&mut self) {
        self.broken = true;
    }

    pub(crate) fn is_away(&self) -> bool {
        self.file.is_none()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::sim::Sim;

    fn head() -> LogHead {
        LogHead { build: std::array::from_fn(|i| i as u8), content: [4; 32], state: StateHash([5; 16]) }
    }

    #[test]
    fn golden_log() {
        let disk = Sim::new();
        let file = LogFile::create_with(&disk, "small.log", &head(), 600, 0x0102_0304_0506_0708).unwrap();
        let mut log = LogWriter::on(file, 600);
        log.command(600, 7, &[1, 2, 3]).unwrap();
        log.flush(603).unwrap();
        log.finish(660, StateHash([6; 16])).unwrap();
        let bytes = disk.read("small.log", 1000).unwrap();
        let recorded = std::fs::read("tests/data/small.log").unwrap_or_default();
        let new = std::env::temp_dir().join("ff-save-small.log");
        if bytes != recorded {
            std::fs::write(&new, &bytes).unwrap();
            panic!("another layout; today's is in {}", new.display());
        }
        let records = vec![
            Record::Hash { step: 600, hash: StateHash([5; 16]) },
            Record::Command { step: 600, player: 7, bytes: &[1, 2, 3] },
            Record::Command { step: 603, player: 0, bytes: &[] },
            Record::Hash { step: 660, hash: StateHash([6; 16]) },
            Record::End,
        ];
        assert_eq!(read_log(&bytes).unwrap(), Log { head: head(), records, ending: Ending::Closed });
    }

    #[test]
    fn a_log_that_could_not_be_read_is_not_written() {
        let disk = Sim::new();
        let mut log = LogWriter::start(&disk, "log", &head(), 0).unwrap();
        log.file.as_mut().unwrap().at = MAX_LOG - 30;
        log.command(1, 1, &[1]).unwrap();
        let error = log.flush(2).unwrap_err();
        assert!(matches!(&error, Error::In { error, .. } if matches!(**error, Error::TooLarge { .. })), "{error}");
        assert!(matches!(log.flush(2), Err(Error::Broken)));
    }

    /// Batches with good checksums whose records make no sense are damage, not an end.
    #[test]
    fn senseless_records_are_damage() {
        let step_back = [Record::Hash { step: 9, hash: StateHash([1; 16]) }, Record::End];
        let after_the_end = [Record::End, Record::End];
        for records in [step_back, after_the_end] {
            let disk = Sim::new();
            let mut log = LogWriter::start(&disk, "log", &head(), 10).unwrap();
            records.iter().for_each(|r| put_record(&mut log.waiting, r));
            log.flush(10).unwrap();
            assert!(matches!(read_log(&disk.read("log", 1000).unwrap()), Err(Error::LogDamaged { .. })));
        }
    }
}
