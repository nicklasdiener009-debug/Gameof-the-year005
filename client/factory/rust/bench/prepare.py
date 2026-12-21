#!/usr/bin/env python3
"""Turns a test factory from tools/bigfactory into the file the benchmark draws.

    python3 prepare.py <content folder> factory.json project/bench.json

Adds to it what drawing needs and the test factory leaves out: size and ports of each kind of
machine, speed of each belt, and a shape and colour for each item.
"""
import colorsys
import hashlib
import json
import sys
from pathlib import Path

GAP_M = 0.6      # goods on a full belt lie this far apart; decides how fast a belt has to run
ROOFS = {"straw": ("mine", "well", "mill", "wheel", "intake", "engine"), "green": ("joiner", "weaving", "forester", "farm", "pasture", "cooperage"),
         "slate": ("hearth", "kiln", "crucible", "still", "vat", "blast")}
FIRES = {"hearth": 1, "kiln": 1, "crucible": 2, "still": 1, "boiling_vat": 1, "blast_works": 4, "great_engine": 4, "oil_engine": 2, "coal_engine": 2}


def rows(content, folder):
    return [r for f in sorted((content / folder).glob("*.json")) for r in json.loads(f.read_text(encoding="utf-8"))]


def main(content, factory, out):
    content = Path(content)
    data = json.loads(Path(factory).read_text(encoding="utf-8"))
    used = {m["kind"] for m in data["machines"]}
    kinds = {}
    for m in rows(content, "machines"):
        if m["id"] in used:
            roof = next((r for r, words in ROOFS.items() if any(w in m["id"] for w in words)), "tile")
            kinds[m["id"]] = {"size_cm": m["size_cm"], "roof": roof, "chimneys": FIRES.get(m["id"], 0),
                              "ports": {p["id"]: p["pos_cm"] for p in m["ports"]}}
    belts = sorted((t["per_min"], t["per_min"] / 60 * GAP_M) for t in rows(content, "transports") if t["kind"] == "belt")
    items = {}
    for name in sorted({line["item"] for line in data["lines"]}):
        h = hashlib.sha256(name.encode()).digest()
        colour = colorsys.hsv_to_rgb(h[0] / 255, 0.35 + h[1] / 600, 0.45 + h[2] / 600)
        items[name] = {"shape": h[3] % 6, "colour": [round(c, 3) for c in colour]}
    cells = [{"site": c["site"], "machines": c["machines"]} for c in data["cells"]]
    machines = [[m["kind"], m["pos_cm"][0], m["pos_cm"][2]] for m in data["machines"]]
    lines = [{"item": x["item"], "pipe": "mergers" not in x, "from": x["from"], "to": x["to"], "per_min": x["per_min"]} for x in data["lines"]]
    Path(out).write_text(json.dumps({"kinds": kinds, "belts": belts, "gap_m": GAP_M, "items": items, "cells": cells,
                                     "machines": machines, "lines": lines}, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
