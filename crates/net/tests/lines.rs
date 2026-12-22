//! Measures the channels on the profiles of the test plan. Takes minutes:
//!
//!     cargo test --release -p ff-net --test lines -- --ignored --nocapture --test-threads 1

mod common;

use common::*;
use ff_net::{Channel::*, Connection, Event, Limits, Reason};
use std::sync::atomic::Ordering::Relaxed;
use std::time::{Duration, Instant};

/// Of each kind.
const MESSAGES: usize = 400;
const EVERY: Duration = Duration::from_millis(50);

fn stamped(number: u32, size: usize) -> Vec<u8> {
    let mut bytes = number.to_le_bytes().to_vec();
    bytes.resize(size, 0);
    bytes
}

fn arrivals(client: &mut Connection) -> Vec<(ff_net::Channel, usize, usize)> {
    let events = client.poll().into_iter().map(|e| match e {
        Event::Message { channel, bytes } => {
            (channel, u32::from_le_bytes([bytes[0], bytes[1], bytes[2], bytes[3]]) as usize, bytes.len())
        }
        other => panic!("{other:?}"),
    });
    events.collect()
}

/// From server to client: every 50 ms a reliable message of 200 bytes and a lossy one
/// of 500 bytes; then 1 MB alone.
fn measure(profile: Profile, seed: u64) -> (Vec<Duration>, f64, f64) {
    let (mut server, identity) = serve(Limits::server());
    let relay = Relay::start(server.address(), profile, seed);
    let (mut client, id) = join(&mut server, relay.address, &identity, Limits::client());
    // Whoever says nothing has to go.
    client.send(Reliable, vec![1]).unwrap();
    until(30, || server.poll().pop());
    let (mut sent, mut took, mut lossy_sent, mut lossy) = (Vec::new(), Vec::new(), 0, vec![false; MESSAGES]);
    let start = Instant::now();
    until(120, || {
        assert!(server.poll().is_empty());
        if sent.len() < MESSAGES && start.elapsed() >= EVERY * sent.len() as u32 {
            sent.push(Instant::now());
            server.send(id, Reliable, stamped(sent.len() as u32 - 1, 200)).unwrap();
        }
        if lossy_sent < MESSAGES && start.elapsed() >= EVERY * lossy_sent as u32 {
            server.send(id, Lossy, stamped(lossy_sent as u32, 500)).unwrap();
            lossy_sent += 1;
        }
        for (channel, number, _) in arrivals(&mut client) {
            match channel {
                Reliable => took.push(sent[number].elapsed()),
                Lossy => lossy[number] = true,
            }
        }
        (took.len() == MESSAGES).then_some(())
    });
    std::thread::sleep(Duration::from_millis(600));
    for (_, number, _) in arrivals(&mut client) {
        lossy[number] = true;
    }
    let share = lossy.iter().filter(|a| **a).count() as f64 / lossy_sent as f64;

    let start = Instant::now();
    let part = 32 << 10;
    for n in 0..32 {
        server.send(id, Reliable, stamped(n, part)).unwrap();
    }
    let mut left = 32;
    until(300, || {
        left -= arrivals(&mut client).len();
        (left == 0).then_some(())
    });
    (took, start.elapsed().as_secs_f64(), share)
}

#[test]
#[ignore = "takes minutes"]
fn table() {
    println!("| line | 200 bytes reliable, middle | 99% | 1 MB, middle of 5 runs (range) | lossy that arrive |");
    println!("|---|---|---|---|---|");
    for profile in [GOOD, HOME, MOBILE, AWFUL] {
        let runs: Vec<_> = std::thread::scope(|s| {
            let runs: Vec<_> = (1..=5).map(|seed| s.spawn(move || measure(profile, seed))).collect();
            runs.into_iter().map(|r| r.join().unwrap()).collect()
        });
        let mut took: Vec<Duration> = runs.iter().flat_map(|r| r.0.clone()).collect();
        took.sort();
        let mut large: Vec<f64> = runs.iter().map(|r| r.1).collect();
        large.sort_by(f64::total_cmp);
        let share = runs.iter().map(|r| r.2).sum::<f64>() / runs.len() as f64;
        println!(
            "| {} | {} ms | {} ms | {:.1} s ({:.1} to {:.1}) | {:.1}% |",
            profile.name,
            took[took.len() / 2].as_millis(),
            took[took.len() * 99 / 100].as_millis(),
            large[2],
            large[0],
            large[4],
            share * 100.0
        );
    }
}

/// The cuts of the profiles: 2 s on "mobile", 10 s and a new address on "awful"; and how
/// long it takes to notice a dead line with the usual limits.
#[test]
#[ignore = "takes a minute"]
fn cuts() {
    for (profile, seconds, new_address) in [(MOBILE, 2, false), (AWFUL, 5, true), (AWFUL, 10, true), (HOME, 60, false)]
    {
        for seed in 1..=3 {
            let (mut server, identity) = serve(Limits::server());
            let relay = Relay::start(server.address(), profile, seed);
            let (mut client, id) = join(&mut server, relay.address, &identity, Limits::client());
            std::thread::sleep(Duration::from_secs(1));
            relay.switches.cut.store(true, Relaxed);
            let start = Instant::now();
            client.send(Reliable, vec![1]).unwrap();
            server.send(id, Reliable, vec![1]).unwrap();
            let (mut here, mut there) = (None, None);
            until(40, || {
                if start.elapsed().as_secs() >= seconds && relay.switches.cut.swap(false, Relaxed) {
                    relay.switches.new_address.store(new_address, Relaxed);
                }
                let time = start.elapsed().as_secs_f64();
                here = here.take().or_else(|| server.poll().pop().map(|(_, e)| (time, e)));
                there = there.take().or_else(|| client.poll().pop().map(|e| (time, e)));
                (here.is_some() && there.is_some()).then_some(())
            });
            let tell = |event: Option<(f64, Event)>| match event {
                Some((time, Event::Disconnected { reason })) => {
                    assert_eq!(reason, Reason::Silent);
                    format!("ended after {time:.1} s")
                }
                Some((time, _)) => format!("went on after {time:.1} s"),
                None => unreachable!(),
            };
            println!(
                "{} cut for {seconds} s, seed {seed}: server {}, client {}",
                profile.name,
                tell(here),
                tell(there)
            );
        }
    }
}
