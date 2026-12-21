#!/usr/bin/env python3
"""Writes STAGES-1-2.md from the data: what a player gets, pays, builds and learns, step by step."""
import json, math, pathlib, collections
H = pathlib.Path(__file__).resolve().parent
L = lambda k: {e["id"]: e for f in sorted((H/"data"/k).glob("*.json")) for e in json.loads(f.read_text())}
I,R,M,T,U,S = (L(k) for k in "items recipes machines transports unlocks stages".split())
main = {}
for r in R.values():
    if not r.get("alternate") and not r["id"].startswith(("fill_","empty_")): main.setdefault(r["outputs"][0]["item"], r)
for r in R.values():  # things that only exist as a by-product
    if not r.get("alternate") and not r["id"].startswith(("fill_","empty_")):
        for p in r["outputs"]: main.setdefault(p["item"], r)
out_of = lambda i: next(p["amount"] for p in main[i]["outputs"] if p["item"] == i)
nm = lambda i: I[i]["name"]
plist = lambda ps: ", ".join(f"{p['amount']:,} {nm(p['item'])}" for p in ps)
def line(cost, minutes):
    """Machines that make `cost` in `minutes` at normal speed, from raw material on. By-products are not counted as help."""
    m, raw = collections.Counter(), collections.Counter(); todo = collections.Counter({p["item"]: p["amount"]/minutes for p in cost})
    while todo:
        i, rate = todo.popitem()
        if I[i].get("raw"): raw[i] += rate; continue
        r = main[i]; out = out_of(i)*60000/r["duration_ms"]; m[r["machines"][0]] += rate/out
        for p in r["inputs"]: todo[p["item"]] += rate/out_of(i)*p["amount"]
    return m, raw
def hand(cost):
    m, raw = collections.Counter(), 0; todo = [(p["item"], p["amount"]) for p in cost]; sec = 0
    while todo:
        i, n = todo.pop()
        if I[i].get("raw"): raw += n; continue
        r = main[i]
        if not r.get("by_hand"): return None
        k = math.ceil(n/out_of(i)); sec += k*r["duration_ms"]/1000
        todo += [(p["item"], p["amount"]*k) for p in r["inputs"]]
    return sec/60, raw
o = ["# Stages 1 and 2, step by step", "", "Made by `guide.py` from the data. Do not edit by hand. All numbers are starting values.", "",
     "\"To pay in 20 minutes\" counts the machines at normal speed that make the cost from raw material on. By-products are not counted as help. Mine heads and other extractors are left out."]
us = [u for u in U.values() if u["how"] == "start"] + sorted((u for u in U.values() if u["how"] == "milestone" and S[u["stage"]]["order"] <= 2), key=lambda u: (S[u["stage"]]["order"], u["order"]))
cur = 0
for u in us:
    st = S[u["stage"]]
    if st["order"] != cur:
        cur = st["order"]; o += ["", f"## Stage {cur}: {st['name']}", "", f"Target: {st['planned_hours']} hours for a team of 4. Ends with delivering {plist(st['delivery'])}."]
        m, raw = line(st["delivery"], 120); o += ["", "Delivery made in 2 hours: " + ", ".join(f"{math.ceil(n-1e-9)} {M[k]['name']}" for k, n in m.most_common()) + f". Power {sum(math.ceil(n-1e-9)*M[k]['power_w'] for k,n in m.items())//1000:,} kW. Raw a minute: " + ", ".join(f"{math.ceil(v)} {'l ' if I[i]['form']=='liquid' else ''}{nm(i)}" for i, v in raw.most_common()) + "."]
    o += ["", f"### {'Start' if u['how']=='start' else str(cur)+'.'+str(u['order'])} {u['name']}", "", u.get("note", "")]
    if u.get("cost"):
        o += ["", f"- **Costs:** {plist(u['cost'])}"]; h = hand(u["cost"]); m, raw = line(u["cost"], 20)
        if h and u["order"] <= 6 and cur == 1: o += [f"- **By hand:** about {h[0]:.0f} minutes of making and {h[1]} raw pieces to gather, for one player"]
        else: o += ["- **To pay in 20 minutes:** " + ", ".join(f"{math.ceil(n-1e-9)} {M[k]['name']}" for k, n in m.most_common()) + f" ({sum(math.ceil(n-1e-9)*M[k]['power_w'] for k,n in m.items())//1000:,} kW)"]
    g = u["gives"]
    for x in g.get("machines", []):
        e = M[x]; bits = [f"built from {plist(e['build_cost'])}"]
        if e.get("power_w"): bits.append(f"uses {e['power_w']//1000} kW")
        if e.get("generates_w"): bits.append(f"gives {e['generates_w']//1000} kW" + (f" ({e['min_w']//1000} to {e['max_w']//1000} with the wind)" if "min_w" in e else ""))
        if e.get("extract_per_min"): bits.append(f"{e['extract_per_min']:,} a minute on a normal vein")
        for f in e.get("fuels", []): bits.append(f"burns {60000/f['duration_ms']:.4g} {nm(f['item'])} a minute")
        for n in e.get("needs", []): bits.append(f"needs {n['per_min']} l {nm(n['item'])} a minute")
        for k, t in (("slots","places"),("tank_l","litres")):
            if k in e: bits.append(f"holds {e[k]:,} {t}")
        o.append(f"- **Machine, {e['name']}:** " + "; ".join(bits))
    for x in g.get("transports", []):
        e = T[x]; b = [f"{plist(e['build_cost'])}" + (f" per {e['cost_per_cm']//100} m" if "cost_per_cm" in e else "")]
        if "per_min" in e: b.append(f"{e['per_min']:,} a minute")
        if "litres_per_min" in e: b.append(f"{e['litres_per_min']:,} litres a minute")
        if "max_power_w" in e: b.append(f"carries {e['max_power_w']//1000:,} kW")
        if "speed_cm_per_s" in e: b.append(f"{e['speed_cm_per_s']/100:g} m a second, {e.get('slots',0)} places")
        o.append(f"- **Transport, {e['name']}:** " + "; ".join(b))
    rs = [R[r] for r in g.get("recipes", [])]
    if rs:
        o += ["", "| Recipe | Machine | Uses a minute | Makes a minute |", "|---|---|---|---|"]
        for r in rs:
            f = lambda ps: ", ".join(f"{p['amount']*60000/r['duration_ms']:.4g} {'l ' if I[p['item']]['form']=='liquid' else ''}{nm(p['item'])}" for p in ps)
            o.append(f"| {r['name']}{' (also by hand)' if r.get('by_hand') else ''} | {M[r['machines'][0]]['name']} | {f(r['inputs'])} | {f(r['outputs'])} |")
(H/"STAGES-1-2.md").write_text("\n".join(o)+"\n"); print(len(us), "steps,", len(o), "lines")
