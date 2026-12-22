#!/usr/bin/env python3
"""Fetches the scanned materials and plants named in scans.json into world/unreal/scans.

They come from Poly Haven and are CC0: free to use, change and pass on. The files stay out of
git; scans.json holds the hash of each, so everyone gets the same ones.

    python3 world/unreal/scans.py                      fetch what is missing
    python3 world/unreal/scans.py add <name> [1k|2k]   look one up and add it to the list
"""
import hashlib
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
LIST = HERE / "scans.json"
TO = HERE / "scans"
MAPS = {"Diffuse": "colour", "nor_dx": "normal", "arm": "arm", "Displacement": "height"}


def get(url):
    ask = urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"})
    with urllib.request.urlopen(ask, timeout=120) as answer:
        return answer.read()


def look_up(name, size):
    files = json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    one = lambda f: {"url": f["url"], "md5": f["md5"], "size": f["size"]}
    if json.loads(get(f"https://api.polyhaven.com/info/{name}"))["type"] == 2:  # a model
        found = files["gltf"][size]["gltf"]
        # What is cut out of a leaf's picture comes apart from it.
        cut = {"textures/alpha.png": one(files["Alpha"][size]["png"])} if "Alpha" in files else {}
        return {f"{name}.gltf": one(found), **{path: one(f) for path, f in found["include"].items()}, **cut}
    return {f"{ours}.{kind}": one(files[theirs][size][kind])
            for theirs, ours in MAPS.items() if theirs in files
            for kind in ["png" if ours == "height" else "jpg"]}


def fetch(name, path, about):
    to = TO / name / path
    if to.exists() and to.stat().st_size == about["size"]:
        return 0
    data = get(about["url"])
    if hashlib.md5(data).hexdigest() != about["md5"]:
        raise SystemExit(f"{name}/{path} is not the file scans.json names")
    to.parent.mkdir(parents=True, exist_ok=True)
    to.write_bytes(data)
    return len(data)


def main():
    known = json.loads(LIST.read_text("utf-8")) if LIST.exists() else {}
    if sys.argv[1:2] == ["add"]:
        name, size = sys.argv[2], (sys.argv[3:] or ["2k"])[0]
        known[name] = {"source": f"https://polyhaven.com/a/{name}", "licence": "CC0-1.0", "size": size, "files": look_up(name, size)}
        LIST.write_text(json.dumps(dict(sorted(known.items())), indent=1) + "\n", "utf-8")
    jobs = [(name, path, about) for name, one in known.items() for path, about in one["files"].items()]
    with ThreadPoolExecutor(8) as pool:
        got = sum(pool.map(lambda job: fetch(*job), jobs))
    print(f"{len(known)} scans, {sum(j[2]['size'] for j in jobs) / 1e6:.0f} MB, {got / 1e6:.0f} MB new")


if __name__ == "__main__":
    main()
