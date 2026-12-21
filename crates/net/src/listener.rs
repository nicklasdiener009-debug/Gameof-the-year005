use crate::link::{self, Ends, Handle, Queued};
use crate::{Channel, Event, Identity, Limits, Reason, SendError};
use quinn::{Endpoint, Incoming};
use std::collections::BTreeMap;
use std::io;
use std::net::{IpAddr, SocketAddr};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{mpsc, Arc, Mutex, PoisonError};
use std::thread::JoinHandle;
use tokio::sync::{oneshot, OwnedSemaphorePermit, Semaphore};
use tokio::time::timeout;

/// One connection to this server. Never used twice while the server runs.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Debug)]
pub struct ConnectionId(pub u64);

/// The server's side. Dropping it says goodbye to everybody in the background; `close`
/// also waits for that, which is needed before the program ends.
pub struct Listener {
    clients: BTreeMap<ConnectionId, Handle>,
    events: mpsc::Receiver<News>,
    address: SocketAddr,
    stop: Option<oneshot::Sender<()>>,
    thread: Option<JoinHandle<()>>,
}

enum News {
    New(ConnectionId, Handle),
    Other(ConnectionId, Queued),
}

impl Listener {
    /// Port 0 picks a free one, see `address`.
    pub fn open(address: SocketAddr, identity: &Identity, limits: Limits) -> io::Result<Self> {
        let mut config = identity.server_config()?;
        config.transport_config(limits.transport()).max_incoming(limits.handshakes);
        let runtime = tokio::runtime::Builder::new_current_thread().enable_all().build()?;
        let inside = runtime.enter();
        let endpoint = Endpoint::server(config, address)?;
        drop(inside);
        let address = endpoint.local_addr()?;
        let (send, events) = mpsc::channel();
        let (stop, stopped) = oneshot::channel();
        let door = Door {
            slots: Arc::new(Semaphore::new(limits.connections.min(Semaphore::MAX_PERMITS))),
            handshakes: Arc::new(Semaphore::new(limits.handshakes.min(Semaphore::MAX_PERMITS))),
            from: Arc::default(),
            next: Arc::default(),
            limits: Arc::new(limits),
            events: send,
        };
        let thread = std::thread::Builder::new().name("ff-net".into()).spawn(move || {
            runtime.block_on(door.keep(endpoint, stopped));
        })?;
        Ok(Self { clients: BTreeMap::new(), events, address, stop: Some(stop), thread: Some(thread) })
    }

    pub fn address(&self) -> SocketAddr {
        self.address
    }

    /// Everything that happened since the last call. Never waits. Call it often: a client's
    /// messages wait in a small queue, and its place is only free after `Disconnected`.
    pub fn poll(&mut self) -> Vec<(ConnectionId, Event)> {
        // Room is given back at the end, so one call never takes more than was allowed to
        // wait, however fast the clients send.
        let (mut out, mut rooms) = (Vec::new(), Vec::new());
        while let Ok(news) = self.events.try_recv() {
            match news {
                News::New(id, handle) => {
                    self.clients.insert(id, handle);
                    out.push((id, Event::Connected));
                }
                News::Other(id, (event, room)) => {
                    rooms.push(room);
                    if matches!(event, Event::Disconnected { .. }) {
                        self.clients.remove(&id);
                    } else if !self.clients.contains_key(&id) {
                        continue; // sent before it noticed our `disconnect`
                    }
                    out.push((id, event));
                }
            }
        }
        out
    }

    /// Puts a message into the queue of a client. Never waits.
    pub fn send(&mut self, id: ConnectionId, channel: Channel, bytes: Vec<u8>) -> Result<(), SendError> {
        self.clients.get_mut(&id).ok_or(SendError::Gone)?.send(channel, bytes)
    }

    /// Ends a connection after everything already sent has been delivered, or after
    /// `Limits::goodbye`. No more messages come from it; `Disconnected` still does.
    pub fn disconnect(&mut self, id: ConnectionId) {
        self.clients.remove(&id);
    }

    /// Says goodbye to everybody and waits until that is done, or `Limits::goodbye` is over.
    pub fn close(mut self) {
        let thread = self.thread.take();
        drop(self);
        if let Some(thread) = thread {
            let _ = thread.join();
        }
    }
}

impl Drop for Listener {
    fn drop(&mut self) {
        self.clients.clear();
        if let Some(stop) = self.stop.take() {
            let _ = stop.send(());
        }
    }
}

