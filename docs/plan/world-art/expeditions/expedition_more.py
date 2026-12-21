#!/usr/bin/env python3
"""Expedition maps 2 and 3: layout, checks and drawings.  Usage: expedition_more.py OUT_DIR FONT_DIR   Needs numpy, Pillow. Exit 1 when a rule fails."""
import heapq, json, math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
out = pathlib.Path(sys.argv[1]); fd = pathlib.Path(sys.argv[2]); RUN = 5.0; fails = 0
MODES = {"solo": (12, 1, 1), "duo": (6, 2, 2), "squad": (4, 4, 3)}
F = lambda n, s: ImageFont.truetype(str(fd / n), s); bold = lambda s: F("AlegreyaSans-Bold.ttf", s); med = lambda s: F("AlegreyaSans-Medium.ttf", s); title = lambda s: F("Cinzel%5Bwght%5D.ttf", s)
TIER = {1: (158, 158, 156), 2: (104, 168, 92), 3: (82, 142, 208), 4: (156, 104, 200), 5: (232, 184, 74)}; INK = (24, 24, 28); CREAM = (240, 232, 214)
class Log:
    def __init__(s, name): s.t = [name]; s.bad = 0
    def rule(s, ok, t): s.t.append(("ok    " if ok else "FAIL  ") + t); s.bad += not ok
    def done(s, f): s.t.append("ALL RULES HOLD" if not s.bad else f"{s.bad} RULES FAIL"); (out / f).write_text("\n".join(s.t) + "\n"); print("\n".join(s.t)); return s.bad
def paths(edges, src, skip=None):
    adj = {}
    for k, (a, b, t) in enumerate(edges):
        if k != skip: adj.setdefault(a, []).append((b, t)); adj.setdefault(b, []).append((a, t))
    D = {src: 0.0}; q = [(0.0, src)]
    while q:
        d, u = heapq.heappop(q)
        if d > D[u]: continue
        for v, t in adj.get(u, []):
            if d + t < D.get(v, 1e9): D[v] = d + t; heapq.heappush(q, (d + t, v))
    return D
def canvas(h, t, sub):
    im = Image.new("RGB", (1800, h), (30, 30, 34)); d = ImageDraw.Draw(im); d.text((900, 52), t, font=title(54), fill=(255, 250, 235), anchor="mm"); d.text((900, 114), sub, font=med(40), fill=(214, 204, 186), anchor="mm"); return im, d
def label(d, xy, s, f, fill=(255, 250, 235)): d.text(xy, s, font=f, fill=fill, anchor="mm", stroke_width=5, stroke_fill=INK)
def door(d, u, v, col): d.rectangle([u - 20, v - 8, u + 20, v + 26], fill=col, outline=INK, width=4); d.pieslice([u - 20, v - 28, u + 20, v + 12], 180, 360, fill=col, outline=INK, width=4)
def start(d, u, v, n): d.ellipse([u - 23, v - 23, u + 23, v + 23], fill=(246, 240, 222), outline=INK, width=5); d.text((u, v), str(n), font=bold(32), fill=INK, anchor="mm")
def tiers(d, x, y):
    for j, n in enumerate(["Worn", "Forged", "Fine", "Masterwork", "Royal"]):
        a = x + j * 345; d.rectangle([a, y - 18, a + 46, y + 18], fill=TIER[j + 1]); d.text((a + 58, y), n, font=med(35), fill=CREAM, anchor="lm")
        for q in range(j + 1): d.polygon([(a + 8 + q * 20, y + 34), (a + 16 + q * 20, y + 44), (a + 8 + q * 20, y + 54), (a + q * 20, y + 44)], fill=TIER[j + 1])

