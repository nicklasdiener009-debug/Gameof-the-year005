//! Measurements with a factory of 2,000 machines and 20,000 goods in sight:
//! `cargo test --release -p ff-client-core --lib speed -- --ignored --nocapture`

use crate::c::*;
use crate::mirror::Mirror;
use crate::*;
use ff_api::{BuildKind, PortRef, SiteChange};
use ff_base::Pos;
use ff_protocol::ServerMessage;
use std::time::{Duration, Instant};

const SITE: SiteId = SiteId(0);
const LINES: u32 = 700;
/// Goods on the first belt of each line.
const GOODS: u32 = 29;

/// Lines of chest, belt, hearth, belt, chest: 2,100 machines and 1,400 belts.
fn town() -> (Client, Factory) {
    let mut content = content().unwrap();
    content.machines.iter_mut().for_each(|m| m.power_w = 0);
    let content = Arc::new(content);
    let mut c = Client::offline(content.clone());
    let mut factory = Factory::new(&content, c.view.land.sites());
    let find = |id: &str| content.find_machine(id).unwrap();
    let (chest, hearth) = (find("chest"), find("hearth"));
    let kind = content.find_transport("belt_1").unwrap();
    let gap = content.transport(kind).unwrap().gap_ticks;
    let start = c.view.land.start(TeamId(0));
    for line in 0..LINES {
        let first = EntityId(line * 5 + 1);
        let next = |n: u32| EntityId(first.0 + n);
        let (x, z) = (start.x - 100_000 + (line % 35) as i32 * 6000, start.z - 100_000 + (line / 35) as i32 * 9000);
        let mut change = |change| factory.change(&content, SITE, &change).unwrap();
        for (n, id) in [(0, chest), (2, hearth), (4, chest)] {
            change(SiteChange::AddMachine { entity: next(n), kind: id, deposit: None, team: TeamId(0) });
            let shape = Shape::Block {
                kind: BuildKind::Machine { id },
                pos: Pos::new(x, start.y, z + n as i32 * 1500),
                turn: 0,
            };
            c.view.show(next(n), Built { team: TeamId(0), site: SITE, shape });
        }
        change(SiteChange::SetRecipe { entity: next(2), recipe: content.find_recipe("iron_bar") });
        for (n, goods) in [(1, GOODS), (3, 5)] {
            let port = |e, port| PortRef { entity: e, port };
            let (from, to) = (port(next(n - 1), 1), port(next(n + 1), 0));
            change(SiteChange::AddBelt { entity: next(n), kind, from, to, travel: goods * gap, gap });
            let points = vec![Pos::new(x, start.y, z + n as i32 * 1500), Pos::new(x, start.y, z + n as i32 * 3000)];
            let shape = Shape::Line { kind, from, to, points };
            c.view.show(next(n), Built { team: TeamId(0), site: SITE, shape });
        }
        for item in ["iron_ore", "coal"] {
            change(SiteChange::Put { entity: first, item: content.find_item(item).unwrap(), amount: 400 });
        }
    }
    (0..GOODS * gap).for_each(|_| factory.tick(&content));
    (c, factory)
}

fn say(what: &str, mut times: Vec<Duration>) -> Duration {
    times.sort();
    let middle = times[times.len() / 2];
    println!("{what}: middle {middle:?}, 99% {:?}, worst {:?}", times[times.len() * 99 / 100], times[times.len() - 1]);
    middle
}

fn time<T>(work: impl FnOnce() -> T) -> Duration {
    let start = Instant::now();
    std::hint::black_box(work());
    start.elapsed()
}

#[test]
#[allow(unsafe_code)] // it calls the C functions
#[ignore = "measures time; run it in release"]
fn a_town_in_sight() {
    const FRAME: u64 = 16_667;
    let most = Duration::from_millis(1);
    let (mut c, factory) = town();
    let mut state = vec![];
    factory.write_site(SITE, &mut state);
    let content = c.view.content.clone();
    let Source::Offline(offline) = &mut c.source else { panic!() };
    offline.replace(factory);

    let middle = c.me().feet;
    let near = c.near(middle, 1e6);
    println!("{} machines, {} belts, {} goods", near.machines.len(), near.belts.len(), near.goods.len());
    assert!(near.machines.len() >= 2000 && near.goods.len() >= 20_000);
    // As an engine calls it.
    let start = Instant::now();
    let engine = Box::into_raw(Box::new(FfClient::new(c)));
    println!("the frame in which everything is new: {:?}", start.elapsed());
    let [x, y, z] = middle.map(|v| v / 1000.0);
    let (feet, eye) = (FfPoint { x, y, z }, FfPoint { x, y: y + 2.0, z });
    let (mut updates, mut nears, mut looks) = (vec![], vec![], vec![]);
    // SAFETY: the handle is used here alone, and closed once.
    unsafe {
        assert!((*ff_frame(engine)).built_count >= 3500);
        ff_hold(engine, 3, content.find_machine("chest").unwrap().0.into());
        for n in 0..2000 {
            updates.push(time(|| ff_update(engine, FRAME)));
            nears.push(time(|| ff_near(engine, &feet, 1000.0)));
            let turn = f64::from(n) / 100.0;
            let direction = FfPoint { x: turn.sin(), y: -0.3, z: turn.cos() };
            looks.push(time(|| ff_look(engine, &eye, &direction)));
        }
        ff_close(engine);
    }
    assert!(say("ff_near", nears) < most);
    assert!(say("ff_update on the made-up land", updates) < most);
    assert!(say("ff_look with a chest in hand", looks) < most);

    // What a server connection adds: one site computed twice, and its hash once a second.
    let mut mirror = Mirror::new(SITE);
    for message in ServerMessage::site_snapshot(SITE, 0, &state).unwrap() {
        let ServerMessage::SiteSnapshot { tick, part, parts, bytes, .. } = message else { panic!() };
        mirror.part(&content, tick, part, parts, bytes).unwrap();
    }
    let mut truth = Factory::new(&content, 1);
    truth.read_site(&content, SITE, &mut ff_base::Reader::new(&state)).unwrap();
    let (mut shows, mut hashes, mut late) = (vec![], vec![], vec![]);
    for tick in 1..=1200 {
        truth.tick(&content);
        shows.push(time(|| mirror.show(&content, tick).unwrap()));
        if tick % 20 == 0 {
            let mut bytes = vec![];
            truth.write_site(SITE, &mut bytes);
            let hash = StateHash::of(&bytes);
            hashes.push(time(|| mirror.hash(&content, tick, hash).unwrap()));
            // A change that arrives after its tick was drawn.
            let change = SiteChange::SetSwitch { entity: EntityId(3), on: tick % 40 == 0 };
            truth.change(&content, SITE, &change).unwrap();
            for _ in 0..3 {
                mirror.show(&content, tick + 3).unwrap();
            }
            mirror.changes(vec![(tick, change)]).unwrap();
            late.push(time(|| mirror.show(&content, tick + 3).unwrap()));
        }
    }
    assert_eq!(mirror.confirmed, 60);
    say("mirror, one tick", shows);
    say("mirror, comparing the hash", hashes);
    say("mirror, a change that came late", late);
}
