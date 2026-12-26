#!/usr/bin/env python3
"""What each guild saves a team in each stage, and that none is the best choice all game long.
A guild may lead in both machine hours and raw goods in one stage, its own, and each leads in something somewhere.
Needs scipy. Usage: guilds.py. Every guild stands for a team in which everybody belongs to it.
Three things are counted for the goods a stage asks for: machine hours, solid raw goods and engine hours. Carters save
none of them: they save room and rounds, which this can't count, so they are only named."""
import json, pathlib, sys
from dataclasses import replace
H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(H.parent/"tools/content-checker"))
from content_checker.checks import reach
from content_checker.flow import Network
from content_checker.load import convert, read_folder
from content_checker.model import POWER
FROM_STAGE = 1   # guilds open with the second stage
NAMES = "machine hours", "raw goods", "engine hours"
c, _ = convert(read_folder(str(H/"data"), str(H.parent/"tools/content-format/check_content.py")), 2.0)
guilds = json.loads((H/"source/guilds.json").read_text())["guilds"]

def with_guild(g):
    out = {}
    for name, p in c.processes.items():
        if p.machine and p.machine.split("/")[-1] in g.get("machines", []):
            p = replace(p, seconds=p.seconds*100/g.get("speed_pct", 100))
            if n := g.get("free_run_every"): p = replace(p, inputs={i: a if i == POWER else a*(n-1)/n for i, a in p.inputs.items()})
            if (n := g.get("extra_run_every")) and len(p.outputs) > 1: p = replace(p, outputs={i: a*(n+1)/n for i, a in p.outputs.items()})
            if POWER in p.outputs: p = replace(p, outputs={i: a*g.get("force_pct", 100)/100 for i, a in p.outputs.items()})
        out[name] = p
    return replace(c, processes=out)

def spent(world):
    out, unlocked = [], set(c.start_unlocks)
    for s in c.stages:
        want = {}
        for g in (g for g in c.goals if g.stage == s.id):
            unlocked |= g.unlocks
            for i, n in g.cost.items(): want[i] = want.get(i, 0)+n
        _, usable = reach(world, unlocked)
        runs = [(world.processes[p], x) for p, x in Network(world, usable).solve(want, strict=False).items()]
        out.append((sum(x*p.seconds for p, x in runs if p.machine and POWER not in p.outputs),
                    sum(x*n for p, x in runs if p.resource for i, n in p.outputs.items() if i != POWER and c.items[i].form == "solid"),
                    sum(x*p.seconds for p, x in runs if POWER in p.outputs)))
    return out

plain, bad = spent(c), []
saves = {g["id"]: [[100*(1-b/a) if a else 0 for a, b in zip(*pair)] for pair in zip(plain, spent(with_guild(g)))]
         for g in guilds if g.get("machines")}
leads = {g: set() for g in saves}; best_at_all = {g: 0 for g in saves}
for n, s in list(enumerate(c.stages))[FROM_STAGE:]:
    top = [max(saves, key=lambda g: saves[g][n][k]) for k in range(3)]
    for k, g in enumerate(top): leads[g].add(f"{NAMES[k]} in {s.id}")
    if top[0] == top[1]: best_at_all[top[0]] += 1   # engine hours belong to the millwrights anyway
print("saves in percent, "+" / ".join(NAMES)+", in "+", ".join(s.id for s in c.stages[FROM_STAGE:]))
for g, rows in saves.items(): print(f"  {g:12}"+"   ".join("/".join(f"{x:4.1f}" for x in row) for row in rows[FROM_STAGE:]))
for g in saves:
    if not leads[g]: bad.append(f"{g} is never the best choice for anything")
    if best_at_all[g] > 1: bad.append(f"{g} save the most machine hours and the most raw goods in {best_at_all[g]} stages")
print(len(bad), "problems"); [print(" -", b) for b in bad]; sys.exit(bool(bad))
