#!/usr/bin/env python3
"""Puts a ready-made server into one file: program, content, maps, scripts and README.txt.

    python3 tools/server/pack.py --out FOLDER [--maps FOLDER] [--target x86_64-pc-windows-gnu or x86_64-unknown-linux-musl]

`--maps` has the maps the players' games were made with (default: client/world/maps and
unreal/Data/Made of this checkout, where unreal/make.py puts them). Missing ones are made, which
needs numpy and scipy and some minutes. Players need the same maps and the same commit.
Without --target a program for Linux runs only where the system is as new as this one; the musl one runs everywhere.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = HERE.parents[1]
# Where FFLinkSubsystem.cpp looks for them in unreal/Data/Made. The two abbeys are different maps.
MAPS = ("world.ffmap", "abbey.ffmap", "expeditions/abbey.ffmap", "expeditions/kings_road.ffmap", "expeditions/salt_mine.ffmap")


def run(*words, **more):
    subprocess.run([str(w) for w in words], check=True, cwd=CORE, **more)


def maps(given, into):
    """World and expeditions, taken from a finished game or made anew."""
    places = [given] if given else [CORE / "unreal/Data/Made", CORE / "client/world/maps"]
    (into / "expeditions").mkdir(parents=True)
    for name in MAPS:
        if file := next((p / name for p in places if (p / name).exists()), None):
            shutil.copyfile(file, into / name)
    if not (into / MAPS[0]).exists():
        run(sys.executable, "world/build_map.py", into / MAPS[0])
    if not (into / MAPS[1]).exists():
        run(sys.executable, "world/build_abbey.py", into / MAPS[1])
    if not all((into / name).exists() for name in MAPS[2:]):
        run(sys.executable, "world/build_extraction.py", into / "expeditions", "--packs-only")
    for file in into.rglob("*"):
        # What only the pictures need.
        if file.is_file() and file.suffix != ".ffmap":
            file.unlink()


def main():
    words = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    words.add_argument("--out", type=Path, required=True)
    words.add_argument("--maps", type=Path)
    words.add_argument("--target", help="for another system than this one")
    words = words.parse_args()
    windows = "windows" in words.target if words.target else os.name == "nt"
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=CORE, capture_output=True, text=True, check=True).stdout.strip()
    # The program knows its commit, so it sees when a world comes from another version.
    run("cargo", "build", "--release", "-q", "-p", "ff-server", *(["--target", words.target] if words.target else []), env={**os.environ, "FF_BUILD": commit})
    built = Path(os.environ.get("CARGO_TARGET_DIR", CORE / "target")) / (words.target or "") / "release"
    words.out.mkdir(parents=True, exist_ok=True)
    name = f"factory-fighter-server-{'windows' if windows else sys.platform}-{commit[:8]}"
    with tempfile.TemporaryDirectory() as scratch:
        folder = Path(scratch) / "factory-fighter-server"
        folder.mkdir()
        program = "ff-server.exe" if windows else "ff-server"
        shutil.copy(built / program, folder / program)
        (folder / program).chmod(0o755)
        shutil.copytree(CORE / "content/data", folder / "content/data")
        maps(words.maps, folder / "maps")
        scripts = ("server.cmd", "on_at_start.cmd", "not_at_start.cmd", "on_at_start.ps1") if windows else ("server.sh", "on_at_start.sh")
        for script in (*scripts, "README.txt"):
            # Windows wants its own ends of lines, above all in a .cmd.
            (folder / script).write_text((HERE / script).read_text("utf-8"), "utf-8", newline="\r\n" if windows else "\n")
            (folder / script).chmod(0o755 if script.endswith(".sh") else 0o644)
        if windows:
            done = words.out / f"{name}.zip"
            with zipfile.ZipFile(done, "w", zipfile.ZIP_DEFLATED) as pack:
                for file in sorted(folder.rglob("*")):
                    pack.write(file, file.relative_to(scratch))
        else:
            done = words.out / f"{name}.tar.gz"
            with tarfile.open(done, "w:gz") as pack:
                pack.add(folder, folder.name, filter=lambda one: one.replace(uid=0, gid=0, uname="", gname="", deep=False))
    print(done)


if __name__ == "__main__":
    main()
