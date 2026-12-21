#!/usr/bin/env python3
"""Compares how many choices a factory asks for: ours against Satisfactory 1.0. Counts and ratios only; none of its data goes into our game.
Usage: choices.py <data1.0.json of github.com/greeny/SatisfactoryTools>
A stage's goods (all unlock costs and the big delivery) are made in a quarter of the stage's planned hours, with normal recipes from raw."""
import json, sys, pathlib, collections, statistics as st
H = pathlib.Path(__file__).resolve().parents[1]
L = lambda k: {e["id"]: e for f in sorted((H/"data"/k).glob("*.json")) for e in json.loads(f.read_text())}

class Game: pass
def ours():
    g = Game(); g.name = "ours"; I,R,M,T,U,S,RES = (L(k) for k in "items recipes machines transports unlocks stages resources".split()); o = lambda x: S[x]["order"]
    pack = lambda r: r["id"].startswith(("fill_","empty_"))
    rec = lambda r: dict(i={p["item"]: p["amount"] for p in r["inputs"]}, o={p["item"]: p["amount"] for p in r["outputs"]}, main=r["outputs"][0]["item"], t=r["duration_ms"]/1000, w=r.get("power_w", M[r["machines"][0]].get("power_w", 0))/1000, st=o(r["stage"]), m=r["machines"][0])
    g.rec = [rec(r) for r in R.values() if not r.get("alternate") and not pack(r)]; g.alt = [rec(r) for r in R.values() if r.get("alternate")]
    g.liq = {i for i in I if I[i]["form"] != "solid"}; g.per = lambda i: 10 if i in g.liq else 1
    g.raw = {r["item"] for r in RES.values()}; g.free = {i for i in I if I[i]["category"] == "by_product"}
    g.hours = {x["order"]: x["planned_hours"] for x in S.values()}; g.need = {n: collections.Counter() for n in g.hours}
    for u in U.values():
        for p in u.get("cost", []): g.need[o(u["stage"])][p["item"]] += p["amount"]
    for x in S.values():
        for p in x["delivery"]: g.need[x["order"]][p["item"]] += p["amount"]
    best = lambda l, n: max([v for s, v in l if s <= n] or [0])
    belts = [(o(t["stage"]), t["per_min"]) for t in T.values() if t["kind"] == "belt"]; gens = [(o(m["stage"]), m["generates_w"]/1000) for m in M.values() if m.get("generates_w")]
    ext = [(o(m["stage"]), m["extract_per_min"]) for m in M.values() if m["id"].startswith("mine_head")]
    g.belt = lambda n: best(belts, n); g.gen = lambda n: best(gens, n); g.mine = lambda n: best(ext, n)
    return g
def theirs(path):
    d = json.load(open(path)); I, B = d["items"], d["buildings"]; g = Game(); g.name = "Satisfactory"
    exec((H/"reference/yardstick.py").read_text().split("allcost=")[0].split("\nO=pathlib")[0].replace("sys.argv[1]", "path"), e := {"path": path}); recs, rst, P, byname, goals = e["recs"], e["rst"], e["P"], e["byname"], e["goals"]
    rec = lambda k, r: dict(i={p["item"]: p["amount"]*(1000 if I[p["item"]]["liquid"] and p["amount"] < 100 else 1) for p in r["ingredients"]}, o={p["item"]: p["amount"]*(1000 if I[p["item"]]["liquid"] and p["amount"] < 100 else 1) for p in r["products"]}, main=r["products"][0]["item"], t=r["time"], w=1000*(B[r["producedIn"][0]]["metadata"].get("powerConsumption") or 0), st=rst.get(k, 5), m=r["producedIn"][0])
    g.rec = [rec(k, r) for k, r in recs.items()]; g.alt = [rec(k, r) for k, r in d["recipes"].items() if r["alternate"] and r["inMachine"]]
    g.liq = {i for i in I if I[i]["liquid"]}; g.per = lambda i: 1000 if i in g.liq else 1
    g.raw = set(e["raws"]); g.free = set(); g.hours = {1: 8, 2: 12, 3: 18, 4: 27, 5: 36}; g.need = {n: collections.Counter() for n in g.hours}
    for _, _, n, c in goals: g.need[n].update(c)
    for n in P: g.need[n].update({byname[x]: a for x, a in P[n].items()})
    g.belt = {1: 120, 2: 270, 3: 480, 4: 780, 5: 1200}.get; g.gen = {1: 30e3, 2: 75e3, 3: 250e3, 4: 2500e3, 5: 2500e3}.get; g.mine = {1: 60, 2: 120, 3: 120, 4: 240, 5: 240}.get
    return g
