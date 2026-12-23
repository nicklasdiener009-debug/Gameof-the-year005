//! The lobby on the network. A message is the key of the asking world, then a
//! [`LobbyRequest`]; the answer is a [`LobbyAnswer`], in the same order.

use crate::Book;
use ff_base::Wire;
use ff_net::{Channel, ConnectionId, Event, Listener};
use ff_protocol::LobbyRequest;
use std::collections::BTreeMap;

pub type Key = [u8; 32];

/// Reads lines of `WORLD KEY`, the key as 64 hex digits. Empty lines and `#` are skipped.
pub fn read_keys(text: &str) -> Result<BTreeMap<Key, u64>, String> {
    let mut keys = BTreeMap::new();
    for (i, line) in text.lines().enumerate() {
        let line = line.trim();
        if line.is_empty() || line.starts_with('#') {
            continue;
        }
        let wrong = || format!("line {} is not `WORLD KEY`", i + 1);
        let (world, hex) = line.split_once(' ').ok_or_else(wrong)?;
        let hex = hex.trim().as_bytes();
        let mut key = [0; 32];
        if hex.len() != 64 {
            return Err(wrong());
        }
        for (byte, pair) in key.iter_mut().zip(hex.chunks(2)) {
            let pair = std::str::from_utf8(pair).map_err(|_| wrong())?;
            *byte = u8::from_str_radix(pair, 16).map_err(|_| wrong())?;
        }
        keys.insert(key, world.parse().map_err(|_| wrong())?);
    }
    Ok(keys)
}

/// Answers everything that has come in. A message that is no request, or has an unknown
/// key, ends its connection.
pub fn step(book: &mut Book, keys: &BTreeMap<Key, u64>, listener: &mut Listener, now: u64) {
    for (id, event) in listener.poll() {
        let Event::Message { channel: Channel::Reliable, bytes } = event else { continue };
        if answer(book, keys, listener, now, id, &bytes).is_none() {
            listener.disconnect(id);
        }
    }
}

fn answer(
    book: &mut Book,
    keys: &BTreeMap<Key, u64>,
    listener: &mut Listener,
    now: u64,
    id: ConnectionId,
    bytes: &[u8],
) -> Option<()> {
    let (key, rest) = bytes.split_first_chunk::<32>()?;
    let world = *keys.get(key)?;
    let request = LobbyRequest::from_bytes(rest).ok()?;
    listener.admit(id, None);
    listener.send(id, Channel::Reliable, book.ask(now, world, request).to_bytes()).ok()
}
