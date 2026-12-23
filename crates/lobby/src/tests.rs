use super::*;
use ff_api::TeamId;

const H: u32 = 500_000;
const START: u64 = H as u64 * HOUR;
const EARLY: u64 = START - 300;
const DECIDED: u64 = START - 100;

fn team(id: u32, stage: u32, strength: u32) -> Entrant {
    Entrant {
        team: TeamId(id.try_into().unwrap()),
        stage,
        strength,
        online: 3,
        may_be_raided: true,
        gaps_ms: BTreeMap::new(),
    }
}

fn send(book: &mut Book, now: u64, world: u64, hour: u32, teams: Vec<Entrant>) -> LobbyAnswer {
    let request = LobbyRequest::Teams { hour, content: [1; 32], address: format!("world{world}"), teams };
    book.ask(now, world, request)
}

fn matches(book: &mut Book, now: u64, world: u64, hour: u32) -> Vec<Matched> {
    match book.ask(now, world, LobbyRequest::Matches { hour }) {
        LobbyAnswer::Matches { matches } => matches,
        other => panic!("{other:?}"),
    }
}

#[test]
fn two_teams_of_two_worlds_raid_each_other() {
    let mut book = Book::default();
    send(&mut book, EARLY, 1, H, vec![team(1, 3, 3)]);
    send(&mut book, EARLY, 2, H, vec![team(1, 3, 3)]);
    assert_eq!(book.ask(EARLY, 1, LobbyRequest::Matches { hour: H }), LobbyAnswer::Waiting {});
    let (a, b) = (matches(&mut book, DECIDED, 1, H), matches(&mut book, DECIDED, 2, H));
    assert_eq!((a.len(), b.len()), (2, 2));
    for m in &a {
        let other = b.iter().find(|o| o.raid == m.raid).expect("both hear of it");
        assert_ne!(m.raiding, other.raiding);
        assert_eq!((m.world, other.world, m.address.as_str()), (2, 1, "world2"));
    }
    assert_eq!(send(&mut book, DECIDED, 3, H, vec![team(1, 3, 3)]), LobbyAnswer::No { why: LobbyNo::TooLate {} });
    assert_eq!(matches(&mut book, DECIDED, 1, H), a, "asking again changes nothing");
}

#[test]
fn three_form_a_ring() {
    let mut book = Book::default();
    for world in 1..=3 {
        send(&mut book, EARLY, world, H, vec![team(1, 3, 3)]);
    }
    for world in 1..=3 {
        let m = matches(&mut book, DECIDED, world, H);
        let raided_by = m.iter().find(|m| !m.raiding).unwrap().world;
        let raids = m.iter().find(|m| m.raiding).unwrap().world;
        assert_ne!(raided_by, raids);
    }
}

#[test]
fn nobody_meets_their_own_world_or_another_content() {
    let mut book = Book::default();
    send(&mut book, EARLY, 1, H, vec![team(1, 3, 3), team(2, 3, 3)]);
    let other = LobbyRequest::Teams { hour: H, content: [2; 32], address: "x".into(), teams: vec![team(1, 3, 3)] };
    book.ask(EARLY, 2, other);
    assert!(matches(&mut book, DECIDED, 1, H).is_empty());
}

#[test]
fn close_ones_first_and_too_far_apart_never() {
    let mut book = Book::default();
    send(&mut book, EARLY, 1, H, vec![team(1, 3, 4)]);
    send(&mut book, EARLY, 2, H, vec![team(1, 4, 4)]);
    send(&mut book, EARLY, 3, H, vec![team(1, 3, 4)]);
    send(&mut book, EARLY, 4, H, vec![team(1, 5, 4)]);
    assert_eq!(matches(&mut book, DECIDED, 1, H)[0].world, 3);
    assert_eq!(matches(&mut book, DECIDED, 2, H)[0].world, 4);
    let mut far = team(1, 3, 4);
    far.gaps_ms.insert(2, 121);
    let next = START + 3000;
    send(&mut book, next, 1, H + 1, vec![far]);
    send(&mut book, next, 2, H + 1, vec![team(1, 3, 4)]);
    assert!(matches(&mut book, next + 500, 1, H + 1).is_empty(), "a long line to them");
}

