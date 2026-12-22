#!/usr/bin/env python3
"""Builds the game's library for engines: client core and menus in one file (crates/client-lib).

    python3 tools/client-core/build.py                 for the system this runs on
    python3 tools/client-core/build.py mac windows     for these, from any system

Writes target/client-core/ (elsewhere with --out): include/ with the headers, a folder for each
system, and manifest.json. Nothing of it goes into git.

A system builds its own library with cargo alone. For another system it takes
`pip install cargo-zigbuild ziglang`, best in a venv whose bin folder is on the PATH.
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
import struct
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CRATE = "crates/client-lib"
CLIENT, MENUS = "crates/client-core/include/ff_client.h", "crates/menus/include/ff_menus.h"
HEADERS = (CLIENT, MENUS, "crates/drawing/include/ff_draw.h", "crates/weather/include/ff_weather.h",
           "crates/client-lib/include/ff_game.h")
HERE = {"Darwin": "mac", "Windows": "windows", "Linux": "linux"}.get(platform.system())
MAC = ("aarch64-apple-darwin", "x86_64-apple-darwin")
OLDEST_MAC = "13.0"
# The folders are named as Unreal names its platforms.
SYSTEMS = {
    "mac": ("Mac", "libff_game.dylib"),
    "windows": ("Win64", "ff_game.dll"),
    "linux": ("Linux", "libff_game.so"),
}


def crates(start=CRATE):
    """The folders of a crate and of all of ours that it is built from."""
    found, open_ = set(), [ROOT / start]
    while open_:
        folder = open_.pop().resolve()
        if folder in found:
            continue
        found.add(folder)
        file = tomllib.loads((folder / "Cargo.toml").read_text("utf-8"))
        for kind in ("dependencies", "build-dependencies"):
            for spec in file.get(kind, {}).values():
                if isinstance(spec, dict) and "path" in spec:
                    open_.append(folder / spec["path"])
    return sorted(found)


def plain(file):
    """The bytes of a text file with the same line ends on every system."""
    return file.read_bytes().replace(b"\r\n", b"\n")


def sources():
    files = [ROOT / name for name in ("Cargo.toml", "Cargo.lock", "rust-toolchain.toml")]
    for folder in crates():
        files += [f for f in (folder / "Cargo.toml", folder / "build.rs") if f.exists()]
        files += [*folder.glob("src/**/*.rs"), *folder.glob("include/*.h")]
        # Words and pictures that the menus carry in them.
        files += [f for kind in ("text", "art") for f in (folder / kind).rglob("*") if f.is_file()]
    files += [f for f in (ROOT / "content/data").rglob("*") if f.is_file()]
    return sorted(files, key=lambda f: f.relative_to(ROOT).as_posix())


def source_hash():
    """Changes when anything changes that the library is built from."""
    all_ = hashlib.sha256()
    for file in sources():
        all_.update(f"{file.relative_to(ROOT).as_posix()}\0{hashlib.sha256(plain(file)).hexdigest()}\n".encode())
    return all_.hexdigest()


def run(*command, **env):
    print("$", " ".join(map(str, command)), flush=True)
    subprocess.run(command, cwd=ROOT, check=True, env={**os.environ, **env})


def target_folder():
    said = subprocess.run(["cargo", "metadata", "--no-deps", "--format-version", "1"], cwd=ROOT, check=True,
                          capture_output=True, text=True)
    return Path(json.loads(said.stdout)["target_directory"])


def cargo(target, built_as, cross, *linker):
    """Builds only the shared library. Gives the folder where it lies."""
    # No folder of the computer that built it stays in the library.
    home = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo"))
    flags = [f"--remap-path-prefix={ROOT}=ff", f"--remap-path-prefix={home}=cargo"]
    flags += [f"-Clink-arg={a}" for a in linker]
    command = ["cargo-zigbuild", "rustc"] if cross else ["cargo", "rustc"]
    run(*command, "-p", "ff-client-lib", "--lib", "--release", "--locked", "--crate-type", "cdylib",
        "--target", target, CARGO_ENCODED_RUSTFLAGS="\x1f".join(flags), MACOSX_DEPLOYMENT_TARGET=OLDEST_MAC)
    return target_folder() / built_as / "release"


def version(header, name):
    lines = (ROOT / header).read_text("utf-8").splitlines()
    return int(next(line.split()[2] for line in lines if line.startswith(f"#define {name}")))


def exported():
    """What the headers declare."""
    text = "".join((ROOT / h).read_text("utf-8") for h in HEADERS)
    words = text.replace("*", " ").replace("(", " ( ").split()
    return sorted({w for w, after in zip(words, words[1:]) if w.startswith(("ff_", "ffm_")) and after == "("})


def import_library(folder):
    """What the Microsoft linker wants beside a DLL that another linker made."""
    names = folder / "ff_game.def"
    names.write_text("LIBRARY ff_game.dll\nEXPORTS\n" + "".join(f"    {n}\n" for n in exported()))
    # Beside cargo-zigbuild, in the same venv.
    python = Path(shutil.which("cargo-zigbuild")).with_name("python.exe" if os.name == "nt" else "python")
    run(python, "-m", "ziglang", "dlltool", "-m", "i386:x86-64", "-d", names, "-l", folder / "ff_game.lib")
    names.unlink()


def both_macs(arm, intel):
    """One file for both kinds of Mac: a list of the parts in big-endian, then each on its own page."""
    page = 1 << 14
    room = lambda size: -(-size // page) * page
    parts = [(0x0100000C, 0, page, arm), (0x01000007, 3, page + room(len(arm)), intel)]
    head = struct.pack(">II", 0xCAFEBABE, len(parts))
    head += b"".join(struct.pack(">5I", kind, sub, at, len(data), 14) for kind, sub, at, data in parts)
    return head.ljust(page, b"\0") + arm.ljust(room(len(arm)), b"\0") + intel


def build(system, to):
    cross = system != HERE
    folder, name = SYSTEMS[system]
    to = to / folder
    shutil.rmtree(to, ignore_errors=True)
    to.mkdir(parents=True)
    if system == "linux":
        target = "x86_64-unknown-linux-gnu"
        zig = cross or shutil.which("cargo-zigbuild") is not None  # then it also runs on older systems
        made = cargo(target + ".2.17" * zig, target, zig, f"-Wl,-soname,{name}")
        shutil.copy2(made / name, to / name)
    elif system == "mac":
        link = f"-Wl,-install_name,@rpath/{name}"
        (to / name).write_bytes(both_macs(*((cargo(t, t, cross, link) / name).read_bytes() for t in MAC)))
    else:
        target = "x86_64-pc-windows-gnu" if cross else "x86_64-pc-windows-msvc"
        made = cargo(target, target, cross)
        shutil.copy2(made / name, to / name)
        if cross:
            import_library(to)
        else:
            shutil.copy2(made / "ff_game.dll.lib", to / "ff_game.lib")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("systems", nargs="*", metavar="system", help=", ".join(SYSTEMS))
    parser.add_argument("--out", type=Path)
    asked = parser.parse_args()
    systems = asked.systems or [HERE]
    if unknown := set(systems) - set(SYSTEMS):
        parser.error(f"unknown: {', '.join(map(str, unknown))}")
    to = (asked.out or target_folder() / "client-core").resolve()
    before = source_hash()
    for system in dict.fromkeys(systems):
        build(system, to)
    if source_hash() != before:
        sys.exit("a source changed during the build; run it again")
    (to / "include").mkdir(exist_ok=True)
    for header in HEADERS:
        (to / "include" / Path(header).name).write_bytes(plain(ROOT / header))

    manifest = to / "manifest.json"
    files = {}
    for system in SYSTEMS:
        for file in sorted((to / SYSTEMS[system][0]).glob("*")):
            files[file.relative_to(to).as_posix()] = file
    # Libraries of an earlier run count only when they were built from the same source.
    old = json.loads(manifest.read_text()) if manifest.exists() else {}
    new = {SYSTEMS[s][0] for s in systems}
    for name in [n for n in files if n.split("/")[0] not in new and old.get("source_sha256") != before]:
        files.pop(name).unlink()
    manifest.write_text(json.dumps({
        "version": version(CLIENT, "FF_CLIENT_VERSION"),
        "menus_version": version(MENUS, "FFM_VERSION"),
        "header_sha256": hashlib.sha256(b"".join(plain(ROOT / h) for h in HEADERS)).hexdigest(),
        "source_sha256": before,
        "files": {n: {"sha256": hashlib.sha256(f.read_bytes()).hexdigest(), "bytes": f.stat().st_size}
                  for n, f in files.items()},
    }, indent=2) + "\n")
    print(manifest.read_text(), end="")


if __name__ == "__main__":
    main()
