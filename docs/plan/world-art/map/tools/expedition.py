#!/usr/bin/env python3
"""Plan of the first expedition map: layout, walking-time checks and drawing.
Usage: expedition.py OUT_DIR FONT_DIR     Needs numpy, scipy, Pillow. Exit code 1 when a rule fails."""
import json, math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
out = pathlib.Path(sys.argv[1]); fd = pathlib.Path(sys.argv[2]); S, C = 600, 2; N = S // C
SPEED = {"run": 5.0, "loaded": 4.0}; ROUND_MIN = 25
# name, centre x, z, width, depth (metres), loot tier 1 to 5, danger 1 to 4, doors: side and offset from the middle
B = [("Mill", -205, 120, 50, 40, 2, 1, "SE"), ("Farm", 200, 130, 60, 44, 2, 1, "SW"), ("Charcoal camp", -215, -75, 50, 44, 1, 1, "NE"), ("Hunter's lodge", 215, -60, 44, 40, 2, 1, "NW"),
     ("Village", 10, -205, 120, 60, 3, 2, "NEW"), ("Graveyard", 0, 200, 110, 56, 3, 2, "SEW"), ("Bell tower", -120, 25, 30, 30, 4, 3, "EN"), ("Infirmary", 125, 25, 54, 40, 4, 2, "WS"),
     ("Workshop", -115, -110, 56, 44, 3, 2, "NE"), ("Brewhouse", 120, -105, 56, 44, 3, 2, "NW"), ("Abbey church", 0, 18, 70, 110, 4, 3, "SEWN"), ("Cloister", 0, -95, 80, 64, 3, 3, "SEW")]
CRYPT = [("Crypt hall", 0, 18, 120, 70, 5, 4), ("Flooded tunnel", 0, -90, 24, 210, 4, 3), ("West vault", -110, 25, 120, 26, 4, 3), ("East vault", 110, 25, 120, 26, 4, 3)]
STAIRS = [("Church stairs", 0, 18), ("Bell tower stairs", -120, 25), ("Infirmary cellar", 125, 25), ("Village well", 0, -184)]
ENTR = [(round(272 * math.sin(math.radians(15 + 30 * k))), round(272 * math.cos(math.radians(15 + 30 * k)))) for k in range(12)]
EXITS = [("North road", 0, 280), ("Mill bridge", -205, 200), ("Farm gate", 205, 205), ("West ford", -286, -20), ("East ford", 282, 10), ("South road", 10, -284), ("Quarry path", -190, -215), ("Forest path", 195, -210)]
DEEP_EXIT = ("Underground river", 0, -146)
MODES = {"solo": (12, 1, 1), "duo": (6, 2, 2), "squad": (4, 4, 3)}   # groups, players each, use every n-th entrance
ax = (np.arange(N) + .5) * C - S / 2; X, Z = np.meshgrid(ax, ax); free = np.zeros((2, N, N), bool)
free[0] = np.hypot(X, Z) < 296
for n, x, z, w, d, *_ , doors in B:
    shell = (np.abs(X - x) <= w / 2) & (np.abs(Z - z) <= d / 2) & ~((np.abs(X - x) <= w / 2 - 3) & (np.abs(Z - z) <= d / 2 - 3)); free[0] &= ~shell
    for q in doors: dx, dz = {"N": (0, d / 2), "S": (0, -d / 2), "E": (w / 2, 0), "W": (-w / 2, 0)}[q]; free[0] |= (np.abs(X - x - dx) <= 5) & (np.abs(Z - z - dz) <= 5)
for n, x, z, w, d, *_ in CRYPT: free[1] |= (np.abs(X - x) <= w / 2) & (np.abs(Z - z) <= d / 2)
idx = np.arange(2 * N * N).reshape(2, N, N); I, J, W = [], [], []
for dz, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
    a = (slice(None), slice(0, N - dz), slice(max(0, -dx), N - max(0, dx))); b = (slice(None), slice(dz, N), slice(max(0, dx), N - max(0, -dx))); ok = free[a] & free[b]
    I.append(idx[a][ok]); J.append(idx[b][ok]); W.append(np.full(ok.sum(), math.hypot(dx, dz) * C / SPEED["run"]))
