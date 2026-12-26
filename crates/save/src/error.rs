use ff_base::{Bad, StateHash};
use std::fmt;

/// Why a save, a log or a world folder could not be read or written.
#[derive(Debug)]
pub enum Error {
    /// The file does not start like a save or a log.
    NotOurs { what: &'static str },
    /// Made by a later build. Never treated as damage.
    Newer { what: String, found: u16, known: u16 },
    /// The file ends too early.
    CutOff { what: &'static str },
    /// Something in the file was changed.
    Damaged { what: &'static str, at: u64 },
    /// More bytes than a file, or an unpacked save, may have.
    TooLarge { bytes: u64, limit: u64 },
    /// Checksums are good, but the state is not the one the head names.
    WrongHash { stated: StateHash, found: StateHash },
    /// An old section could not be brought to today's layout.
    Upgrade { id: u32, instance: u32, from: u16, why: Bad },
    /// Two sections with the same id and instance.
    Twice { id: u32, instance: u32 },
    /// The start of a log never reached the disk, so nothing was ever recorded in it.
    LogNeverStarted,
    /// A log is damaged at `at`, but it goes on at `next`.
    LogDamaged { at: u64, next: u64 },
    /// The log starts from another save.
    OtherSave { save: StateHash, log: StateHash },
    /// A command without bytes, or with more than `MAX_COMMAND`.
    CommandSize { bytes: usize },
    /// A step lower than one already recorded.
    StepBack { step: u64, last: u64 },
    /// A record belongs to a step that this state can't reach.
    StepsDoNotFit { state: u64, record: u64 },
    /// Saves are made between two ticks only.
    NotAWholeTick { step: u64 },
    /// Another server has this world open.
    Locked,
    /// The folder holds no save.
    NoSave,
    /// A new world can't start in a folder that already holds one.
    NotEmpty,
    /// Every save in the folder was refused: file name and reason.
    NoGoodSave { refused: Vec<(String, String)> },
    /// The epoch file is missing or unreadable although the world has been running.
    EpochLost,
    /// All epochs are used up.
    EpochsUsedUp,
    /// The replay came to another state than the server had.
    Differs(crate::Difference),
    /// A log with work in it was written by another build or with other content, so a replay
    /// may come to another state.
    OtherBuild { build: [u8; 20], content: [u8; 32] },
    /// The last save is still being written.
    SaveRunning,
    /// The thread that writes the save stopped unexpectedly.
    SaveThread,
    /// The thread that writes the log is gone, and the file with it.
    LogThread,
    /// An earlier write failed. Nothing is accepted any more; stop and recover.
    Broken,
    /// The operating system refused something.
    File { doing: &'static str, name: String, error: std::io::Error },
    /// An error in a file of the world folder.
    In { file: String, error: Box<Error> },
}

impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::NotOurs { what } => write!(f, "this is not a {what}"),
            Self::Newer { what, found, known } => {
                write!(f, "{what} has version {found}, this build knows only up to {known}: use a newer build")
            }
            Self::CutOff { what } => write!(f, "the file is cut off in the {what}"),
            Self::Damaged { what, at } => write!(f, "the {what} is damaged (byte {at})"),
            Self::TooLarge { bytes, limit } => write!(f, "{bytes} bytes are more than the limit of {limit}"),
            Self::WrongHash { stated, found } => write!(f, "the state hash is {found}, the save states {stated}"),
            Self::Upgrade { id, instance, from, why } => {
                write!(f, "section {id}/{instance} can't be upgraded from version {from}: {why}")
            }
            Self::Twice { id, instance } => write!(f, "section {id}/{instance} is there twice"),
            Self::LogNeverStarted => write!(f, "the log has no readable start and no records"),
            Self::LogDamaged { at, next } => {
                write!(f, "the log is damaged at byte {at}, and goes on at byte {next}")
            }
            Self::OtherSave { save, log } => write!(f, "the log starts from state {log}, the save holds {save}"),
            Self::CommandSize { bytes } => {
                write!(f, "a command of {bytes} bytes; allowed are 1 to {}", crate::MAX_COMMAND)
            }
            Self::StepBack { step, last } => write!(f, "step {step} comes after step {last} in the log"),
            Self::StepsDoNotFit { state, record } => {
                write!(f, "a record for step {record} can't be reached from step {state}")
            }
            Self::NotAWholeTick { step } => write!(f, "step {step} is not a whole tick"),
            Self::Locked => write!(f, "another server has this world open"),
            Self::NoSave => write!(f, "the folder holds no save"),
            Self::NotEmpty => write!(f, "the folder already holds a world"),
            Self::NoGoodSave { refused } => {
                write!(f, "no save can be read")?;
                refused.iter().try_for_each(|(name, why)| write!(f, "; {name}: {why}"))
            }
            Self::EpochLost => write!(f, "the epoch file is missing or unreadable; starting could repeat an epoch"),
            Self::EpochsUsedUp => write!(f, "there is no higher epoch left"),
            Self::Differs(d) => write!(f, "{d}"),
            Self::OtherBuild { build, content } => {
                let hex = |bytes: &[u8]| bytes.iter().map(|b| format!("{b:02x}")).collect::<String>();
                write!(
                    f,
                    "written by another build or with other content (build {}, content {}); start with those, stop in \
                     good order, and only then update",
                    hex(build),
                    hex(content)
                )
            }
            Self::SaveRunning => write!(f, "the last save is still being written"),
            Self::SaveThread => write!(f, "the thread that writes the save stopped unexpectedly"),
            Self::LogThread => write!(f, "the thread that writes the log stopped unexpectedly"),
            Self::Broken => write!(f, "an earlier write failed; the server must stop and recover"),
            // A player reads this, too.
            Self::File { doing, name, error } if error.kind() == std::io::ErrorKind::StorageFull => {
                write!(f, "the disk is full: {doing} {name}")
            }
            Self::File { doing, name, error } => write!(f, "{doing} {name}: {error}"),
            Self::In { file, error } => write!(f, "{file}: {error}"),
        }
    }
}

impl std::error::Error for Error {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            Self::File { error, .. } => Some(error),
            Self::In { error, .. } => Some(error),
            Self::Upgrade { why, .. } => Some(why),
            _ => None,
        }
    }
}

impl Error {
    pub(crate) fn within(self, file: &str) -> Self {
        Self::In { file: file.into(), error: Box::new(self) }
    }
}
