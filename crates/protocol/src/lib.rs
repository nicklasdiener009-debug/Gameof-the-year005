//! Messages between client and server, their encoding and version
//! (docs/plan/INTERFACES.md section 3).
//!
//! The first reliable message each way is an [`Opening`] (client) and a [`Reply`]
//! (server). Their layout never changes, so every version can tell every other version
//! why it can't play. Everything after that is a [`ClientMessage`] or [`ServerMessage`].
//!
//! `encode` and `decode` hold every message to its channel, its largest size and the
//! limits of its lists. Whether a wish is allowed in the game is the world's decision.

mod client;
mod inbox;
mod kinds;
mod opening;
mod server;
mod snapshot;

pub use client::{ClientMessage, Move, Token, LAST_MOVES, MOST_COMMANDS};
pub use inbox::MoveInbox;
pub use kinds::{Channel, Kind, Unfit, LARGEST_LOSSY};
pub use opening::{NotOurs, Opening, Reply};
pub use server::{
    Answer, Answered, Blob, Body, CartSeen, CartTrip, Mount, MountPlace, Moving, OwnBody, Placed, Ride, RouteSeen,
    ServerMessage, Shape, MOST_SLOTS,
};
pub use snapshot::{SnapshotError, SnapshotParts, LARGEST_SNAPSHOT, MOST_PARTS, PART_BYTES};

/// Goes up with every change to a message. Both sides must have the same.
pub const PROTOCOL: u16 = 2;

/// No name of a player is longer, in bytes.
pub const LONGEST_NAME: usize = 64;
/// No line has more points, its ends included.
pub const MOST_POINTS: usize = 256;

#[cfg(test)]
mod tests;
