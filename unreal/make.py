#!/usr/bin/env python3
"""Everything the Unreal project needs, in order. The same command for people and the build station.

    python3 unreal/make.py                  everything up to `assets`, for a first start
    python3 unreal/make.py library compile  only these steps
    python3 unreal/make.py walk --out=FOLDER            the fixed walk as single pictures
    python3 unreal/make.py pictures --out=FOLDER        its eight fixed moments

Steps:
    models    our models and pictures, without Unreal (needs numpy, scipy and Pillow)
    library   the Rust library, into unreal/Library
    compile   the C++ modules
    assets    materials, meshes and levels, with every area's script in Make/
    test      the automatic tests named FactoryFighter
    walk, pictures, play, editor

    space     how much room we take, and stops when it is too much

The engine is found by itself; --engine=<folder with Engine in it>, or UE_ROOT, says it outright.
FF_CORE=<another checkout> takes the Rust library from there.
FF_HOME=<folder> is where everything of ours lives on a shared computer: `space` measures it
before each compile and each run of the editor.
"""
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PROJECT = HERE / "FactoryFighter.uproject"
SYSTEM = {"Darwin": "Mac", "Windows": "Win64", "Linux": "Linux"}[platform.system()]
# On a computer that belongs to somebody. First guesses.
LIMIT_GB = 20
FREE_GB = 60
FIRST = ["models", "library", "compile", "assets"]


def stop(text):
    sys.exit(f"make.py: {text}")


def run(*command, **more):
    print("$", " ".join(map(str, command)), flush=True)
    if subprocess.run([str(c) for c in command], **more).returncode:
        stop(f"{Path(str(command[0])).name} failed")


def engine():
    """The folder of the engine whose version the project asks for."""
    for word in sys.argv[1:]:
        if word.startswith("--engine="):
            os.environ["UE_ROOT"] = word[9:]
    wanted = json.loads(PROJECT.read_text("utf-8"))["EngineAssociation"]
    places = [os.environ["UE_ROOT"]] if "UE_ROOT" in os.environ else [
        Path("/Users/Shared") / "Epic Games" / f"UE_{wanted}", f"/opt/UE_{wanted}",
        f"C:/Program Files/Epic Games/UE_{wanted}"]
    for place in map(Path, places):
        file = place / "Engine/Build/Build.version"
        if file.exists():
            v = json.loads(file.read_text("utf-8"))
            if f"{v['MajorVersion']}.{v['MinorVersion']}" != wanted:
                stop(f"{place} is version {v['MajorVersion']}.{v['MinorVersion']}, the project needs {wanted}")
            return place / "Engine"
    stop(f"Unreal {wanted} not found; set UE_ROOT")


def editor():
    folder = engine() / "Binaries" / SYSTEM
    for name in ("UnrealEditor-Cmd", "UnrealEditor.app/Contents/MacOS/UnrealEditor", "UnrealEditor-Cmd.exe"):
        if (folder / name).exists():
            return folder / name
    stop(f"no editor in {folder}")


def size(folder):
    """In bytes, as the disk counts them."""
    total = 0
    for place, _, files in os.walk(folder):
        for name in files:
            try:
                total += os.lstat(os.path.join(place, name)).st_blocks * 512
            except OSError:
                pass  # Gone in the meantime.
    return total


def space():
    """Only where FF_HOME is set: a computer that belongs to somebody."""
    if "FF_HOME" not in os.environ:
        return
    home = Path(os.environ["FF_HOME"]).resolve()
    if home != ROOT and home not in ROOT.parents:
        stop("FF_HOME must hold this checkout")
    # Pictures and logs of earlier runs are only ours and can go.
    for old in ("Saved/Screenshots", "Saved/Logs", "Saved/Crashes", "Saved/Autosaves"):
        shutil.rmtree(HERE / old, ignore_errors=True)
    used, free = size(home), shutil.disk_usage(home).free
    print(f"we take {used / 1e9:.1f} of {LIMIT_GB} GB; {free / 1e9:.0f} GB free on the disk")
    if used > LIMIT_GB * 1e9:
        stop("we take too much room")
    if free < FREE_GB * 1e9:
        stop("too little room left on the disk")


def cache():
    """Unreal's own cache goes in our folder too; its size limit is in Config/DefaultEngine.ini."""
    return [f"-ZenDataPath={Path(os.environ['FF_HOME']).resolve() / 'Cache'}"] if "FF_HOME" in os.environ else []


