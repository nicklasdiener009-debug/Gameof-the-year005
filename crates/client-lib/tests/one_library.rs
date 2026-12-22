//! The library as an engine finds it.
#![cfg(unix)]

use std::path::{Path, PathBuf};
use std::process::Command;

fn library() -> PathBuf {
    let name = if cfg!(target_os = "macos") { "libff_game.dylib" } else { "libff_game.so" };
    std::env::current_exe().unwrap().with_file_name(name)
}

fn done(command: &mut Command) -> String {
    let done = command.output().expect("a compiler and nm");
    assert!(done.status.success(), "{}", String::from_utf8_lossy(&done.stderr));
    String::from_utf8(done.stdout).unwrap()
}

#[test]
fn an_engine_opens_a_game_and_draws_a_menu_from_it() {
    let here = Path::new(env!("CARGO_MANIFEST_DIR"));
    let program = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join("engine");
    let mut compiler = Command::new("c++");
    compiler.args(["-std=c++17", "-Wall", "-Wextra", "-Werror", "-Wshadow", "-pthread"]);
    for headers in ["include", "../client-core/include", "../drawing/include", "../weather/include", "../menus/include"]
    {
        compiler.arg("-I").arg(here.join(headers));
    }
    done(compiler.arg("-o").arg(&program).arg(here.join("tests/cpp/engine.cpp")).arg("-ldl"));
    let player = Path::new(env!("CARGO_TARGET_TMPDIR")).join("engine-player");
    done(Command::new(program).arg(library()).arg(player));
}

/// Everything the headers declare can be found from outside, and nothing else.
#[test]
fn it_shows_exactly_what_the_headers_declare() {
    let headers = [
        include_str!("../../client-core/include/ff_client.h"),
        include_str!("../../menus/include/ff_menus.h"),
        include_str!("../include/ff_game.h"),
    ];
    let mut declared: Vec<String> = headers
        .iter()
        .flat_map(|header| header.lines().filter(|l| !l.starts_with([' ', '/', '#', '}'])))
        .filter_map(|line| line.split_once('(')?.0.rsplit([' ', '*']).next())
        .filter(|name| name.starts_with("ff"))
        .map(String::from)
        .collect();
    let args: &[&str] = if cfg!(target_os = "macos") { &["-gU"] } else { &["-D", "--defined-only"] };
    let shown = done(Command::new("nm").args(args).arg(library()));
    let mut shown: Vec<String> = shown
        .lines()
        .filter_map(|l| l.split_whitespace().last())
        .map(|name| name.trim_start_matches('_').to_owned())
        .collect();
    declared.sort();
    shown.sort();
    assert!(declared.len() > 30, "{declared:?}");
    assert_eq!(shown, declared);
}
