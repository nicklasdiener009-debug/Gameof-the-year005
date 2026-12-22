//! Builds small engines with the C and C++ compiler of this computer and runs them.
#![cfg(unix)]

use std::path::{Path, PathBuf};
use std::process::Command;

/// The folder where cargo has put the library for this test.
fn libraries() -> PathBuf {
    std::env::current_exe().unwrap().parent().unwrap().to_path_buf()
}

/// Compiles a program with every warning as an error, and runs it.
fn works(compiler: &str, standard: &[&str], source: &str) {
    let here = Path::new(env!("CARGO_MANIFEST_DIR"));
    let out = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join(source.replace(['/', '.'], "_"));
    let done = Command::new(compiler)
        .args(standard)
        .args(["-Wall", "-Wextra", "-Werror", "-pedantic", "-o"])
        .arg(&out)
        .arg(here.join("tests").join(source))
        .arg(format!("-L{}", libraries().display()))
        .arg(format!("-Wl,-rpath,{}", libraries().display()))
        .arg("-lff_client_core")
        .output()
        .expect("a compiler");
    assert!(done.status.success(), "{}", String::from_utf8_lossy(&done.stderr));
    let done = Command::new(out).output().unwrap();
    assert!(done.status.success(), "{}", String::from_utf8_lossy(&done.stderr));
}

#[test]
fn an_engine_in_c_can_use_it() {
    works("cc", &["-std=c11", "-D_POSIX_C_SOURCE=199309L"], "c/try.c");
}

#[test]
fn an_engine_in_cpp_can_build_by_looking_and_clicking() {
    works("c++", &["-std=c++17", "-Wshadow", "-Wconversion", "-Wno-sign-conversion"], "cpp/build_a_belt.cpp");
}

#[test]
fn an_engine_in_cpp_can_build_with_keys() {
    works("c++", &["-std=c++17", "-Wshadow", "-Wconversion", "-Wno-sign-conversion"], "cpp/build_with_keys.cpp");
}

/// Every struct of the library has the size and offsets that a compiler of C++ finds in the
/// header, as an engine would.
#[test]
fn header_and_library_agree_in_every_field() {
    let mut code = String::from("#include \"ff_client.h\"\n#include <cstddef>\n");
    let mut names = vec![];
    for (name, size, fields) in ff_client_core::layout() {
        let name = if name.starts_with("Ff") { name.to_string() } else { format!("Ff{name}") };
        code += &format!("static_assert(sizeof({name}) == {size}, \"size of {name}\");\n");
        for (field, offset, size) in *fields {
            code += &format!("static_assert(offsetof({name}, {field}) == {offset}, \"{name}.{field}\");\n");
            code += &format!("static_assert(sizeof({name}::{field}) == {size}, \"size of {name}.{field}\");\n");
        }
        names.push(name);
    }
    let include = Path::new(env!("CARGO_MANIFEST_DIR")).join("include");
    let header = std::fs::read_to_string(include.join("ff_client.h")).unwrap();
    // Every struct that has fields in the header is in the list.
    let ends = header.lines().filter_map(|l| l.split_once("} Ff").map(|e| e.1.split(';').next().unwrap()));
    let in_header: Vec<String> = ends.map(|e| format!("Ff{e}")).collect();
    names.sort();
    let mut sorted = in_header.clone();
    sorted.sort();
    assert_eq!(names, sorted);

    let file = PathBuf::from(env!("CARGO_TARGET_TMPDIR")).join("layout.cpp");
    std::fs::write(&file, code).unwrap();
    let done = Command::new("c++")
        .args(["-std=c++17", "-Wall", "-Wextra", "-Werror", "-pedantic", "-fsyntax-only", "-I"])
        .arg(include)
        .arg(file)
        .output()
        .expect("a C++ compiler");
    assert!(
        done.status.success(),
        "{}{}",
        String::from_utf8_lossy(&done.stdout),
        String::from_utf8_lossy(&done.stderr)
    );
}
