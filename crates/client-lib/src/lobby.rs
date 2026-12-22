//! What comes before the game: the player's worlds, the way into one, and the server of a world of
//! their own, which runs in this program on a thread of its own. The player joins that one over the
//! network like all others, so there is only one way to play.

use crate::real::link;
use ff_client_core::{Client, State};
use ff_content::Content;
use ff_menus::Door;
use ff_protocol::ANY_TEAM;
use ff_screens::start::{Book, Enter, Start, World};
use ff_screens::Screens;
use ff_server::{run, Options, Server, Speed, Stop};
use ff_terrain::Map;
use serde_json::{json, Value};
use std::fs;
use std::hash::{BuildHasher, RandomState};
use std::io::Write;
use std::net::{Ipv4Addr, SocketAddr, UdpSocket};
use std::path::{Path, PathBuf};
use std::sync::mpsc::{channel, Receiver, TryRecvError};
use std::sync::Arc;
use std::thread::JoinHandle;
use std::time::{SystemTime, UNIX_EPOCH};

const BOOK: &str = "worlds.json";
/// The first world of a player listens here, the next ones close by.
const FIRST_PORT: u16 = 4020;
const PORTS: u16 = 100;

/// The server of our own world.
struct Home {
    stop: Stop,
    /// Its address, once it listens.
    ready: Receiver<String>,
    thread: Option<JoinHandle<Result<(), String>>>,
}

impl Home {
    fn start(folder: PathBuf, content: Arc<Content>, land: Arc<Map>, world: &World) -> Self {
        let stop = Stop::default();
        let (tell, ready) = channel();
        let (theirs, one_team, port, name) = (stop.clone(), !world.open, world.port, world.name.clone());
        let work = move || {
            let mut last = port;
            let server = loop {
                // A folder without anything in it: also when the first start was cut off.
                let empty = fs::read_dir(&folder).map_or(true, |mut files| files.next().is_none());
                let port = free_port(last);
                let listen = SocketAddr::from((Ipv4Addr::UNSPECIFIED, port));
                let options =
                    Options { listen, new: empty.then(random), one_team, name: name.clone(), ..Options::default() };
                match Server::open(&folder, content.clone(), land.clone(), options) {
                    // Another program was faster.
                    Err(_) if port != 0 && !is_free(port) => last = 0,
                    done => break done?,
                }
            };
            // Nobody waits any more: then it stops at once.
            let _ = tell.send(server.invitation());
            run(server, Speed::Real, None, &theirs, None)
        };
        let thread = std::thread::Builder::new().name("own world".into()).spawn(work);
        Self { stop, ready, thread: thread.ok() }
    }

    /// Why it ended, if it did.
    fn ended(&mut self) -> Option<String> {
        if self.thread.as_ref().is_some_and(|t| !t.is_finished()) {
            return None;
        }
        Some(match self.thread.take().map(JoinHandle::join) {
            Some(Ok(Err(why))) => why,
            _ => "Your world stopped because of a mistake in the game.".to_owned(),
        })
    }
}

impl Drop for Home {
    /// Saves everything, and nothing of this library runs on.
    fn drop(&mut self) {
        self.stop.now();
        if let Some(Ok(Err(why))) = self.thread.take().map(JoinHandle::join) {
            eprintln!("the world didn't stop in good order: {why}");
        }
    }
}

/// For what no server said.
fn ended(text: &str) -> Value {
    json!({"state": "ended", "text": text})
}

/// The one of last time, or one that nobody uses.
fn free_port(last: u16) -> u16 {
    let first = Some(last).filter(|p| *p > 0);
    first.into_iter().chain(FIRST_PORT..FIRST_PORT + PORTS).find(|p| is_free(*p)).unwrap_or(0)
}

fn is_free(port: u16) -> bool {
    UdpSocket::bind((Ipv4Addr::UNSPECIFIED, port)).is_ok()
}