rc = lambda x, z: (int(np.clip((z + S / 2) / C, 0, N - 1)), int(np.clip((x + S / 2) / C, 0, N - 1)))
nd = lambda x, z, f=0: idx[(f, *rc(x, z))]
for _, x, z in STAIRS: assert free[1][rc(x, z)], "stairs miss the crypt"; I.append([nd(x, z)]); J.append([nd(x, z, 1)]); W.append([6.0])
I, J, W = map(np.concatenate, (I, J, W)); G = coo_matrix((np.r_[W, W], (np.r_[I, J], np.r_[J, I])), shape=(idx.size,) * 2).tocsr()
E = dijkstra(G, indices=[nd(*p) for p in ENTR]); Q = dijkstra(G, indices=[nd(x, z) for _, x, z in EXITS] + [nd(*DEEP_EXIT[1:], 1)])
bad = []; log = []
def rule(ok, t): log.append(("ok    " if ok else "FAIL  ") + t); bad.append(t) if not ok else None
church, vault = E[:, nd(0, 18)], E[:, nd(0, 18, 1)]
rule(np.isfinite(E[:, [nd(b[1], b[2]) for b in B]]).all(), "every building can be reached from every entrance")
rule(church.max() <= 1.35 * church.min(), f"way to the abbey church: slowest start at most 35% behind the fastest ({church.min():.0f} to {church.max():.0f} s)")
rule(45 <= church.min(), "nobody reaches the best loot in under 45 seconds")
for m, (g, p, step) in MODES.items():
    u = list(range(0, 12, step))[:g]; D = min(math.dist(ENTR[a], ENTR[b]) for a in u for b in u if a < b); rule(D >= {"solo": 130, "duo": 260, "squad": 370}[m], f"{m}: {g} groups of {p}, {g*p} players, nearest other start {D:.0f} m away ({D/5:.0f} s)")
inside = np.sort(Q[:8][:, idx[0][free[0]]], 0); rule((inside[1] <= 75).all(), f"from every spot above ground two possible exits lie within 75 s ({inside[1].max():.0f} s at worst)")
c = np.sort(Q[:, idx[1][free[1]]], 0); rule((c[1] <= 120).all(), f"from every spot in the crypt two possible exits lie within 120 s ({c[1].max():.0f} s at worst)")
pts = [nd(b[1], b[2]) for b in B] + [nd(x[1], x[2], 1) for x in CRYPT]; M = dijkstra(G, indices=pts)[:, pts]; tour, left, cur = 0, set(range(1, len(pts))), 0
while left: n = min(left, key=lambda k: M[cur, k]); tour += M[cur, n]; left.remove(n); cur = n
rule(tour / 60 <= ROUND_MIN * .45, f"running past every place takes {tour/60:.1f} of {ROUND_MIN} minutes, so there is time to search and fight, not to empty the map")
(out / "expedition-check.txt").write_text("\n".join(log + ["ALL RULES HOLD" if not bad else f"{len(bad)} RULES FAIL"]) + "\n"); print("\n".join(log))
json.dump({"format": 1, "status": "proposal, starting values", "name": "The Sunken Abbey (working name)", "size_m": S, "round_min": ROUND_MIN,
  "modes": {k: {"groups": g, "players_per_group": p, "entrances": list(range(0, 12, s))[:g]} for k, (g, p, s) in MODES.items()},
  "buildings": [dict(zip(("name", "x", "z", "width_m", "depth_m", "loot_tier", "danger", "doors"), b)) for b in B], "crypt": [dict(zip(("name", "x", "z", "width_m", "depth_m", "loot_tier", "danger"), b)) for b in CRYPT],
  "stairs": [dict(zip(("name", "x", "z"), s)) for s in STAIRS], "entrances": [{"x": x, "z": z} for x, z in ENTR], "exits": [dict(zip(("name", "x", "z"), e)) for e in EXITS], "deep_exit": dict(zip(("name", "x", "z"), DEEP_EXIT)),
  "exit_times": [{"from_min": 8, "open": 2}, {"from_min": 14, "open": 3}, {"from_min": 20, "open": 4}, {"from_min": 0, "open": "deep exit, always, but needs a key found in the round"}]}, open(out / "expedition.json", "w"), indent=1)
# --- drawing
WW = 1800; HEAD, LEG = 150, 470; im = Image.new("RGB", (WW, HEAD + WW + LEG), (30, 30, 34)); dr = ImageDraw.Draw(im); F = lambda n, s: ImageFont.truetype(str(fd / n), s)
bold, med, title = (lambda s, n=n: F(n, s) for n in ("AlegreyaSans-Bold.ttf", "AlegreyaSans-Medium.ttf", "Cinzel%5Bwght%5D.ttf"))
k = WW / 620; P = lambda x, z: (WW / 2 + x * k, HEAD + WW / 2 - z * k); rng = np.random.default_rng(3)
dr.ellipse([*P(-298, 298), *P(298, -298)], fill=(74, 84, 66)); dr.ellipse([*P(-225, 225), *P(225, -225)], fill=(92, 98, 76)); dr.ellipse([*P(-150, 160), *P(150, -140)], fill=(112, 112, 92))
for _ in range(1100):
    a, r = rng.uniform(0, 6.283), 298 * math.sqrt(rng.uniform(.28, .98)); x, z = r * math.sin(a), r * math.cos(a)
    if all(abs(x - b[1]) > b[3] / 2 + 10 or abs(z - b[2]) > b[4] / 2 + 10 for b in B) and all(math.dist((x, z), e[-2:]) > 20 for e in ENTR + EXITS): u, v = P(x, z); w = rng.uniform(8, 15); dr.ellipse([u - w, v - w, u + w, v + w], fill=tuple(int(c * rng.uniform(.85, 1.1)) for c in (50, 68, 48)))