def models():
    run(sys.executable, HERE / "Make/prepare.py")


def library():
    name = {"Mac": "libff_client_core.dylib", "Win64": "ff_client_core.dll", "Linux": "libff_client_core.so"}[SYSTEM]
    target = HERE / "Library" / SYSTEM / name
    if not shutil.which("cargo"):
        if not target.exists():
            stop(f"no Rust here, and no ready library at {target}")
        print("no Rust here: the ready library is used")
        return
    core = Path(os.environ.get("FF_CORE", ROOT))
    run("cargo", "build", "--release", "-p", "ff-client-core", cwd=core)
    target.parent.mkdir(parents=True, exist_ok=True)
    # A new file, not new contents: a library that is in use stays whole.
    fresh = target.with_suffix(".new")
    shutil.copyfile(Path(os.environ.get("CARGO_TARGET_DIR", core / "target")) / "release" / name, fresh)
    fresh.replace(target)


def compile_():
    batch = engine() / "Build/BatchFiles"
    script = batch / "Build.bat" if SYSTEM == "Win64" else batch / SYSTEM / "Build.sh"
    run(script, "FactoryFighterEditor", SYSTEM, "Development", f"-Project={PROJECT}", "-WaitMutex", "-NoHotReload")


def assets():
    result = HERE / "Saved/assets.txt"
    result.unlink(missing_ok=True)
    subprocess.run([str(editor()), str(PROJECT), *cache(), f"-ExecutePythonScript={HERE / 'Make/assets.py'}",
                    "-unattended", "-nosplash", "-nopause", "-stdout", "-FullStdOutLogOutput"])
    text = result.read_text("utf-8") if result.exists() else "failed: the editor ended before the scripts did"
    print(text)
    if "failed" in text:
        stop("assets")


def test():
    report = HERE / "Saved/Report"
    shutil.rmtree(report, ignore_errors=True)
    subprocess.run([str(editor()), str(PROJECT), *cache(), "-ExecCmds=Automation RunTests FactoryFighter;Quit", f"-ReportExportPath={report}",
                    "-unattended", "-nosplash", "-nopause", "-nullrhi", "-stdout"])
    # On a Mac the exit code says nothing; the report does.
    file = report / "index.json"
    if not file.exists():
        stop("the tests left no report")
    found = json.loads(file.read_text("utf-8-sig"))
    print(f"{found['succeeded']} good, {found['failed']} failed")
    if found["failed"] or not found["succeeded"]:
        stop("tests")


def game(*more, wide=1920, high=1080):
    run(editor(), PROJECT, "/Game/Made/Maps/Yard", *cache(), "-game", "-windowed", f"-ResX={wide}", f"-ResY={high}", "-nosplash", *more)


def out():
    for word in sys.argv[1:]:
        if word.startswith("--out="):
            folder = Path(word[6:]).resolve()
            folder.mkdir(parents=True, exist_ok=True)
            return folder
    stop("where to? --out=FOLDER")


def walk():
    folder = out()
    frames = HERE / "Saved/Screenshots"
    shutil.rmtree(frames, ignore_errors=True)
    # Counts frames, not time: 30 for every second, however long each takes.
    game("-FFWalk", "-benchmark", "-fps=30", "-dumpmovie", "-unattended")
    found = sorted(frames.rglob("MovieFrame*"), key=lambda f: int(re.search(r"(\d+)\.\w+$", f.name)[1]))
    if not found:
        stop("no pictures came out")
    for i, frame in enumerate(found):
        frame.replace(folder / f"{i:05d}{frame.suffix}")
    print(f"{len(found)} pictures in {folder}")


def pictures():
    game("-FFWalk", "-benchmark", "-fps=30", "-unattended", f"-FFPictures={out()}")


def play():
    game()


def open_editor():
    run(editor(), PROJECT, *cache())


STEPS = {"models": models, "library": library, "compile": compile_, "assets": assets, "test": test,
         "space": space, "walk": walk, "pictures": pictures, "play": play, "editor": open_editor}

if __name__ == "__main__":
    chosen = [a for a in sys.argv[1:] if not a.startswith("--")] or FIRST
    unknown = [a for a in chosen if a not in STEPS]
    if unknown:
        stop(f"unknown: {' '.join(unknown)}; there are {' '.join(STEPS)}")
    for step in chosen:
        if step not in ("space", "models"):
            space()
        start = time.monotonic()
        STEPS[step]()
        print(f"{step}: {time.monotonic() - start:.0f} s", flush=True)
