use crate::{Blob, ServerMessage};
use ff_api::SiteId;

/// Bytes of a site in one part. Small, so that other messages get in between.
pub const PART_BYTES: usize = 32 * 1024;
pub const MOST_PARTS: u16 = 512;
/// 16 MB: far more than the budget of 100 kB for a site.
pub const LARGEST_SNAPSHOT: usize = PART_BYTES * MOST_PARTS as usize;

impl ServerMessage {
    /// The full state of a site, cut into parts. `None` when it is larger than
    /// `LARGEST_SNAPSHOT`.
    pub fn site_snapshot(site: SiteId, tick: u64, state: &[u8]) -> Option<Vec<Self>> {
        if state.len() > LARGEST_SNAPSHOT {
            return None;
        }
        // An empty state still is one part.
        let parts = state.len().div_ceil(PART_BYTES).max(1) as u16;
        let piece = |i: u16| {
            let from = usize::from(i) * PART_BYTES;
            Blob(state[from..state.len().min(from + PART_BYTES)].to_vec())
        };
        Some((0..parts).map(|part| Self::SiteSnapshot { site, tick, part, parts, bytes: piece(part) }).collect())
    }
}

/// The parts don't follow each other as the server sends them.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct SnapshotError;

/// Puts the parts of one site's snapshot together again. A part 0 starts anew, so a
/// server may break off a snapshot and send a newer one.
#[derive(Clone, Default, Debug)]
pub struct SnapshotParts {
    /// The tick, the number of parts, and the next one.
    now: Option<(u64, u16, u16)>,
    bytes: Vec<u8>,
}

impl SnapshotParts {
    /// Takes the next part, and gives the whole state after the last one.
    pub fn add(&mut self, tick: u64, part: u16, parts: u16, bytes: Blob) -> Result<Option<Vec<u8>>, SnapshotError> {
        if part == 0 {
            self.bytes.clear();
            self.now = Some((tick, parts, 0));
        }
        let last = part.checked_add(1) == Some(parts);
        let full = last || bytes.0.len() == PART_BYTES;
        if self.now != Some((tick, parts, part)) || parts > MOST_PARTS || bytes.0.len() > PART_BYTES || !full {
            *self = Self::default();
            return Err(SnapshotError);
        }
        self.bytes.extend_from_slice(&bytes.0);
        if last {
            self.now = None;
            return Ok(Some(std::mem::take(&mut self.bytes)));
        }
        self.now = Some((tick, parts, part + 1));
        Ok(None)
    }
}
