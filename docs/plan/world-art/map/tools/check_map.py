#!/usr/bin/env python3
"""Checks the planning map. Usage: check_map.py CONFIG CONTENT_DATA_DIR MAP_JSON     Exit code 1 when a rule fails."""
import json, sys, pathlib, collections
cfg = json.load(open(sys.argv[1])); D = pathlib.Path(sys.argv[2]); m = json.load(open(sys.argv[3])); bad = []
regs = {r["id"]: r for r in json.load(open(D / "regions/all.json"))}; res = {r["id"]: r for r in json.load(open(D / "resources/all.json"))}
def rule(ok, text): print(("ok    " if ok else "FAIL  ") + text); bad.append(text) if not ok else None
T = m["times_from_home"]; mm = lambda s: f"{s//60}:{s%60:02d}"
print("Travel time from home, minutes on foot / on horse"); keys = list(next(iter(T.values())))
for k in keys: print(f"  {k:16}", "  ".join(f"{mm(T[r][k]['foot_s'])}/{mm(T[r][k]['horse_s'])}" for r in T))
for k in ("near", "special", "high", "lake_shore"):
    v = [T[r][k]["horse_s"] for r in T]; rule(max(v) <= 1.25 * min(v), f"{k}: slowest team at most 25% behind the fastest ({min(v)} to {max(v)} s on horse)")
v = [min(T[r][a]["horse_s"] for a in ("border_left", "border_right")) for r in T]; rule(max(v) <= 1.25 * min(v), f"nearest border site: within 25% ({min(v)} to {max(v)} s)")
v = [min(T[r][a]["horse_s"] for a in ("neighbour_left", "neighbour_right")) for r in T]; rule(min(v) >= 240, f"nearest other home at least 4 minutes on horse ({min(v)} s)")
rule(all(T[r]["near"]["foot_s"] <= 240 for r in T), "second site within 4 minutes on foot")
rule(all(T[r][k]["horse_s"] <= 300 for r in T for k in ("near", "special", "high")), "every own site within 5 minutes on horse")
for r in m["routes"]:
    if not r["possible"]: rule(False, f"no {r['kind']} route {r['from']} to {r['to']}")
for k in ("cart", "rail", "boat"):
    v = [r for r in m["routes"] if r["kind"] == k and r["possible"]]; print(f"  {k}: {len(v)} routes, {min(r['length_m'] for r in v)} to {max(r['length_m'] for r in v)} m, {mm(min(r['seconds'] for r in v))} to {mm(max(r['seconds'] for r in v))}")
have = collections.defaultdict(float); world = collections.defaultdict(float)
for v in m["veins"]:
    if v["region"]: have[v["region"], v["resource"]] += v["purity_pct"] / 100; world[v["resource"]] += v["purity_pct"] / 100
    rule(v["purity_pct"] in res[v["resource"]]["purity_pct"], "purity known") if v["purity_pct"] not in res[v["resource"]]["purity_pct"] else None
S0 = {s['id']: s for s in m['sites']}
safe = m['variant'] == 'wild_lands'
off = [(r, q["resource"], round(have[r, q["resource"]] / world[q["resource"]] * 100), q["share_pct"]) for r in m["regions"] for q in regs[r]["resources"] if abs(have[r, q["resource"]] / world[q["resource"]] * 100 - q["share_pct"]) > 4]
rule(not off, f"vein shares match the content data within 4 points {off[:4]}")
rule(all(have[r, i] > 0 for r in m["regions"] for i, x in res.items() if x["basic"]), "every region has every basic resource")
where = collections.defaultdict(set)
for v in m["veins"]: where[v["resource"]].add(v["site"])
rule(all(len(where[i]) >= 3 for i, x in res.items() if not x["basic"]), "every rare resource is found in its own region and at both of its borders")
if safe: rule(all(any(v["resource"] == i and v["region"] == r and S0[v["site"]]["land"] == "home" for v in m["veins"]) for r in m["regions"] for i, x in res.items() if x["basic"]), "every team has every basic resource inside its home land")
first = {i["item"] for f in (D / "recipes").glob("stage_1.json") for x in json.load(open(f)) for i in x["inputs"]}
home = {(v["region"], v["resource"]) for v in m["veins"] if v["site"].endswith("_home")}
rule(all((r, i) in home for r in m["regions"] for i, x in res.items() if x["item"] in first), "the home site alone has everything stage 1 needs")
rule(all(len([c for c in m["raid_camps"] if c["site"] == s["id"]]) == 2 for s in m["sites"] if (s["land"] == "wild" if safe else s["region"])), "two raid camps per site")
rule(len(m["places"]) == cfg["points_of_interest"]["count"], f"{len(m['places'])} places to discover")
w = [x for s in m["sites"] for x in s["wall"].values()]
rule(all(x["dry"] and x["highest_step_m"] <= 3 for x in w), f"room for a small and a large wall at every site, no step above 3 m (worst {max(x['highest_step_m'] for x in w)} m)")
rule(max(x["height_range_inside_m"] for x in w) <= 12, f"ground inside the walls varies at most 12 m (worst {max(x['height_range_inside_m'] for x in w)} m)")
S = {s["id"]: s for s in m["sites"]}; o = [v for v in m["veins"] if ((v["x"] - S[v["site"]]["x"]) ** 2 + (v["z"] - S[v["site"]]["z"]) ** 2) ** .5 > S[v["site"]]["wall"]["large"]["radius_m"]]
print(f"  {len(o)} of {len(m['veins'])} veins lie outside even the large wall")
if safe:
    L = m["lands"]; print("  home km2 per team", L["home_km2_per_team"], "wild km2", L["wild_km2"]); a = L["home_km2_per_team"]; rule(max(a) <= 1.15 * min(a), "home lands within 15% of the same size")
    kind = {s["id"]: s["land"] for s in m["sites"]}; rule(all(v == "home" for k, v in kind.items() if k.endswith(("_home", "_near", "_special"))) and all(v == "wild" for k, v in kind.items() if k.endswith("_high") or k.startswith("border")), "home, second and special sites are in home land; mountain and border sites are wild")
    rule(all(v["purity_pct"] == 200 for v in m["veins"] if kind[v["site"]] == "wild") and all(v["purity_pct"] <= 100 for v in m["veins"] if kind[v["site"]] == "home"), "wild veins are at least twice as rich as home ones")
    for w in L["wild_sites"]: print("   ", w)
    g = [w["run_from_nearest_gate_s"] for w in L["wild_sites"]]; rule(min(g) >= 60 and max(g) <= 420, f"visitors arrive 1 to 7 minutes' run from every wild site ({min(g)} to {max(g)} s)")
print(f"  land {m['land_km2']} km2, {len(m['sites'])} sites, {len(m['veins'])} veins"); print("ALL RULES HOLD" if not bad else f"{len(bad)} RULES FAIL"); sys.exit(bool(bad))
