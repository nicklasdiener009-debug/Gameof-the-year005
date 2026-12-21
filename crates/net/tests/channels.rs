//! The channels on good and bad connections, and against clients that misbehave.

mod common;

use common::*;
use ff_base::Rng;
use ff_net::{Channel::*, Connection, Event, Fault, Identity, Limits, Reason, SendError, LARGEST_LOSSY};
use std::collections::BTreeMap;
use std::net::UdpSocket;
use std::sync::atomic::Ordering::Relaxed;
use std::time::{Duration, Instant};

fn message(number: u32, size: usize) -> Vec<u8> {
    let mut bytes = number.to_le_bytes().to_vec();
    bytes.resize(4 + size, number as u8);
    bytes
}

fn number(bytes: &[u8]) -> u32 {
    let number = u32::from_le_bytes([bytes[0], bytes[1], bytes[2], bytes[3]]);
    assert!(bytes[4..].iter().all(|b| *b == number as u8), "damaged");
    number
}

#[test]
fn many_clients_at_once() {
    let (mut server, identity) = serve(roomy());
    let open = || Connection::open(server.address(), identity.fingerprint(), Limits::client()).unwrap();
    let mut clients: Vec<_> = (0..40).map(|_| (open(), Vec::new(), 0)).collect();
    for (client, _, _) in &mut clients {
        for n in 0..50 {
            client.send(Reliable, message(n, 100)).unwrap();
        }
    }
    let mut asked = BTreeMap::new();
    until(15, || {
        // The server sends everything back on both channels.
        for (id, event) in server.poll() {
            if let Event::Message { channel, bytes } = event {
                assert_eq!(channel, Reliable);
                *asked.entry(id).or_insert(0) += 1;
                server.send(id, Lossy, bytes.clone()).unwrap();
                server.send(id, Reliable, bytes).unwrap();
            }
        }
        for (client, reliable, lossy) in &mut clients {
            for event in client.poll() {
                match event {
                    Event::Connected => {}
                    Event::Message { channel: Reliable, bytes } => reliable.push(number(&bytes)),
                    Event::Message { bytes, .. } => {
                        number(&bytes);
                        *lossy += 1;
                    }
                    Event::Disconnected { reason } => panic!("{reason}"),
                }
            }
        }
        clients.iter().all(|(_, reliable, _)| reliable.len() == 50).then_some(())
    });
    assert!(clients.iter().all(|(_, reliable, _)| reliable.iter().copied().eq(0..50)));
    assert_eq!((asked.len(), asked.values().sum::<i32>()), (40, 2000));
    assert!(clients.iter().all(|(_, _, lossy)| *lossy > 0));
}

#[test]
fn a_cut_is_noticed_and_the_client_comes_back() {
    let limits = |l: Limits| Limits { silence: Duration::from_secs(1), ..l };
    let (mut server, identity) = serve(limits(Limits::server()));
    let relay = Relay::start(server.address(), GOOD, 1);
    let (mut client, first) = join(&mut server, relay.address, &identity, limits(Limits::client()));
    // Signs of life alone keep it up.
    std::thread::sleep(Duration::from_millis(1500));
    assert_eq!((client.poll(), server.poll()), (vec![], vec![]));

    let start = Instant::now();
    relay.switches.cut.store(true, Relaxed);
    assert_eq!(client_end(&mut client, 5), Reason::Silent);
    let gone = vec![(first, Event::Disconnected { reason: Reason::Silent })];
    until(5, || (server.poll() == gone).then_some(()));
    assert!(start.elapsed() < Duration::from_secs(3), "noticed after {:?}", start.elapsed());
    assert_eq!(client.send(Reliable, vec![1]), Err(SendError::Gone));
    assert_eq!(server.send(first, Reliable, vec![1]), Err(SendError::Gone));

    // While the line is dead, a new attempt ends too.
    let mut hopeless = Connection::open(relay.address, identity.fingerprint(), limits(Limits::client())).unwrap();
    assert_eq!(client_end(&mut hopeless, 5), Reason::Silent);
    relay.switches.cut.store(false, Relaxed);
    let (mut client, second) = join(&mut server, relay.address, &identity, limits(Limits::client()));
    assert_ne!(first, second);
    client.send(Reliable, vec![7]).unwrap();
    let news = until(5, || Some(server.poll()).filter(|e| !e.is_empty()));
    assert_eq!(news, [(second, Event::Message { channel: Reliable, bytes: vec![7] })]);
}

