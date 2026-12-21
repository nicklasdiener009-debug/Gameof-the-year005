#!/usr/bin/env python3
"""The opening on paper: every step by hand with one helper machine of each kind. Assumptions at the top."""
import sys
GATHER_S, PLACE_S, READ_MIN = 2.0, 45, 3      # a raw piece picked up; one building placed and joined; reading and deciding
import contextlib, io, pathlib
src = (pathlib.Path(__file__).resolve().parent/"guide.py").read_text().split("o = [")[0].replace("Path(__file__)", f"Path({str(pathlib.Path(__file__))!r})")
exec(src)
us = sorted((u for u in U.values() if u["how"]=="milestone" and S[u["stage"]]["order"]==1), key=lambda u: u["order"])[:9]
owned = set()
def work(cost):
    """Seconds of picking up raw pieces and of making. A machine we own makes a product while hands do something else."""
    pick = make = mach = 0; todo = [(p["item"], p["amount"]) for p in cost]
    while todo:
        i, n = todo.pop()
        if I[i].get("raw"): pick += 0 if mined(i) else n*GATHER_S; continue
        r = main[i]; k = math.ceil(n/out_of(i)); sec = k*r["duration_ms"]/1000
        if r["machines"][0] in owned: mach += sec
        elif r.get("by_hand"): make += sec
        else: raise SystemExit(f"{i} can't be made at this step")
        todo += [(p["item"], p["amount"]*k) for p in r["inputs"]]
    return pick, make, mach
RES = L("resources")
mined = lambda i: any(RES[x]["item"] == i for m in owned for x in M[m].get("extracts", []))
for players in (1, 4):
    t = 0; owned = set(); print(f"\n{players} player(s)\nfrom   to  picking  making  machine  building  step (minutes)")
    for u in us:
        p, h, m = work(u["cost"])
        gives = u["gives"].get("machines", []); b = len(gives)*PLACE_S; bp = bh = 0
        for g in gives:
            x = work([c for c in M[g]["build_cost"]]) if all(I[c["item"]].get("raw") or main[c["item"]].get("by_hand") or main[c["item"]]["machines"][0] in owned for c in M[g]["build_cost"]) else (0,0,0)
            bp += x[0]; bh += x[1]; m += x[2]
        total = max((p+h+bp+bh+b)/players/60 + READ_MIN, m/60)
        print(f"{t:4.0f} {t+total:4.0f} {(p+bp)/60:7.1f} {(h+bh)/60:7.1f} {m/60:8.1f} {b/60:8.1f}  {u['name']}"); t += total; owned |= set(gives)
    kw = sum(M[m].get("power_w",0) for m in owned)//1000; print("power wanted by one of each:", kw, "kW")
