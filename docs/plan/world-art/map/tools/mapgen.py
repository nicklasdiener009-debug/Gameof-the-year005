#!/usr/bin/env python3
"""Builds the planning map: heights, rivers, sites, veins, routes, travel times.
Usage: mapgen.py CONFIG CONTENT_DATA_DIR OUT_DIR     Needs numpy, scipy. Same config gives the same map."""
import json, math, pathlib, sys
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

cfg = json.load(open(sys.argv[1])); content = pathlib.Path(sys.argv[2]); out = pathlib.Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
S, C = cfg["size_m"], cfg["cell_m"]; N = S // C
rng = np.random.default_rng(cfg["seed"])
ax = (np.arange(N) + .5) * C - S / 2
X, Z = np.meshgrid(ax, ax)                       # row = z (north up), column = x
R = np.hypot(X, Z); TH = np.degrees(np.arctan2(X, Z))   # degrees clockwise from north
slots = cfg["slots_clockwise_from_north"]; K = len(slots); STEP = 360 / K
smooth = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
angdiff = lambda a, b: (a - b + 180) % 360 - 180

def noise(size):
    n = gaussian_filter(rng.standard_normal((N, N)), size / C, mode="wrap"); return n / n.std()
hills = noise(260) * .6 + noise(110) * .3 + noise(45) * .12
ridge = 1 - np.abs(noise(230)); wob = noise(500)

# --- land: low middle, rising to a mountain rim, sea outside
coast = 3780 + 110 * wob
H = 14 + 40 * smooth(700, 2500, R) + 330 * smooth(2550, 3500, R)
H += hills * (5 + 9 * smooth(700, 2200, R) + 30 * smooth(2600, 3400, R)) + ridge * 45 * smooth(2800, 3500, R)
edge = np.min([np.abs(angdiff(TH, (i + .5) * STEP)) for i in range(K)], axis=0) * np.pi / 180 * R   # metres to the nearest border
H += 95 * np.exp(-(edge / 260) ** 2) * smooth(1100, 1700, R) * (1 - .55 * np.exp(-((R - cfg["sites"]["frontier"]["r"]) / 260) ** 2))
rough = {"iron_hills": 1.0, "stonevale": .7, "dyers_meadow": .3, "tar_marsh": .15, "greatwood": .6}
for i, s in enumerate(slots):
    w = np.exp(-(angdiff(TH, i * STEP) / 26) ** 4) * smooth(900, 1500, R) * (1 - smooth(2500, 3000, R))
    H += w * (rough.get(s, .5) - .5) * hills * 14
H = np.where(R < coast, H, 0) * (1 - smooth(-160, 0, R - coast)) - 40 * smooth(0, 200, R - coast)
LAKE = 12.0; lake_r = 720 + 40 * wob; island_r = 330
H = np.where(R < lake_r + 150, LAKE - 14 + 16 * smooth(lake_r - 60, lake_r + 150, R), H)
H = np.where(R < island_r + 60, np.maximum(H, LAKE - 14 + 26 * (1 - smooth(island_r - 90, island_r + 60, R))), H)

# --- rivers: one past every home into the lake, one out to the sea
def pol(r, d): return np.array([r * math.sin(math.radians(d)), r * math.cos(math.radians(d))])
def river(i):
    r = np.arange(3080, 640, -C / 2); d0 = i * STEP + 9
    d = d0 + 2.2 * np.sin(r / 260 + i) * smooth(700, 1100, r)
    return np.stack([r * np.sin(np.radians(d)), r * np.cos(np.radians(d))], 1), LAKE + np.maximum(0, (r - 1100)) ** 1.35 / 750