/// A phone that changes networks, or a router that forgets: the connection goes on.
#[test]
fn a_new_address_does_not_end_the_connection() {
    let (mut server, identity) = serve(Limits::server());
    let relay = Relay::start(server.address(), GOOD, 2);
    let (mut client, id) = join(&mut server, relay.address, &identity, Limits::client());
    relay.switches.new_address.store(true, Relaxed);
    client.send(Reliable, vec![1]).unwrap();
    until(5, || server.poll().contains(&(id, Event::Message { channel: Reliable, bytes: vec![1] })).then_some(()));
    server.send(id, Reliable, vec![2]).unwrap();
    until(5, || client.poll().contains(&Event::Message { channel: Reliable, bytes: vec![2] }).then_some(()));
}

#[test]
fn reliable_means_once_and_in_order_on_the_awful_line() {
    let (mut server, identity) = serve(Limits::server());
    let relay = Relay::start(server.address(), AWFUL, 3);
    let (mut client, id) = join(&mut server, relay.address, &identity, Limits::client());
    let mut rng = Rng::new(3, "sizes");
    let count = 200;
    let (mut sent, mut up, mut down, mut lossy) = (0, Vec::new(), Vec::new(), 0);
    let mut last = Instant::now();
    until(18, || {
        if sent < count && last.elapsed() > Duration::from_millis(15) {
            last = Instant::now();
            client.send(Reliable, message(sent, rng.below(400) as usize)).unwrap();
            client.send(Lossy, message(sent, 50)).unwrap();
            server.send(id, Reliable, message(sent, rng.below(400) as usize)).unwrap();
            sent += 1;
        }
        for (_, event) in server.poll() {
            match event {
                Event::Message { channel: Reliable, bytes } => up.push(number(&bytes)),
                Event::Message { bytes, .. } => lossy += u32::from(number(&bytes) < count),
                other => panic!("{other:?}"),
            }
        }
        for event in client.poll() {
            let Event::Message { bytes, .. } = event else { panic!("{event:?}") };
            down.push(number(&bytes));
        }
        (up.len() >= count as usize && down.len() >= count as usize).then_some(())
    });
    assert!(up.iter().copied().eq(0..count) && down.iter().copied().eq(0..count));
    // The line really was bad.
    let (packets, lost) = relay.counts();
    assert!(lost * 100 > packets * 2, "{lost} of {packets}");
    assert!(lossy > count / 2, "{lossy} lossy ones");
}

#[test]
fn another_server_is_refused() {
    let (mut server, _) = serve(Limits::server());
    let expected = Identity::new().unwrap().fingerprint();
    let mut client = Connection::open(server.address(), expected, Limits::client()).unwrap();
    client.send(Reliable, b"secret".to_vec()).unwrap();
    assert_eq!(client_end(&mut client, 5), Reason::WrongServer);
    std::thread::sleep(Duration::from_millis(100));
    assert_eq!(server.poll(), []);
}

#[test]
fn oversized_messages_are_refused() {
    let small = Limits { largest_in: 1000, ..Limits::server() };
    let (mut server, identity) = serve(small);
    let address = server.address();
    let (mut client, id) = join(&mut server, address, &identity, Limits::client());
    // Our own mistakes are told at once and cost nothing.
    let too_large = vec![0; Limits::client().largest_out + 1];
    assert_eq!(client.send(Reliable, too_large), Err(SendError::TooLarge));
    assert_eq!(client.send(Lossy, vec![0; LARGEST_LOSSY + 1]), Err(SendError::TooLarge));
    client.send(Lossy, vec![5; LARGEST_LOSSY]).unwrap();
    client.send(Reliable, vec![6; 1000]).unwrap();
    let mut sizes = Vec::new();
    until(5, || {
        sizes.extend(server.poll().into_iter().map(|(_, e)| match e {
            Event::Message { bytes, .. } => bytes.len(),
            other => panic!("{other:?}"),
        }));
        (sizes.len() == 2).then_some(())
    });
    sizes.sort();
    assert_eq!(sizes, [1000, LARGEST_LOSSY]);
    // A forged client that ignores the limit.
    client.send(Reliable, vec![7; 1001]).unwrap();
    assert_eq!(client_end(&mut client, 5), Reason::OurFault(Fault::BrokeRules));
    let end = Event::Disconnected { reason: Reason::TheirFault(Fault::BrokeRules) };
    until(5, || (server.poll() == [(id, end.clone())]).then_some(()));
}

