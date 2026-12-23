#!/usr/bin/env python3
"""Can every team dig what the game asks for? Compares the raw goods of each stage with the ore places on the world map.

A team holds its home and up to `sites_per_team` sites in all, picks from its own sites and the wild border ones, and
puts the best mine of the stage on every place. The rule: in no region may digging one raw material take longer than
SHARE of the planned hours, so nobody is stuck behind a single small vein. The market and trade come on top.
Usage: supply.py [data folder]. Needs numpy and scipy; exit code 1 when a rule fails."""
import collections, itertools, json, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; ROOT = H.parent; sys.path.insert(0, str(ROOT/"tools/content-checker"))
from content_checker import checks, flow, hours, load
import numpy as np
from scipy.optimize import linprog
SHARE = .5   # of the planned hours: the other half goes into planning and building
data = load.read_folder(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else H/"data"); c, _ = load.convert(data)
world = json.loads((ROOT/"docs/plan/world-art/map/walls_and_wild/map.json").read_text())
order = {s["id"]: s["order"] for s in data["stages"].values()}; most = data["balance"]["sites_per_team"]["value"]; bad = []

asked = collections.defaultdict(collections.Counter); known = {}   # what each stage's unlocks and delivery cost, and what can be done at its end
for g, unlocked in checks.timeline(c):
    asked[g.stage].update(g.cost); known[g.stage] = checks.reach(c, unlocked)[1]

def rate(resource, stage):
    """The most one place of 100% gives a minute: every mine and tier known when the stage begins."""
    best = 0
    for m in data["machines"].values():
        if resource in m.get("extracts", ()) and order[m["stage"]] <= stage:
            best = max([best, m["extract_per_min"]]+[m["extract_per_min"]*t["speed_pct"]/100 for t in m.get("tiers", ()) if order[t["stage"]] < stage])
    return best

places = collections.defaultdict(collections.Counter)
for v in world["veins"]: places[v["site"]][v["resource"]] += v["purity_pct"]
for r in data["resources"]:
    if not any(r in v for v in places.values()): bad.append(f"{r}: no place on the whole map")

def digging(net, goods, sites, stage):
    """The fewest hours in which these sites give all that `goods` take, power included, and the raw material that decides."""
    b = np.array([goods.get(i, 0) for i in net.items], float)
    raw = sorted({c.processes[p].resource for p in net.pids} - {None})
    dig = np.zeros((len(raw), len(net.pids)+1))
    for k, r in enumerate(raw):
        for j, p in enumerate(net.pids):
            if c.processes[p].resource == r: dig[k, j] = sum(c.processes[p].outputs.values())
        dig[k, -1] = -rate(r, stage)*60*sum(places[x][r] for x in sites)/100
    wide = np.hstack([net.a.toarray(), np.zeros((len(net.items), 1))]); hours_only = np.zeros(len(net.pids)+1); hours_only[-1] = 1
    out = linprog(hours_only, A_ub=np.vstack([-wide, dig]), b_ub=np.concatenate([-b, np.zeros(len(raw))]), bounds=(0, None), method="highs")
    if out.status: return float("inf"), "?"
    tight = [r for r, m in zip(raw, out.ineqlin.marginals[len(net.items):]) if m < -1e-9]
    return out.x[-1], " and ".join(tight)

for s, goods in asked.items():
    n, plan = order[s], data["stages"][s]["planned_hours"]; worst = {}; net = flow.Network(c, {p for p in known[s] if c.processes[p].machine})
    for region in world["regions"]:
        own = [f"{region}_{k}" for k in ("home", "near", "special", "high")]; wild = [x["id"] for x in world["sites"] if x["kind"] == "frontier"]
        # A stage's special goods lie at the border. Two own sites and any borders, so many as a team may hold.
        sets = [own[:2]+list(more) for more in itertools.combinations(own[2:]+wild, most-2)]
        worst[region] = min(digging(net, goods, x, n) for x in sets)
    region = max(worst, key=worst.get); h, r = worst[region]
    print(f"{s}: digging takes at most {h:.1f} of {plan} hours ({r}, {region})")
    for region, (h, r) in worst.items():
        if h > SHARE*plan: bad.append(f"{s}: a team of {region} digs {r} for {h:.0f} hours, the stage has {plan}")
print(len(bad), "problems"); [print(" -", b) for b in bad]; sys.exit(bool(bad))
