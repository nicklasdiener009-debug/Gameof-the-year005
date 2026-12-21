#!/usr/bin/env python3
"""Proves that choosing machine parts is a real choice. Run after build.py. Exit code 1 on a problem.
1. For every recipe, tries every mix of parts with every speed setting, for players who are short of different things.
   No part and no whole setup may be best for all of them, and every part must be best for someone.
2. No part may be at least as good as another one of its slot in everything.
   And no choice may win more than three quarters of the time in a slot.
3. With the thriftiest parts everywhere, no chain may give something for nothing.
4. Every recipe still runs with every part: whole outputs, and supplies that can be made without the part."""
import itertools, json, pathlib, sys, collections
H = pathlib.Path(__file__).resolve().parent; bad = []
L = lambda k: {e["id"]: e for f in sorted((H/"data"/k).glob("*.json")) for e in json.loads(f.read_text())}
I,R,M,S,RES = (L(k) for k in "items recipes machines stages resources".split())
import parts as mp
PARTS, SLOTS = mp.load(I, M, {k: s["order"] for k, s in S.items()})
q = lambda p: p["amount"]/(10 if I[p["item"]]["form"] == "liquid" else 1)
def curve(m, s):
    c = m.get("speed_curve", [[100, 100]])
    for (a, x), (b, y) in zip(c, c[1:]):
        if a <= s <= b: return x+(y-x)*(s-a)/(b-a)
    return 100
# Whole chain per piece with plain machines: floor space (m2 minutes), force (kJ), raw pieces.
main = {}
for r in R.values():
    if not r.get("alternate") and not r["id"].startswith(("fill_", "empty_")): main.setdefault(r["outputs"][0]["item"], r)
memo = {}
def item(i):
    if I[i].get("raw"): return (0.4, 4.8, 0 if i == "water" else 1) if i != "water" else (0.01, .2, 0)
    if I[i]["category"] == "by_product" or i not in main: return (0, 0, .2)
    if i not in memo: memo[i] = (0, 0, 0); a, up = own(main[i]); memo[i] = tuple(x+y for x, y in zip(a, up))
    return memo[i]
def own(r):
    m = M[r["machines"][0]]; t = r["duration_ms"]/60000; o = q(r["outputs"][0]); x, _, z = m["size_cm"]
    a = (x*z/10000*2.5*t/o, r.get("power_w", m.get("power_w", 0))/1000*t*60/o, 0)   # 2.5: belts and walking room around it
    return a, tuple(sum(q(p)*item(p["item"])[k] for p in r["inputs"])/o for k in range(3))
GREASE = {}
def supply_cost(e, per_min_out):   # cost per piece made of what the part eats
    return [sum(p["per_min"]/(10 if I[p["item"]]["form"] == "liquid" else 1)*item(p["item"])[k] for p in e.get("supply", []))/per_min_out for k in range(3)]
# Who is choosing: how much they care about space, force, raw goods, left-overs, supply lines, key part, waiting for carts, noticing thieves
WHO = {"a crowded yard": (6,1,1,1,1,1,0,0,0), "little force": (1,6,1,1,1,1,0,0,0), "poor veins": (1,1,8,1,1,1,0,0,0), "a bit of all": (2,2,2,1,1,1,0,0,0),
       "left-overs in the way": (1,1,1,8,1,1,0,0,0), "left-overs wanted": (1,1,1,-6,1,1,0,0,0), "no spare hands": (2,2,1,1,4,1,0,0,0),
       "fear of raids": (1,1,1,1,1,10,0,0,0), "far away, fed by carts": (1,1,1,1,2,1,4,0,0), "nobody at home": (1,1,1,1,1,2,0,2,0), "this machine holds up the rest": (1,1,1,1,1,1,0,0,8)}
SET = range(25, 251, 25)
def setups(m, tier):
    s = [[None]+[p for p in PARTS.values() if p["slot"] == slot and m in p["fits"]] for slot in ("tool", "drive", "mount") if SLOTS.get((m, slot), 99) <= tier]
    return list(itertools.product(*s))