#[test]
fn sixteen_megabytes_pass_when_allowed() {
    let most = 16 << 20;
    let (mut server, identity) = serve(Limits { largest_out: most, ..Limits::server() });
    let address = server.address();
    let (mut client, id) = join(&mut server, address, &identity, Limits { largest_in: most, ..Limits::client() });
    let mut rng = Rng::new(4, "large");
    let large: Vec<u8> = (0..most / 8).flat_map(|_| rng.next_u64().to_le_bytes()).collect();
    server.send(id, Reliable, large.clone()).unwrap();
    let got = until(15, || client.poll().pop());
    assert!(got == Event::Message { channel: Reliable, bytes: large });
}

#[test]
fn garbage_does_not_disturb() {
    let (mut server, identity) = serve(Limits::server());
    let relay = Relay::start(server.address(), PERFECT, 5);
    let (mut client, id) = join(&mut server, relay.address, &identity, Limits::client());
    relay.switches.noise.store(true, Relaxed);
    let stranger = UdpSocket::bind("127.0.0.1:0").unwrap();
    let mut rng = Rng::new(5, "garbage");
    let (mut up, mut down) = (Vec::new(), Vec::new());
    for n in 0..300 {
        for _ in 0..20 {
            // Some look like the first packet of a handshake.
            let mut bytes: Vec<u8> = (0..rng.below(1500)).map(|_| rng.next_u64() as u8).collect();
            if rng.below(2) == 0 && bytes.len() > 6 {
                bytes[..6].copy_from_slice(&[0xc3, 0, 0, 0, 1, 8]);
            }
            let _ = stranger.send_to(&bytes, server.address());
        }
        client.send(Reliable, message(n, 300)).unwrap();
        server.send(id, Reliable, message(n, 300)).unwrap();
        std::thread::sleep(Duration::from_millis(1));
    }
    until(10, || {
        for (from, event) in server.poll() {
            let Event::Message { bytes, .. } = event else { panic!("{event:?}") };
            assert_eq!(from, id);
            up.push(number(&bytes));
        }
        for event in client.poll() {
            let Event::Message { bytes, .. } = event else { panic!("{event:?}") };
            down.push(number(&bytes));
        }
        (up.len() >= 300 && down.len() >= 300).then_some(())
    });
    assert!(up.iter().copied().eq(0..300) && down.iter().copied().eq(0..300));
}

/// One client sends without pause, on either channel; another one notices nothing.
#[test]
fn a_flooding_client_is_cut_off() {
    for channel in [Reliable, Lossy] {
        let (mut server, identity) = serve(Limits::server());
        let address = server.address();
        let (mut calm, calm_id) = join(&mut server, address, &identity, Limits::client());
        let (mut flood, flood_id) = join(&mut server, address, &identity, Limits::client());
        let (mut answers, mut worst, mut end, mut taken) = (0, Duration::ZERO, None, 0);
        let mut asked = Instant::now();
        calm.send(Reliable, vec![1]).unwrap();
        until(10, || {
            for _ in 0..50 {
                let _ = flood.send(channel, vec![0; 100]);
            }
            for (id, event) in server.poll() {
                match event {
                    Event::Message { channel, bytes } if id == calm_id => server.send(id, channel, bytes).unwrap(),
                    Event::Disconnected { reason } if id == flood_id => end = Some(reason),
                    Event::Message { .. } => taken += 1,
                    other => panic!("{other:?}"),
                }
            }
            for event in calm.poll() {
                assert_eq!(event, Event::Message { channel: Reliable, bytes: vec![1] });
                (answers, worst) = (answers + 1, worst.max(asked.elapsed()));
                asked = Instant::now();
                calm.send(Reliable, vec![1]).unwrap();
            }
            std::thread::sleep(Duration::from_millis(5)); // less than the allowed rate
            end.filter(|_| answers > 50)
        });
        assert_eq!(end, Some(Reason::TheirFault(Fault::TooFast)));
        assert!((1000..=2500).contains(&taken), "{taken} taken");
        assert!(worst < Duration::from_millis(500), "the calm client waited {worst:?}");
        // On the reliable channel what it wrote may fill its own queue before it hears why.
        let told = client_end(&mut flood, 5);
        assert!(matches!(told, Reason::OurFault(Fault::TooFast) | Reason::TheirFault(_)), "{told:?}");
    }
}

