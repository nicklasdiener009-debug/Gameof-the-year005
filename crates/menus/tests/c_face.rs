//! Builds `c/try.c` with the C compiler of this computer and runs it.
#![cfg(unix)]

use std::path::{Path, PathBuf};
use std::process::Command;

#[test]
fn an_engine_in_c_can_use_it() {
    let here = Path::new(env!("CARGO_MANIFEST_DIR"));
    let libraries = std::env::current_exe().unwrap().parent().unwrap().to_path_buf();
    let out = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join("try_menus");
    let done = Command::new("cc")
        .args(["-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic", "-o"])
        .arg(&out)
        .arg(here.join("tests/c/try.c"))
        .arg(format!("-L{}", libraries.display()))
        .arg(format!("-Wl,-rpath,{}", libraries.display()))
        .arg("-lff_menus")
        .output()
        .expect("a C compiler");
    assert!(done.status.success(), "{}", String::from_utf8_lossy(&done.stderr));
    // Cargo names a folder first that may hold an older build of the library.
    let done = Command::new(out).arg(here.join("../..")).env("LD_LIBRARY_PATH", &libraries).output().unwrap();
    assert!(done.status.success(), "{}", String::from_utf8_lossy(&done.stderr));
}
