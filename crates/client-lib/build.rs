//! Packs the content that only the screens read into the library, so that a game needs no loose files.

use std::fmt::Write;
use std::path::Path;

fn main() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/extra");
    let mut out = String::from("&[\n");
    add(&root, "", &mut out);
    out.push(']');
    std::fs::write(Path::new(&std::env::var("OUT_DIR").unwrap()).join("extra.rs"), out).unwrap();
}

fn add(folder: &Path, before: &str, out: &mut String) {
    println!("cargo:rerun-if-changed={}", folder.display());
    let mut all: Vec<_> = std::fs::read_dir(folder).unwrap().map(|e| e.unwrap().path()).collect();
    all.sort();
    for path in all {
        let name = format!("{before}{}", path.file_name().unwrap().to_string_lossy());
        if path.is_dir() {
            add(&path, &format!("{name}/"), out);
        } else if path.extension().is_some_and(|e| e == "json") {
            let path = path.canonicalize().unwrap();
            writeln!(out, "    ({name:?}, include_bytes!({:?})),", path.display().to_string()).unwrap();
        }
    }
}
