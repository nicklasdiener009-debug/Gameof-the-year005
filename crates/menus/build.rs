//! Packs the pictures of the finished models into the library. A new picture is only a new file in
//! `art/models`, named by its content id, such as `machine.hearth.png`.

use std::fmt::Write;
use std::path::Path;

fn main() {
    let folder = Path::new(env!("CARGO_MANIFEST_DIR")).join("art/models");
    println!("cargo:rerun-if-changed={}", folder.display());
    let mut all: Vec<_> = std::fs::read_dir(&folder).unwrap().map(|e| e.unwrap().path()).collect();
    all.retain(|p| p.extension().is_some_and(|e| e == "png"));
    all.sort();
    let mut out = String::from("&[\n");
    for path in all {
        let key = path.file_stem().unwrap().to_string_lossy();
        writeln!(out, "    ({key:?}, include_bytes!({:?})),", path.canonicalize().unwrap().display().to_string())
            .unwrap();
    }
    out.push(']');
    std::fs::write(Path::new(&std::env::var("OUT_DIR").unwrap()).join("models.rs"), out).unwrap();
}
