//! A number that rises at every start of a server and is never given out twice.
//!
//! The file has two places, far enough apart that one failed write can't hurt both. The
//! new number goes over the older one, so the newer one stays readable all the time, and
//! no rename is needed, which Windows can't make durable.
//!
//! If one place is unreadable, either the last start was cut short (its number was never
//! used) or a used number has rotted. Both look the same, so one number is skipped.

use crate::disk::{doing, Disk};
use crate::file::array;
use crate::Error;

const NAME: &str = "epoch";
const MAGIC: &[u8; 4] = b"FFEP";
const PLACE: usize = 4096;
const SIZE: usize = 12;

fn place(epoch: u32) -> [u8; SIZE] {
    let mut p = [0; SIZE];
    p[..4].copy_from_slice(MAGIC);
    p[4..8].copy_from_slice(&epoch.to_le_bytes());
    let crc = crc32fast::hash(&p[..8]);
    p[8..].copy_from_slice(&crc.to_le_bytes());
    p
}

fn read(file: &[u8], at: usize) -> Option<u32> {
    let p: [u8; SIZE] = array(file.get(at..at + SIZE)?, 0);
    let epoch = u32::from_le_bytes(array(&p, 4));
    (p == place(epoch)).then_some(epoch)
}

/// The next epoch, already on disk. `new_world` says that this folder has never had a
/// finished save, so no epoch of it was ever used.
pub(crate) fn raise(disk: &dyn Disk, new_world: bool) -> Result<u32, Error> {
    let file = match disk.read(NAME, 2 * PLACE as u64) {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Vec::new(),
        other => doing(other, "reading", NAME)?,
    };
    let (next, at) = match (read(&file, 0), read(&file, PLACE)) {
        (Some(a), Some(b)) => (a.max(b).checked_add(1), if a < b { 0 } else { PLACE }),
        (Some(a), None) => (a.checked_add(2), PLACE),
        (None, Some(b)) => (b.checked_add(2), 0),
        (None, None) if new_world => {
            let mut both = place(1).to_vec();
            both.resize(PLACE, 0);
            both.extend_from_slice(&place(0));
            let mut file = doing(disk.create(NAME), "creating", NAME)?;
            doing(file.write(0, &both).and_then(|()| file.sync()), "writing", NAME)?;
            doing(disk.sync_folder(), "flushing the folder of", NAME)?;
            return Ok(1);
        }
        (None, None) => return Err(Error::EpochLost),
    };
    let next = next.ok_or(Error::EpochsUsedUp)?;
    let mut file = doing(disk.open(NAME), "opening", NAME)?;
    doing(file.write(at as u64, &place(next)).and_then(|()| file.sync()), "writing", NAME)?;
    doing(disk.sync_folder(), "flushing the folder of", NAME)?;
    Ok(next)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::sim::Sim;

    #[test]
    fn rises_by_one_and_is_never_reset() {
        let disk = Sim::new();
        assert!(matches!(raise(&disk, false), Err(Error::EpochLost)));
        assert_eq!((1..=5).map(|_| raise(&disk, true).unwrap()).collect::<Vec<_>>(), [1, 2, 3, 4, 5]);
        disk.change("epoch", |f| f[5] ^= 1); // 5 stood in the first place, 4 in the second
        assert_eq!(raise(&disk, false).unwrap(), 6);
        assert_eq!(raise(&disk, false).unwrap(), 7);
        disk.change("epoch", |f| f[PLACE + 5] ^= 1);
        assert_eq!(raise(&disk, false).unwrap(), 8);
        disk.change("epoch", |f| f.truncate(3));
        assert!(matches!(raise(&disk, false), Err(Error::EpochLost)));
    }

    #[test]
    fn stops_at_the_highest_number() {
        let disk = Sim::new();
        raise(&disk, true).unwrap();
        disk.change("epoch", |f| f[..SIZE].copy_from_slice(&place(u32::MAX)));
        assert!(matches!(raise(&disk, false), Err(Error::EpochsUsedUp)));
    }
}
