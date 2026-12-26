"""Plays the newest version that the day and night round has built, on the computer that builds.

    play.py --work FOLDER

It ends the round first, as the file `stop` does: a game that is running holds its library, and two builds in one
folder spoil each other. start.cmd goes on again afterwards. Your worlds stay in FOLDER/player.
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

import watch


def text(file, otherwise=""):
    try:
        return file.read_text("utf-8-sig").strip()
    except OSError:
        return otherwise


def play(work, wait=1.0, patience=600):
    code = work / "code"
    if not (code / "unreal/Content/Made/Maps/Yard.umap").exists():
        print("There is nothing to play yet: the first build has to finish. Double-click start.cmd and leave it running.")
        return 1
    (work / "stop").write_text("", "utf-8")
    until = time.monotonic() + patience
    while not (held := watch.lock(work)):
        if time.monotonic() > until:
            print("The build does not stop. Close its window and try again.")
            return 1
        time.sleep(wait)
    with held:
        env = {**os.environ, "FF_HOME": str(work), "FF_LIMIT_GB": text(work / "limit.txt") or "120",
               "CARGO_TARGET_DIR": str(work / "target"), "PYTHONUTF8": "1"}
        if engine := text(work / "engine.txt"):
            env["UE_ROOT"] = engine
        # A round that was ended halfway leaves half a build: these finish it, and are quick when nothing is missing.
        for steps in (["library", "compile"], ["play"]):
            code_of = subprocess.run([sys.executable, str(code / "unreal/make.py"), *steps], cwd=code, env=env).returncode
            if code_of:
                return code_of
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--work", type=Path, required=True)
    return play(parser.parse_args().work.resolve())


if __name__ == "__main__":
    sys.exit(main())
