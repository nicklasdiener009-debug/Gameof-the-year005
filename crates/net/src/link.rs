//! What both sides share: one connection, seen from the simulation (`Handle`) and from
//! the network thread (`run`).

use crate::limits::Allowance;
use crate::{Channel, Event, Fault, Limits, Reason, SendError, LARGEST_LOSSY};
use quinn::{ConnectionError, ReadError, ReadExactError};
use std::future::pending;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use tokio::sync::{mpsc, oneshot, OwnedSemaphorePermit, Semaphore};
use tokio::time::{sleep, timeout};

/// Counted for each message on top of its bytes, so that empty ones aren't free.
pub(crate) const OVERHEAD: usize = 64;
/// Lossy messages that wait for the network thread, a matter of microseconds.
const LOSSY_WAITING: usize = 256;

/// The simulation's end. Dropping it says goodbye: what is waiting is still delivered.
pub(crate) struct Handle {
    reliable: mpsc::UnboundedSender<Vec<u8>>,
    lossy: mpsc::Sender<Vec<u8>>,
    waiting: Arc<AtomicUsize>,
    /// Used to cut the connection at once.
    cut: Option<oneshot::Sender<Fault>>,
    largest: usize,
    queue: usize,
}

/// The network thread's end.
pub(crate) struct Ends {
    reliable: mpsc::UnboundedReceiver<Vec<u8>>,
    lossy: mpsc::Receiver<Vec<u8>>,
    waiting: Arc<AtomicUsize>,
    cut: oneshot::Receiver<Fault>,
}

/// Something for `poll`, with the room it takes up until then.
pub(crate) type Queued = (Event, Option<OwnedSemaphorePermit>);

pub(crate) fn handle(limits: &Limits) -> (Handle, Ends) {
    let (reliable, reliable_out) = mpsc::unbounded_channel();
    let (lossy, lossy_out) = mpsc::channel(LOSSY_WAITING);
    let (cut, cut_out) = oneshot::channel();
    let waiting = Arc::new(AtomicUsize::new(0));
    let queue = limits.queue_out.max(limits.largest_out + OVERHEAD);
    let largest = limits.largest_out.min(u32::MAX as usize);
    let ends = Ends { reliable: reliable_out, lossy: lossy_out, waiting: waiting.clone(), cut: cut_out };
    (Handle { reliable, lossy, waiting, cut: Some(cut), largest, queue }, ends)
}

impl Handle {
    /// Bytes that wait to be sent.
    pub fn waiting(&self) -> usize {
        self.waiting.load(Ordering::Relaxed)
    }

    pub fn send(&mut self, channel: Channel, bytes: Vec<u8>) -> Result<(), SendError> {
        match channel {
            Channel::Lossy if bytes.len() > LARGEST_LOSSY => Err(SendError::TooLarge),
            Channel::Lossy => match self.lossy.try_send(bytes) {
                Err(mpsc::error::TrySendError::Closed(_)) => Err(SendError::Gone),
                _ => Ok(()),
            },
            Channel::Reliable if bytes.len() > self.largest => Err(SendError::TooLarge),
            Channel::Reliable => {
                let Some(cut) = self.cut.take() else { return Err(SendError::Gone) };
                let cost = bytes.len() + OVERHEAD;
                if self.waiting.fetch_add(cost, Ordering::Relaxed) + cost > self.queue {
                    let _ = cut.send(Fault::NotReading);
                    return Err(SendError::Gone);
                }
                self.cut = Some(cut);
                self.reliable.send(bytes).map_err(|_| SendError::Gone)
            }
        }
    }
}

/// Resolves when this side wants the connection to end. The simulation dropped its end:
/// say goodbye, but not for ever.
pub(crate) async fn cut(cut: oneshot::Receiver<Fault>, leaving: &AtomicBool, limits: &Limits) -> Reason {
    match cut.await {
        Ok(fault) => Reason::TheirFault(fault),
        Err(_) => {
            leaving.store(true, Ordering::Relaxed);
            sleep(limits.goodbye).await;
            Reason::ByUs
        }
    }
}

impl Ends {
    /// Takes out what `cut` needs.
    pub fn split(self) -> (oneshot::Receiver<Fault>, Lines) {
        (self.cut, Lines { reliable: self.reliable, lossy: self.lossy, waiting: self.waiting })
    }
}

