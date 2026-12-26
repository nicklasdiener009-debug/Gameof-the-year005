//! What the person who runs the server reads, on the standard error output. A thread of its own
//! writes it: whoever should read along may have stopped, and then every write waits for ever.

use std::io::Write;
use std::sync::mpsc::{sync_channel, Receiver, SyncSender};
use std::sync::OnceLock;
use std::time::Duration;

/// So many lines wait. When nobody reads them, the next ones are lost, not the world.
const LINES: usize = 1000;
/// So long the end of the program waits for them.
const LAST_WORDS: Duration = Duration::from_secs(1);

enum Line {
    Text(String),
    /// Tells when everything before it is written.
    Mark(SyncSender<()>),
}

fn write(lines: Receiver<Line>, mut out: impl Write) {
    for line in lines {
        match line {
            // Whoever read along may be gone. The world goes on.
            Line::Text(text) => _ = writeln!(out, "{text}"),
            Line::Mark(done) => _ = done.try_send(()),
        }
    }
}

fn start(out: impl Write + Send + 'static) -> Option<SyncSender<Line>> {
    let (lines, read) = sync_channel(LINES);
    std::thread::Builder::new().name("ff-say".into()).spawn(move || write(read, out)).ok().map(|_| lines)
}

fn lines() -> Option<&'static SyncSender<Line>> {
    static LINES: OnceLock<Option<SyncSender<Line>>> = OnceLock::new();
    LINES.get_or_init(|| start(std::io::stderr())).as_ref()
}

fn wait(lines: &SyncSender<Line>) {
    let (done, written) = sync_channel(1);
    if lines.try_send(Line::Mark(done)).is_ok() {
        let _ = written.recv_timeout(LAST_WORDS);
    }
}

/// Never waits. Never a token, never a message as a whole.
pub(crate) fn say(text: &str) {
    if let Some(lines) = lines() {
        let _ = lines.try_send(Line::Text(text.into()));
    }
}

/// Before the program ends: waits a moment until everything is written.
pub(crate) fn said() {
    if let Some(lines) = lines() {
        wait(lines);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::{Arc, Mutex};
    use std::time::Instant;

    /// Like a pipe that is full because nobody reads it.
    struct Stuck;

    impl Write for Stuck {
        fn write(&mut self, _: &[u8]) -> std::io::Result<usize> {
            loop {
                std::thread::park();
            }
        }
        fn flush(&mut self) -> std::io::Result<()> {
            Ok(())
        }
    }

    #[derive(Clone, Default)]
    struct Read(Arc<Mutex<Vec<u8>>>);

    impl Write for Read {
        fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
            self.0.lock().unwrap().write(bytes)
        }
        fn flush(&mut self) -> std::io::Result<()> {
            Ok(())
        }
    }

    #[test]
    fn nobody_waits_for_a_reader_who_is_gone() {
        let lines = start(Stuck).unwrap();
        let begun = Instant::now();
        for n in 0..10 * LINES {
            let _ = lines.try_send(Line::Text(n.to_string()));
        }
        wait(&lines);
        assert!(begun.elapsed() < LAST_WORDS * 5);
    }

    #[test]
    fn the_last_words_are_written() {
        let read = Read::default();
        let lines = start(read.clone()).unwrap();
        (0..500).for_each(|n| lines.try_send(Line::Text(n.to_string())).unwrap());
        wait(&lines);
        let text = String::from_utf8(read.0.lock().unwrap().clone()).unwrap();
        assert!(text.lines().eq((0..500).map(|n| n.to_string())));
    }
}
