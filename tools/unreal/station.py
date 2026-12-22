#!/usr/bin/env python3
"""The build station: brings one version of the game to life in Unreal, on a computer that has the engine.

    station.py --engine "<folder of Unreal>" --work <empty folder> [--ref origin/main] [--steps build,film]

Gets the version from git, builds our C++, makes levels and materials from our scripts, runs the tests and films the
fixed walk. Everything lands in WORK/out/: result.json, one log per step, and the pictures of the walk in film/.
WORK/out/ holds the last run only. Nothing outside WORK is touched. A step that did not run is "not run", never "passed".
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPOSITORY = "https://github.com/nicklasdiener009-debug/Gameof-the-year005.git"
PROJECT = "unreal/FactoryFighter.uproject"
FREE_BYTES = 15 * 10**9
# Minutes per step. A step that takes longer is stopped and counts as failed.
STEPS = {"build": 60, "generate": 40, "test": 20, "film": 30}
NEEDS = {"generate": ("build",), "test": ("build", "generate"), "film": ("build", "generate")}


def system():
    return {"Darwin": "Mac", "Linux": "Linux", "Windows": "Win64"}[platform.system()]


def programs(engine, kind):
    """Where the engine keeps its build script, the editor without and the editor with a window."""
    binaries = engine / "Engine/Binaries" / kind
    batch = engine / "Engine/Build/BatchFiles"
    if kind == "Win64":
        return batch / "Build.bat", binaries / "UnrealEditor-Cmd.exe", binaries / "UnrealEditor.exe"
    if kind == "Mac":
        return batch / "Mac/Build.sh", binaries / "UnrealEditor-Cmd", binaries / "UnrealEditor.app/Contents/MacOS/UnrealEditor"
    return batch / "Linux/Build.sh", binaries / "UnrealEditor-Cmd", binaries / "UnrealEditor"


def commands(engine, code, out, kind):
    build, quiet, editor = programs(engine, kind)
    project = code / PROJECT
    silent = ["-unattended", "-nosplash", "-nopause", "-stdout", "-FullStdOutLogOutput"]
    return {
        "build": [build, "FactoryFighterEditor", kind, "Development", f"-project={project}", "-waitmutex"],
        "generate": [quiet, project, "-run=pythonscript", f"-script={code / 'unreal/Tools/make_all.py'}", *silent],
        "test": [sys.executable, code / "tools/unreal-check/run.py", "--project", project, "--engine", engine, "--out", out / "test"],
        "film": [editor, project, "-game", "-FFWalk", f"-FFPictures={out / 'film'}", "-RenderOffscreen", "-windowed",
                 "-ResX=1280", "-ResY=720", "-benchmark", "-fps=24", "-nosound", *silent],
    }


def run(command, log, minutes, folder):
    """The step's problem in words, or None."""
    with open(log, "wb") as file:
        try:
            process = subprocess.Popen([str(part) for part in command], cwd=folder, stdout=file, stderr=subprocess.STDOUT,
                                       start_new_session=os.name != "nt")
        except OSError as error:
            return f"cannot start {command[0]}: {error.strerror}"
        try:
            code = process.wait(minutes * 60)
        except subprocess.TimeoutExpired:
            stop(process)
            return f"stopped after {minutes} minutes"
    return f"ended with code {code}" if code else None


def stop(process):
    """Stops the program and what it started, and nothing else."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        os.killpg(process.pid, 9)
    process.wait()


def git(*words, folder=None):
    return subprocess.run(["git", *map(str, words)], cwd=folder, check=True, capture_output=True, text=True).stdout.strip()


def fetch(work, repository, ref):
    code = work / "code"
    if not (code / ".git").is_dir():
        git("clone", "--quiet", repository, code)
    git("fetch", "--quiet", "--prune", "origin", folder=code)
    git("checkout", "--quiet", "--force", "--detach", ref, folder=code)
    return code


def station(engine, work, repository=REPOSITORY, ref="origin/main", steps=tuple(STEPS), kind=None, table=commands, free=FREE_BYTES):
    work.mkdir(parents=True, exist_ok=True)
    out = work / "out"
    code = fetch(work, repository, ref)
    if out.exists():
        shutil.rmtree(out)
    (out / "film").mkdir(parents=True)
    kind = kind or system()
    result = {"version": git("rev-parse", "HEAD", folder=code), "machine": f"{platform.system()} {platform.machine()}",
              "engine": engine_version(engine), "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "steps": {name: {"state": "not run", "why": "not asked for"} for name in STEPS}}
    room = shutil.disk_usage(work).free
    plan = table(engine, code, out, kind)
    for name in STEPS:
        step = result["steps"][name]
        missing = [need for need in NEEDS.get(name, ()) if need in steps and result["steps"][need]["state"] != "passed"]
        if name not in steps:
            continue
        if room < free:
            step["why"] = f"only {room / 1e9:.0f} GB free, {free / 1e9:.0f} GB needed"
            continue
        if missing:
            step["why"] = f"{missing[0]} did not pass"
            continue
        begin = time.monotonic()
        problem = run(plan[name], out / f"{name}.log", STEPS[name], code)
        if name == "film" and not problem and not any((out / "film").iterdir()):
            problem = "no pictures were made"
        step.clear()
        step.update(state="failed" if problem else "passed", seconds=round(time.monotonic() - begin))
        if problem:
            step["why"] = problem
    result["bytes"] = sum(file.stat().st_size for file in work.rglob("*") if file.is_file() and not file.is_symlink())
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n", "utf-8")
    return result


def engine_version(engine):
    try:
        version = json.loads((engine / "Engine/Build/Build.version").read_text("utf-8"))
        return "{MajorVersion}.{MinorVersion}.{PatchVersion}".format(**version)
    except (OSError, ValueError, KeyError):
        return "unknown"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--engine", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--ref", default="origin/main")
    parser.add_argument("--steps", default=",".join(STEPS))
    words = parser.parse_args()
    steps = tuple(words.steps.split(","))
    if unknown := set(steps) - set(STEPS):
        parser.error(f"unknown step {sorted(unknown)[0]}; there are {', '.join(STEPS)}")
    result = station(words.engine.expanduser(), words.work.expanduser().resolve(), ref=words.ref, steps=steps)
    print(json.dumps(result, indent=2))
    return any(result["steps"][name]["state"] != "passed" for name in steps)


if __name__ == "__main__":
    sys.exit(main())