/// Where others in the same network find this computer. Nothing is sent for it: the system only
/// says from which address it would.
fn own_address() -> Ipv4Addr {
    let ask = || {
        let socket = UdpSocket::bind((Ipv4Addr::UNSPECIFIED, 0)).ok()?;
        socket.connect((Ipv4Addr::new(192, 0, 2, 1), 9)).ok()?;
        match socket.local_addr().ok()? {
            SocketAddr::V4(here) => Some(*here.ip()),
            SocketAddr::V6(_) => None,
        }
    };
    ask().filter(|ip| !ip.is_unspecified()).unwrap_or(Ipv4Addr::LOCALHOST)
}

/// Each hasher of the standard library starts with random keys of the system.
fn random() -> u64 {
    RandomState::new().hash_one(0)
}

/// A new token. As the keys of one thread follow each other, all goes through one hash.
fn secret() -> String {
    let bytes: Vec<u8> = (0..8).flat_map(|n| RandomState::new().hash_one(n).to_le_bytes()).collect();
    ff_base::hash32(&bytes).iter().map(|b| format!("{b:02x}")).collect()
}

fn now() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| d.as_secs())
}

/// The book holds the player's tokens, so only they may read it. A crash never leaves half of it.
fn write_book(folder: &Path, book: &Book) -> std::io::Result<()> {
    fs::create_dir_all(folder)?;
    let half = folder.join("worlds.tmp");
    match fs::remove_file(&half) {
        Err(e) if e.kind() != std::io::ErrorKind::NotFound => return Err(e),
        _ => {}
    }
    let mut how = fs::OpenOptions::new();
    how.write(true).create_new(true);
    #[cfg(unix)]
    std::os::unix::fs::OpenOptionsExt::mode(&mut how, 0o600);
    let mut file = how.open(&half)?;
    file.write_all(&serde_json::to_vec_pretty(book)?)?;
    file.sync_all()?;
    drop(file);
    fs::rename(&half, folder.join(BOOK))
}

fn read_book(folder: &Path) -> Result<Book, String> {
    let path = folder.join(BOOK);
    match fs::read(&path) {
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(Book::default()),
        Err(e) => Err(format!("{}: {e}", path.display())),
        // Written over it, all worlds would be gone.
        Ok(bytes) => serde_json::from_slice(&bytes).map_err(|e| format!("{} is damaged: {e}", path.display())),
    }
}

/// The main menu's side of everything.
pub struct Lobby {
    folder: PathBuf,
    content: Arc<Content>,
    land: Arc<Map>,
    screens: Screens,
    start: Start,
    /// Where we are going or are.
    world: Option<u64>,
    home: Option<Home>,
    /// On its way in.
    client: Option<Client>,
    /// The game was handed out.
    inside: bool,
    /// How the last way in ended, as `link` tells it.
    ended: Option<Value>,
}

impl Lobby {
    /// `folder` is the player's own, for the book and their worlds.
    pub fn new(folder: PathBuf, content: Arc<Content>, land: Arc<Map>) -> Result<Self, String> {
        let start = Start { book: read_book(&folder)?, now: now(), ..Start::default() };
        let screens = crate::real::screens("en")?;
        Ok(Self {
            folder,
            content,
            land,
            screens,
            start,
            world: None,
            home: None,
            client: None,
            inside: false,
            ended: None,
        })
    }

