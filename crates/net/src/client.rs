use crate::identity::{client_config, random};
use crate::link::{self, Ends, Handle, Queued};
use crate::{Channel, Event, Fingerprint, Limits, Reason, SendError};
use quinn::{ClientConfig, Endpoint};
use std::io;
use std::net::{Ipv4Addr, Ipv6Addr, SocketAddr};
use std::pin::pin;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc;
use std::thread::JoinHandle;
use std::time::{Duration, Instant};
use tokio::time::{sleep, timeout};

/// About how long to wait after the first refusal, and at most.
pub(crate) const FIRST_WAIT: Duration = Duration::from_millis(200);
pub(crate) const LONGEST_WAIT: Duration = Duration::from_secs(2);

/// The client's side. Dropping it says goodbye in the background; `close` also waits for
/// that, which is needed before the program ends. To come back, open a new one.
pub struct Connection {
    handle: Option<Handle>,
    events: mpsc::Receiver<Queued>,
    thread: Option<JoinHandle<()>>,
}

impl Connection {
    /// Starts to connect and returns at once. `poll` tells how it went. Messages may be
    /// sent right away; they wait for the connection.
    pub fn open(server: SocketAddr, expected: Fingerprint, limits: Limits) -> io::Result<Self> {
        #[cfg(any(test, feature = "relay"))]
        if let Some((handle, events)) = crate::clockwork::dial(server, expected, &limits) {
            return Ok(Self { handle: Some(handle), events, thread: None });
        }
        let (mut config, wrong) = client_config(expected)?;
        config.transport_config(limits.transport());
        let runtime = tokio::runtime::Builder::new_current_thread().enable_all().build()?;
        let inside = runtime.enter();
        let from: SocketAddr =
            if server.is_ipv4() { (Ipv4Addr::UNSPECIFIED, 0).into() } else { (Ipv6Addr::UNSPECIFIED, 0).into() };
        let endpoint = Endpoint::client(from)?;
        drop(inside);
        let (handle, ends) = link::handle(&limits);
        let (send, events) = mpsc::channel();
        let thread = std::thread::Builder::new().name("ff-net".into()).spawn(move || {
            runtime.block_on(async {
                let reason = attend(&endpoint, server, config, ends, &limits, &|queued| {
                    let _ = send.send(queued);
                })
                .await;
                let reason = if wrong.load(Ordering::Relaxed) { Reason::WrongServer } else { reason };
                let _ = send.send((Event::Disconnected { reason }, None));
                let _ = timeout(limits.goodbye, endpoint.wait_idle()).await;
            });
        })?;
        Ok(Self { handle: Some(handle), events, thread: Some(thread) })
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

async fn attend(
    endpoint: &Endpoint,
    server: SocketAddr,
    config: ClientConfig,
    ends: Ends,
    limits: &Limits,
    events: &(dyn Fn(Queued) + Send + Sync),
) -> Reason {
    let leaving = AtomicBool::new(false);
    let (cut, lines) = ends.split();
    let mut ended = pin!(link::cut(cut, &leaving, limits));
    let (start, mut wait) = (Instant::now(), FIRST_WAIT);
    let connection = loop {
        // The name is not checked: the fingerprint is.
        let Ok(connecting) = endpoint.connect_with(config.clone(), server, "server") else { return Reason::Lost };
        let why = tokio::select! {
            reason = &mut ended => return reason,
            done = timeout(limits.silence.min(limits.answer), connecting) => match done {
                Ok(Ok(connection)) => break connection,
                Ok(Err(e)) => link::why(&e),
                Err(_) => Reason::Silent,
            },
        };
        // Between a half and one and a half times, so that a crowd doesn't come back as one.
        let pause = wait / 2 + wait.mul_f64(random());
        if why != Reason::Refused || start.elapsed() + pause > limits.try_again {
            return why;
        }
        tokio::select! {
            reason = &mut ended => return reason,
            () = sleep(pause) => wait = (wait * 2).min(LONGEST_WAIT),
        }
    };
    events((Event::Connected, None));
    link::run(&connection, lines, ended, &leaving, None, limits, events).await
}
