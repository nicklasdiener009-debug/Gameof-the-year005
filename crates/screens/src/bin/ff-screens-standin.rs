//! Answers screens over standard input and output, until the client core does.
//!
//!     ff-screens-standin <content folder> <game file>
//!
//! One question or wish in JSON per line. An answer is its length in bytes, a new line, and
//! that many bytes of JSON.

use ff_screens::{Catalogue, Screens};
use serde_json::{json, Value};
use std::io::{BufRead, Write};
use std::path::Path;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<String> = std::env::args().collect();
    let [_, content, game] = args.as_slice() else {
        return Err("use: ff-screens-standin <content folder> <game file>".into());
    };
    let game = serde_json::from_str(&std::fs::read_to_string(game)?)?;
    let mut screens = Screens::new(Catalogue::load(Path::new(content), "en")?, game);
    let mut out = std::io::stdout().lock();
    for line in std::io::stdin().lock().lines() {
        let answer = match serde_json::from_str::<Value>(&line?) {
            Ok(said) if said["do"].is_string() => screens.send(&said),
            Ok(said) => screens.ask(&said),
            Err(e) => json!({"error": e.to_string()}),
        };
        let text = answer.to_string();
        write!(out, "{}\n{text}", text.len())?;
        out.flush()?;
    }
    Ok(())
}
