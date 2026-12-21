#!/usr/bin/env python3
"""Compares every found recipe with the normal one. A find must win somewhere and lose somewhere.
Per finished piece, whole chain with normal recipes: raw (pieces; 10 litres = 1; water free), energy (kJ).
Step: seconds in the last machine. Special: uses a raw material of one region that the normal recipe does not.
Awkward: a by-product, or a liquid input, that the normal recipe does not have. Exit code 1 if a find is all gain or all loss."""
import json, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; D = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1] != "-v" else H/"data"
L = lambda k: {e["id"]: e for f in sorted((D/k).glob("*.json")) for e in json.loads(f.read_text())}
I,R,M,RES = (L(k) for k in "items recipes machines resources".split())
special = {r["item"] for r in RES.values() if not r["basic"]}
q = lambda p: p["amount"]/(10 if I[p["item"]]["form"] == "liquid" else 1)
FREE = {i for i, e in I.items() if e["category"] == "by_product"}
main = {}
for r in R.values():
    if not r.get("alternate") and not r["id"].startswith(("fill_","empty_")): main.setdefault(r["outputs"][0]["item"], r)
memo = {}
def item(i):
    if I[i].get("raw"): return (0 if i == "water" else 1, 0, frozenset([i]) & special)
    if i in FREE: return (0.2, 0, frozenset())   # left-overs are cheap, not free
    if i not in memo: memo[i] = None; memo[i] = chain(main[i])
    return memo[i] or (0, 0, frozenset())
def chain(r):
    o = q(r["outputs"][0]); t = r["duration_ms"]/1000; m = M[r["machines"][0]]
    raw = 0; en = t*r.get("power_w", m.get("power_w", 0))/1000; sp = frozenset()
    for p in r["inputs"]: x = item(p["item"]); raw += q(p)*x[0]; en += q(p)*x[1]; sp |= x[2]
    for p in r["outputs"][1:]:   # a useful second product is worth its raw
        if p["item"] not in FREE: raw -= 0.5*q(p)*item(p["item"])[0]
    return raw/o, en/o, sp
bad = 0; rows = []
for r in R.values():
    if not r.get("alternate"): continue
    n = main[r["outputs"][0]["item"]]; a, b = chain(r), chain(n)
    st = (r["duration_ms"]/q(r["outputs"][0]))/(n["duration_ms"]/q(n["outputs"][0]))
    raw, en = a[0]/b[0], (a[1]/b[1] if b[1] else 9)
    by = {p["item"] for p in r["outputs"][1:]} - {p["item"] for p in n["outputs"][1:]}
    liq = {p["item"] for p in r["inputs"] if I[p["item"]]["form"] == "liquid"} and not any(I[p["item"]]["form"] == "liquid" for p in n["inputs"])
    win = [k for k, v in (("raw", raw < .92), ("energy", en < .92), ("speed", st < .92)) if v]
    lose = [k for k, v in (("raw", raw > 1.08), ("energy", en > 1.08), ("speed", st > 1.08)) if v] + [f"special {i}" for i in sorted(a[2]-b[2])] + [f"leaves {i}" for i in sorted(by)] + (["liquid"] if liq else [])
    ok = win and lose; bad += not ok
    rows.append((bool(ok), f"{'ok ' if ok else 'BAD'} {r['name']:28} raw x{raw:.2f} energy x{en:.2f} step x{st:.2f}  wins {win}  costs {lose}"))
for ok, l in sorted(rows):
    if not ok or "-v" in sys.argv: print(l)
print(len(rows), "found recipes,", bad, "without a real choice"); sys.exit(bool(bad))