rivers = [river(i) for i in range(K)]
r = np.arange(640, 4000, C / 2); mid = (K // 2 + .5) * STEP if K % 2 else 180 + STEP / 2
d = mid - 8.5 + 2 * np.sin(r / 300)
outlet = np.stack([r * np.sin(np.radians(d)), r * np.cos(np.radians(d))], 1), np.interp(r, [640, 3000, 3700], [LAKE, 8, 0])
water = (R < lake_r) & (H < LAKE) | (H < 0)
rivermask = np.zeros((N, N), bool)
def rc(p): return np.clip(((np.asarray(p)[..., ::-1] + S / 2) / C).astype(int), 0, N - 1)
for pts, lev in rivers + [outlet]:
    m = np.ones((N, N), bool); q = rc(pts); m[q[:, 0], q[:, 1]] = False
    L = np.zeros((N, N)); L[q[:, 0], q[:, 1]] = lev
    dist, (a, b) = distance_transform_edt(m, return_indices=True); dist = dist * C; lv = L[a, b]
    H = np.minimum(H, lv + 2 + np.maximum(0, dist - 40) * .16 + np.maximum(0, dist - 600) ** 2 / 2500); H = np.where(dist < 20, lv - 2, H); rivermask |= dist < 20

# --- sites, each on flat ground
reg_data = {x["id"]: x for x in json.load(open(content / "regions/all.json"))}
res_data = {x["id"]: x for x in json.load(open(content / "resources/all.json"))}
assert set(slots) <= set(reg_data), "unknown region id"
sites = []
for i, s in enumerate(slots):
    for kind, v in cfg["sites"].items():
        p = pol(v["r"], i * STEP + v["deg"])
        sites.append({"id": f"{s}_{kind}" if kind != "frontier" else f"border_{s}_{slots[(i+1)%K]}", "region": s if kind != "frontier" else None,
                      "kind": kind, "x": round(float(p[0])), "z": round(float(p[1])), "pad_m": v["pad_m"], "danger": v["danger"], "stage": v["stage"]})
for s in sites:
    D = np.hypot(X - s["x"], Z - s["z"]); pad = s["pad_m"]
    flat = np.median(H[(D < pad) & ~rivermask]); w = 1 - smooth(max(pad * .75, 210), pad * 1.8, D)
    H = np.where(rivermask, H, H * (1 - w) + flat * w)
H = np.where(rivermask | water, H, gaussian_filter(H, .8)); H = np.where(water, np.minimum(H, LAKE - .5), H)
land = ~water & ~rivermask & (H > .5)
np.save(out / "heights_cm.npy", np.round(H * 100).astype(np.int32))

# --- movement on the land
def graph(speed, maxg, soft, road=None, off=1.0):
    idx = np.arange(N * N).reshape(N, N); I, J, W = [], [], []
    for dz, dx in ((0, 1), (1, 0), (1, 1), (1, -1), (1, 2), (2, 1), (2, -1), (1, -2)):
        a = (slice(0, N - dz), slice(max(0, -dx), N - max(0, dx))); b = (slice(dz, N), slice(max(0, dx), N - max(0, -dx)))
        L = math.hypot(dz, dx) * C; g = np.abs(H[a] - H[b]) / L
        riv = rivermask[a] | rivermask[b]; g = np.where(riv, np.minimum(g, .02), g)      # ford or bridge
        ok = (g <= maxg) & ~water[a] & ~water[b]
        t = L / speed * (1 + soft * (g / maxg) ** 2) + np.where(rivermask[b] & ~rivermask[a], 8, 0)
        if road is not None: t = np.where(road[a] & road[b], t, t / off)
        I.append(idx[a][ok]); J.append(idx[b][ok]); W.append(t[ok])
    I, J, W = map(np.concatenate, (I, J, W)); return coo_matrix((np.r_[W, W], (np.r_[I, J], np.r_[J, I])), shape=(N * N, N * N)).tocsr()
node = lambda x, z: int(rc((x, z)) @ [N, 1])
V, G = cfg["speeds_m_per_s"], cfg["max_grade"]
def trace(pred, t):
    p = [t]
    while pred[p[-1]] >= 0: p.append(pred[p[-1]])
    return p[::-1]
by = lambda i, kind: next(s for s in sites if s["kind"] == kind and (s["region"] == slots[i] or s["id"].startswith(f"border_{slots[i]}_")))
bridge_deg = [i * STEP for i in range(K)]
harbours = [pol(840, i * STEP) for i in range(K)]       # lake shore: road ends, bridge or ferry to the island town
links = []
for i in range(K):
    h = by(i, "home"); links += [(h, by(i, k)) for k in ("near", "special", "high")]
    links += [(h, by(i, "frontier")), (by((i + 1) % K, "home"), by(i, "frontier"))]
    links.append((h, {"id": f"harbour_{slots[i]}", "x": float(harbours[i][0]), "z": float(harbours[i][1])}))
routes = []; roadmask = np.zeros((N, N), bool)
def build(kind, pairs):
    g = graph(V[kind], G[kind], 1.5); src = sorted({node(a["x"], a["z"]) for a, _ in pairs}); dist, pred = dijkstra(g, indices=src, return_predecessors=True)
    for a, b in pairs:
        k = src.index(node(a["x"], a["z"])); t = node(b["x"], b["z"])
        if not np.isfinite(dist[k, t]): routes.append({"kind": kind, "from": a["id"], "to": b["id"], "possible": False}); continue
        p = trace(pred[k], t); pts = [[round(float(ax[q % N])), round(float(ax[q // N]))] for q in p]
        L = sum(math.dist(u, v) for u, v in zip(pts, pts[1:]))
        routes.append({"kind": kind, "from": a["id"], "to": b["id"], "possible": True, "length_m": round(L), "seconds": round(float(dist[k, t])), "points": pts[::3] + [pts[-1]]})
        if kind == "cart":
            for u, v in zip(pts, pts[1:]):
                for f in np.linspace(0, 1, 5): q = rc(np.array(u) * (1 - f) + np.array(v) * f); roadmask[q[0], q[1]] = True
build("cart", links); build("rail", [(a, b) for a, b in links if not b["id"].endswith("_high")])
for i in range(K):
    pts = rivers[i][0]; keep = np.hypot(*pts.T) <= cfg["home_radius_m"] + 100; L = float(keep.sum() * C / 2)
    routes.append({"kind": "boat", "from": slots[i] + "_home", "to": f"harbour_{slots[i]}", "possible": True, "length_m": round(L), "seconds": round(L / V["boat"]), "points": [[round(float(a)), round(float(b))] for a, b in pts[keep][::12]]})

# --- travel times
rm = np.maximum.reduce([np.roll(roadmask, s, (0, 1)) for s in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1))])
gf, gh = graph(V["foot"], G["foot"], 2), graph(V["horse"], G["horse"], 2, rm, .8)
homes = [node(by(i, "home")["x"], by(i, "home")["z"]) for i in range(K)]
df, dh = dijkstra(gf, indices=homes), dijkstra(gh, indices=homes)
times = {}
for i, s in enumerate(slots):
    row = {}
    prev = by((i - 1) % K, "frontier")
    tgt = {k: by(i, k) for k in ("near", "special", "high")} | {"border_right": by(i, "frontier"), "border_left": prev}
    tgt["lake_shore"] = {"x": harbours[i][0], "z": harbours[i][1]}
    for n, t in (("neighbour_right", 1), ("neighbour_left", -1), ("far_right", 2), ("far_left", -2)): tgt[n] = by((i + t) % K, "home")
    for k, t in tgt.items(): q = node(t["x"], t["z"]); row[k] = {"foot_s": round(float(df[i, q])), "horse_s": round(float(dh[i, q]))}
    times[s] = row

# --- home lands and wild lands (proposal)
VAR = cfg.get("variant", "all_open"); SL = cfg["wild_lands"]; safe = np.zeros((N, N), np.int8); lands = None
if VAR == "wild_lands":
    from scipy.ndimage import binary_closing
    for i, s in enumerate(slots):
        m = np.logical_or.reduce([np.hypot(X - by(i, k)["x"], Z - by(i, k)["z"]) < rad for k, rad in SL["radius_m"].items()])
        m = binary_closing(np.pad(m, 40), np.hypot(*np.ogrid[-28:29, -28:29]) <= 28)[40:-40, 40:-40]
        m = gaussian_filter(m.astype(float), SL["smooth_m"] / C) > .5; assert not (safe[m] > 0).any(), "home lands overlap"; safe[m] = i + 1
    for s in sites: s["land"] = "home" if safe[tuple(rc((s["x"], s["z"])))] else "wild"
    np.save(out / "home_land.npy", safe)
    wild = land & (safe == 0); to_safe = dijkstra(gf, indices=np.flatnonzero((safe > 0) & land), min_only=True).reshape(N, N)
    gates = []
    for i in range(K):                                # stone gates where raiders from other worlds arrive, on the rim behind each border site
        f = by(i, "frontier"); p = pol(3330, i * STEP + 31); ok = wild & np.logical_and.reduce([np.hypot(X - s["x"], Z - s["z"]) > s["pad_m"] * 1.6 for s in sites]) & np.isfinite(to_safe)
        q = np.argwhere(ok); j = q[np.argmin(np.hypot(ax[q[:, 1]] - p[0], ax[q[:, 0]] - p[1]))]
        gates.append({"id": f"visitor_gate_{i+1}", "x": round(float(ax[j[1]])), "z": round(float(ax[j[0]]))})
    dg = dijkstra(gf, indices=[node(g["x"], g["z"]) for g in gates])
    lands = {"home_km2": round(float(((safe > 0) & land).sum()) * C * C / 1e6, 1), "wild_km2": round(float(wild.sum()) * C * C / 1e6, 1),
             "home_km2_per_team": [round(float(((safe == i + 1) & land).sum()) * C * C / 1e6, 2) for i in range(K)], "visitor_gates": gates,
             "wild_sites": [{"id": s["id"], "run_to_nearest_home_land_s": round(float(to_safe[tuple(rc((s["x"], s["z"])))])), "run_from_nearest_gate_s": round(float(dg[:, node(s["x"], s["z"])].min()))} for s in sites if s["land"] == "wild"]}

# --- raid camps: two per site, on different sides, about two minutes' run away
camps = []
main = [s for s in sites if (s["region"] if VAR == 'all_open' else s["land"] == 'wild')]
dist = dijkstra(gf, indices=[node(s["x"], s["z"]) for s in main], limit=cfg["raid_camp_walk_s"] + 40)
for s, d in zip(main, dist):
    d = d.reshape(N, N); ok = land & (safe == 0) & (np.abs(d - cfg["raid_camp_walk_s"]) < 5) & np.logical_and.reduce([np.hypot(X - o["x"], Z - o["z"]) > o["pad_m"] * 1.3 for o in sites])
    q = np.argwhere(ok); bear = np.arctan2(ax[q[:, 1]] - s["x"], ax[q[:, 0]] - s["z"])
    away = math.atan2(s["x"], s["z"]); a = int(np.argmin(np.abs((bear - away + np.pi) % (2 * np.pi) - np.pi))); b = int(np.argmax(np.abs((bear - bear[a] + np.pi) % (2 * np.pi) - np.pi)))
    for n, j in enumerate((a, b)): camps.append({"id": f"{s['id']}_camp_{n+1}", "site": s["id"], "x": round(float(ax[q[j, 1]])), "z": round(float(ax[q[j, 0]])), "run_s": round(float(d[tuple(q[j])]))})

# --- can a wall ring be built here?
for s in sites:
    s["wall"] = {}
    for name in ("small", "large"):
        w = cfg["wall_radius_m"][name]; a = np.arange(0, 2 * np.pi, C / w / 2); q = rc(np.stack([s["x"] + w * np.sin(a), s["z"] + w * np.cos(a)], 1)); hh = H[q[:, 0], q[:, 1]]
        inside = np.hypot(X - s["x"], Z - s["z"]) < w
        s["wall"][name] = {"radius_m": w, "length_m": round(2 * math.pi * w), "dry": bool(land[q[:, 0], q[:, 1]].all()), "highest_step_m": round(float(np.abs(np.diff(hh)).max()), 1), "height_range_inside_m": round(float(np.ptp(H[inside])), 1)}

# --- veins: shares per region come from the content data
units = cfg["world_units"]; veins = []
def split(u):
    n = []
    for size, pct in ((2, 200), (1, 100), (.5, 50)):
        while u >= size - 1e-9 and (size < 2 or u >= 4 or not n): n.append(pct); u -= size
    return n
early = {"iron_ore_vein", "copper_ore_vein", "limestone_vein", "clay_vein", "sand_vein", "oak_log_grove", "flax_field", "barley_field"}
stage_no = {x["id"]: x["order"] for x in json.load(open(content / "stages/all.json"))}; used = {}
for f in sorted((content / "recipes").glob("*.json")):
    for x in json.load(open(f)):
        for y in x["inputs"]: used[y["item"]] = min(used.get(y["item"], 9), stage_no[x["stage"]])
late = {r for r, x in res_data.items() if used.get(x["item"], 9) >= 4}
own = {s: [q["resource"] for q in reg_data[s]["resources"] if not res_data[q["resource"]]["basic"]] for s in slots}
for i, s in enumerate(slots):
    for q in reg_data[s]["resources"]:
        rid = q["resource"]; basic = res_data[rid]["basic"]; total = units.get(rid, units["basic" if basic else "not_basic"])
        u = total * q["share_pct"] / 100; rich = q["share_pct"] > 150 / K
        if not basic: parts = {"high" if rid in late else "special": u}
        elif rich: parts = {"home" if rid in early else "near": 2, "special": u - 2}
        elif rid in early: parts = {"home": max(1.5, u / 2)}; parts["near"] = u - parts["home"]
        else: parts = {"near": u}
        for kind, w in parts.items():
            cap = [100] * int(w) + [50] * round(w % 1 * 2) if VAR == "wild_lands" and kind != "high" else split(w)
            for pct in cap: veins.append({"resource": rid, "purity_pct": pct, "site": by(i, kind)["id"], "region": s})
    f = by(i, "frontier")["id"]                   # a border site holds rare goods of both neighbours, on top of the shares
    for o in (s, slots[(i + 1) % K]):
        for rid in own[o]: veins.append({"resource": rid, "purity_pct": 100, "site": f, "region": None})
if VAR == "wild_lands":
    for s in sites:
        if s["land"] == "wild":
            i = slots.index(s["region"]) if s["region"] else next(k for k in range(K) if by(k, "frontier") is s)
            have = {v["resource"] for v in veins if v["site"] == s["id"]}
            pick = [r for r in SL["wild_veins"] if r not in have]
            for n in range(4): rid = pick[(i * 3 + n) % len(pick)]; veins.append({"resource": rid, "purity_pct": SL["wild_purity_pct"], "site": s["id"], "region": None})
            for v in veins:
                if v["site"] == s["id"]: v["purity_pct"] = SL["wild_purity_pct"]
S_by = {s["id"]: s for s in sites}; groups = {}
for v in veins: groups.setdefault(v["site"], []).append(v)
ways = [r["points"] for r in routes if r["possible"]]
def off_the_ways(x, z, clear):                    # no road or rail runs over the place
    for line in ways:
        for (ax, az), (bx, bz) in zip(line, line[1:]):
            dx, dz = bx - ax, bz - az
            f = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz or 1)))
            if math.hypot(x - ax - f * dx, z - az - f * dz) < clear: return False
    return True
for sid, vs in groups.items():
    s = S_by[sid]; n = len(vs); placed = []
    near = {}                                     # a team's first places lie near where it appears, so its first lines are short
    if s["kind"] == "home":
        for r in cfg["first_places"]:
            for rid, deg in r["resources"].items():
                best = max((v for v in vs if v["resource"] == rid), key=lambda v: v["purity_pct"])
                near[id(best)] = (r["radius_m"], math.radians(deg))
    for k, v in sorted(enumerate(vs), key=lambda e: id(e[1]) not in near):
        # The others in a sunflower pattern: even spacing, none in the building space in the middle.
        rr, a = near.get(id(v)) or (s["pad_m"] * (.62 + .5 * math.sqrt((k + .5) / n)), k * 2.399963)
        for t in range(60):
            x, z = s["x"] + rr * math.sin(a + t * .13), s["z"] + rr * math.cos(a + t * .13); q = rc((x, z))
            if land[q[0], q[1]] and all(math.hypot(x - o["x"], z - o["z"]) > 45 for o in placed) and (id(v) not in near or off_the_ways(x, z, 16)): break
        else: raise SystemExit(f"no room for a vein at {sid}")
        v["x"], v["z"] = round(x), round(z); v["id"] = f"{sid}_{v['resource']}_{k+1}"; placed.append(v)

# --- places to discover
poi = []; kinds = ["ruin", "cave", "shrine", "wreck", "watchtower", "old workshop"]
tries = 0
while len(poi) < cfg["points_of_interest"]["count"] and tries < 60000:
    tries += 1; x, z = rng.uniform(-S / 2, S / 2, 2); q = rc((x, z))
    if land[q[0], q[1]] and math.hypot(x, z) > 860 and np.isfinite(df[0, q @ [N, 1]]) and all(math.hypot(x - p["x"], z - p["z"]) > cfg["points_of_interest"]["min_spacing_m"] for p in poi) and all(math.hypot(x - s["x"], z - s["z"]) > s["pad_m"] * 1.4 for s in sites):
        hs = min(float(df[i, q @ [N, 1]]) for i in range(K)); poi.append({"kind": kinds[len(poi) % len(kinds)], "x": round(x), "z": round(z), "danger": int(np.digitize(hs, [120, 240, 360, 480]))})

result = {"format": 1, "status": "planning map, starting values", "seed": cfg["seed"], "size_m": S, "land_km2": round(float((land | rivermask).sum()) * C * C / 1e6, 1),
          "regions": slots, "vacant_regions": cfg["vacant_regions"], "town": {"x": 0, "z": 0}, "sites": sites, "veins": veins, "raid_camps": camps, "places": poi, "routes": routes, "times_from_home": times, "rivers": [[[round(float(a)), round(float(b))] for a, b in q[::10]] for q, _ in rivers + [outlet]], "variant": VAR, "lands": lands}
json.dump(result, open(out / "map.json", "w"), indent=None, separators=(",", ":"))
