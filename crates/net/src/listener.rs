use crate::link::{self, Ends, Handle, Queued};
use crate::{Channel, Event, Identity, Limits, Reason, SendError};
use quinn::{Endpoint, Incoming};
use std::collections::BTreeMap;
use std::io;
use std::net::{IpAddr, SocketAddr};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{mpsc, Arc, Mutex, PoisonError};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};
use tokio::sync::{oneshot, OwnedSemaphorePermit, Semaphore};
use tokio::time::timeout;

/// First packets that wait for the network thread, a matter of microseconds, and the bytes
/// each may bring along.
const KNOCKING: usize = 1024;
const KNOCKING_BYTES: u64 = 16 << 10;
/// So long `move_to` waits at most until the old socket is gone. It takes a few milliseconds.
const LET_GO: Duration = Duration::from_millis(500);

/// One connection to this server. Never used twice while the server runs.
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Debug)]
pub struct ConnectionId(pub u64);

/// The server's side. Dropping it says goodbye to everybody in the background; `close`
/// also waits for that, which is needed before the program ends.
pub struct Listener {
    clients: BTreeMap<ConnectionId, Handle>,
    /// Of every connection that has not told its end yet, also of those we have left.
    places: BTreeMap<ConnectionId, Place>,
    players: Arc<Semaphore>,
    events: mpsc::Receiver<News>,
    /// What `reopen` found in the queue.
    old_news: Vec<(ConnectionId, Event)>,
    address: SocketAddr,
    config: quinn::ServerConfig,
    door: Door,
    line: Line,
    /// Tests reach the same door on lines that run on the game's clock.
    #[cfg(any(test, feature = "relay"))]
    _sign: crate::clockwork::Sign,
}

/// The network thread. A new one is made when the network broke down.
struct Line {
    stop: Option<oneshot::Sender<()>>,
    thread: Option<JoinHandle<()>>,
    over: Arc<AtomicBool>,
    runtime: tokio::runtime::Handle,
    /// Holds the port, so it goes before the next line is opened.
    endpoint: Option<Endpoint>,
}

/// Room in one of the two pools.
struct Place {
    _room: OwnedSemaphorePermit,
    from: IpAddr,
    admitted: bool,
}

pub(crate) enum News {
    New(ConnectionId, IpAddr, Handle, OwnedSemaphorePermit),
    Other(ConnectionId, Queued),
}

fn pool(size: usize) -> Arc<Semaphore> {
    Arc::new(Semaphore::new(size.min(Semaphore::MAX_PERMITS)))
}

impl Listener {
    /// Port 0 picks a free one, see `address`.
    pub fn open(address: SocketAddr, identity: &Identity, limits: Limits) -> io::Result<Self> {
        let mut config = identity.server_config()?;
        config
            .transport_config(limits.transport())
            .max_incoming(KNOCKING)
            .incoming_buffer_size(KNOCKING_BYTES)
            .incoming_buffer_size_total(KNOCKING as u64 * KNOCKING_BYTES);
        let (send, events) = mpsc::channel();
        let door = Door {
            newcomers: pool(limits.newcomers),
            from: Arc::default(),
            next: Arc::default(),
            limits: Arc::new(limits),
            events: send,
        };
        let (line, address) = Line::open(address, config.clone(), door.clone())?;
        #[cfg(any(test, feature = "relay"))]
        let _sign = crate::clockwork::hang_out(address, door.clone(), identity.fingerprint());
        Ok(Self {
            clients: BTreeMap::new(),
            places: BTreeMap::new(),
            players: pool(door.limits.connections),
            events,
            old_news: Vec::new(),
            address,
            config,
            door,
            line,
            #[cfg(any(test, feature = "relay"))]
            _sign,
        })
    }

    pub fn address(&self) -> SocketAddr {
        self.address
    }

    /// False when the network broke down, for example because the system took the port away.
    /// Then nobody can come any more and all connections are over; `poll` says so for each.
    pub fn is_open(&self) -> bool {
        !self.line.over.load(Ordering::Acquire)
    }

    /// Listens again at the same address after a breakdown. May fail, and may be tried again.
    pub fn reopen(&mut self) -> io::Result<()> {
        if self.is_open() {
            return Ok(());
        }
        let rest = self.poll();
        self.old_news.extend(rest);
        self.line.wait();
        self.line.endpoint = None;
        self.line = Line::open(self.address, self.config.clone(), self.door.clone())?.0;
        Ok(())
    }

