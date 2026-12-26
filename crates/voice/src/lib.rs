//! Voices between players: from the microphone to small pieces for the network, and back to sound,
//! also when some of the pieces get lost, come late or in the wrong order. It knows no network, no
//! engine and no clock: whoever uses it hands over what came and asks how much is still to be played.

mod mouth;
mod opus;
mod throat;

pub use mouth::Mouth;
pub use throat::Throat;

/// Samples a second, one channel, on both sides.
pub const RATE: usize = 48_000;
/// 40 ms, the length of one piece.
pub const PIECE: usize = RATE / 25;
/// No piece has more bytes. `ff_protocol::MOST_VOICE_BYTES` is the same.
pub const MOST_BYTES: usize = 160;