/// Decides who may come in.
struct Door {
    limits: Arc<Limits>,
    slots: Arc<Semaphore>,
    handshakes: Arc<Semaphore>,
    from: Arc<Mutex<BTreeMap<IpAddr, usize>>>,
    next: Arc<AtomicU64>,
    events: mpsc::Sender<News>,
}

/// One of the places an address has. Given back when dropped.
struct Seat(IpAddr, Arc<Mutex<BTreeMap<IpAddr, usize>>>);

impl Drop for Seat {
    fn drop(&mut self) {
        let mut from = self.1.lock().unwrap_or_else(PoisonError::into_inner);
        if let Some(n) = from.get_mut(&self.0) {
            *n -= 1;
            if *n == 0 {
                from.remove(&self.0);
            }
        }
    }
}

/// Who counts as one address: with IPv6 a home has a whole /64 network.
fn network(ip: IpAddr) -> IpAddr {
    match ip.to_canonical() {
        IpAddr::V6(v6) => IpAddr::V6((u128::from(v6) >> 64 << 64).into()),
        v4 => v4,
    }
}

impl Door {
    async fn keep(self, endpoint: Endpoint, mut stopped: oneshot::Receiver<()>) {
        loop {
            tokio::select! {
                _ = &mut stopped => break,
                incoming = endpoint.accept() => match incoming {
                    Some(incoming) => self.knock(incoming),
                    None => break,
                },
            }
        }
        endpoint.set_server_config(None);
        let goodbye = self.limits.goodbye;
        // A little more than each connection takes for its own goodbye.
        let _ = timeout(goodbye + goodbye / 4, endpoint.wait_idle()).await;
    }

    fn knock(&self, incoming: Incoming) {
        let ip = network(incoming.remote_address().ip());
        let mut from = self.from.lock().unwrap_or_else(PoisonError::into_inner);
        let here = from.get(&ip).copied().unwrap_or(0);
        // The sender of a first packet can be forged. So such packets get only a part of
        // the places; for the others the client must first show that it receives there.
        let busy = self.handshakes.available_permits() <= self.limits.handshakes * 3 / 4;
        if !incoming.remote_address_validated() && (busy || here >= self.limits.per_address.div_ceil(2)) {
            let _ = incoming.retry();
            return;
        }
        let slot = self.slots.clone().try_acquire_owned();
        let handshake = self.handshakes.clone().try_acquire_owned();
        let (Ok(slot), Ok(handshake), true) = (slot, handshake, here < self.limits.per_address) else {
            incoming.refuse();
            return;
        };
        *from.entry(ip).or_default() += 1;
        drop(from);
        let guest = Guest {
            seat: Seat(ip, self.from.clone()),
            slot,
            handshake,
            limits: self.limits.clone(),
            next: self.next.clone(),
            events: self.events.clone(),
        };
        tokio::spawn(guest.serve(incoming));
    }
}

struct Guest {
    seat: Seat,
    slot: OwnedSemaphorePermit,
    handshake: OwnedSemaphorePermit,
    limits: Arc<Limits>,
    next: Arc<AtomicU64>,
    events: mpsc::Sender<News>,
}

impl Guest {
    async fn serve(self, incoming: Incoming) {
        let Ok(connecting) = incoming.accept() else { return };
        let Ok(Ok(connection)) = timeout(self.limits.silence, connecting).await else { return };
        drop(self.handshake);
        let id = ConnectionId(self.next.fetch_add(1, Ordering::Relaxed));
        let (handle, ends) = link::handle(&self.limits);
        let events = self.events;
        let _ = events.send(News::New(id, handle));
        let reason = attend(&connection, ends, &self.limits, &|queued| {
            let _ = events.send(News::Other(id, queued));
        })
        .await;
        drop(self.seat);
        // The slot stays taken until the simulation has seen the end. So clients that come
        // and go can't fill the queue of events.
        let _ = events.send(News::Other(id, (Event::Disconnected { reason }, Some(self.slot))));
    }
}

async fn attend(
    connection: &quinn::Connection,
    ends: Ends,
    limits: &Limits,
    events: &(dyn Fn(Queued) + Send + Sync),
) -> Reason {
    let leaving = AtomicBool::new(false);
    let (cut, lines) = ends.split();
    link::run(connection, lines, link::cut(cut, &leaving, limits), &leaving, limits, events).await
}