    /// Listens at another address of this computer from now on, with the same port. Connections that
    /// reach it there, too, go on and notice nothing. After an error it listens where it did before.
    pub fn move_to(&mut self, ip: IpAddr) -> io::Result<()> {
        let (old, new) = (self.address, SocketAddr::new(ip, self.address.port()));
        let endpoint = self.line.endpoint.clone().filter(|_| self.is_open());
        let endpoint = endpoint.ok_or_else(|| io::Error::other("the network is down"))?;
        if old == new {
            return Ok(());
        }
        // The system gives the port to one socket only, so the old one has to go first. It is gone
        // when every connection has let go of it, and the endpoint keeps the last one, too.
        let elsewhere = || std::net::UdpSocket::bind((old.ip(), 0)).and_then(|s| endpoint.rebind(s));
        // The runtime of the line takes the sockets.
        let _inside = self.line.runtime.enter();
        elsewhere()?;
        elsewhere()?;
        let take = |at: SocketAddr| {
            let start = Instant::now();
            loop {
                match std::net::UdpSocket::bind(at) {
                    Err(e) if e.kind() == io::ErrorKind::AddrInUse && start.elapsed() < LET_GO => {
                        std::thread::sleep(Duration::from_millis(2));
                    }
                    done => return done.and_then(|s| endpoint.rebind(s)),
                }
            }
        };
        let done = take(new);
        if done.is_ok() {
            self.address = new;
        } else if take(old).is_err() {
            // Everybody is gone then, and `reopen` tries to get the port back.
            self.line.stop = None;
        }
        done
    }

    /// Everything that happened since the last call. Never waits. Call it often: a client's
    /// messages wait in a small queue, and its place is only free after `Disconnected`.
    pub fn poll(&mut self) -> Vec<(ConnectionId, Event)> {
        // Asked first: then everything that was sent before the breakdown is in the queue.
        let over = !self.is_open();
        // Room is given back at the end, so one call never takes more than was allowed to
        // wait, however fast the clients send.
        let (mut out, mut rooms) = (std::mem::take(&mut self.old_news), Vec::new());
        while let Ok(news) = self.events.try_recv() {
            match news {
                News::New(id, from, handle, room) => {
                    self.clients.insert(id, handle);
                    self.places.insert(id, Place { _room: room, from, admitted: false });
                    out.push((id, Event::Connected));
                }
                News::Other(id, (event, room)) => {
                    rooms.push(room);
                    if matches!(event, Event::Disconnected { .. }) {
                        self.clients.remove(&id);
                        self.places.remove(&id);
                    } else if !self.clients.contains_key(&id) {
                        continue; // sent before it noticed our `disconnect`
                    }
                    out.push((id, event));
                }
            }
        }
        if over {
            self.clients.clear();
            let gone = std::mem::take(&mut self.places).into_keys();
            out.extend(gone.map(|id| (id, Event::Disconnected { reason: Reason::Lost })));
        }
        out
    }

    /// Moves a connection from the newcomers to the players, once it is known who it is.
    /// If it replaces an `older` one of the same player, it takes over that one's place.
    /// False when there is no place, or when the connection is over.
    pub fn admit(&mut self, id: ConnectionId, older: Option<ConnectionId>) -> bool {
        if !self.clients.contains_key(&id) {
            return false;
        }
        let Some(mut place) = self.places.remove(&id) else { return false };
        if !place.admitted {
            let older = older.and_then(|older| self.places.get_mut(&older)).filter(|p| p.admitted);
            if let Some(older) = older {
                std::mem::swap(older, &mut place);
                std::mem::swap(&mut older.from, &mut place.from);
            } else if let Ok(room) = self.players.clone().try_acquire_owned() {
                place = Place { _room: room, admitted: true, ..place };
            }
        }
        let admitted = place.admitted;
        self.places.insert(id, place);
        admitted
    }

    /// Where a connection comes from: with IPv6 the /56 network, as in `Limits::per_address`.
    /// `None` when it is over.
    pub fn from(&self, id: ConnectionId) -> Option<IpAddr> {
        self.places.get(&id).map(|p| p.from)
    }

    /// Puts a message into the queue of a client. Never waits.
    pub fn send(&mut self, id: ConnectionId, channel: Channel, bytes: Vec<u8>) -> Result<(), SendError> {
        self.clients.get_mut(&id).ok_or(SendError::Gone)?.send(channel, bytes)
    }

    /// Bytes of reliable messages that wait to be sent to a client. Whoever has much to say
    /// says it bit by bit, while this is small: more than `Limits::queue_out` ends the
    /// connection.
    pub fn waiting(&self, id: ConnectionId) -> usize {
        self.clients.get(&id).map_or(0, Handle::waiting)
    }

    /// Ends a connection after everything already sent has been delivered, or after
    /// `Limits::goodbye`. No more messages come from it; `Disconnected` still does.
    pub fn disconnect(&mut self, id: ConnectionId) {
        self.clients.remove(&id);
    }

