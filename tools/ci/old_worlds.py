"""What a world that people play in may hold stays in the content.

A save names everything by its id, and belts by the number of the opening they lead to. If one of
them is gone, the world doesn't open any more. So this compares the content with an earlier commit.
"""
import json
import subprocess
from pathlib import Path

# These have numbers in saves: `Content::names` in crates/content/src/types.rs.
KINDS = ("items", "recipes", "machines", "transports", "structures", "resources", "stages", "unlocks", "clocks")


def held(files):
    """(kind, id) to its openings, out of (path below content/data, text)."""
    found = {}
    for path, text in files:
        kind = Path(path).parts[0]
        if kind in KINDS and path.endswith(".json"):
            for entry in json.loads(text):
                found[kind, entry["id"]] = [(p["kind"], p["flow"]) for p in entry.get("ports", [])]
    return found


def lost(before, now):
    """What a world of before can't find now, in words."""
    problems = []
    for (kind, name), ports in before.items():
        there = now.get((kind, name))
        if there is None:
            problems.append(f"{kind}/{name} is gone from the content, and worlds that hold it would not open any more. "
                            "Put it back")
        elif there[:len(ports)] != ports:
            problems.append(f"{kind}/{name}: its openings were {ports} and are {there}. Belts in old worlds lead to them by "
                            "number, and those worlds would not open any more. Keep their order and add new ones at the end")
    return problems


def files_now(root):
    data = root / "content/data"
    return [(str(p.relative_to(data)), p.read_text(encoding="utf-8")) for p in data.glob("*/*.json")]


def files_at(root, commit):
    def git(*words):
        return subprocess.run(["git", *words], cwd=root, check=True, capture_output=True).stdout.decode()
    names = git("ls-tree", "-r", "--name-only", "-z", f"{commit}:content/data").split("\0")
    return [(name, git("show", f"{commit}:content/data/{name}")) for name in names if name.endswith(".json")]


def check(root, base):
    return lost(held(files_at(root, base)), held(files_now(root)))