# ---------- map 2: the drowned salt mine. Three levels, water rises from below ----------
N, E, KIND = {}, [], {}
def room(i, name, lev, r, deg, tier): N[i] = dict(name=name, level=lev, x=round(r * math.sin(math.radians(deg))), z=round(r * math.cos(math.radians(deg))), tier=tier)
def link(a, b, kind="tunnel", s=None): L = math.dist((N[a]["x"], N[a]["z"]), (N[b]["x"], N[b]["z"])); E.append((a, b, s or L * 1.15 / RUN)); KIND[len(E) - 1] = kind
for k in range(12): room(f"a{k}", f"Adit {k+1}", 1, 165, 15 + 30 * k, 1)
for k, n in enumerate(["Stables", "Smithy", "Tally office", "Chapel", "Rope store", "Bunkhouse"]): room(f"b{k}", n, 1, 95, 30 + 60 * k, [2, 3, 3, 3, 2, 2][k])
room("c", "Winding hall", 1, 0, 0, 2)
for k in range(12): link(f"a{k}", f"b{k//2}"); link(f"a{k}", f"a{(k+1)%12}")
for k in range(6): link(f"b{k}", f"b{(k+1)%6}"); link(f"b{k}", "c")
for k, n in enumerate(["Brine works", "Lamp room", "Pick store", "Old face", "Pump room", "Cart junction"]): room(f"d{k}", n, 2, 105, 60 * k, [3, 3, 3, 4, 4, 3][k])
room("e", "Shaft foot", 2, 0, 0, 3)
for k in range(6): link(f"d{k}", f"d{(k+1)%6}"); link(f"d{k}", "e")
for a, b in (("b0", "d1"), ("b1", "d2"), ("b2", "d3"), ("b3", "d4"), ("b4", "d5"), ("b5", "d0")): link(a, b, "ladder", 14)
for k, n in enumerate(["Salt cathedral", "Drowned gallery", "Master's strongroom", "Crystal cave"]): room(f"f{k}", n, 3, 80, 45 + 90 * k, [5, 4, 5, 4][k])
for k in range(4): link(f"f{k}", f"f{(k+1)%4}")
link("f0", "f2"); 
for a, b in (("d1", "f0"), ("d2", "f1"), ("d4", "f2"), ("d5", "f3")): link(a, b, "ramp", 18)
EX = [0, 2, 3, 5, 6, 8, 9, 11]; FLOOD = {3: 15, 2: 21}
L = Log("Map 2, the drowned salt mine"); D = {i: paths(E, i) for i in N}; rooms = [i for i in N if i[0] != "a"]; deep = [i for i in N if N[i]["level"] == 3]
L.rule(all(len(D[i]) == len(N) for i in N), "every room can be reached from every start")
L.rule(all(len(paths(E, "c", k)) == len(N) for k in range(len(E))), "no single blocked tunnel cuts off a room, so nobody can seal one")
v = [min(D[f"a{k}"][i] for i in ("f0", "f2")) for k in range(12)]; L.rule(max(v) <= 1.6 * min(v) and min(v) >= 45, f"way down to the best loot: {min(v):.0f} to {max(v):.0f} s")
up = max(min(D[i][j] for j in N if N[j]["level"] == 2) for i in deep); L.rule(up <= 30, f"from any deep room to the level above in {up:.0f} s, before the water")
w = max(sorted(D[i][f"a{k}"] for k in EX)[1] for i in N); L.rule(w <= 90, f"from every room two possible exits lie within 90 s ({w:.0f} s at worst)")
for m, (g, p, s) in MODES.items(): u = list(range(0, 12, s))[:g]; q = min(D[f"a{a}"][f"a{b}"] for a in u for b in u if a < b); L.rule(q >= {"solo": 18, "duo": 36, "squad": 54}[m], f"{m}: {g} groups of {p}, nearest other start {q:.0f} s away through the tunnels")
cur, left, tour = "a0", set(rooms), 0
while left: n = min(left, key=lambda i: (D[cur][i], i)); tour += D[cur][n]; left.remove(n); cur = n
L.rule(tour / 60 <= 11, f"running past every room takes {tour/60:.1f} of 25 minutes"); fails += L.done("salt-mine-check.txt")
im, d = canvas(2170, "Expedition map: the drowned salt mine", "Three levels in the dark, 25 minutes. Water rises from below. A proposal.")
LEV = {1: ((900, 565), 2.0, (92, 80, 68)), 2: ((480, 1330), 2.45, (70, 66, 74)), 3: ((1330, 1330), 2.75, (48, 62, 78))}
P = lambda i: (LEV[N[i]["level"]][0][0] + N[i]["x"] * LEV[N[i]["level"]][1], LEV[N[i]["level"]][0][1] - N[i]["z"] * LEV[N[i]["level"]][1])
for lev, ((x, y), k, c) in LEV.items(): r = {1: 372, 2: 345, 3: 300}[lev]; d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(q * .72) for q in c))
for k, (a, b, t) in enumerate(E):
    if KIND[k] == "tunnel": d.line([P(a), P(b)], fill=(196, 180, 152), width=15)
