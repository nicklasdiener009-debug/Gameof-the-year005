#!/usr/bin/env python3
"""Builds a large, working test factory out of the game content.

    python3 bigfactory.py CONTENT --machines 5000 --seed 1 --out factory.json

The same content, seed and size always give the same file. The factory is a plain list of
machines, connections and expected amounts; the game's own tools turn it into a save.

How it is built: a "cell" makes one product from raw materials, with every belt and pipe
within its limit. Cells with different products are spread over the sites of all teams until
the wished number of machines is reached. In a cell, all makers of an item are merged into
one trunk line, and the line is split over all users.
"""
import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "content-checker"))
from content_checker.checks import reach                       # noqa: E402
from content_checker.flow import Network, rates                 # noqa: E402
from content_checker.load import LoadError, convert, read_folder  # noqa: E402
from content_checker.model import POWER                         # noqa: E402

VERSION = 1
TEAMS, SITES_PER_TEAM = 5, 4
GAP_CM = 400                     # free space between machines, for belts and players
MAX_CELL = 0.1                   # a cell holds at most this part of all machines


class Builder:
    def __init__(self, data):
        self.data = data
        self.content, _ = convert(data)
        c = self.content
        unlocked = c.start_unlocks.union(*(g.unlocks for g in c.goals))
        made, usable = reach(c, unlocked)
        self.net = Network(c, {p for p in usable if c.processes[p].machine})
        self.line = {}           # best transport per kind
        for t in sorted(data["transports"].values(), key=lambda t: t["id"]):
            if f"transports/{t['id']}" in unlocked:
                size = t.get("per_min") or t.get("litres_per_min") or t.get("max_power_w") or 0
                if t["kind"] not in self.line or size > self.line[t["kind"]][1]:
                    self.line[t["kind"]] = (t, size)
        self.targets = sorted({i for r in data["recipes"].values() if not r.get("alternate")
                               for i in (o["item"] for o in r["outputs"] if not o.get("by_product"))} & made)

    def limit(self, item):
        kind = "belt" if self.content.items[item].form == "solid" else "pipe"
        return self.line[kind][1] if kind in self.line else 0

    def plan_cell(self, target, max_machines):
        """{process: (machines, exact machines)} and flows per minute, or None if it can't run cleanly."""
        c = self.content
        runs = self.net.solve({target: 1})   # strict: nothing is left over that would jam the cell
        if runs is None:
            return None
        flow = {}
        for p, x in runs.items():
            for i, n in c.processes[p].outputs.items():
                if i != POWER:
                    flow[i] = flow.get(i, 0) + n * x
        if any(not self.limit(i) for i in flow):
            return None
        per_min = min(self.limit(i) / n for i, n in flow.items())
        load = {p: x * c.processes[p].seconds / 60 for p, x in runs.items()}   # machines per unit a minute
        # Shrink the cell until it fits. Rounding up adds at most one machine per process.
        while self._count(load, per_min) > max_machines:
            per_min /= 1.25
            if per_min < 1e-4:
                return None
        per_min = float(f"{per_min:.4g}")    # hides tiny differences between computers
        return {p: self._whole(x * per_min) for p, x in sorted(load.items())}, {i: n * per_min for i, n in sorted(flow.items())}, per_min

    @staticmethod
    def _whole(x):
        return max(1, math.ceil(x - 1e-6))

    def _count(self, load, per_min):
        return sum(self._whole(x * per_min) for x in load.values())