#[test]
fn the_same_two_meet_again_after_a_week() {
    let mut book = Book::default();
    for (hour, expected) in [(H, 2), (H + 1, 0), (H + 167, 0), (H + 168, 2)] {
        let at = u64::from(hour) * HOUR - 300;
        send(&mut book, at, 1, hour, vec![team(1, 3, 3)]);
        send(&mut book, at, 2, hour, vec![team(1, 3, 3)]);
        assert_eq!(matches(&mut book, at + 200, 1, hour).len(), expected, "{hour}");
    }
}

#[test]
fn a_raid_is_ready_when_both_worlds_confirmed() {
    let mut book = Book::default();
    send(&mut book, EARLY, 1, H, vec![team(1, 3, 3)]);
    send(&mut book, EARLY, 2, H, vec![team(1, 3, 3)]);
    let raids: Vec<u64> = matches(&mut book, DECIDED, 1, H).iter().map(|m| m.raid).collect();
    let confirm = |raids: &[u64]| LobbyRequest::Confirm { hour: H, raids: raids.to_vec() };
    book.ask(DECIDED, 1, confirm(&raids));
    book.ask(DECIDED, 2, confirm(&raids[..1]));
    book.ask(DECIDED, 9, confirm(&raids));
    assert_eq!(book.ask(DECIDED, 1, LobbyRequest::Ready { hour: H }), LobbyAnswer::Waiting {});
    let LobbyAnswer::Matches { matches } = book.ask(START, 1, LobbyRequest::Ready { hour: H }) else { panic!() };
    assert_eq!(matches.iter().map(|m| m.raid).collect::<Vec<_>>(), raids[..1]);
    let late = book.ask(START + KEPT_AFTER + 1, 1, LobbyRequest::Ready { hour: H });
    assert_eq!(late, LobbyAnswer::No { why: LobbyNo::Invalid {} });
}

#[test]
fn a_world_asks_over_the_network_and_a_stranger_gets_nothing() {
    use ff_base::Wire;
    use ff_net::{Channel, Connection, Event, Identity, Limits, Listener};

    let keys = service::read_keys(&format!("# worlds\n7 {}\n", "ab".repeat(32))).unwrap();
    assert!(service::read_keys("7 xyz").is_err());
    let identity = Identity::new().unwrap();
    let mut listener = Listener::open("127.0.0.1:0".parse().unwrap(), &identity, Limits::server()).unwrap();
    let mut book = Book::default();
    let folder = std::env::temp_dir().join(format!("ff-lobby-test-{}", std::process::id()));
    let mut ledger = service::open_ledger(&folder, 1).unwrap();
    let ask = |key: u8| {
        let mut bytes = vec![key; 32];
        LobbyRequest::Matches { hour: H }.put(&mut bytes);
        let mut c = Connection::open(listener.address(), identity.fingerprint(), Limits::client()).unwrap();
        c.send(Channel::Reliable, bytes).unwrap();
        c
    };
    let (mut known, mut stranger) = (ask(0xab), ask(0xcd));
    let (mut answer, mut gone) = (None, false);
    for _ in 0..1000 {
        service::step(&mut book, &mut ledger, &keys, &mut listener, EARLY).unwrap();
        for e in known.poll() {
            if let Event::Message { bytes, .. } = e {
                answer = Some(LobbyAnswer::from_bytes(&bytes).unwrap());
            }
        }
        for e in stranger.poll() {
            assert!(!matches!(e, Event::Message { .. }));
            gone |= matches!(e, Event::Disconnected { .. });
        }
        if answer.is_some() && gone {
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(5));
    }
    assert_eq!(answer, Some(LobbyAnswer::Waiting {}));
    assert!(gone);
    let _ = std::fs::remove_dir_all(folder);
}