pair = 0
for k, (a, b, t) in enumerate(E):
    if KIND[k] != "tunnel":
        pair += 1
        for i in (a, b): u, v = P(i); u += 50 if KIND[k] == "ladder" or i == a else -50; v -= 34; d.ellipse([u - 21, v - 21, u + 21, v + 21], fill=(250, 226, 150), outline=INK, width=4); d.text((u, v), "ABCDEFGHJK"[pair - 1], font=bold(30), fill=INK, anchor="mm")
for i, n in N.items():
    u, v = P(i)
    if i[0] == "a":
        a = int(i[1:]); start(d, u, v, a + 1)
        if a in EX: g = math.hypot(u - 900, v - 565); door(d, u + (u - 900) / g * 62, v + (v - 565) / g * 58, (120, 220, 170))
    else: d.rounded_rectangle([u - 32, v - 25, u + 32, v + 25], 10, fill=TIER[n["tier"]], outline=(226, 218, 200), width=6); label(d, (u, v + 49), n["name"], bold(32))
for i in ("c", "e"): u, v = P(i); d.rectangle([u - 13, v - 13, u + 13, v + 13], fill=(232, 184, 74), outline=INK, width=4)
for t, xy in (("Upper level: dry", (270, 270)), ("Middle level: under water at minute 21", (480, 1730)), ("Deep level: under water at minute 15", (1330, 1730))): label(d, xy, t, bold(40), (180, 214, 236) if "water" in t else CREAM)
y = 1830; start(d, 84, y, 1); d.text((125, y), "Start: 12 solo, 6 duos or 4 squads", font=med(36), fill=CREAM, anchor="lm"); door(d, 84, y + 66, (120, 220, 170)); d.text((125, y + 70), "Possible exits: 2 open at minute 8, 4 by minute 20", font=med(36), fill=CREAM, anchor="lm")
d.ellipse([964, y - 21, 1006, y + 21], fill=(250, 226, 150)); d.text((985, y), "A", font=bold(30), fill=INK, anchor="mm"); d.text((1030, y), "Ladder or ramp: same letter, same way", font=med(36), fill=CREAM, anchor="lm")
d.rectangle([972, y + 57, 998, y + 83], fill=(232, 184, 74)); d.text((1030, y + 70), "Cage to the surface: slow, and all hear it", font=med(36), fill=CREAM, anchor="lm")
d.text((60, y + 160), "Best loot you can find there", font=bold(38), fill=CREAM, anchor="lm"); tiers(d, 60, y + 225); im.save(out / "salt-mine.png")
json.dump({"format": 1, "status": "proposal, starting values", "round_min": 25, "rooms": N, "links": [{"from": a, "to": b, "seconds": round(t, 1), "kind": KIND[k]} for k, (a, b, t) in enumerate(E)], "possible_exits": [f"a{k}" for k in EX], "flood_from_min": FLOOD, "cage": {"from": ["e"], "to": "surface", "wind_s": 45, "heard_by": "everyone"}}, open(out / "salt-mine.json", "w"), indent=1)