    /// Says goodbye to everybody and waits until that is done, or `Limits::goodbye` is over.
    pub fn close(mut self) {
        self.clients.clear();
        self.line.stop = None;
        self.line.wait();
    }

    /// For tests: the system takes the socket away.
    #[cfg(any(test, feature = "relay"))]
    pub fn break_down(&mut self) {
        if let Some(endpoint) = self.line.endpoint.take() {
            let _ = endpoint.rebind_abstract(Arc::new(broken::Socket(self.address)));
        }
    }
}

/// Set when dropped, also by a panic.
struct Over(Arc<AtomicBool>);

impl Drop for Over {
    fn drop(&mut self) {
        self.0.store(true, Ordering::Release);
    }
}

impl Line {
    fn open(address: SocketAddr, config: quinn::ServerConfig, door: Door) -> io::Result<(Self, SocketAddr)> {
        let runtime = tokio::runtime::Builder::new_current_thread().enable_all().build()?;
        let handle = runtime.handle().clone();
        let inside = runtime.enter();
        let endpoint = Endpoint::server(config, address)?;
        drop(inside);
        let address = endpoint.local_addr()?;
        let (stop, stopped) = oneshot::channel();
        let over = Arc::new(AtomicBool::new(false));
        let flag = Over(over.clone());
        let copy = Some(endpoint.clone());
        let thread = std::thread::Builder::new().name("ff-net".into()).spawn(move || {
            // Dropped last, after the runtime with all connections and the socket.
            let _flag = flag;
            let runtime = runtime;
            runtime.block_on(door.keep(endpoint, stopped));
        })?;
        let line = Self { stop: Some(stop), thread: Some(thread), over, runtime: handle, endpoint: copy };
        Ok((line, address))
    }

    fn wait(&mut self) {
        if let Some(thread) = self.thread.take() {
            let _ = thread.join();
        }
    }
}

/// Decides who may come in.
#[derive(Clone)]
pub(crate) struct Door {
    pub limits: Arc<Limits>,
    newcomers: Arc<Semaphore>,
    from: Arc<Mutex<BTreeMap<IpAddr, usize>>>,
    next: Arc<AtomicU64>,
    pub events: mpsc::Sender<News>,
}

/// One of the places an address has. Given back when dropped.
pub(crate) struct Seat(pub IpAddr, Arc<Mutex<BTreeMap<IpAddr, usize>>>);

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

/// What becomes of somebody at the door.
pub(crate) enum Knock {
    Enter(Seat, OwnedSemaphorePermit),
    /// First they must show that they receive at their address.
    Prove,
    Refused,
}

/// Who counts as one address: with IPv6 a home can have a whole /56 network.
fn network(ip: IpAddr) -> IpAddr {
    match ip.to_canonical() {
        IpAddr::V6(v6) => IpAddr::V6((u128::from(v6) >> 72 << 72).into()),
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
                    None => return, // the socket is gone, so there is nobody to say goodbye to
                },
            }
        }
        endpoint.set_server_config(None);
        let goodbye = self.limits.goodbye;
        // A little more than each connection takes for its own goodbye.
        let _ = timeout(goodbye + goodbye / 4, endpoint.wait_idle()).await;
    }

    /// Is there a place for somebody from here? `proven`: the address is not forged.
    pub fn place(&self, ip: IpAddr, proven: bool) -> Knock {
        let ip = network(ip);
        let mut from = self.from.lock().unwrap_or_else(PoisonError::into_inner);
        let here = from.get(&ip).copied().unwrap_or(0);
        // The sender of a first packet can be forged. So such packets get only a part of
        // the places; for the others the client must first show that it receives there.
        let busy = self.newcomers.available_permits() <= self.limits.newcomers * 3 / 4;
        if !proven && (busy || here >= self.limits.per_address.div_ceil(2)) {
            return Knock::Prove;
        }
        let room = self.newcomers.clone().try_acquire_owned();
        let (Ok(room), true) = (room, here < self.limits.per_address) else {
            return Knock::Refused;
        };
        *from.entry(ip).or_default() += 1;
        drop(from);
        Knock::Enter(Seat(ip, self.from.clone()), room)
    }

    fn knock(&self, incoming: Incoming) {
        match self.place(incoming.remote_address().ip(), incoming.remote_address_validated()) {
            Knock::Prove => drop(incoming.retry()),
            Knock::Refused => incoming.refuse(),
            Knock::Enter(seat, room) => {
                tokio::spawn(Guest { seat, room, door: self.clone() }.serve(incoming));
            }
        }
    }

    pub fn next_id(&self) -> ConnectionId {
        ConnectionId(self.next.fetch_add(1, Ordering::Relaxed))
    }
}

struct Guest {
    seat: Seat,
    room: OwnedSemaphorePermit,
    door: Door,
}

