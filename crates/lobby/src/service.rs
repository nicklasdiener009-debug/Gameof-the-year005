//! The lobby on the network. A message is the key of the asking world, then a
//! [`LobbyRequest`]; the answer is a [`LobbyAnswer`], in the same order. It also keeps the
//! ledger of the trips between worlds, which both ends of a raid have to reach.

use crate::Book;
use ff_base::Wire;
use ff_ledger::{Asker, Ledger};
use ff_net::{Channel, ConnectionId, Event, Listener};
use ff_protocol::{LineState, LobbyAnswer, LobbyRequest, Visitor, MOST_LINES};
use std::collections::BTreeMap;
use std::io;
use std::path::Path;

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

/// Opens the ledger in `folder`, or starts an empty one. `number` is used only for that.
pub fn open_ledger(folder: &Path, number: u64) -> Result<Ledger, String> {
    let copies = ["a", "b"].map(|c| folder.join("ledger").join(c));
    let disks = copies.each_ref().map(|c| c.as_path());
    if copies.iter().all(|c| !c.join("ledger.log").exists()) {
        for copy in &copies {
            std::fs::create_dir_all(copy).map_err(|e| format!("{}: {e}", copy.display()))?;
        }
        Ledger::create(disks, number).map_err(|e| format!("the ledger: {e}"))?;
    }
    let (ledger, repaired) = Ledger::open(disks).map_err(|e| format!("the ledger: {e}"))?;
    if repaired != Default::default() {
        eprintln!("the ledger was mended: {repaired:?}");
    }
    Ok(ledger)
}

/// Answers everything that has come in. A message that is no request, or has an unknown
/// key, ends its connection.
/// After an error the ledger answers nobody any more: whoever runs the lobby stops it and
/// starts it again.
pub fn step(
    book: &mut Book,
    ledger: &mut Ledger,
    keys: &BTreeMap<Key, u64>,
    listener: &mut Listener,
    now: u64,
) -> io::Result<()> {
    for (id, event) in listener.poll() {
        let Event::Message { channel: Channel::Reliable, bytes } = event else { continue };
        if answer(book, ledger, keys, listener, now, id, &bytes)?.is_none() {
            listener.disconnect(id);
        }
    }
    Ok(())
}

fn visitors(book: &Book, ledger: &Ledger, host: u64) -> Vec<Visitor> {
    let open = ledger.book().lines().filter(|l| l.host == host && l.state == LineState::Open {});
    let one = |l: &ff_protocol::Line| {
        let crossing = book.crossing(l.trip);
        Visitor {
            trip: l.trip,
            raid: crossing.map_or(0, |c| c.raid),
            name: crossing.map_or_else(|| l.player.clone(), |c| c.name.clone()),
            ticket: crossing.map_or([0; 32], |c| c.ticket),
            content: l.content,
            goods: l.brought.clone(),
        }
    };
    open.take(MOST_LINES).map(one).collect()
}

fn answer(
    book: &mut Book,
    ledger: &mut Ledger,
    keys: &BTreeMap<Key, u64>,
    listener: &mut Listener,
    now: u64,
    id: ConnectionId,
    bytes: &[u8],
) -> io::Result<Option<()>> {
    let Some((world, request)) = bytes
        .split_first_chunk::<32>()
        .and_then(|(key, rest)| Some((*keys.get(key)?, LobbyRequest::from_bytes(rest).ok()?)))
    else {
        return Ok(None);
    };
    listener.admit(id, None);
    let answer = match request {
        LobbyRequest::Visitors {} => LobbyAnswer::Visitors { list: visitors(book, ledger, world) },
        LobbyRequest::Ledger { request } => {
            LobbyAnswer::Ledger { answer: ledger.handle(Asker::World { id: world }, &request)? }
        }
        other => book.ask(now, world, other),
    };
    Ok(listener.send(id, Channel::Reliable, answer.to_bytes()).ok())
}