class Factory:
    """Collects machines and connections and gives them numbers."""

    def __init__(self, builder):
        self.b = builder
        self.machines, self.links, self.cells = [], [], []

    def add_cell(self, site, target, plan, flows, per_min, origin):
        c, data = self.b.content, self.b.data
        makers, users, power = {}, {}, {"from": [], "to": []}
        first = len(self.machines)
        x = z = depth = width = 0
        row_limit = 20000
        for p, count in plan.items():
            proc = c.processes[p]
            m = data["machines"][proc.machine.split("/")[1]]
            recipe = next((n.split("/")[1] for n in sorted(proc.needs) if n.startswith("recipes/")), None)
            for _ in range(count):
                w, _, d = m["size_cm"]
                if x and x + w > row_limit:
                    x, z, depth = 0, z + depth + GAP_CM, 0
                n = len(self.machines)
                row = {"n": n, "kind": m["id"], "site": site, "pos_cm": [origin[0] + x + w // 2, 0, origin[1] + z + d // 2], "turn": 0}
                if recipe:
                    row["recipe"] = recipe
                if proc.resource:
                    row["resource"] = proc.resource
                fuel = next((f["item"] for f in m.get("fuels", ()) if f["item"] in proc.inputs), None)
                if fuel:
                    row["fuel"] = fuel
                self.machines.append(row)
                x, depth, width = x + w + GAP_CM, max(depth, d), max(width, x + w)
                ports = Ports(m)
                for i in proc.inputs:
                    users.setdefault(i, []).append((n, ports.take(c.items[i].form, "in")))
                for i in proc.outputs:
                    if i != POWER:
                        makers.setdefault(i, []).append((n, ports.take(c.items[i].form, "out")))
                if POWER in proc.outputs:
                    power["from"].append(n)
                elif proc.power_kw:
                    power["to"].append(n)
        lines = []
        for i in sorted(makers):
            to = users.get(i, [])
            if i == target:
                to = to + [("delivery", None)]
            lines.append(self._trunk(i, makers[i], to, flows[i]))
        self.links += lines
        net = {}
        for p, count in plan.items():
            for i, n in rates(c.processes[p]).items():
                if i == POWER:
                    net["w"] = net.get("w", 0) + max(0, -n) / c.processes[p].seconds * count * 1000
        self.cells.append({"site": site, "product": target, "per_min": round(per_min, 4), "machines": [first, len(self.machines)],
                           "power": {**power, "max_w": round(net.get("w", 0))},
                           "flow_per_min": {i: round(n, 4) for i, n in flows.items()}})
        return width, z + depth

    def _trunk(self, item, makers, users, flow):
        kind = "belt" if self.b.content.items[item].form == "solid" else "pipe"
        t = self.b.line[kind][0]
        spots = [self.machines[n]["pos_cm"] for n, _ in makers + users if n != "delivery"]
        reach_cm = sum(max(s[k] for s in spots) - min(s[k] for s in spots) for k in (0, 2)) + GAP_CM
        per_piece = t.get("max_length_cm", 5000)
        line = {"item": item, "transport": t["id"], "from": makers, "to": users, "per_min": round(flow, 4),
                "pieces": len(makers) + len(users) - 1 + math.ceil(reach_cm / per_piece)}
        if kind == "belt":
            line["mergers"], line["splitters"] = len(makers) - 1, len(users) - 1
        return line


class Ports:
    """Hands out the ports of one machine, each once."""

    def __init__(self, machine):
        self.free = {}
        for p in machine["ports"]:
            self.free.setdefault((p["kind"], p["flow"]), []).append(p["id"])

    def take(self, form, flow):
        return self.free[("belt" if form == "solid" else "pipe", flow)].pop(0)


def build(data, machines, seed):
    b, f = Builder(data), None
    rng = random.Random(seed)
    f = Factory(b)
    sites = TEAMS * SITES_PER_TEAM
    size, plans = max(1, int(machines * MAX_CELL)), {}
    left = [0] * sites           # next free place per site
    bag, misses = [], 0
    while len(f.machines) < machines and misses < 3 * len(b.targets):
        room = min(size, machines - len(f.machines))
        if not bag:
            bag = sorted(b.targets, key=lambda _: rng.random())
        target = bag.pop()
        if (target, room) not in plans:
            plans[target, room] = b.plan_cell(target, room)
        plan = plans[target, room]
        if plan is None:
            misses += 1
            continue
        misses = 0
        site = min(range(sites), key=lambda s: (left[s], s))
        # Sites lie 2 km apart; cells in a site stand behind each other.
        _, used = f.add_cell(site, target, *plan, (site % SITES_PER_TEAM * 200000, site // SITES_PER_TEAM * 2000000 + left[site]))
        left[site] += used + 2 * GAP_CM
    totals = {}
    for cell in f.cells:
        totals[cell["product"]] = round(totals.get(cell["product"], 0) + cell["per_min"], 4)
    return {"factory": VERSION, "seed": seed, "teams": TEAMS, "sites": [{"n": s, "team": s // SITES_PER_TEAM} for s in range(sites)],
            "counts": {"machines": len(f.machines), "lines": len(f.links),
                       "belts": sum(x["pieces"] for x in f.links if "mergers" in x),
                       "pipes": sum(x["pieces"] for x in f.links if "mergers" not in x),
                       "mergers": sum(x.get("mergers", 0) for x in f.links),
                       "splitters": sum(x.get("splitters", 0) for x in f.links)},
            "expected_per_min": dict(sorted(totals.items())), "cells": f.cells, "machines": f.machines, "lines": f.links}


def text(factory):
    """One machine or line per row, so that two files can be compared."""
    out = []
    for key, value in factory.items():
        if key in ("cells", "machines", "lines"):
            out.append(f'"{key}": [\n' + ",\n".join(json.dumps(v, separators=(",", ":")) for v in value) + "\n]")
        else:
            out.append(f'"{key}": {json.dumps(value)}')
    return "{" + ",\n".join(out) + "}\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("content")
    ap.add_argument("--machines", type=int, required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    o = ap.parse_args(argv)
    try:
        data = read_folder(o.content)
    except LoadError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2
    factory = build(data, o.machines, o.seed)
    if factory["counts"]["machines"] < 0.99 * o.machines:
        print(f"ERROR only {factory['counts']['machines']} machines could be placed", file=sys.stderr)
        return 1
    body = text(factory)
    Path(o.out).write_text(body, encoding="utf-8")
    print(json.dumps(factory["counts"]), f"{len(factory['cells'])} cells, {len(factory['expected_per_min'])} products, {len(body) / 1e6:.1f} MB")
    print("sha256", hashlib.sha256(body.encode()).hexdigest())
    return 0


if __name__ == "__main__":
    sys.exit(main())
