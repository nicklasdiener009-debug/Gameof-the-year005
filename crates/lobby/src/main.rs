//! `ff-lobby DIR [ADDRESS]`. DIR holds `worlds`, one line `WORLD KEY` for each world that may
//! ask (a server prints its line when it starts), `identity`, which is made at the first
//! start, and `ledger`, the trips between the worlds. The first line of the standard output
//! is `ready ADDRESS#FINGERPRINT`.

use ff_lobby::{service, Book};
use ff_net::{Identity, Limits, Listener};
use std::path::Path;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

fn main() {
    if let Err(why) = run() {
        eprintln!("ff-lobby: {why}");
        std::process::exit(2);
    }
}

fn run() -> Result<(), String> {
    let words: Vec<String> = std::env::args().skip(1).collect();
    let folder = Path::new(words.first().ok_or("use: ff-lobby DIR [ADDRESS]")?);
    let address = words.get(1).map_or("127.0.0.1:0", String::as_str);
    let address = address.parse().map_err(|_| format!("no address: {address}"))?;
    let worlds = folder.join("worlds");
    let read = || {
        let text = std::fs::read_to_string(&worlds).map_err(|e| format!("{}: {e}", worlds.display()))?;
        service::read_keys(&text)
    };
    let mut keys = read()?;
    let identity = identity(&folder.join("identity"))?;
    let mut listener = Listener::open(address, &identity, Limits::server()).map_err(|e| e.to_string())?;
    println!("ready {}#{}", listener.address(), identity.fingerprint());
    let mut book = Book::default();
    let started = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default();
    let mut ledger = service::open_ledger(folder, started.as_nanos() as u64)?;
    let mut ticks = 0u32;
    loop {
        let now = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs();
        // A world that is new is written into `worlds` while the lobby runs.
        ticks += 1;
        if ticks.is_multiple_of(50) {
            keys = read().unwrap_or(keys);
        }
        service::step(&mut book, &mut ledger, &keys, &mut listener, now).map_err(|e| format!("the ledger: {e}"))?;
        if !listener.is_open() {
            let _ = listener.reopen();
        }
        std::thread::sleep(Duration::from_millis(100));
    }
}

/// Worlds know the lobby by it, so a damaged one is an error and never replaced in silence.
fn identity(path: &Path) -> Result<Identity, String> {
    let wrong = |e: std::io::Error| format!("{}: {e}", path.display());
    match std::fs::read(path) {
        Ok(bytes) => Identity::from_secret_bytes(&bytes).map_err(|_| format!("{} is damaged", path.display())),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => {
            let identity = Identity::new().map_err(wrong)?;
            std::fs::write(path, identity.to_secret_bytes()).map_err(wrong)?;
            Ok(identity)
        }
        Err(e) => Err(wrong(e)),
    }
}
