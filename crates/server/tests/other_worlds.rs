//! The raid hour between two servers: a lobby matches a team of each, a raider crosses over,
//! raids and comes home. Both servers are killed on the way, one while the raider is there.

mod common;
#[path = "common/raw.rs"]
#[allow(dead_code)]
mod raw;

use common::*;
use ff_api::*;
use ff_client_core::State;
use ff_lobby::{service, Book};
use ff_net::{Identity, Limits, Listener};
use ff_protocol::{ClientMessage, LineState, ServerMessage};
use ff_server::Options;
use raw::{hello, Raw};
use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;

const HOUR: u32 = 500_000;

/// Milliseconds since 1970, as the test wants them. The lobby and both servers read it.
static NOW: AtomicU64 = AtomicU64::new(0);
fn set_by_hand() -> Duration {
    Duration::from_millis(NOW.load(Ordering::Relaxed))
}

struct Worlds {
    /// The home of the raider, and the raided world.
    at: [Stage; 2],
    lobby: (Book, ff_ledger::Ledger, std::collections::BTreeMap<service::Key, u64>, Listener),
    address: String,
    folder: Folder,
}

impl Worlds {
    fn new() -> Self {
        let folder = Folder::new("other-worlds-lobby");
        let identity = Identity::new().unwrap();
        let listener = Listener::open("127.0.0.1:0".parse().unwrap(), &identity, Limits::server()).unwrap();
        let address = format!("{}#{}", listener.address(), identity.fingerprint());
        let ledger = service::open_ledger(&folder.0, 1).unwrap();
        let mut content = easy_content();
        for (id, value) in [
            ("raid_first_stage", 1),
            ("raid_first_played_hours", 0),
            ("raid_sign_up_closes_seconds", 130),
            ("raid_length_seconds", 600),
            ("raid_present_seconds", 30),
        ] {
            content.balance.insert(id.into(), value);
        }
        NOW.store(u64::from(HOUR) * 3_600_000 - 150_000, Ordering::Relaxed);
        let start = |name: &str, content| {
            // Not FAST: over two minutes a client would pass the server's limit of messages a second.
            let mut s = Stage::with(name, Duration::from_micros(7_000), content);
            s.server.take().unwrap().stop().unwrap();
            s.start(Options { lobby: Some(address.clone()), clock: set_by_hand, ..open() });
            s
        };
        let at = [start("other-worlds-home", content.clone()), start("other-worlds-raided", content)];
        let lines: Vec<String> = at.iter().map(|s| s.server().lobby_line().unwrap()).collect();
        let keys = service::read_keys(&lines.join("\n")).unwrap();
        Self { at, lobby: (Book::default(), ledger, keys, listener), address, folder }
    }

    /// The server dies where it stands, and starts again at the same address.
    fn kill(&mut self, which: usize) {
        let listen = self.at[which].server().address();
        self.at[which].server.take();
        std::thread::sleep(Duration::from_millis(300));
        let lobby = Some(self.address.clone());
        self.at[which].start(Options { listen, lobby, clock: set_by_hand, ..open() });
    }

    fn frame(&mut self) {
        NOW.fetch_add(STEP_US / 1000, Ordering::Relaxed);
        self.at.iter_mut().for_each(Stage::frame);
        let (book, ledger, keys, listener) = &mut self.lobby;
        let now = NOW.load(Ordering::Relaxed) / 1000;
        service::step(book, ledger, keys, listener, now).unwrap();
    }

    fn until(&mut self, what: &str, so: impl Fn(&Self) -> bool) {
        for _ in 0..60 * 240 {
            if so(self) {
                return;
            }
            self.frame();
        }
        let at = |w: usize| {
            let s = &self.at[w];
            let world = &s.server().game().world;
            let players: Vec<_> = s.players.iter().map(|p| (p.client.world_id(), p.client.state().clone())).collect();
            format!("{players:?}, travellers {}, guests {:?}", travellers(s), world.guests())
        };
        panic!("no {what}: home {}; raided {}", at(0), at(1));
    }

    fn send(&mut self, which: usize, command: PlayerCommand) {
        let ticket = self.at[which].players[0].client.send(command.clone());
        self.until("an answer", |w| w.at[which].players[0].answer(ticket).is_some());
        assert_eq!(self.at[which].players[0].answer(ticket), Some(Ok(())), "{command:?}");
    }

    fn world_of(&self, which: usize) -> Option<u64> {
        self.at[which].players[0].client.world_id()
    }

    fn playing_in(&self, world: u64) -> bool {
        let ada = &self.at[0].players[0].client;
        ada.world_id() == Some(world) && *ada.state() == State::Playing && !ada.slots().is_empty()
    }
}

fn travellers(s: &Stage) -> usize {
    s.server().game().world.trips().map_or(0, |t| t.travellers().count())
}