pub(crate) struct Lines {
    pub reliable: mpsc::UnboundedReceiver<Vec<u8>>,
    pub lossy: mpsc::Receiver<Vec<u8>>,
    pub waiting: Arc<AtomicUsize>,
}

/// Carries messages both ways until the connection ends, and says why it did.
/// `ended` comes from `cut`; `first` is the time for the first reliable message.
pub(crate) async fn run(
    connection: &quinn::Connection,
    lines: Lines,
    ended: impl std::future::Future<Output = Reason>,
    leaving: &AtomicBool,
    first: Option<Duration>,
    limits: &Limits,
    events: &(dyn Fn(Queued) + Send + Sync),
) -> Reason {
    let Lines { reliable, lossy, waiting } = lines;
    let size = inbox_size(limits);
    let inbox = Inbox {
        events,
        room: Arc::new(Semaphore::new(size)),
        size,
        allowance: Mutex::new(Allowance::new(limits, Instant::now())),
        spoke: AtomicBool::new(false),
    };
    let reason = tokio::select! {
        r = ended => r,
        r = read_reliable(connection, &inbox, limits.largest_in) => r,
        r = read_lossy(connection, &inbox) => r,
        r = write_reliable(connection, reliable, &waiting, limits.stuck) => r,
        r = write_lossy(connection, lossy) => r,
        r = stays_silent(&inbox, first) => r,
    };
    connection.close(code(reason).into(), reason.to_string().as_bytes());
    in_the_end(reason, leaving.load(Ordering::Relaxed))
}

/// Room for messages that wait for `poll`.
pub(crate) fn inbox_size(limits: &Limits) -> usize {
    limits.queue_in.max(limits.largest_in + OVERHEAD).min(Semaphore::MAX_PERMITS.min(u32::MAX as usize))
}

/// How this side tells the other one why it ends the connection.
pub(crate) fn code(reason: Reason) -> u8 {
    match reason {
        Reason::TheirFault(Fault::NotReading) => 1,
        Reason::TheirFault(Fault::TooFast) => 2,
        Reason::TheirFault(Fault::BrokeRules) => 3,
        // The time for the goodbye was over, so something may be missing.
        Reason::ByUs => 4,
        _ => 0,
    }
}

/// What a `code` of the other side means here.
pub(crate) fn told(code: u64) -> Reason {
    match code {
        0 => Reason::ByThem,
        1 => Reason::OurFault(Fault::NotReading),
        2 => Reason::OurFault(Fault::TooFast),
        3 => Reason::OurFault(Fault::BrokeRules),
        _ => Reason::Lost,
    }
}

/// What the game hears. `leaving`: this side had said goodbye.
pub(crate) fn in_the_end(reason: Reason, leaving: bool) -> Reason {
    match reason {
        // It answered our goodbye.
        Reason::ByThem if leaving => Reason::ByUs,
        other => other,
    }
}

pub(crate) fn why(error: &ConnectionError) -> Reason {
    match error {
        ConnectionError::TimedOut => Reason::Silent,
        ConnectionError::LocallyClosed => Reason::ByUs,
        ConnectionError::ApplicationClosed(close) => told(close.error_code.into_inner()),
        ConnectionError::ConnectionClosed(close)
            if close.error_code == quinn::TransportErrorCode::CONNECTION_REFUSED =>
        {
            Reason::Refused
        }
        _ => Reason::Lost,
    }
}

struct Inbox<'a> {
    events: &'a (dyn Fn(Queued) + Send + Sync),
    room: Arc<Semaphore>,
    size: usize,
    allowance: Mutex<Allowance>,
    /// A whole reliable message has come.
    spoke: AtomicBool,
}

impl Inbox<'_> {
    fn allows(&self, bytes: usize) -> bool {
        self.allowance.lock().is_ok_and(|mut a| a.take(bytes + OVERHEAD, Instant::now()))
    }

    fn permits(&self, bytes: usize) -> u32 {
        (bytes + OVERHEAD).min(self.size) as u32
    }

    fn put(&self, channel: Channel, bytes: Vec<u8>, room: OwnedSemaphorePermit) {
        (self.events)((Event::Message { channel, bytes }, Some(room)));
    }
}