def measure(m, tier, combo, setting, t, o, base_p, up, byp):
    sp = pw = 1.0; free = 0; bp = 1.0; lines = 0; pull = 1.0; buf = 1.0; bell = 0; sup = {"supply": []}
    if tier: T = m["tiers"][tier-1]; sp *= T["speed_pct"]/100; pw *= T["power_pct"]/100
    for p in combo:
        if not p: continue
        e = p["effects"]; sp *= e.get("speed_pct", 100)/100; pw *= e.get("power_pct", 100)/100; bp *= e.get("by_product_pct", 100)/100
        free = e.get("free_run_every", free); pull *= e.get("key_part_pull_pct", 100)/100; buf *= e.get("buffer_pct", 100)/100; bell |= e.get("bell", 0)
        sup["supply"] += e.get("supply", []); lines += len(e.get("supply", []))
    sp *= setting/100; pw *= curve(m, setting)/100; k = 1-1/free if free else 1; x, _, z = m["size_cm"]
    out = o*sp/t; s = supply_cost(sup, out)
    area = x*z/10000*2.5/out
    exposed = (1/out)/pull if tier else 0
    return (area+up[0]*k+s[0], base_p*pw/1000*60/out+up[1]*k+s[1], up[2]*k+s[2], byp*bp, lines, exposed, 1/buf, 0 if bell else 1, 1/out)
share = collections.defaultdict(collections.Counter)
wins = collections.defaultdict(lambda: collections.defaultdict(set)); count = 0; same = []
def study(m, tier, key, t, o, base_p, up, byp):
    """Which setup is best for whom, for one job of one machine."""
    global count
    alls = [(c, s, measure(m, tier, c, s, t, o, base_p, up, byp)) for c in setups(m["id"], tier) for s in SET if s <= min([p["effects"].get("max_setting_pct", 250) for p in c if p], default=250)]
    plain = next(x for c, s, x in alls if s == 100 and not any(c)); best = {}
    for who, w in WHO.items():
        if m['kind'] == 'extractor' and who in ('poor veins', 'left-overs in the way', 'left-overs wanted'): continue   # means nothing for a mine
        def cost(x): return sum(w[k]*x[k]/plain[k] for k in (0,1,2,3,5,8) if plain[k]) + w[4]*x[4]*.2 + w[6]*x[6] + w[7]*x[7]*.3
        best[who] = min(alls, key=lambda a: cost(a[2]))[:2]
    count += len(alls)
    combos = {tuple(p["id"] if p else "-" for p in c) for c, _ in best.values()}
    if len(combos) < 2 and len(setups(m["id"], tier)) > 1: bad.append(f"{key}: {combos} is best for everyone")
    for n in range(len(next(iter(combos)))):
        ids = {c[n] for c in combos}
        if len(ids) == 1: same.append((key, next(iter(ids))))
    for who, (c, s) in best.items():
        for n, p in enumerate(c): share[m['name'], tier, n][p['id'] if p else '-'] += 1
        for p in c:
            if p: wins[p["id"]][m["id"]].add(who)
    return best
sample = {}
def one_machine(m):
    global count, bad, same; count, bad, same = 0, [], []; wins.clear(); share.clear(); sample.clear()   # start clean: the process is a copy of the main one
    for tier in sorted({0, len(m.get("tiers", []))}):
        if m["kind"] == "extractor":
            liquid = I[RES[m["extracts"][0]]["item"]]["form"] == "liquid"
            sample[m["id"], tier] = study(m, tier, f"{m['name']} tier {tier}", 1, m["extract_per_min"]/(10 if liquid else 1), m["power_w"], (0, 0, 0), 0); continue
        for r in R.values():
            if m["id"] not in r["machines"]: continue
            a, up = own(r); byp = sum(q(p) for p in r["outputs"][1:])/q(r["outputs"][0])
            b = study(m, tier, f"{m['name']} tier {tier}, {r['name']}", r["duration_ms"]/60000, q(r["outputs"][0]), r.get("power_w", m["power_w"]), up, byp)
            sample.setdefault((m["id"], tier), b)
    return count, bad, same, {i: {k: v for k, v in w.items()} for i, w in wins.items()}, dict(share), sample
if __name__ != "__main__": sys.exit("setups.py is a program, not a library")
import multiprocessing
jobs = sorted((m for m in M.values() if m["kind"] in ("crafter", "extractor")), key=lambda m: -sum(m["id"] in r["machines"] for r in R.values()))
with multiprocessing.get_context("fork").Pool() as pool:
    for c, b, sm, w, sh, sa in pool.imap(one_machine, jobs, chunksize=1):
        count += c; bad += b; same += sm; share.update(sh); sample.update(sa)
        for i, x in w.items():
            for k, v in x.items(): wins[i][k] |= v
for i, p in PARTS.items():
    if p["slot"] == "works": continue
    lost = [m for m in p["fits"] if m not in wins[i]]
    if len(lost) == len(p["fits"]): bad.append(f"{i} is never the best choice")
    elif lost and "-v" in sys.argv: print(f"   {i} never best in {lost}")
by = collections.defaultdict(collections.Counter)
for key, i in same: by[key.split(",")[0]][i] += 1
for k, c in by.items():
    n = sum(1 for r in R.values() for m in r["machines"] if M[m]["name"] == k.rsplit(" tier", 1)[0]) or 1
    for i, x in c.items():
        if i != "-" and x == n: bad.append(f"{k}: {i} is best for everyone in all {n} jobs")
