//! Packs what the menus read from the content folder into the library.

use std::fmt::Write;
use std::path::Path;

fn add(folder: &Path, under: &str, out: &mut String) {
    println!("cargo:rerun-if-changed={}", folder.display());
    let mut entries: Vec<_> = std::fs::read_dir(folder).unwrap().map(|e| e.unwrap().path()).collect();
    entries.sort();
    for path in entries {
        let name = format!("{under}{}", path.file_name().unwrap().to_string_lossy());
        if path.is_dir() {
            add(&path, &format!("{name}/"), out);
        } else if path.extension().is_some_and(|e| e == "json") {
            let whole = path.canonicalize().unwrap().display().to_string();
            writeln!(out, "    ({name:?}, include_bytes!({whole:?})),").unwrap();
        }
    }
}

fn main() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content");
    let mut out = String::from("const FILES: &[(&str, &[u8])] = &[\n");
    add(&root.join("data"), "data/", &mut out);
    add(&root.join("extra"), "extra/", &mut out);
    out.push_str("];\n");
    std::fs::write(Path::new(&std::env::var("OUT_DIR").unwrap()).join("menu_files.rs"), out).unwrap();
}