/// A client that takes nothing: its queue fills up, then it is out. Others go on.
#[test]
fn a_client_that_does_not_read_is_cut_off() {
    let (mut server, identity) = serve(Limits { queue_out: 1 << 20, ..Limits::server() });
    let address = server.address();
    let lazy_limits = Limits { queue_in: 64 << 10, ..Limits::client() };
    let (_lazy, lazy_id) = join(&mut server, address, &identity, lazy_limits);
    let (mut calm, calm_id) = join(&mut server, address, &identity, Limits::client());
    let mut sent = 0;
    let (mut arrived, mut calm_sent) = (0, 0);
    until(10, || {
        let result = server.send(lazy_id, Reliable, vec![0; 30_000]);
        sent += 30_000;
        if calm_sent < 100 {
            server.send(calm_id, Reliable, vec![0; 1000]).unwrap();
            calm_sent += 1;
        }
        arrived += calm.poll().len();
        // Queue, what QUIC holds back for repeats, and what the client took.
        assert!(sent < 5 << 20, "{sent} bytes were taken");
        result.is_err().then_some(())
    });
    until(5, || {
        arrived += calm.poll().len();
        (arrived == calm_sent).then_some(())
    });
    let end = (lazy_id, Event::Disconnected { reason: Reason::TheirFault(Fault::NotReading) });
    until(5, || server.poll().contains(&end).then_some(()));
}

/// A server that stands still for a while, for example at a save, punishes nobody.
#[test]
fn a_pause_of_the_server_loses_nothing() {
    let (mut server, identity) = serve(Limits { queue_in: 10_000, largest_in: 1000, ..Limits::server() });
    let address = server.address();
    let (mut client, _) = join(&mut server, address, &identity, Limits::client());
    for n in 0..1000 {
        client.send(Reliable, message(n, 100)).unwrap();
        client.send(Lossy, message(n, 100)).unwrap();
    }
    std::thread::sleep(Duration::from_millis(500));
    let (mut got, first) = (Vec::new(), server.poll());
    let bytes: usize =
        first.iter().map(|(_, e)| if let Event::Message { bytes, .. } = e { bytes.len() } else { 0 }).sum();
    assert!((1..=10_000).contains(&bytes), "{bytes} bytes were waiting");
    let mut take = |events: Vec<_>| {
        for (_, event) in events {
            match event {
                Event::Message { channel: Reliable, bytes } => got.push(number(&bytes)),
                Event::Message { .. } => {}
                other => panic!("{other:?}"),
            }
        }
        got.len() == 1000
    };
    take(first);
    until(10, || take(server.poll()).then_some(()));
    assert!(got.iter().copied().eq(0..1000));
}

