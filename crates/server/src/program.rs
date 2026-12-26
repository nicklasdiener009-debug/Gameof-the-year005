//! The command line. Exit codes: 0 good, 1 the check failed, 2 wrong use, 3 unreadable file, 4 a kept server
//! that needs its owner.

use crate::game::Game;
use crate::run::{run, Speed, Stop};
use crate::say::{said, say};
use crate::server::{Options, Server};
use ff_base::STEPS_PER_TICK;
use ff_content::Content;
use ff_save::{decode, hash_sections, read_log, replay, State};
use ff_terrain::Map;
use std::collections::BTreeMap;
use std::fs::File;
use std::path::{Path, PathBuf};
use std::sync::Arc;

const USE: &str = "\
ff-server run --world DIR [--new SEED] [--listen ADDR] [--content DIR] [--map FILE]
              [--round-map FILE]... [--lobby ADDR#FP] [--found-at HOST:PORT[,HOST:PORT]...] [--ticks N] [--speed real|max] [--metrics FILE] [--hash-every TICKS]
              [--save-every TICKS] [--name NAME] [--open-teams] [--one-team] [--accept-difference]
              [--accept-other-build] [--recover-to STEP|damage]
ff-server keep FOLDER [--mend] [--stay]
ff-server replay SAVE LOG [--until STEP] [--content DIR] [--map FILE]
ff-server hash SAVE
ff-server check SAVE [--content DIR] [--map FILE]

`keep` runs a server that stays on by itself, as FOLDER/settings.txt says: see tools/server/README.txt.

`run` listens on 127.0.0.1 unless --listen names another address. Its first line on the
standard output is `ready ADDRESS#FINGERPRINT`, which is what a client needs.
The first player of a team founds it and gets a join code, which others need to come in.
NAME is how players see this world before they come in.
Give --round-map FILE once per destination. Players need the same packs.
The world folder holds the rounds and the ledger of the trips.
With --lobby ADDRESS#FINGERPRINT (an ff-lobby) the raid hour matches teams of different
worlds, and raiders cross to the other server. The second line this prints is the world's
line for the `worlds` file of the lobby. Raiders of other worlds come to --found-at: the address of
this server as seen from outside, if it is not the one it listens on.
With --one-team nobody can found a second one.
With --open-teams everybody may join every team: for tests, bots and playing at home.

For a world that refuses to start; make a copy of its folder first:
--accept-other-build   replay a log that another build or other content wrote
--accept-difference    play on although the replay came to another state
--recover-to STEP      drop everything from this step on, or from the first damage in a log
--recover-to damage    drop only what can't be replayed because of damage
What is dropped is listed, and the old files stay in the folder as *.dropped.";

/// The exit code, and what to say about it.
pub struct Failed(pub u8, pub String);

type Done<T = ()> = Result<T, Failed>;

fn wrong_use(what: impl std::fmt::Display) -> Failed {
    Failed(2, format!("{what}\n\n{USE}"))
}

/// The words after the command: options with a value, options without, and the rest.
struct Words {
    options: BTreeMap<String, String>,
    round_maps: Vec<String>,
    rest: Vec<String>,
}

impl Words {
    fn read(words: &[String], known: &[&str], flags: &[&str], rest: usize) -> Done<Self> {
        let mut new = Self { options: BTreeMap::new(), round_maps: vec![], rest: vec![] };
        let mut words = words.iter();
        while let Some(word) = words.next() {
            if let Some(name) = word.strip_prefix("--") {
                let value = if flags.contains(&name) {
                    String::new()
                } else if known.contains(&name) {
                    words.next().ok_or(wrong_use(format!("--{name} needs a value")))?.clone()
                } else {
                    return Err(wrong_use(format!("--{name} is unknown")));
                };
                if name == "round-map" {
                    new.round_maps.push(value);
                } else {
                    new.options.insert(name.into(), value);
                }
            } else {
                new.rest.push(word.clone());
            }
        }
        if new.rest.len() == rest {
            Ok(new)
        } else {
            Err(wrong_use("wrong number of files"))
        }
    }

    fn get<T: std::str::FromStr>(&self, name: &str) -> Done<Option<T>> {
        let read = |v: &String| v.parse().map_err(|_| wrong_use(format!("--{name} can't be {v}")));
        self.options.get(name).map(read).transpose()
    }

    fn ground(&self) -> Done<(Arc<Content>, Arc<Map>)> {
        let folder = self.options.get("content").map_or("content/data", String::as_str);
        let content = Content::load(Path::new(folder)).map_err(|e| Failed(3, e))?;
        let map = match self.options.get("map") {
            None => Map::test_map(&content),
            Some(file) => Map::from_pack(&content, &load(file)?).map_err(|e| Failed(3, format!("{file}: {e}")))?,
        };
        Ok((Arc::new(content), Arc::new(map)))
    }
}

fn load(file: &str) -> Done<Vec<u8>> {
    ff_save::read_file(Path::new(file), ff_save::MAX_FILE).map_err(|e| Failed(3, format!("{file}: {e}")))
}

pub fn main(words: &[String]) -> Done {
    let Some((command, words)) = words.split_first() else { return Err(wrong_use("nothing to do")) };
    match command.as_str() {
        "run" => serve(words),
        "keep" => {
            let words = Words::read(words, &[], &["mend", "stay"], 1)?;
            crate::keep::keep(
                Path::new(&words.rest[0]),
                words.options.contains_key("mend"),
                words.options.contains_key("stay"),
            )
        }
        "replay" => check_log(words),
        "hash" => print_hash(words),
        "check" => check_save(words),
        other => Err(wrong_use(format!("{other} is unknown"))),
    }
}

fn serve(words: &[String]) -> Done {
    let known = [
        "world",
        "new",
        "listen",
        "name",
        "content",
        "map",
        "round-map",
        "lobby",
        "found-at",
        "ticks",
        "speed",
        "metrics",
        "hash-every",
        "save-every",
        "recover-to",
    ];
    let words = Words::read(words, &known, &["open-teams", "one-team", "accept-difference", "accept-other-build"], 0)?;
    let folder: PathBuf = words.get("world")?.ok_or(wrong_use("--world is missing"))?;
    let ticks = |name| -> Done<Option<u64>> { Ok(words.get::<u64>(name)?.map(|n| n.saturating_mul(STEPS_PER_TICK))) };
    let speed = match words.options.get("speed").map(String::as_str) {
        None | Some("real") => Speed::Real,
        Some("max") => Speed::Max,
        Some(other) => return Err(wrong_use(format!("--speed can't be {other}"))),
    };
    let mut options = Options { new: words.get("new")?, build: build(), ..Options::default() };
    options.listen = words.get("listen")?.unwrap_or(options.listen);
    options.hash_every_steps = ticks("hash-every")?.unwrap_or(options.hash_every_steps).max(1);
    options.save_every_steps = ticks("save-every")?.unwrap_or(options.save_every_steps).max(1);
    options.name = words.get("name")?.unwrap_or_default();
    options.lobby = words.options.get("lobby").cloned();
    if let Some(places) = words.options.get("found-at") {
        options.found_at = places.split(',').map(str::to_owned).collect();
        let good = options.found_at.iter().all(|place| ff_protocol::is_place(place));
        if !good || options.found_at.len() > ff_protocol::MOST_PLACES || places.len() > 180 {
            return Err(wrong_use("--found-at needs up to 8 HOST:PORT without spaces, together at most 180 letters"));
        }
    }
    let own = [options.listen.to_string()];
    let places = if options.found_at.is_empty() { &own[..] } else { &options.found_at };
    if options.lobby.is_some() && !places.iter().any(|place| is_reachable(place)) {
        say("raiders of other worlds can't find this server: --found-at must say where it is reached from outside");
    }
    options.open_teams = words.options.contains_key("open-teams");
    options.one_team = words.options.contains_key("one-team");
    options.accept_difference = words.options.contains_key("accept-difference");
    options.accept_other_build = words.options.contains_key("accept-other-build");
    options.recover_to = match words.options.get("recover-to").map(String::as_str) {
        Some("damage") => Some(u64::MAX),
        _ => words.get("recover-to")?,
    };
    let metrics = words.options.get("metrics").map(File::create).transpose();
    let metrics = metrics.map_err(|e| Failed(3, format!("--metrics: {e}")))?;
    let (content, map) = words.ground()?;
    for file in &words.round_maps {
        let round = Map::from_pack(&content, &load(file)?).map_err(|e| Failed(3, format!("{file}: {e}")))?;
        options.round_maps.push(Arc::new(round));
    }

    let stop = Stop::default();
    stop.on_signals();
    let server = Server::open(&folder, content, map, options).map_err(|e| {
        said();
        Failed(1, e)
    })?;
    println!("ready {}", server.invitation());
    if let Some(line) = server.lobby_line() {
        println!("{line}");
    }
    let ran = run(server, speed, ticks("ticks")?, &stop, metrics).map_err(|e| Failed(1, e));
    if ran.is_ok() {
        say("stopped in good order");
    }
    said();
    ran
}

/// Can other computers use this `host:port` as it is?
fn is_reachable(place: &str) -> bool {
    place.parse::<std::net::SocketAddr>().map_or(true, |a| !a.ip().is_unspecified() && !a.ip().is_loopback())
}

/// The commit, if whoever built this program gave it in FF_BUILD.
pub(crate) fn build() -> [u8; 20] {
    let mut bytes = [0; 20];
    let text = option_env!("FF_BUILD").unwrap_or("").as_bytes();
    for (byte, two) in bytes.iter_mut().zip(text.chunks_exact(2)) {
        *byte = std::str::from_utf8(two).ok().and_then(|t| u8::from_str_radix(t, 16).ok()).unwrap_or(0);
    }
    bytes
}

fn check_log(words: &[String]) -> Done {
    let words = Words::read(words, &["until", "content", "map"], &[], 2)?;
    let (content, map) = words.ground()?;
    let unreadable = |file: &str, e: ff_save::Error| Failed(3, format!("{file}: {e}"));
    let (save, log) = (&words.rest[0], &words.rest[1]);
    let (head, sections) = decode(&load(save)?).map_err(|e| unreadable(save, e))?;
    let bytes = load(log)?;
    let log = read_log(&bytes).map_err(|e| unreadable(log, e))?;
    let mut game = Game::from_sections(content, map, sections).map_err(|e| Failed(3, format!("{save}: {e}")))?;
    match replay(&mut game, &head, &log, words.get("until")?).map_err(|e| Failed(1, e.to_string()))? {
        Some(difference) => Err(Failed(1, difference.to_string())),
        None => {
            println!("{} records, every hash matches up to step {}", log.records.len(), game.step());
            Ok(())
        }
    }
}

fn print_hash(words: &[String]) -> Done {
    let words = Words::read(words, &[], &[], 1)?;
    let file = &words.rest[0];
    let (_, sections) = decode(&load(file)?).map_err(|e| Failed(3, format!("{file}: {e}")))?;
    println!("{}", hash_sections(&sections));
    for s in &sections {
        println!("{}/{} {} {} bytes", s.id, s.instance, ff_base::StateHash::of(&s.bytes), s.bytes.len());
    }
    Ok(())
}

fn check_save(words: &[String]) -> Done {
    let words = Words::read(words, &["content", "map"], &[], 1)?;
    let file = &words.rest[0];
    let bytes = load(file)?;
    let version = bytes.get(4..6).map_or(0, |v| u16::from_le_bytes([v[0], v[1]]));
    let (head, sections) = decode(&bytes).map_err(|e| Failed(3, format!("{file}: {e}")))?;
    let (content, map) = words.ground()?;
    let game = Game::from_sections(content, map, sections).map_err(|e| Failed(1, format!("{file}: {e}")))?;
    let lost = game.world.imbalance();
    if let Some((item, n)) = lost.first() {
        return Err(Failed(1, format!("{file}: {} items don't add up, first number {}: {n}", lost.len(), item.0)));
    }
    println!("good: version {version}, step {}, world {:016x}, epoch {}", head.step, head.world, game.world.epoch());
    Ok(())
}
