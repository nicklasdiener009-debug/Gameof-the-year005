#!/usr/bin/env python3
"""The build station: brings one version of the game to life in Unreal, on a computer that has the engine.

    station.py --engine "<folder of Unreal>" --work <empty folder> [--ref origin/main] [--steps compile,walk]

Gets the version from git and calls the steps of its unreal/make.py: compile our C++, make levels and materials, run the
checks of tools/unreal-check, film the fixed walk. Everything lands in WORK/out/: result.json, one log per step, and the pictures in walk/.
WORK/out/ holds the last run only. Nothing outside WORK is touched. A step that did not run is "not run", never "passed".
FF_HOME is set to WORK, so make.py keeps its rules for a computer that belongs to somebody.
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
# Minutes per step of unreal/make.py, in order. A step that takes longer is stopped and counts as failed.
# The last four may first wait 20 minutes for enough free memory, the test twice.
STEPS = {"space": 2, "models": 10, "library": 10, "compile": 80, "assets": 60, "test": 75, "walk": 50}
NEEDS = {"models": ("space",), "library": ("space",), "compile": ("space", "library"), "assets": ("models", "compile"),
         "test": ("compile", "assets"), "walk": ("compile", "assets")}


def commands(engine, code, out):
    """unreal/make.py knows the engine; the station only calls it."""
    make = [sys.executable, code / "unreal/make.py"]
    calls = {name: [*make, name, f"--engine={engine}"] for name in STEPS}
    calls["walk"].append(f"--out={out / 'walk'}")
    calls["test"] = [sys.executable, code / "tools/unreal-check/check.py", f"--project={code / 'unreal'}", f"--engine={engine}",
                     f"--out={out / 'check'}"]
    return calls


def run(command, log, minutes, folder, home):
    """The step's problem in words, or None."""
    with open(log, "wb") as file:
        try:
            process = subprocess.Popen([str(part) for part in command], cwd=folder, stdout=file, stderr=subprocess.STDOUT,
                                       env={**os.environ, "FF_HOME": str(home)}, start_new_session=os.name != "nt")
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


def station(engine, work, repository=REPOSITORY, ref="origin/main", steps=tuple(STEPS), table=commands):
    work.mkdir(parents=True, exist_ok=True)
    out = work / "out"
    code = fetch(work, repository, ref)
    if out.exists():
        shutil.rmtree(out)
    (out / "walk").mkdir(parents=True)
    result = {"version": git("rev-parse", "HEAD", folder=code), "machine": f"{platform.system()} {platform.machine()}",
              "engine": engine_version(engine), "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "steps": {name: {"state": "not run", "why": "not asked for"} for name in STEPS}}
    plan = table(engine, code, out)
    for name in STEPS:
        step = result["steps"][name]
        missing = [need for need in NEEDS.get(name, ()) if need in steps and result["steps"][need]["state"] != "passed"]
        if name not in steps:
            continue
        if missing:
            step["why"] = f"{missing[0]} did not pass"
            continue
        begin = time.monotonic()
        problem = run(plan[name], out / f"{name}.log", STEPS[name], code, work)
        if name == "walk" and not problem and not any((out / "walk").glob("*.*")):
            problem = "no pictures were made"
        step.clear()
        step.update(state="failed" if problem else "passed", seconds=round(time.monotonic() - begin))
        if problem:
            step["why"] = problem
        if name == "test":
            judge(step, result, out / "check/checks.json")
    result["bytes"] = sum(file.stat().st_size for file in work.rglob("*") if file.is_file() and not file.is_symlink())
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n", "utf-8")
    return result


def judge(step, result, file):
    """Copies what tools/unreal-check found. The step only stays "passed" if every check was really measured."""
    try:
        result["checks"] = json.loads(file.read_text("utf-8"))["checks"]
        states = {check["state"] for check in result["checks"].values()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        states = set()
    if step["state"] == "passed" and states != {"passed"}:
        step.update(state="failed" if "failed" in states else "not measured",
                    why="a check failed" if "failed" in states else "not every check could be measured")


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
