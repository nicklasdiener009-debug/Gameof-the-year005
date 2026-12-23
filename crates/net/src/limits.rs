use std::sync::Arc;
use std::time::{Duration, Instant};

/// The time to an answer before one was measured. The first packets are sent again after three times as long, then after
/// twice as long as before. The usual 333 ms make somebody whose first packets get lost wait for seconds; on a slower
/// line than this one or two small packets go out for nothing.
pub(crate) const FIRST_GUESS: Duration = Duration::from_millis(150);

/// What one connection may use, and how many there may be. Starting values.
#[derive(Clone, Debug)]
pub struct Limits {
    /// Bytes of one reliable message. At most 16 MB is useful; memory for it is only
    /// taken as it arrives.
    pub largest_in: usize,
    pub largest_out: usize,
    /// Bytes per connection that wait for `poll`. When it is full, reliable messages wait
    /// on the other side and lossy ones are dropped, so a pause of the server hurts nobody.
    /// Never less than one message of `largest_in`.
    pub queue_in: usize,
    /// Bytes per connection that wait to be sent. More ends the connection.
    pub queue_out: usize,
    /// What the other side may send on average. `u32::MAX`: no limit.
    pub messages_per_second: u32,
    pub bytes_per_second: u32,
    /// So many seconds' worth may come at once, for example after a gap.
    pub burst_seconds: u32,
    /// A connection that is silent for so long is dead. Both sides send a sign of life
    /// 20 times as often. The shorter one of the two sides counts.
    pub silence: Duration,
    /// How long an ending connection may take to deliver what is still waiting.
    pub goodbye: Duration,
    /// Somebody may show signs of life and take nothing. When the first message waiting to
    /// be sent doesn't move at all for so long, the connection ends.
    pub stuck: Duration,
    /// How the speed of the line is found: by measuring it (BBR), or by sending more until
    /// packets get lost (Cubic). Each side chooses for what it sends.
    pub bbr: bool,

    /// Server only: connections that `Listener::admit` has let in, at the same time.
    pub connections: usize,
    /// Server only: all others, from the first packet on. They have a pool of their own, so
    /// strangers can't take the places of players. The server must admit or end them soon.
    pub newcomers: usize,
    /// Server only: connections from one address (IPv6: one /56 network, a home).
    pub per_address: usize,
    /// Server only: how long the handshake may take, and then the first reliable message
    /// until it is complete.
    pub first_message: Duration,
    /// Client only: how long one try to connect may take. Each hello that gets no answer is repeated only after twice
    /// as long, so after a dead line a new try is there sooner than an old one that waits.
    pub answer: Duration,
    /// Client only: a server that refuses may only have a rush. For so long the client tries
    /// again by itself, after delays that grow and are partly chance, before it gives up.
    pub try_again: Duration,
}

const NO_LIMIT: u32 = u32::MAX;

impl Limits {
    /// For a server: clients send little.
    pub fn server() -> Self {
        Self {
            largest_in: ff_protocol::ClientMessage::LARGEST,
            largest_out: ff_protocol::ServerMessage::LARGEST,
            queue_in: 256 << 10,
            queue_out: 8 << 20,
            messages_per_second: 200,
            bytes_per_second: 64 << 10,
            burst_seconds: 10,
            silence: Duration::from_secs(10),
            goodbye: Duration::from_secs(3),
            stuck: Duration::from_secs(10),
            bbr: true,
            connections: 64,
            newcomers: 48,
            per_address: 8,
            first_message: Duration::from_secs(5),
            answer: Duration::from_secs(4),
            try_again: Duration::from_secs(20),
        }
    }

    /// For a client: it knows its server, so nothing but the queue is limited.
    pub fn client() -> Self {
        Self {
            largest_in: ff_protocol::ServerMessage::LARGEST,
            largest_out: ff_protocol::ClientMessage::LARGEST,
            queue_in: 8 << 20,
            queue_out: 1 << 20,
            messages_per_second: NO_LIMIT,
            bytes_per_second: NO_LIMIT,
            ..Self::server()
        }
    }

