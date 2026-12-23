use crate::identity::{client_config, random};
use crate::link::{self, Handle, Queued};
use crate::{Channel, Event, Fingerprint, Limits, Reason, SendError};
use quinn::{ClientConfig, Endpoint};
use std::io;
use std::net::{Ipv4Addr, Ipv6Addr, SocketAddr};
use std::pin::pin;
use std::sync::atomic::{AtomicBool, AtomicUsize, Ordering};
use std::sync::{mpsc, Arc};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};
use tokio::time::{sleep, timeout};

/// About how long to wait after the first refusal, and at most.
pub(crate) const FIRST_WAIT: Duration = Duration::from_millis(200);
pub(crate) const LONGEST_WAIT: Duration = Duration::from_secs(2);
/// So long after one address the next is tried, too. Most answers are there by then.
const NEXT_ROAD: Duration = Duration::from_millis(200);

/// The client's side. Dropping it says goodbye in the background; `close` also waits for
/// that, which is needed before the program ends. To come back, open a new one.
pub struct Connection {
    handle: Option<Handle>,
    events: mpsc::Receiver<Queued>,
    thread: Option<JoinHandle<()>>,
    /// Which of the addresses answered. Counts once the connection stands.
    reached: Arc<AtomicUsize>,
}

/// One way to the server. Each has a socket of its own.
struct Road {
    endpoint: Endpoint,
    server: SocketAddr,
    config: ClientConfig,
    /// Somebody else answered there.
    wrong: Arc<AtomicBool>,
}

impl Road {
    fn new(server: SocketAddr, expected: Fingerprint, limits: &Limits) -> io::Result<Self> {
        let (mut config, wrong) = client_config(expected)?;
        config.transport_config(limits.transport());
        let from: SocketAddr =
            if server.is_ipv4() { (Ipv4Addr::UNSPECIFIED, 0).into() } else { (Ipv6Addr::UNSPECIFIED, 0).into() };
        Ok(Self { endpoint: Endpoint::client(from)?, server, config, wrong })
    }

    fn why(&self, reason: Reason) -> Reason {
        if self.wrong.load(Ordering::Relaxed) {
            Reason::WrongServer
        } else {
            reason
        }
    }
}

impl Connection {
    /// Starts to connect and returns at once. `poll` tells how it went. Messages may be
    /// sent right away; they wait for the connection.
    pub fn open(server: SocketAddr, expected: Fingerprint, limits: Limits) -> io::Result<Self> {
        Self::open_any(&[server], expected, limits)
    }

    /// The same for a server that may be found at several addresses, of which some lead nowhere from
    /// here. All are tried, each a moment after the one before, and the first that answers counts.
    pub fn open_any(servers: &[SocketAddr], expected: Fingerprint, limits: Limits) -> io::Result<Self> {
        let reached = Arc::new(AtomicUsize::new(0));
        #[cfg(any(test, feature = "relay"))]
        for (n, server) in servers.iter().enumerate() {
            if let Some((handle, events)) = crate::clockwork::dial(*server, expected, &limits) {
                reached.store(n, Ordering::Relaxed);
                return Ok(Self { handle: Some(handle), events, thread: None, reached });
            }
        }
        let runtime = tokio::runtime::Builder::new_current_thread().enable_all().build()?;
        let inside = runtime.enter();
        // A computer without IPv6 can still go the other ways.
        let (mut roads, mut wrong) = (vec![], io::Error::other("no address"));
        for (n, server) in servers.iter().enumerate() {
            match Road::new(*server, expected, &limits) {
                Ok(road) => roads.push((n, road)),
                Err(e) => wrong = e,
            }
        }
        drop(inside);
        if roads.is_empty() {
            return Err(wrong);
        }
        let (handle, ends) = link::handle(&limits);
        let (send, events) = mpsc::channel();
        let which = reached.clone();
        let thread = std::thread::Builder::new().name("ff-net".into()).spawn(move || {
            runtime.block_on(async {
                let leaving = AtomicBool::new(false);
                let (cut, lines) = ends.split();
                let mut ended = pin!(link::cut(cut, &leaving, &limits));
                let events = |queued| {
                    let _ = send.send(queued);
                };
                let first = tokio::select! {
                    reason = &mut ended => Err(reason),
                    first = first_of(roads, &limits) => first,
                };
                let (reason, endpoint) = match first {
                    Err(reason) => (reason, None),
                    Ok((n, road, connection)) => {
                        which.store(n, Ordering::Relaxed);
                        events((Event::Connected, None));
                        let reason = link::run(&connection, lines, ended, &leaving, None, &limits, &events).await;
                        (road.why(reason), Some(road.endpoint))
                    }
                };
                let _ = send.send((Event::Disconnected { reason }, None));
                if let Some(endpoint) = endpoint {
                    let _ = timeout(limits.goodbye, endpoint.wait_idle()).await;
                }
            });
        })?;
        Ok(Self { handle: Some(handle), events, thread: Some(thread), reached })
    }