# ---------- map 3: the king's road. A guarded wagon train drives through ----------
X0, X1, HALF = -620, 620, 210; V, LEAVE = 1.6, 180; HALTS = [("Toll bridge", -140, 90), ("Inn yard", 300, 90)]
road = lambda x: 46 * math.sin(x / 190)
S = [(x + (0 if s > 0 else 50), s * 185) for s in (1, -1) for x in (-525, -315, -105, 105, 315, 525)]; order = [0, 6, 1, 7, 2, 8, 3, 9, 4, 10, 5, 11]; S = [S[i] for i in order]
USE = {"solo": list(range(12)), "duo": [0, 3, 4, 7, 8, 11], "squad": [0, 1, 10, 11]}
EXR = [("Ferry", -600, 60), ("Shepherd's gate", -390, 200), ("Old ford", -228, -200), ("Beech path", -20, 200), ("Quarry", 90, -200), ("Vineyard stairs", 240, 200), ("Smuggler's gap", 430, -200), ("Post road", 612, -20)]
PLACES = [("Farm", -430, -95, 2), ("Watchtower", -300, 120, 3), ("Toll bridge", -140, -34, 3), ("Chapel", -40, 120, 2), ("Mill", 30, -110, 3), ("Customs house", 180, 125, 4), ("Inn yard", 300, 46, 4), ("Camp", 385, -100, 2), ("Gatehouse", 555, 85, 3)]
def convoy(t):
    x, now = X0 + 40, LEAVE
    for stop, wait in [(h[1], h[2]) for h in HALTS] + [(X1 - 30, 0)]:
        arrive = now + (stop - x) / V
        if t < arrive: return max(x, x + (t - now) * V)
        if t < arrive + wait: return stop
        x, now = stop, arrive + wait
    return None
T = [t for t in range(0, 1500, 2) if convoy(t) is not None]; end = T[-1]; bridge = next(t for t in T if t > LEAVE and convoy(t) >= HALTS[0][1])
dist = lambda a, b: math.dist(a, b) * 1.12 / RUN; L = Log("\nMap 3, the king's road")
at = lambda s, x: dist(s, (x, road(x)))
v = [at(s, HALTS[0][1]) for s in S]; L.rule(max(v) <= bridge - 60, f"every start reaches the toll bridge at least a minute before the wagons (wagons at {bridge//60}:{bridge%60:02d}, slowest player {max(v):.0f} s)")
L.rule(17 * 60 <= end <= 21 * 60, f"the wagons leave the map at {end//60}:{end%60:02d}, so there is time to get out")
grid = [(x, z) for x in range(X0, X1 + 1, 20) for z in range(-HALF, HALF + 1, 20)]
w = max(sorted(dist(g, e[1:]) for e in EXR)[1] for g in grid); L.rule(w <= 90, f"from every spot two possible exits lie within 90 s ({w:.0f} s at worst)")
for m, (g, p, _) in MODES.items(): u = USE[m]; q = min(math.dist(S[a], S[b]) for a in u for b in u if a < b); L.rule(len(u) == g and q >= {"solo": 180, "duo": 300, "squad": 360}[m], f"{m}: {g} groups of {p}, nearest other start {q:.0f} m away")
hedges = [(x, road(x) + (28 if j % 2 else -28)) for j, x in enumerate(range(X0 + 50, X1 + 10, 55)) if abs(x + 140) > 25]
cover = [(p[1], p[2]) for p in PLACES] + hedges; rng = np.random.default_rng(5); trees = []
while len(trees) < 520:
    x, z = rng.uniform(X0, X1), rng.uniform(-HALF, HALF)
    if abs(z - road(x)) > 20 and all(math.dist((x, z), p[1:3]) > 34 for p in PLACES) and all(math.dist((x, z), s) > 16 for s in S) and rng.random() < (.95 if abs(z - road(x)) > 70 else .42): trees.append((x, z))