TIER = {1: (158, 158, 156), 2: (104, 168, 92), 3: (82, 142, 208), 4: (156, 104, 200), 5: (232, 184, 74)}
for n, x, z, w, d, t, *_ in CRYPT:
    a, b = P(x - w / 2, z + d / 2); c_, e = P(x + w / 2, z - d / 2)
    for q in range(int(a), int(c_), 26): dr.line([q, b, min(q + 13, c_), b], fill=(20, 20, 24), width=6); dr.line([q, e, min(q + 13, c_), e], fill=(20, 20, 24), width=6)
    for q in range(int(b), int(e), 26): dr.line([a, q, a, min(q + 13, e)], fill=(20, 20, 24), width=6); dr.line([c_, q, c_, min(q + 13, e)], fill=(20, 20, 24), width=6)
def text(xy, s, f, fill=(255, 250, 235)): dr.text(xy, s, font=f, fill=fill, anchor="mm", stroke_width=5, stroke_fill=(24, 24, 28))
for n, x, z, w, d, t, dg, doors in B:
    a, b = P(x - w / 2, z + d / 2); c_, e = P(x + w / 2, z - d / 2); dr.rectangle([a, b, c_, e], fill=tuple(int(q * .62) for q in TIER[t]), outline=(226, 218, 200), width=9)
    for q in doors: dx, dz = {"N": (0, d / 2), "S": (0, -d / 2), "E": (w / 2, 0), "W": (-w / 2, 0)}[q]; u, v = P(x + dx, z + dz); dr.rectangle([u - 14, v - 14, u + 14, v + 14], fill=(112, 112, 92))
for n, x, z in STAIRS: u, v = P(x, z); [dr.rectangle([u - 24 + 7 * j, v - 14 + 9 * j, u + 24 - 7 * j, v - 8 + 9 * j], fill=(250, 226, 150)) for j in range(4)]
for n, x, z, w, d, *_ in B: u, v = P(x, z); text((u, v + (d / 2) * k + 26 if n not in ("Abbey church", "Cloister") else v + (62 if n == "Abbey church" else 0)), n, bold(38))
for j, (x, z) in enumerate(ENTR): u, v = P(x, z); dr.ellipse([u - 25, v - 25, u + 25, v + 25], fill=(246, 240, 222), outline=(24, 24, 28), width=5); dr.text((u, v), "●" if False else str(j + 1), font=bold(34), fill=(24, 24, 28), anchor="mm")
def door(u, v, col): dr.rectangle([u - 20, v - 8, u + 20, v + 26], fill=col, outline=(24, 24, 28), width=4); dr.pieslice([u - 20, v - 28, u + 20, v + 12], 180, 360, fill=col, outline=(24, 24, 28), width=4)
for n, x, z in EXITS: door(*P(x, z), (120, 220, 170))
door(*P(*DEEP_EXIT[1:]), (232, 184, 74))
dr.text((WW / 2, 52), "Expedition map: the sunken abbey", font=title(56), fill=(255, 250, 235), anchor="mm"); dr.text((WW / 2, 114), "600 m across, 25 minutes. Separate from the main world. A proposal.", font=med(40), fill=(214, 204, 186), anchor="mm")
y0 = HEAD + WW + 45; f = med(37); names = ["Worn", "Forged", "Fine", "Masterwork", "Royal"]
dr.text((60, y0), "Best loot you can find there", font=bold(40), fill=(255, 250, 235), anchor="lm")
for j, n in enumerate(names):
    y = y0 + 62 * (j + 1); dr.rectangle([60, y - 20, 130, y + 20], fill=TIER[j + 1])
    for q in range(j + 1): dr.polygon([(155 + q * 24, y - 12), (165 + q * 24, y), (155 + q * 24, y + 12), (145 + q * 24, y)], fill=TIER[j + 1])
    dr.text((290, y), n, font=f, fill=(240, 232, 214), anchor="lm")
c0 = 800; dr.ellipse([c0, y0 - 24, c0 + 48, y0 + 24], fill=(246, 240, 222)); dr.text((c0 + 80, y0), "Start: 12 solo, 6 duos or 4 squads", font=f, fill=(240, 232, 214), anchor="lm")
door(c0 + 24, y0 + 72, (120, 220, 170)); dr.text((c0 + 80, y0 + 74), "Possible exits: 2 open at minute 8, 4 by minute 20", font=f, fill=(240, 232, 214), anchor="lm")
door(c0 + 24, y0 + 146, (232, 184, 74)); dr.text((c0 + 80, y0 + 148), "Hidden river exit: always open with a found key", font=f, fill=(240, 232, 214), anchor="lm")
[dr.rectangle([c0 + 7 * j, y0 + 208 + 9 * j, c0 + 48 - 7 * j, y0 + 214 + 9 * j], fill=(250, 226, 150)) for j in range(4)]; dr.text((c0 + 80, y0 + 222), "Stairs down to the crypt (dashed), Royal loot", font=f, fill=(240, 232, 214), anchor="lm")
text((WW / 2, 0), "", f); im.save(out / "expedition-map.png"); sys.exit(bool(bad))
