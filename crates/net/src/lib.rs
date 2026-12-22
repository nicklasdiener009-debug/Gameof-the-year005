//! Encrypted channels between one server and its clients, over UDP (QUIC).
//!
//! The simulation never waits for the network: a thread of its own does all of it, and
//! the calls here only put things into queues or take them out. All queues are bounded.
//! Whoever doesn't read, or sends too fast, loses the connection, not the server's memory.
//!
//! - **Reliable** messages arrive once and in order, up to [`Limits::largest_in`].
//! - **Lossy** messages arrive soon or never, up to [`LARGEST_LOSSY`] bytes.
//!
//! The client knows the server by the [`Fingerprint`] that is given beside the address,
//! so nobody in between can read or change anything.

#[cfg(any(test, feature = "relay"))]
extern crate self as ff_net;
#[cfg(any(test, feature = "relay"))]
#[path = "../tests/common/mod.rs"]
pub mod relay;
#[cfg(any(test, feature = "relay"))]
pub mod clockwork;

mod client;
mod identity;
mod limits;
mod link;
mod listener;

pub use client::Connection;
pub use ff_protocol::{Channel, LARGEST_LOSSY};
pub use identity::{BadIdentity, Fingerprint, Identity};
pub use limits::Limits;
pub use listener::{ConnectionId, Listener};

/// What happened on a connection. First `Connected`, then messages, and once, at the
/// end, `Disconnected`. A client that never got through has only the last.
#[derive(Clone, PartialEq, Eq)]
pub enum Event {
    Connected,
    Message { channel: Channel, bytes: Vec<u8> },
    Disconnected { reason: Reason },
}

/// Messages carry the proof of who a player is, so what is in them never gets into a log.
impl std::fmt::Debug for Event {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Event::Connected => f.write_str("Connected"),
            Event::Message { channel, bytes } => write!(f, "Message({channel:?}, {} bytes)", bytes.len()),
            Event::Disconnected { reason } => write!(f, "Disconnected({reason:?})"),
        }
    }
}

/// Why a connection ended.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Reason {
    /// This side ended it.
    ByUs,
    /// The other side ended it. Everything it had sent before has arrived.
    ByThem,
    /// The other side broke a rule, and this side ended it.
    TheirFault(Fault),
    /// The other side says that we broke a rule.
    OurFault(Fault),
    /// Nothing was heard for `Limits::silence`, or nobody answered at all, or a client sent
    /// no complete message within `Limits::first_message`.
    Silent,
    /// The server's fingerprint is not the expected one.
    WrongServer,
    /// The server has no room for newcomers, or none for more connections from this address.
    Refused,
    /// The connection broke in another way.
    Lost,
}

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Fault {
    /// Too much was waiting to be sent to it, or for too long.
    NotReading,
    /// It sent more than `Limits` allow.
    TooFast,
    /// A message too large, or bytes that this crate never sends.
    BrokeRules,
}

impl std::fmt::Display for Reason {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(match self {
            Reason::ByUs => "we ended the connection",
            Reason::ByThem => "the other side ended the connection",
            Reason::TheirFault(Fault::NotReading) => "the other side was too slow to receive",
            Reason::TheirFault(Fault::TooFast) => "the other side sent too much",
            Reason::TheirFault(Fault::BrokeRules) => "the other side sent something that is not allowed",
            Reason::OurFault(Fault::NotReading) => "we were too slow to receive",
            Reason::OurFault(Fault::TooFast) => "we sent too much",
            Reason::OurFault(Fault::BrokeRules) => "we sent something that is not allowed",
            Reason::Silent => "the other side does not answer",
            Reason::WrongServer => "this is not the expected server: its fingerprint differs",
            Reason::Refused => "the server is full or takes no more connections from here",
            Reason::Lost => "the connection broke",
        })
    }
}

/// Why a message was not taken.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum SendError {
    /// The connection is over. `Disconnected` says why.
    Gone,
    /// Larger than `Limits::largest_out` or `LARGEST_LOSSY`. The connection goes on.
    TooLarge,
}

impl std::fmt::Display for SendError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(match self {
            SendError::Gone => "the connection is over",
            SendError::TooLarge => "the message is too large",
        })
    }
}

impl std::error::Error for SendError {}
