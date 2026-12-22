//! Packs the content into the library, so that an exported game needs no loose files.

use std::fmt::Write;
use std::path::Path;

fn main() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../content/data");
    println!("cargo:rerun-if-changed={}", root.display());
    let mut out = String::from("pub const FILES: &[(&str, &[u8])] = &[\n");
    let mut add = |name: String, path: &Path| {
        let path = path.canonicalize().unwrap();
        writeln!(out, "    ({name:?}, include_bytes!({:?})),", path.display().to_string()).unwrap();
    };
    add("format.json".into(), &root.join("format.json"));
    let mut folders: Vec<_> = std::fs::read_dir(&root).unwrap().map(|e| e.unwrap().path()).collect();
    folders.sort();
    for folder in folders.iter().filter(|f| f.is_dir()) {
        println!("cargo:rerun-if-changed={}", folder.display());
        let mut files: Vec<_> = std::fs::read_dir(folder).unwrap().map(|e| e.unwrap().path()).collect();
        files.sort();
        for file in files.iter().filter(|f| f.extension().is_some_and(|e| e == "json")) {
            let name = |p: &Path| p.file_name().unwrap().to_string_lossy().into_owned();
            add(format!("{}/{}", name(folder), name(file)), file);
        }
    }
    out.push_str("];\n");
    std::fs::write(Path::new(&std::env::var("OUT_DIR").unwrap()).join("files.rs"), out).unwrap();
}