c = max(min(math.dist((x, road(x)), q) for q in trees + cover) for x in range(X0 + 40, X1 - 30, 10)); L.rule(c <= 45, f"cover for an ambush within 45 m of every point of the road ({c:.0f} m at worst)"); fails += L.done("kings-road-check.txt")
im, d = canvas(1420, "Expedition map: the king's road", "1.2 km of open country, 25 minutes. A guarded wagon train drives through. A proposal."); k = 1760 / 1300; O = (900, 520); P = lambda x, z: (O[0] + x * k, O[1] - z * k)
d.rectangle([*P(X0 - 20, HALF + 15), *P(X1 + 20, -HALF - 15)], fill=(112, 122, 84))
for x, z in trees: u, v = P(x, z); r = 8 + (int(x * 7 + z) % 5); d.ellipse([u - r, v - r, u + r, v + r], fill=(62, 84 + int(x) % 14, 54))
for x, z in hedges: u, v = P(x, z); d.rounded_rectangle([u - 22, v - 6, u + 22, v + 6], 5, fill=(48, 74, 44))
d.line([P(-150, -HALF - 14), P(-125, -90), P(-140, road(-140)), P(-165, 100), P(-140, HALF + 14)], fill=(104, 146, 166), width=26, joint="curve")
rd = [P(x, road(x)) for x in range(X0 - 20, X1 + 21, 10)]; d.line(rd, fill=(92, 58, 30), width=22, joint="curve"); d.line(rd, fill=(232, 208, 158), width=15, joint="curve")
for n, x, z, t in PLACES: u, v = P(x, z); d.rounded_rectangle([u - 27, v - 21, u + 27, v + 21], 8, fill=TIER[t], outline=(226, 218, 200), width=5); label(d, (u, v + 43), n, bold(32))
for j, t in enumerate((400, 720, 1080)):
    x = convoy(t) - (30 if t > 1000 else 0); u, v = P(x, road(x) - 30)
    for q in range(3): d.rectangle([u - 44 + q * 32, v - 12, u - 20 + q * 32, v + 10], fill=((156, 104, 200), (232, 184, 74), (82, 142, 208))[q], outline=INK, width=3)
    label(d, (u, v + 34), f"minute {t//60}", bold(32), (255, 224, 150))
for j, s in enumerate(S): start(d, *P(*s), j + 1)
for n, x, z in EXR: door(d, *P(x, z), (120, 220, 170))
y = 890; start(d, 84, y, 1); d.text((125, y), "Start: 12 solo, 6 duos or 4 squads", font=med(36), fill=CREAM, anchor="lm"); door(d, 84, y + 66, (120, 220, 170)); d.text((125, y + 70), "Possible exits: 2 open at minute 8, 4 by minute 20", font=med(36), fill=CREAM, anchor="lm")
for q, (c_, t) in enumerate((((156, 104, 200), "First wagon: drawings"), ((232, 184, 74), "Second wagon: weapons and key parts, best guarded"), ((82, 142, 208), "Third wagon: rare goods from other regions"))): d.rectangle([964, y - 18 + q * 62, 1008, y + 18 + q * 62], fill=c_); d.text((1026, y + q * 62), t, font=med(34), fill=CREAM, anchor="lm")
d.text((60, y + 215), "Best loot you can find there", font=bold(38), fill=CREAM, anchor="lm"); tiers(d, 60, y + 280)
d.text((60, y + 395), "You choose: rob the wagons, search the farms, or wait for the robbers.", font=med(38), fill=(214, 204, 186), anchor="lm"); im.save(out / "kings-road.png")
json.dump({"format": 1, "status": "proposal, starting values", "round_min": 25, "size_m": [X1 - X0, 2 * HALF], "starts": [{"x": a, "z": b} for a, b in S], "starts_used": USE, "possible_exits": [dict(zip(("name", "x", "z"), e)) for e in EXR], "places": [dict(zip(("name", "x", "z", "loot_tier"), p)) for p in PLACES],
  "wagons": {"speed_m_per_s": V, "leaves_at_s": LEAVE, "halts": [dict(zip(("name", "x", "wait_s"), h)) for h in HALTS], "gone_at_s": end, "cargo": ["drawings", "weapons and key parts", "rare goods"]}}, open(out / "kings-road.json", "w"), indent=1)
sys.exit(bool(fails))
