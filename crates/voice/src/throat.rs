//! From pieces that came over the network back to sound, for one speaker.

use crate::opus::{Decoder, Piece};
use crate::PIECE;
use std::collections::BTreeMap;

/// So much silence goes first, in samples: what comes up to this late is still in time.
const HEAD_START: usize = PIECE * 5 / 2;
/// A missing piece is waited for until so little is left to play.
const WAITS_UNTIL: usize = PIECE * 3 / 2;
/// Pieces that wait behind a missing one. With more, or after a larger gap, it goes on without.
const MOST_WAITING: usize = 6;
const MOST_LOST: u16 = 4;
/// More than this is behind the speaker: quiet pieces are left out until it has caught up.
const BEHIND: usize = PIECE * 7;
const FAR_BEHIND: usize = PIECE * 14;
const QUIET: f32 = 0.01;
/// So many pieces are guessed while nothing comes. Then they have stopped.
const SILENT: u32 = 3;

pub struct Throat {
    decoder: Decoder,
    waiting: BTreeMap<u16, Vec<u8>>,
    /// The piece that comes next. `None` between two times of talking.
    next: Option<u16>,
    dry: u32,
}

impl Throat {
    pub fn new() -> Option<Self> {
        Some(Self { decoder: Decoder::new()?, waiting: BTreeMap::new(), next: None, dry: 0 })
    }

    /// Whether they are in the middle of saying something.
    pub fn talks(&self) -> bool {
        self.next.is_some() || !self.waiting.is_empty()
    }

    pub fn came(&mut self, number: u16, sound: Vec<u8>) {
        // Far behind or ahead of the others: somebody who began anew. So all that wait lie close together,
        // and it is clear which comes first.
        if self.next.or_else(|| self.first()).is_some_and(|next| ahead(next, number).unsigned_abs() > 64) {
            self.waiting.clear();
            self.next = None;
        }
        let late = self.next.is_some_and(|next| ahead(next, number) < 0);
        if !late && self.waiting.len() < 64 {
            self.waiting.insert(number, sound);
        }
    }

    /// Adds to `out` what can be played now. `left`: samples of before that are not played yet.
    pub fn sound(&mut self, left: usize, out: &mut Vec<f32>) {
        let had = out.len();
        let Some(first) = self.first() else {
            if self.next.is_none() || left > PIECE {
                return;
            }
            if self.dry == SILENT {
                // They stopped, and the piece that said so got lost.
                self.next = None;
                return;
            }
            // It is only late: a guess that fades away fills the time, and it still comes afterwards.
            self.dry += 1;
            let mut piece = [0.0; PIECE];
            self.decoder.decode(Piece::Lost, &mut piece);
            out.extend_from_slice(&piece);
            return;
        };
        self.dry = 0;
        if self.next.is_none() {
            // The first word: whatever came with it out of order is sorted in while this plays.
            self.next = Some(first);
            out.resize(had + HEAD_START.saturating_sub(left), 0.0);
        }
        while let (Some(next), Some(first)) = (self.next, self.first()) {
            let left = left + out.len() - had;
            let missing = ahead(next, first) as u16;
            if missing > 0 && self.waiting.len() < MOST_WAITING && left > WAITS_UNTIL {
                break;
            }
            let mut piece = [0.0; PIECE];
            if missing > 0 {
                if missing <= MOST_LOST {
                    let after = self.waiting.get(&first).filter(|b| missing == 1 && !b.is_empty());
                    self.decoder.decode(after.map_or(Piece::Lost, |b| Piece::Before(b)), &mut piece);
                    out.extend_from_slice(&piece);
                    self.next = Some(next.wrapping_add(1));
                } else {
                    self.next = Some(first);
                }
                continue;
            }
            let bytes = self.waiting.remove(&first).unwrap_or_default();
            self.next = Some(next.wrapping_add(1));
            if bytes.is_empty() {
                // They stopped. A little silence, so that also a single word is long enough to be begun.
                out.resize(out.len() + HEAD_START, 0.0);
                self.next = None;
                continue;
            }
            self.decoder.decode(Piece::Came(&bytes), &mut piece);
            let quiet = piece.iter().all(|x| x.abs() < QUIET);
            if left > FAR_BEHIND || quiet && left > BEHIND {
                continue;
            }
            out.extend_from_slice(&piece);
        }
    }

    /// The one that comes first of those that wait: the numbers start again after the largest.
    fn first(&self) -> Option<u16> {
        let from = self.next.or_else(|| self.waiting.keys().next().copied())?;
        self.waiting.keys().copied().min_by_key(|n| ahead(from, *n))
    }
}

/// How far `number` lies ahead of `next`, over the end of the numbers too.
fn ahead(next: u16, number: u16) -> i16 {
    number.wrapping_sub(next) as i16
}