def flows(g, n, one=None):
    """Pieces of everything for stage n (or for one piece of `one`), and kJ, with the first normal recipe of each product."""
    main = {}
    for r in g.rec:
        if r["main"] not in g.free: main.setdefault(r["main"], r)
    rate, kj = collections.Counter(), 0; todo = [(i, a, 0) for i, a in (one.items() if one else g.need[n].items())]
    while todo:
        i, a, d = todo.pop(); rate[i] += a
        if i in g.raw or i not in main or d > 25: continue
        r = main[i]; k = a/r["o"][i]; kj += k*r["t"]*r["w"]
        todo += [(j, k*b, d+1) for j, b in r["i"].items()]
    return rate, kj
def report(g):
    print(f"\n== {g.name}: {len(g.rec)} normal and {len(g.alt)} found recipes")
    users = collections.defaultdict(set); stages = collections.defaultdict(set)
    for k, r in enumerate(g.rec):
        for i in r["i"]: users[i].add(k); stages[i].add(r["st"])
    made = {r["main"] for r in g.rec}-g.raw; c = [len(users[i]) for i in made if users[i]]
    print(f"products feeding 1 / 2 / 3+ / 6+ recipes: {sum(x==1 for x in c)/len(c):.0%} {sum(x==2 for x in c)/len(c):.0%} {sum(x>=3 for x in c)/len(c):.0%} {sum(x>=6 for x in c)/len(c):.0%}, mean {st.mean(c):.1f}")
    print(f"products used in 2+ stages {sum(len(stages[i])>=2 for i in made)/len(made):.0%}, in 3+ {sum(len(stages[i])>=3 for i in made)/len(made):.0%}")
    old = None
    for n in g.hours:
        f, kj = flows(g, n); mins = g.hours[n]*60/4; r = {i: a/mins for i, a in f.items() if i not in g.liq}; b0, b1 = g.belt(max(1, n-1)), g.belt(n)
        kw = kj/60/mins; keep = [i for i in r if old and i in old]
        print(f"stage {n}: {len(r):3} solids; over one belt of the last stage {sum(x>b0 for x in r.values()):2}, of this stage {sum(x>b1 for x in r.values()):2}; top flow {max(r.values()):6.0f}/min = {max(r.values())/g.mine(n):4.1f} mines; {kw/1000:7.1f} MW = {kw/g.gen(max(1,n-1)):5.1f} old or {kw/g.gen(n):4.1f} new engines" + (f"; of {len(keep)} older products {sum(r[i]>2*old[i] for i in keep)/len(keep):.0%} need 2x, {sum(r[i]>5*old[i] for i in keep)/len(keep):.0%} 5x" if keep else ""))
        old = r if not old else {**old, **{i: max(r[i], old.get(i, 0)) for i in r}}
    base = {}
    def cost(i):
        if i not in base: f, kj = flows(g, 0, {i: 1}); base[i] = (sum(a/g.per(j) for j, a in f.items() if j in g.raw and "water" not in j.lower()), kj)
        return base[i]
    gain = collections.Counter(); best = []
    for r in g.alt:
        q = r["o"][r["main"]]; raw = sum(a*cost(i)[0] for i, a in r["i"].items())/q; en = (sum(a*cost(i)[1] for i, a in r["i"].items())+r["t"]*r["w"])/q; n = cost(r["main"]); m = next((x for x in g.rec if x["main"] == r["main"]), None)
        if not m or not n[0]: continue
        a, b, s = raw/n[0], en/n[1] if n[1] else 1, (q/r["t"])/(m["o"][r["main"]]/m["t"]); best.append(a)
        gain["saves over 25% raw"] += a < .75; gain["saves over 25% force"] += b < .75; gain["makes 1.5x or more per machine"] += s >= 1.5; gain["skips a product"] += len(set(m["i"])-set(r["i"])) > 0; gain["fewer inputs"] += len(r["i"]) < len(m["i"])
    print("found recipes: " + ", ".join(f"{k} {v/len(best):.0%}" for k, v in gain.items()) + f"; median raw x{st.median(best):.2f}, best x{min(best):.2f}")
    print("most used:", ", ".join(f"{i} {len(users[i])}" for i in sorted(made, key=lambda i: -len(users[i]))[:12]))
for g in ([theirs(sys.argv[1])] if len(sys.argv) > 1 else [])+[ours()]: report(g)