    /// After `Connected`: the place among the addresses of the one that answered.
    pub fn reached(&self) -> usize {
        self.reached.load(Ordering::Relaxed)
    }

    /// Everything that happened since the last call. Never waits.
    pub fn poll(&mut self) -> Vec<Event> {
        // The room for all of them is given back at the end, so this never goes on for ever.
        self.events.try_iter().unzip::<_, _, _, Vec<_>>().0
    }

    /// Puts a message into the queue. Never waits.
    pub fn send(&mut self, channel: Channel, bytes: Vec<u8>) -> Result<(), SendError> {
        self.handle.as_mut().ok_or(SendError::Gone)?.send(channel, bytes)
    }

    /// Ends the connection after everything already sent has been delivered, or after
    /// `Limits::goodbye`. `Disconnected` follows.
    pub fn disconnect(&mut self) {
        self.handle = None;
    }

    /// Says goodbye and waits until that is done, or `Limits::goodbye` is over.
    pub fn close(mut self) {
        let thread = self.thread.take();
        drop(self);
        if let Some(thread) = thread {
            let _ = thread.join();
        }
    }
}

/// The first of the roads on which the right server answers. When none does: why, and it only is
/// `WrongServer` when somebody else answers on every one of them.
async fn first_of(roads: Vec<(usize, Road)>, limits: &Limits) -> Result<(usize, Road, quinn::Connection), Reason> {
    let mut tries = tokio::task::JoinSet::new();
    for (turn, (n, road)) in (0u32..).zip(roads) {
        let limits = limits.clone();
        tries.spawn(async move {
            sleep(NEXT_ROAD * turn).await;
            match dial(&road, &limits).await {
                Ok(connection) => Ok((n, road, connection)),
                Err(reason) => Err(road.why(reason)),
            }
        });
    }
    let mut why = None;
    while let Some(done) = tries.join_next().await {
        match done.unwrap_or(Err(Reason::Lost)) {
            // The others are dropped, and with them their sockets.
            Ok(first) => return Ok(first),
            Err(reason) => why = why.filter(|_| reason == Reason::WrongServer).or(Some(reason)),
        }
    }
    Err(why.unwrap_or(Reason::Lost))
}

async fn dial(road: &Road, limits: &Limits) -> Result<quinn::Connection, Reason> {
    let (start, mut wait) = (Instant::now(), FIRST_WAIT);
    loop {
        // The name is not checked: the fingerprint is.
        let connecting = road.endpoint.connect_with(road.config.clone(), road.server, "server");
        let why = match timeout(limits.silence.min(limits.answer), connecting.map_err(|_| Reason::Lost)?).await {
            Ok(Ok(connection)) => return Ok(connection),
            Ok(Err(e)) => link::why(&e),
            Err(_) => Reason::Silent,
        };
        // Between a half and one and a half times, so that a crowd doesn't come back as one.
        let pause = wait / 2 + wait.mul_f64(random());
        if why != Reason::Refused || start.elapsed() + pause > limits.try_again {
            return Err(why);
        }
        sleep(pause).await;
        wait = (wait * 2).min(LONGEST_WAIT);
    }
}