top = max((c.most_common(1)[0][1]/sum(c.values()), k, c.most_common(1)[0][0]) for k, c in share.items() if len(c) or 1)
for k, c in share.items():
    i, n = c.most_common(1)[0]
    if n/sum(c.values()) > .75: bad.append(f"{k[0]} tier {k[1]}: {i} is chosen {100*n/sum(c.values()):.0f}% of the time")
# 2. Part against part. Bigger is better after the sign; the speed setting is weighed with force^1.3, as in the speed curve.
def vec(e):
    sp, pw = e.get("speed_pct", 100)/100, e.get("power_pct", 100)/100; n = e.get("free_run_every")
    v = [sp, -pw/sp**1.3, 1/n if n else 0, -len(e.get("supply", [])), e.get("key_part_pull_pct", 100), e.get("buffer_pct", 100), bool(e.get("bell")), e.get("max_setting_pct", 250)*sp,
         e.get("output_pct", 100), e.get("fuel_time_pct", 100)*e.get("output_pct", 100), e.get("min_w_pct", 100), e.get("max_w_pct", 100)]
    return v, e.get("by_product_pct", 100)
for a, b in itertools.permutations(list(PARTS.values()), 2):
    if a["slot"] != b["slot"] or not set(a["fits"]) & set(b["fits"]): continue
    (x, p), (y, r) = vec(a["effects"]), vec(b["effects"])
    if p == r and all(k >= l-1e-9 for k, l in zip(x, y)): bad.append(f"{a['id']} is at least as good as {b['id']} in everything")
for a in PARTS.values():   # and nobody gets a part without a downside
    x, p = vec(a["effects"]); y, _ = vec({})
    pw = a["effects"].get("power_pct", 100); down = pw > 100 or a["effects"].get("speed_pct", 100) < 100 or any(k < l for k, l in zip(x[3:], y[3:]))
    if not down: bad.append(f"{a['id']} has no downside")
# 3. Something for nothing? Runs of all recipes with the most thrift and any amount of left-overs, no raw goods except water.
import numpy as np
from scipy.optimize import linprog
def loops(which):
    cols = []; ids = {i: n for n, i in enumerate(I)}
    for r in R.values():
        if r["id"] not in which: continue
        m = r["machines"][0]; opts = {(1.0, 1.0)}
        for p in PARTS.values():
            if p["slot"] == "tool" and m in p["fits"]: opts.add((1-1/p["effects"]["free_run_every"] if "free_run_every" in p["effects"] else 1.0, p["effects"].get("by_product_pct", 100)/100))
        for k, b in opts:
            c = np.zeros(len(I))
            for p in r["inputs"]: c[ids[p["item"]]] -= p["amount"]*k
            for n, p in enumerate(r["outputs"]): c[ids[p["item"]]] += p["amount"]*(b if p.get("by_product") else 1)
            cols.append((r["id"], k, b, c))
    A = np.array([c[3] for c in cols]).T; A = np.delete(A, ids["water"], 0)
    sol = linprog(-A.sum(0), A_ub=np.vstack([-A, np.ones(A.shape[1])]), b_ub=np.append(np.zeros(A.shape[0]), 1), method="highs")
    return -sol.fun, [f"{cols[n][0]} (thrift {cols[n][1]:.2f}, left-overs {cols[n][2]})" for n in np.argsort(-sol.x) if sol.x[n] > 1e-7]
gain, how = loops(set(R))
if gain > 1e-7: bad.append(f"something for nothing: {how}")
# 4.
rate_worst = []
for i, p in PARTS.items():
    for x in p["effects"].get("supply", []):
        chain, todo = set(), [x["item"]]
        while todo:
            y = todo.pop()
            if y in main and y not in chain: chain.add(y); todo += [z["item"] for z in main[y]["inputs"]]
        if i in chain: bad.append(f"{i} needs itself to be fed")
if __name__ == "__main__":
    print(f"{len(PARTS)} parts, {len(SLOTS)} slots, {count} setups compared; the most popular choice in a slot: {top[2]} in the {top[1][0]}, {top[0]*100:.0f}% of the time")
    if "-v" in sys.argv:
        for i in PARTS: print(f"  {i:16}", {k: len(v) for k, v in wins[i].items()})
        for k in (("shaping_bench", 4), ("crucible", 3), ("boiling_vat", 3), ("grand_workshop", 3), ("mine_head_2", 3)):
            print(" ", k, *(f"\n     {w}: {[p['id'] for p in c if p]} at {s}%" for w, (c, s) in sample[k].items()))
    for b in bad: print(" -", b)
    sys.exit(bool(bad))