#[test]
fn a_raider_crosses_to_another_server_and_comes_home() {
    let mut w = Worlds::new();
    w.at[0].join("Ada", 0);
    w.at[1].join("Bea", 0);
    let (home, raided) = (w.world_of(0).unwrap(), w.world_of(1).unwrap());
    assert_ne!(home, raided);
    w.until("an hour to sign up for", |w| w.at.iter().all(|s| s.players[0].client.progress().raid.hour == HOUR));
    (0..2).for_each(|p| w.send(p, PlayerCommand::SignUp { hour: HOUR }));
    let conjure = w.at[0].players[0].conjuring("plank");
    w.send(0, conjure);
    w.until("a plank", |w| w.at[0].players[0].has("plank") > 0);
    let planks = w.at[0].players[0].has("plank");
    // She raids with an axe of her own.
    let conjure = w.at[0].players[0].conjuring("fine_axe");
    w.send(0, conjure);
    w.until("an axe", |w| w.at[0].players[0].has("fine_axe") > 0);
    w.send(0, PlayerCommand::Equip { gear: [1, 0, 0, 0] });
    let pieces = |s: &Stage| {
        let world = &s.server().game().world;
        world.players().all().flat_map(|(id, _)| world.pieces(id)).map(|p| (p.item, p.left)).collect::<Vec<_>>()
    };
    w.until("it is hers", |w| pieces(&w.at[0]).len() == 1);
    let own = pieces(&w.at[0]);

    w.until("a raid on the other world", |w| w.at[0].players[0].client.progress().raid.away != 0);
    let raid = w.at[0].players[0].client.progress().raid.away;
    w.send(0, PlayerCommand::Cross { raid });
    w.until("the raider over there", |w| w.playing_in(raided));
    assert_eq!(travellers(&w.at[0]), 1);
    assert_eq!(w.at[1].server().game().world.guests().here.len(), 1);
    assert_eq!(w.at[0].players[0].has("plank"), planks);

    assert_eq!(pieces(&w.at[1]), own);
    // Whoever knows the raider's name, but not the ticket, comes in at neither world.
    let forged = [("Ada", "visit:"), ("Ada", "visit:00000000000000000000000000000000"), ("Bea", "visit:1")];
    let mut strangers: Vec<(usize, Raw)> = vec![];
    for (at, (name, token)) in (0..2).flat_map(|at| forged.map(|f| (at, f))) {
        let mut eve = Raw::new(&mut w.at[at]);
        eve.say(&hello(name, 0, token));
        // Some only wait, and some talk.
        if token.len() < 20 {
            strangers.push((at, eve));
            continue;
        }
        eve.say(&ClientMessage::Ready { yes: true, map: ff_base::StateHash([1; 16]), wants: 0 });
        strangers.push((at, eve));
    }
    for _ in 0..60 * 10 {
        w.frame();
        strangers.iter_mut().for_each(|(_, e)| e.poll());
    }
    for (at, eve) in &strangers {
        assert!(eve.over, "a stranger still waits at world {at}");
        assert!(!eve.heard.iter().any(|m| matches!(m, ServerMessage::Welcome { .. })));
    }
    drop(strangers);
    assert!(w.playing_in(raided));
    // A visitor sets off to nowhere from here.
    w.at[0].players[0].client.ready(true);
    (0..30).for_each(|_| w.frame());
    assert_eq!((travellers(&w.at[0]), travellers(&w.at[1])), (1, 0));
    w.at[0].players[0].client.ready(false);

    // Both servers die and come back; the raider finds the way again.
    w.kill(1);
    w.kill(0);
    w.until("broken line", |w| !w.playing_in(raided));
    w.until("the raider back over there", |w| w.playing_in(raided));
    assert_eq!(w.at[0].players[0].has("plank"), planks);

    // Onto the raided land and off it again: home.
    let camp = w.at[0].players[0].client.me().pos;
    w.at[0].players[0].client.send(walk(-127, 0));
    w.until("on their land", |w| w.at[1].server().game().world.raids().visitors().count() == 1);
    w.at[0].players[0].client.send(walk(127, 0));
    w.until("home again", |w| w.playing_in(home) && travellers(&w.at[0]) == 0);
    assert!(w.at[0].players[0].client.me().pos.x < camp.x, "at home, not at their camp");
    assert_eq!(w.at[0].players[0].has("plank"), planks);
    w.until("nothing open", |w| {
        let guests = w.at[1].server().game().world.guests();
        guests.here.is_empty() && guests.leaving.is_empty()
    });
    // The axe is back, once, and nothing of it stayed over there.
    w.until("the axe at home", |w| pieces(&w.at[0]) == own);
    assert_eq!(pieces(&w.at[1]), []);
    // the host can still be saved and loaded: nothing of the guest is left in its fights
    w.kill(1);
    let lines: Vec<_> = w.lobby.1.book().lines().collect();
    assert_eq!(lines.len(), 1);
    assert!(matches!(lines[0].state, LineState::Closed { .. }), "{lines:?}");
    w.at.iter().for_each(|s| assert_eq!(s.server().game().world.imbalance(), []));
    drop(w.folder);
}