    fn keep(&self) -> Result<(), &'static str> {
        write_book(&self.folder, &self.start.book).map_err(|e| {
            eprintln!("{}: {e}", self.folder.display());
            "not_kept"
        })
    }

    fn entered(&mut self) -> Option<&mut World> {
        let id = self.world?;
        self.start.book.worlds.iter_mut().find(|w| w.id == id)
    }

    fn enter(&mut self, enter: &Enter) {
        self.leave();
        self.world = Some(enter.world);
        let Some(world) = self.entered().cloned() else { return };
        if world.mine {
            let folder = self.folder.join("worlds").join(world.id.to_string());
            self.home = Some(Home::start(folder, self.content.clone(), self.land.clone(), &world));
        } else {
            self.connect(&world, &world.address);
        }
    }

    fn connect(&mut self, world: &World, address: &str) {
        let (content, land, name) = (self.content.clone(), self.land.clone(), &self.start.book.name);
        let made = Client::connect_with_code(content, land, address, name, ANY_TEAM, &world.token, &world.code);
        match made {
            Ok(client) => self.client = Some(client),
            Err(why) => self.end(ended(&why)),
        }
    }

    /// Didn't get in. Which world it was stays known, for the menu to say.
    fn end(&mut self, link: Value) {
        self.client = None;
        self.home = None;
        self.ended = Some(link);
    }

    /// Out of the world, or not into it after all. Our own is saved and stops; that may take a moment.
    /// Close the client that `update` gave first, or it sees a broken line.
    pub fn leave(&mut self) {
        self.client = None;
        self.home = None;
        self.world = None;
        self.inside = false;
        self.ended = None;
        self.start.now = now();
    }

    /// Lets time pass, once a picture. Gives the game once the player is in it.
    pub fn update(&mut self, microseconds: u64) -> Option<Client> {
        let ready = self.home.as_ref().map(|home| home.ready.try_recv());
        match ready {
            Some(Ok(address)) => self.at_home(&address),
            // On the way in it is the reason; later `problem` tells.
            Some(Err(TryRecvError::Disconnected)) if !self.inside => {
                if let Some(why) = self.home.as_mut().and_then(Home::ended) {
                    self.end(ended(&why));
                }
            }
            _ => {}
        }
        let client = self.client.as_mut()?;
        client.update(microseconds);
        let named = client.world().map(|(name, _)| name.to_owned());
        match client.state().clone() {
            State::Connecting => None,
            State::Ended(_) => {
                let link = link(client);
                self.end(link);
                None
            }
            State::Playing => {
                let now = now();
                if let Some(world) = self.entered() {
                    world.played = now;
                    if let Some(name) = named.filter(|_| !world.mine) {
                        world.name = ff_screens::start::tidy(&name);
                    }
                }
                // It is played all the same.
                let _ = self.keep();
                self.inside = true;
                self.client.take()
            }
        }
    }

    /// Our own world listens at `0.0.0.0:port#fingerprint`.
    fn at_home(&mut self, address: &str) {
        let Some((place, print)) = address.split_once('#') else { return };
        let port = place.rsplit_once(':').and_then(|(_, port)| port.parse().ok()).unwrap_or(0);
        let Some(world) = self.entered() else { return };
        world.port = port;
        let world = world.clone();
        self.connect(&world, &format!("{}:{port}#{print}", Ipv4Addr::LOCALHOST));
        if let Some(client) = &mut self.client {
            client.found_at(format!("{}:{port}#{print}", own_address()));
        }
    }

    /// During the game: why our own world stopped, if it did. Says so once.
    pub fn problem(&mut self) -> Option<String> {
        self.home.as_mut().filter(|_| self.inside)?.ended().inspect(|_| self.home = None)
    }

    fn link(&self) -> Value {
        let mut link = match (&self.client, &self.ended) {
            (Some(client), _) => link(client),
            (None, Some(ended)) => ended.clone(),
            _ if self.home.is_some() => json!({"state": "connecting"}),
            _ => return json!(self.start.link),
        };
        let world = self.start.book.worlds.iter().find(|w| Some(w.id) == self.world);
        link["name"] = json!(world.map_or("", |w| w.name.as_str()));
        link
    }
}

impl Door for Lobby {
    fn ask(&self, question: &Value) -> Value {
        if question["ask"] == "link" {
            return self.link();
        }
        self.start.ask(question).unwrap_or_else(|| self.screens.ask(question))
    }

    fn send(&mut self, wish: &Value) -> Value {
        if wish["do"] == "stop_joining" {
            self.leave();
            return json!({"ok": true});
        }
        let done = self.start.send(wish, &mut secret).unwrap_or(Err("not_possible_here"));
        let done = done.and_then(|enter| {
            // A world that isn't in the book would be lost, and so would who we are in it.
            self.keep()?;
            if let Some(enter) = enter {
                self.enter(&enter);
            }
            Ok(())
        });
        done.map_or_else(|why| json!({"refused": why}), |()| json!({"ok": true}))
    }
}