    pub(crate) fn transport(&self) -> Arc<quinn::TransportConfig> {
        let mut t = quinn::TransportConfig::default();
        // One stream each way carries all reliable messages.
        t.max_concurrent_uni_streams(1u8.into()).max_concurrent_bidi_streams(0u8.into());
        // What may be under way: enough for a fast line, small against forged senders.
        let window = (self.queue_in.clamp(64 << 10, 2 << 20) as u32).into();
        t.stream_receive_window(window).receive_window(window).send_window(2 << 20);
        t.datagram_receive_buffer_size(Some(64 << 10)).datagram_send_buffer_size(32 << 10);
        t.max_idle_timeout(self.silence.min(Duration::from_secs(3600)).try_into().ok());
        t.keep_alive_interval(Some(self.silence / 20));
        // On a wobbling line packets overtake each other all the time. Only one that is
        // late counts as lost, not one that three others have overtaken.
        t.packet_threshold(1000).time_threshold(1.5);
        t.initial_rtt(FIRST_GUESS);
        // The usual way of finding the speed of the line (Cubic) takes every lost packet as
        // a sign that it is full, and gets slower and slower on a bad line: 1 MB took 9 to
        // 22 s on "mobile". This one measures the speed instead: 2 to 3 s. See `tests/lines.rs`.
        if self.bbr {
            t.congestion_controller_factory(Arc::new(quinn::congestion::BbrConfig::default()));
        }
        Arc::new(t)
    }
}

/// How much more somebody may send now.
pub(crate) struct Allowance {
    messages: Bucket,
    bytes: Bucket,
}

impl Allowance {
    pub fn new(l: &Limits, now: Instant) -> Self {
        // The largest message must always be possible.
        let least = l.largest_in + crate::link::OVERHEAD;
        Self {
            messages: Bucket::new(l.messages_per_second, l.burst_seconds, 1, now),
            bytes: Bucket::new(l.bytes_per_second, l.burst_seconds, least, now),
        }
    }

    pub fn take(&mut self, bytes: usize, now: Instant) -> bool {
        self.messages.take(1, now) && self.bytes.take(bytes, now)
    }
}

/// Fills up at a steady rate. Counts in millionths, so that nothing is lost by rounding.
struct Bucket {
    per_second: u32,
    most: u128,
    left: u128,
    last: Instant,
}

const MILLION: u128 = 1_000_000;

impl Bucket {
    fn new(per_second: u32, seconds: u32, least: usize, now: Instant) -> Self {
        let most = (u128::from(per_second) * u128::from(seconds)).max(least as u128) * MILLION;
        Self { per_second, most, left: most, last: now }
    }

    fn take(&mut self, amount: usize, now: Instant) -> bool {
        if self.per_second == NO_LIMIT {
            return true;
        }
        let micros = now.saturating_duration_since(self.last).as_micros();
        self.last = now;
        self.left = (self.left + micros * u128::from(self.per_second)).min(self.most);
        let amount = amount as u128 * MILLION;
        let enough = self.left >= amount;
        if enough {
            self.left -= amount;
        }
        enough
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_steady_rate_passes_and_a_flood_does_not() {
        let limits = Limits { messages_per_second: 100, burst_seconds: 2, ..Limits::server() };
        let start = Instant::now();
        let mut steady = Allowance::new(&limits, start);
        assert!((0..100_000).all(|i| steady.take(10, start + Duration::from_millis(10) * i)));
        let mut flood = Allowance::new(&limits, start);
        assert_eq!((0..1000).filter(|_| flood.take(10, start)).count(), 200);
        // Large ones count by their bytes; the largest is always possible once.
        let small = Limits { bytes_per_second: 10, ..limits };
        let mut one = Allowance::new(&small, start);
        let most = small.largest_in + crate::link::OVERHEAD;
        assert!(one.take(most, start) && !one.take(most, start + Duration::from_secs(5)));
        let mut free = Allowance::new(&Limits::client(), start);
        assert!((0..100_000).all(|_| free.take(1 << 20, start)));
    }
}
