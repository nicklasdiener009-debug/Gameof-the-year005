//! A player without a screen, for bots in any language. It uses the same client core as the
//! real game. One JSON object a line on the standard input, one line back for each.
//!
//!     ff-player ADDRESS NAME TEAM TOKEN [--code JOIN_CODE] [--content DIR] [--map FILE]
//!
//! {"send": "Put", ...}   a wish; the answer has its "ticket"
//! {"walk": [x, z], "near": mm}   goes there in a straight line, around what is in the way
//! {"stop": true}         stands still
//! {"look": true}         everything the player sees, and what happened since the last look
//!
//! All lengths are millimetres. The end of the input ends the player, without a goodbye.

use ff_api::TeamId;
use ff_client_core::Client;
use ff_content::Content;
use ff_player::legs::Legs;
use ff_player::words;
use ff_terrain::Map;
use serde_json::{json, Value};
use std::io::{BufRead, Write};
use std::path::Path;
use std::sync::mpsc::{channel, RecvTimeoutError};
use std::sync::Arc;
use std::time::{Duration, Instant};

const FRAME: Duration = Duration::from_micros(16_667);

fn open(words: &[String]) -> Result<Client, String> {
    let (mut plain, mut folder, mut map, mut code) = (vec![], None, None, None);
    let mut words = words.iter();
    while let Some(word) = words.next() {
        match word.as_str() {
            "--content" => folder = words.next(),
            "--map" => map = words.next(),
            "--code" => code = words.next(),
            _ => plain.push(word),
        }
    }
    let [address, name, team, token] = plain[..] else {
        return Err("ff-player ADDRESS NAME TEAM TOKEN [--code JOIN_CODE] [--content DIR] [--map FILE]".into());
    };
    let content = Arc::new(match folder {
        Some(folder) => Content::load(Path::new(folder))?,
        None => ff_client_core::content()?,
    });
    let map = match map {
        Some(file) => {
            let bytes = std::fs::read(file).map_err(|e| format!("{file}: {e}"))?;
            Map::from_pack(&content, &bytes).map_err(|e| format!("{file}: {e}"))?
        }
        None => Map::test_map(&content),
    };
    let team = TeamId(team.parse().map_err(|_| "the team is a number")?);
    let code = code.map_or("", String::as_str);
    Client::connect_with_code(content, Arc::new(map), address, name, team, token, code)
}

fn answer(client: &mut Client, legs: &mut Legs, line: &str) -> Result<Value, String> {
    let ask: Value = serde_json::from_str(line).map_err(|e| e.to_string())?;
    if let Some(what) = ask["send"].as_str() {
        let command = words::command(client.content(), what, &ask)?;
        return Ok(json!({ "ticket": client.send(command) }));
    }
    if let Some(to) = ask["walk"].as_array() {
        let at = |i: usize| to.get(i).and_then(Value::as_f64).ok_or("walk needs [x, z]");
        *legs = Legs::to(at(0)?, at(1)?, ask["near"].as_f64().unwrap_or(2000.0));
        return Ok(json!({}));
    }
    if ask["stop"] == true {
        *legs = Legs::default();
        return Ok(json!({}));
    }
    if ask["look"] == true {
        return Ok(words::look(client, legs.arrived()));
    }
    Err("nothing I know".into())
}

fn play(mut client: Client) {
    let (tell, asked) = channel();
    std::thread::spawn(move || {
        let lines = std::io::stdin().lock().lines().map_while(Result::ok);
        lines.map(|line| tell.send(line)).take_while(Result::is_ok).for_each(drop);
    });
    let (mut legs, mut last, mut out) = (Legs::default(), Instant::now(), std::io::stdout().lock());
    loop {
        let now = Instant::now();
        if now - last >= FRAME {
            let me = client.me();
            let keys = legs.step(me.pos, me.turn, me.on_ground, now - last);
            client.send(keys);
            client.update((now - last).as_micros() as u64);
            last = now;
        }
        let line = match asked.recv_timeout((last + FRAME).saturating_duration_since(now)) {
            Ok(line) => line,
            Err(RecvTimeoutError::Timeout) => continue,
            Err(RecvTimeoutError::Disconnected) => return,
        };
        let back = answer(&mut client, &mut legs, &line).unwrap_or_else(|e| json!({ "wrong": e }));
        if writeln!(out, "{back}").and_then(|()| out.flush()).is_err() {
            return;
        }
    }
}

fn main() {
    let words: Vec<String> = std::env::args().skip(1).collect();
    match open(&words) {
        Ok(client) => play(client),
        Err(e) => {
            eprintln!("{e}");
            std::process::exit(2);
        }
    }
}
