//! Builds `c/try.c` with the C compiler of this computer and runs it.
#![cfg(unix)]

use std::path::{Path, PathBuf};
use std::process::Command;

/// The folder where cargo has put the library for this test.
fn libraries() -> PathBuf {
    std::env::current_exe().unwrap().parent().unwrap().to_path_buf()
}

pub fn build() -> PathBuf {
    let here = Path::new(env!("CARGO_MANIFEST_DIR"));
    let out = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join("try");
    let done = Command::new("cc")
        .args(["-std=c11", "-Wall", "-Wextra", "-Werror", "-pedantic", "-D_POSIX_C_SOURCE=199309L", "-o"])
        .arg(&out)
        .arg(here.join("tests/c/try.c"))
        .arg(format!("-L{}", libraries().display()))
        .arg(format!("-Wl,-rpath,{}", libraries().display()))
        .arg("-lff_client_core")
        .output()
        .expect("a C compiler");
    assert!(done.status.success(), "{}", String::from_utf8_lossy(&done.stderr));
    out
}

#[test]
fn an_engine_in_c_can_use_it() {
    let done = Command::new(build()).output().unwrap();
    assert!(done.status.success(), "{}", String::from_utf8_lossy(&done.stderr));
}
