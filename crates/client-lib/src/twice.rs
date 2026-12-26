//! A file of the player's that nobody could bring back, kept twice: `NAME.json` and
//! `NAME.second.json`. When a disk spoils the first, the second one serves, and the spoiled one stays
//! as `NAME.damaged.json`.

use std::fs;
use std::io::{ErrorKind, Read, Write};
use std::path::{Path, PathBuf};

/// The second one of `file`.
fn second(file: &Path) -> PathBuf {
    file.with_extension("second.json")
}

pub fn write(file: &Path, bytes: &[u8]) -> std::io::Result<()> {
    write_whole(file, bytes)?;
    // The first is what counts.
    let second = second(file);
    if let Err(e) = write_whole(&second, bytes) {
        eprintln!("{}: {e}", second.display());
        // Without the newest changes it must not serve later.
        let _ = fs::remove_file(second);
    }
    Ok(())
}

/// Only the player may read it: it may hold their tokens. A crash never leaves half of it.
fn write_whole(file: &Path, bytes: &[u8]) -> std::io::Result<()> {
    let half = file.with_extension("tmp");
    match fs::remove_file(&half) {
        Err(e) if e.kind() != ErrorKind::NotFound => return Err(e),
        _ => {}
    }
    let mut how = fs::OpenOptions::new();
    how.write(true).create_new(true);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut how, 0o600);
    let mut out = how.open(&half)?;
    out.write_all(bytes)?;
    out.sync_all()?;
    drop(out);
    fs::rename(&half, file)
}

/// `None` when there is none yet. One that is longer than `most` is not ours. An error means that
/// nothing may be written, or everything would be gone.
pub fn read<T>(file: &Path, most: u64, parse: impl Fn(&[u8]) -> Result<T, String>) -> Result<Option<T>, String> {
    // What can't be read now may be whole the next time. Only a damaged one is replaced.
    let read = |file: &Path| {
        let mut bytes = Vec::new();
        let result = fs::File::open(file).and_then(|f| f.take(most.saturating_add(1)).read_to_end(&mut bytes));
        let damaged = |why| format!("{} is damaged: {why}", file.display());
        match result {
            Err(e) if e.kind() == ErrorKind::NotFound => Ok(Ok(None)),
            Err(e) => Err(format!("{}: {e}", file.display())),
            Ok(_) if bytes.len() as u64 > most => Ok(Err(damaged("too large".into()))),
            Ok(_) => Ok(parse(&bytes).map(Some).map_err(damaged)),
        }
    };
    match (read(file)?, read(&second(file)).unwrap_or_else(Err)) {
        (Ok(None), Ok(None)) => Ok(None),
        (Ok(Some(found)), _) | (Ok(None), Ok(Some(found))) => Ok(Some(found)),
        (Err(why), Ok(Some(found))) => {
            eprintln!("{why}. The second one is used.");
            // The next change writes a new one, and somebody may still want to look at this.
            fs::rename(file, file.with_extension("damaged.json")).map(|()| Some(found)).map_err(|_| why)
        }
        (Err(why), _) | (_, Err(why)) => Err(why),
    }
}