/// What was sent before the goodbye still arrives, also a refusal in the first message.
#[test]
fn the_last_words_arrive() {
    let (mut server, identity) = serve(Limits::server());
    let relay = Relay::start(server.address(), HOME, 6);
    for server_ends in [true, false] {
        let (mut client, id) = join(&mut server, relay.address, &identity, Limits::client());
        for n in 0..100 {
            if server_ends {
                server.send(id, Reliable, message(n, 1000)).unwrap();
            } else {
                client.send(Reliable, message(n, 1000)).unwrap();
            }
        }
        if server_ends {
            server.disconnect(id);
            assert_eq!(server.send(id, Reliable, vec![1]), Err(SendError::Gone));
        } else {
            client.disconnect();
            assert_eq!(client.send(Reliable, vec![1]), Err(SendError::Gone));
        }
        let (mut here, mut there): (Vec<Event>, Vec<Event>) = Default::default();
        until(5, || {
            here.extend(server.poll().into_iter().map(|(_, e)| e));
            there.extend(client.poll());
            (end_of(&here).is_some() && end_of(&there).is_some()).then_some(())
        });
        let (ender, other) = if server_ends { (here, there) } else { (there, here) };
        assert_eq!(ender, [Event::Disconnected { reason: Reason::ByUs }]);
        assert_eq!(other.len(), 101);
        for (n, event) in other[..100].iter().enumerate() {
            assert_eq!(*event, Event::Message { channel: Reliable, bytes: message(n as u32, 1000) });
        }
        assert_eq!(other[100], Event::Disconnected { reason: Reason::ByThem });
    }
}

#[test]
fn closing_the_server_tells_everybody() {
    let (mut server, identity) = serve(Limits::server());
    let address = server.address();
    let (mut one, id) = join(&mut server, address, &identity, Limits::client());
    let (mut two, _) = join(&mut server, address, &identity, Limits::client());
    server.send(id, Reliable, vec![9]).unwrap();
    let start = Instant::now();
    server.close();
    assert!(start.elapsed() < Duration::from_secs(4));
    let last = until(1, || Some(one.poll()).filter(|e| e.len() > 1));
    let end = Event::Disconnected { reason: Reason::ByThem };
    assert_eq!(last, [Event::Message { channel: Reliable, bytes: vec![9] }, end]);
    assert_eq!(client_end(&mut two, 1), Reason::ByThem);
}

#[test]
fn places_are_limited() {
    let (mut server, identity) = serve(Limits { per_address: 2, ..Limits::server() });
    let address = server.address();
    let open = || Connection::open(address, identity.fingerprint(), Limits::client()).unwrap();
    let (one, _) = join(&mut server, address, &identity, Limits::client());
    let (_two, _) = join(&mut server, address, &identity, Limits::client());
    assert_eq!(client_end(&mut open(), 5), Reason::Refused);
    one.close();
    until(5, || (!server.poll().is_empty()).then_some(()));
    join(&mut server, address, &identity, Limits::client());

    let (mut full, identity) = serve(Limits { connections: 1, ..Limits::server() });
    let address = full.address();
    let open = || Connection::open(address, identity.fingerprint(), Limits::client()).unwrap();
    let (one, _) = join(&mut full, address, &identity, Limits::client());
    assert_eq!(client_end(&mut open(), 5), Reason::Refused);
    one.close();
    // The place is free only once the simulation has heard of the end.
    std::thread::sleep(Duration::from_millis(200));
    assert_eq!(client_end(&mut open(), 5), Reason::Refused);
    assert_eq!(full.poll().len(), 1);
    join(&mut full, address, &identity, Limits::client());
}

/// Clients that begin and never finish take only the places for handshakes, and those
/// come back.
#[test]
fn unfinished_handshakes_are_limited() {
    let limits = Limits { handshakes: 4, per_address: 100, silence: Duration::from_secs(1), ..Limits::server() };
    let (mut server, identity) = serve(limits);
    let relay = Relay::start(server.address(), PERFECT, 7);
    // The answers never arrive, so the server can't check that these addresses are real.
    relay.switches.cut_down.store(true, Relaxed);
    let open = |at| Connection::open(at, identity.fingerprint(), Limits::client()).unwrap();
    let stuck: Vec<_> = (0..20).map(|_| open(relay.address)).collect();
    std::thread::sleep(Duration::from_millis(300));
    // Somebody real still gets in.
    let address = server.address();
    let (client, id) = join(&mut server, address, &identity, Limits::client());
    drop(stuck);
    client.close();
    until(5, || server.poll().iter().any(|(i, e)| *i == id && end_of(std::slice::from_ref(e)).is_some()).then_some(()));
    assert_eq!(server.poll(), []);
}