async fn stays_silent(inbox: &Inbox<'_>, first: Option<Duration>) -> Reason {
    if let Some(time) = first {
        sleep(time).await;
        if !inbox.spoke.load(Ordering::Relaxed) {
            return Reason::Silent;
        }
    }
    pending().await
}

/// Each message: its length as 4 bytes, low byte first, then its bytes.
async fn read_reliable(connection: &quinn::Connection, inbox: &Inbox<'_>, largest: usize) -> Reason {
    let mut stream = match connection.accept_uni().await {
        Ok(stream) => stream,
        Err(e) => return why(&e),
    };
    loop {
        let mut head = [0; 4];
        match stream.read_exact(&mut head).await {
            Ok(()) => {}
            Err(ReadExactError::FinishedEarly(0)) => return Reason::ByThem,
            Err(ReadExactError::ReadError(ReadError::ConnectionLost(e))) => return why(&e),
            Err(_) => return Reason::TheirFault(Fault::BrokeRules),
        }
        let length = u32::from_le_bytes(head) as usize;
        if length > largest {
            return Reason::TheirFault(Fault::BrokeRules);
        }
        if !inbox.allows(length) {
            return Reason::TheirFault(Fault::TooFast);
        }
        // When nobody polls, this waits, and soon the other side has to wait too.
        let Ok(room) = inbox.room.clone().acquire_many_owned(inbox.permits(length)).await else {
            return Reason::Lost;
        };
        let mut bytes = Vec::with_capacity(length.min(64 << 10));
        while bytes.len() < length {
            match stream.read_chunk(length - bytes.len(), true).await {
                Ok(Some(chunk)) => bytes.extend_from_slice(&chunk.bytes),
                Err(ReadError::ConnectionLost(e)) => return why(&e),
                _ => return Reason::TheirFault(Fault::BrokeRules),
            }
        }
        inbox.spoke.store(true, Ordering::Relaxed);
        inbox.put(Channel::Reliable, bytes, room);
    }
}

async fn read_lossy(connection: &quinn::Connection, inbox: &Inbox<'_>) -> Reason {
    // On an error the reliable side ends the connection, after it has read everything.
    while let Ok(bytes) = connection.read_datagram().await {
        if bytes.len() > LARGEST_LOSSY {
            return Reason::TheirFault(Fault::BrokeRules);
        }
        if !inbox.allows(bytes.len()) {
            return Reason::TheirFault(Fault::TooFast);
        }
        if let Ok(room) = inbox.room.clone().try_acquire_many_owned(inbox.permits(bytes.len())) {
            inbox.put(Channel::Lossy, bytes.to_vec(), room);
        }
    }
    pending().await
}

async fn write_reliable(
    connection: &quinn::Connection,
    mut queue: mpsc::UnboundedReceiver<Vec<u8>>,
    waiting: &AtomicUsize,
    stuck: Duration,
) -> Reason {
    let Ok(mut stream) = connection.open_uni().await else { return pending().await };
    while let Some(bytes) = queue.recv().await {
        let head = (bytes.len() as u32).to_le_bytes();
        for mut rest in [&head[..], &bytes] {
            while !rest.is_empty() {
                match timeout(stuck, stream.write(rest)).await {
                    Ok(Ok(n)) => rest = &rest[n..],
                    Err(_) => return Reason::TheirFault(Fault::NotReading),
                    // The reading side knows why, unless the other side only closed this stream.
                    Ok(Err(_)) if connection.close_reason().is_some() => return pending().await,
                    Ok(Err(_)) => return Reason::TheirFault(Fault::BrokeRules),
                }
            }
        }
        waiting.fetch_sub(bytes.len() + OVERHEAD, Ordering::Relaxed);
    }
    // The end of the stream is the goodbye. The other side reads up to it, then closes.
    let _ = stream.finish();
    pending().await
}

async fn write_lossy(connection: &quinn::Connection, mut queue: mpsc::Receiver<Vec<u8>>) -> Reason {
    while let Some(bytes) = queue.recv().await {
        // An error means: it doesn't fit now, or the connection is over. Both may happen.
        let _ = connection.send_datagram(bytes.into());
    }
    pending().await
}
