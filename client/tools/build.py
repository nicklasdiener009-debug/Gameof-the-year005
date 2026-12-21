#!/usr/bin/env python3
"""Builds the Rust libraries of the client into client/bin/.

    python3 client/tools/build.py                       for this computer
    python3 client/tools/build.py --target mac windows  for others, needs cargo-zigbuild and zig
    python3 client/tools/build.py --debug               quicker to build, slower to run

An area adds its library by adding a line to LIBRARIES.
"""
import argparse
import os
import platform
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CLIENT = Path(__file__).resolve().parents[1]
# Every crate builds into target/ of the repository: its .cargo/config.toml says so.
TARGET = CLIENT.parent / "target"
# Folder of the crate, and the name of its library.
LIBRARIES = {"link": "ff_link", "factory/rust": "ff_draw", "world/native": "ff_land"}
TARGETS = {
    "linux": (["x86_64-unknown-linux-gnu"], "lib{}.so"),
    "windows": (["x86_64-pc-windows-gnu"], "{}.dll"),
    "mac": (["aarch64-apple-darwin", "x86_64-apple-darwin"], "lib{}.dylib"),
}


def build(folder, name, target, debug, here):
    triples, pattern = TARGETS[target]
    kind = "debug" if debug else "release"
    for triple in triples:
        command = ["cargo", "build" if target == here else "zigbuild", "--quiet"]
        command += [] if debug else ["--release"]
        # Without a target Cargo reuses what tests and editors already built.
        command += [] if target == here else ["--target", triple]
        subprocess.run(command, cwd=CLIENT / folder, check=True)
        made = Path(os.environ.get("CARGO_TARGET_DIR", TARGET / folder.replace("/", "-")))
        made = made / ("" if target == here else triple) / kind / pattern.format(name)
        suffix = f".{triple.split('-')[0]}" if target == "mac" and target != here else ""
        out = CLIENT / "bin" / (target + suffix)
        out.mkdir(parents=True, exist_ok=True)
        shutil.copy2(made, out / pattern.format(name))
        print(f"{out.relative_to(CLIENT)}/{pattern.format(name)}")


def main():
    p = argparse.ArgumentParser()
    here = {"Linux": "linux", "Darwin": "mac", "Windows": "windows"}[platform.system()]
    p.add_argument("--target", nargs="+", choices=TARGETS, default=[here])
    p.add_argument("--debug", action="store_true")
    a = p.parse_args()
    jobs = [(f, n, t, a.debug, here) for f, n in LIBRARIES.items() if (CLIENT / f / "Cargo.toml").exists()
            for t in a.target]
    with ThreadPoolExecutor(2) as pool:
        try:
            list(pool.map(lambda j: build(*j), jobs))
        except subprocess.CalledProcessError as e:
            sys.exit(e.returncode)


if __name__ == "__main__":
    main()
