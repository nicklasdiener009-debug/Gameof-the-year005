//! The program as a person or a script uses it.

mod common;

use common::*;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};

fn call(words: &[&str]) -> Output {
    let content = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data");
    let mut call = Command::new(env!("CARGO_BIN_EXE_ff-server"));
    call.args(words);
    if !words.is_empty() && words[0] != "hash" {
        call.arg("--content").arg(content);
    }
    call.output().unwrap()
}

fn code(words: &[&str]) -> i32 {
    call(words).status.code().unwrap()
}

fn text(bytes: &[u8]) -> &str {
    std::str::from_utf8(bytes).unwrap()
}

/// All files whose name ends like this, sorted.
fn files(folder: &Path, end: &str) -> Vec<PathBuf> {
    let all = std::fs::read_dir(folder).unwrap().map(|f| f.unwrap().path());
    let mut all: Vec<_> = all.filter(|f| f.to_str().unwrap().ends_with(end)).collect();
    all.sort();
    all
}

#[test]
fn run_then_check_hash_and_replay() {
    let folder = Folder::new("program");
    let (world, metrics) = (folder.0.join("world"), folder.0.join("metrics"));
    std::fs::create_dir(&world).unwrap();
    let (w, m) = (world.to_str().unwrap(), metrics.to_str().unwrap());
    let run = ["run", "--world", w, "--speed", "max", "--hash-every", "5", "--save-every", "1000"];
    assert_eq!(code(&run), 1, "there is no world yet");
    let done = call(&[&run[..], &["--new", "3", "--ticks", "500", "--metrics", m]].concat());
    assert!(done.status.success(), "{}", text(&done.stderr));
    let ready = text(&done.stdout).strip_prefix("ready 127.0.0.1:").unwrap().trim();
    assert_eq!(ready.split_once('#').unwrap().1.len(), 64);
    let lines = std::fs::read_to_string(&metrics).unwrap();
    assert_eq!(lines.lines().count(), 25);
    assert!(lines.starts_with("{\"step\":60,\"players\":0,"));

    let (saves, logs) = (files(&world, ".save"), files(&world, ".log"));
    assert!(saves.len() == 2 && !logs.is_empty(), "{saves:?} {logs:?}");
    let (first, last, log) = (saves[0].to_str().unwrap(), saves[1].to_str().unwrap(), logs[0].to_str().unwrap());
    let good = call(&["check", last]);
    assert!(text(&good.stdout).contains("step 1500"), "{}", text(&good.stdout));
    let replay = call(&["replay", first, log]);
    assert!(text(&replay.stdout).contains("every hash matches"), "{}", text(&replay.stderr));
    let (a, b) = (call(&["hash", first]), call(&["hash", last]));
    assert!(a.status.success() && a.stdout != b.stdout && a.stdout == call(&["hash", first]).stdout);

    // The same world goes on. It saves the same step again, and that replaces this file.
    let mut bytes = std::fs::read(last).unwrap();
    assert_eq!(code(&[&run[..], &["--ticks", "10"]].concat()), 0);
    assert_eq!(code(&[&run[..], &["--ticks", "10", "--new", "3"]].concat()), 1, "never over an old world");

    let broken = folder.0.join("broken.save");
    let middle = bytes.len() / 2;
    bytes[middle] ^= 1;
    std::fs::write(&broken, bytes).unwrap();
    assert_eq!(code(&["check", broken.to_str().unwrap()]), 3);
    for wrong in [&["run"][..], &["dance"], &["run", "--world"], &["run", "--world", w, "--speed", "9"], &["hash"]] {
        assert_eq!(code(wrong), 2, "{wrong:?}");
    }
    for place in ["", "here", "a.example:0", "a.example:7000, b.example:7000", "a.example:7000#x:1"] {
        assert_eq!(code(&["run", "--world", w, "--ticks", "1", "--found-at", place]), 2, "{place:?}");
    }
}

/// Neither tokens nor the server's key may get into anything that could be shown around.
#[cfg(unix)]
#[test]
fn secrets_stay_secret() {
    use std::os::unix::fs::PermissionsExt;
    let mut s = Stage::new("secrets", FAST);
    let ada = s.join("Ada", 0);
    s.conjure(ada, &["plank"]);
    s.server.take().unwrap().stop().unwrap();
    let mut seen = 0;
    for file in files(&s.folder.0, "") {
        let bytes = std::fs::read(&file).unwrap();
        let has = |word: &str| bytes.windows(word.len()).any(|w| w == word.as_bytes());
        assert!(!has("the token of"), "{file:?}");
        seen += u32::from(has("Ada") || file.ends_with("identity"));
        if file.ends_with("identity") {
            assert_eq!(std::fs::metadata(&file).unwrap().permissions().mode() & 0o777, 0o600);
        }
    }
    assert!(seen >= 2, "the test looks at the right files");
    assert_eq!(std::fs::metadata(&s.folder.0).unwrap().permissions().mode() & 0o777, 0o700);
}

/// A damaged log stops the start; the operator goes back, or sees what a choice costs.
#[test]
fn a_damaged_world_can_be_opened_by_going_back() {
    let folder = Folder::new("back");
    let world = folder.0.join("world");
    let run = ["run", "--world", world.to_str().unwrap(), "--speed", "max", "--save-every", "1000000"];
    assert_eq!(code(&[&run[..], &["--new", "3", "--ticks", "400"]].concat()), 0);
    // As if the server had been killed before its last save.
    let saves = files(&world, ".save");
    std::fs::remove_file(&saves[1]).unwrap();
    let log = &files(&world, ".log")[0];
    let mut bytes = std::fs::read(log).unwrap();
    let middle = bytes.len() / 2;
    bytes[middle] ^= 1;
    std::fs::write(log, bytes).unwrap();

    let refused = call(&[&run[..], &["--ticks", "10"]].concat());
    assert!(!refused.status.success() && text(&refused.stderr).contains("damaged"), "{}", text(&refused.stderr));
    assert_eq!(code(&[&run[..], &["--recover-to", "yesterday"]].concat()), 2);
    let done = call(&[&run[..], &["--ticks", "10", "--recover-to", "damage"]].concat());
    let said = text(&done.stderr);
    assert!(done.status.success() && said.contains("dropped: 0000000001.log"), "{said}");
    assert!(said.contains("the world goes on from step "), "{said}");
    assert_eq!(files(&world, ".save.dropped").len(), 1);
    assert_eq!(code(&[&run[..], &["--ticks", "10"]].concat()), 0);
}