impl Guest {
    async fn serve(self, incoming: Incoming) {
        let Ok(connecting) = incoming.accept() else { return };
        let Ok(Ok(connection)) = timeout(self.door.limits.first_message, connecting).await else { return };
        let id = self.door.next_id();
        let Door { limits, events, .. } = self.door;
        let (handle, ends) = link::handle(&limits);
        // The simulation keeps the room until it has seen the end. So clients that come and
        // go can't fill the queue of events.
        let _ = events.send(News::New(id, self.seat.0, handle, self.room));
        let reason = attend(&connection, ends, &limits, &|queued| {
            let _ = events.send(News::Other(id, queued));
        })
        .await;
        drop(self.seat);
        let _ = events.send(News::Other(id, (Event::Disconnected { reason }, None)));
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
    let ended = link::cut(cut, &leaving, limits);
    link::run(connection, lines, ended, &leaving, Some(limits.first_message), limits, events).await
}

#[cfg(any(test, feature = "relay"))]
mod broken {
    use quinn::udp::{RecvMeta, Transmit};
    use quinn::{AsyncUdpSocket, UdpPoller};
    use std::io::{Error, IoSliceMut, Result};
    use std::net::SocketAddr;
    use std::pin::Pin;
    use std::sync::Arc;
    use std::task::{Context, Poll};

    /// Fails at everything.
    #[derive(Debug)]
    pub struct Socket(pub SocketAddr);

    impl AsyncUdpSocket for Socket {
        fn create_io_poller(self: Arc<Self>) -> Pin<Box<dyn UdpPoller>> {
            Box::pin(Never)
        }
        fn try_send(&self, _: &Transmit<'_>) -> Result<()> {
            Err(Error::other("broken on purpose"))
        }
        fn poll_recv(&self, _: &mut Context<'_>, _: &mut [IoSliceMut<'_>], _: &mut [RecvMeta]) -> Poll<Result<usize>> {
            Poll::Ready(Err(Error::other("broken on purpose")))
        }
        fn local_addr(&self) -> Result<SocketAddr> {
            Ok(self.0)
        }
    }

    #[derive(Debug)]
    struct Never;

    impl UdpPoller for Never {
        fn poll_writable(self: Pin<&mut Self>, _: &mut Context<'_>) -> Poll<Result<()>> {
            Poll::Pending
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::relay::*;
    use crate::Channel::Reliable;
    use std::net::UdpSocket;

    #[test]
    fn a_home_counts_as_one_address() {
        let same = |a: &str, b: &str| network(a.parse().unwrap()) == network(b.parse().unwrap());
        assert!(same("2001:db8:1:200::1", "2001:db8:1:2ff:5::9"));
        assert!(!same("2001:db8:1:200::1", "2001:db8:1:300::1"));
        assert!(same("::ffff:192.0.2.1", "192.0.2.1") && !same("192.0.2.1", "192.0.2.2"));
    }

    /// The system takes the socket away: the server hears of it, and can listen again.
    #[test]
    fn a_breakdown_is_told_and_repaired() {
        let (mut server, identity) = serve(Limits::server());
        let address = server.address();
        let limits = Limits { silence: Duration::from_secs(2), ..Limits::client() };
        let (mut one, first) = join(&mut server, address, &identity, limits.clone());
        let (mut two, second) = join(&mut server, address, &identity, limits.clone());
        server.disconnect(second);
        assert!(server.is_open() && server.admit(first, None));
        server.break_down();
        until(5, || (!server.is_open()).then_some(()));
        let mut ends = server.poll();
        ends.sort_by_key(|(id, _)| *id);
        assert_eq!(ends.iter().map(|(id, _)| *id).collect::<Vec<_>>(), [first, second]);
        assert_eq!(ends[0].1, Event::Disconnected { reason: Reason::Lost });
        assert_eq!((server.poll(), server.send(first, Reliable, vec![1])), (vec![], Err(SendError::Gone)));
        assert!(end_of(&[one.poll(), two.poll()].concat()) != Some(Reason::WrongServer));

        // Somebody else has the port for a moment.
        let thief = UdpSocket::bind(address).unwrap();
        assert!(server.reopen().is_err() && !server.is_open());
        drop(thief);
        server.reopen().unwrap();
        assert_eq!((server.is_open(), server.address()), (true, address));
        let (_again, third) = join(&mut server, address, &identity, limits.clone());
        assert!(third > second);

        // What nobody has asked for before is told after the repair.
        server.break_down();
        until(5, || (!server.is_open()).then_some(()));
        server.reopen().unwrap();
        assert_eq!(server.poll(), [(third, Event::Disconnected { reason: Reason::Lost })]);
    }
}
