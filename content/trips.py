#!/usr/bin/env python3
"""Checks the 30 guild clocks against the world map, and what expeditions bring against their aims. Run after extras.py.
Exit code 1 when a rule fails. Everything is calculated, not played: chances and starting values only."""
import json, math, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; W = H.parent/"docs/plan/world-art"; bad = []
J = lambda p: json.loads(p.read_text())
def rule(ok, text):
    if not ok: bad.append(text)
# --- the clocks on the map --------------------------------------------------------------------------------
world = J(W/"map/walls_and_wild/map.json"); G = J(H/"extra/guild_clocks.json"); clocks = G["clocks"]
far = lambda a, b: math.hypot(a[0]-b[0], a[1]-b[1]); at = lambda c: (c["x_m"], c["z_m"]); xz = lambda e: (e["x"], e["z"])
home = {s["region"]: xz(s) for s in world["sites"] if s["kind"] == "home"}; places = {xz(p): p for p in world["places"]}; help_ = {}
for c in clocks:
    veins = sum(far(at(c), xz(v)) <= c["reach_m"] for v in world["veins"])
    rule(min(far(at(c), p) for p in places) <= 80, f"{c['name']} is more than 80 m from every place to discover")
    rule(min(home, key=lambda r: far(at(c), home[r])) == c["region"], f"{c['name']} is nearer to another region's home")
    rule(veins >= 2, f"{c['name']} has {veins} ore places in reach")
    help_[c["region"]] = help_.get(c["region"], 0)+veins*c["strength_pct"]
for r in home:
    mine = sorted((c for c in clocks if c["region"] == r), key=lambda c: c["grade"]); d = [far(at(c), home[r]) for c in mine]
    rule([c["grade"] for c in mine] == [1, 1, 2, 3, 4, 5], f"{r} doesn't have two village clocks and one of each better grade")
    rule(min(far(at(a), at(b)) for a in mine for b in mine if a is not b) >= 420, f"{r}: two clocks closer than 420 m")
    rule(d[4] > max(d[:4]) and d[5] > max(d[:4]), f"{r}: the two best clocks are not the farthest")
rule(max(help_.values()) <= 1.1*min(help_.values()), f"clocks help the regions unequally: {help_}")
print("clocks: ore places in reach times strength per region:", ", ".join(f"{r} {v}" for r, v in help_.items()))
# --- what a trip brings -----------------------------------------------------------------------------------
L = J(H/"extra/loot.json"); C = J(H/"source/loot.json"); crates = {(c["stage"], c["tier"]): c for c in L["crates"]}
stages = list(dict.fromkeys(c["stage"] for c in L["crates"])); KINDS = L["commission"]["kinds"]
item = {e["id"]: e for f in (H/"data/items").glob("*.json") for e in J(f)}
spots = {"abbey": [b["loot_tier"] for k in ("buildings", "crypt") for b in J(W/"map/expedition.json")[k]],
         "salt_mine": [r["tier"] for r in J(W/"expeditions/salt-mine.json")["rooms"].values()],
         "kings_road": [p["loot_tier"] for p in J(W/"expeditions/kings-road.json")["places"]]}
def chance(c, kind, m, want=None):
    base = {"recipe": c["recipe_chance_pct"], "paper": c["paper_chance_pct"], "weapon": c["weapon"]["chance_pct"], "key_part": c.get("rare", {}).get("chance_pct", 0),
            **{k: c.get(k, {}).get("chance_pct", 0) for k in ("plan", "machine_part", "special_raw", "treatment")}}[kind]
    return min(1, base/100*L["maps"][m].get(kind, 100)/100*(L["commission"]["chance_pct"]/100 if want == kind else 1))
none = lambda cs, kinds, m, want=None: math.prod(1-chance(c, k, m, want) for c in cs for k in kinds)
USE = [k for k in KINDS if k != "treatment"]; table = {}; typical = C["routes"][1]; out = typical["success_pct"]/100; minutes = typical["minutes"]+C["preparation_min"]
for m, tiers in spots.items():
    n = sum(L["crates_per_place"][str(t)] for t in tiers)+(sum(w["crates"] for w in L["wagons"]) if m == "kings_road" else 0)
    rule(12*L["bag_crates"]*.6 <= n <= 16*L["bag_crates"]*1.5, f"{m}: {n} crates for 12 to 16 bags of {L['bag_crates']}")
    top = max(tiers); route = [min(t, top) for t in typical["crates"]]
    for s in stages[1:]:
        cs = [crates[s, t] for t in route]; got = 1-none(cs, USE, m); table[m, s] = {k: 1-none(cs, [k], m) for k in KINDS}
        rule(got >= .75, f"{m}, {s}: only {got:.0%} of the bags that get out hold more than goods")
        own = {k: 1-none(cs, [k], m, k)-table[m, s][k] for k in KINDS if table[m, s][k]}
        rule(all(v > .02 for v in own.values()), f"{m}, {s}: a commission changes too little: {own}")
    print(f"{m}: {n} crates, {got:.0%} of the bags that get out hold more than goods; " + ", ".join(f"{k} {table[m, stages[-1]][k]:.0%}" for k in KINDS))
for m, kinds in {"abbey": ("recipe", "treatment"), "salt_mine": ("key_part", "machine_part"), "kings_road": ("special_raw", "plan", "weapon")}.items():
    for k in kinds:
        for s in stages[1:]:
            deep = {x: 1-none([crates[s, min(t, max(spots[x]))] for t in C["routes"][2]["crates"]], [k], x) for x in spots}
            rule(deep[m] == max(deep.values()), f"{s}: {m} should be the best map for {k}, but {deep}")
# the factory stays first: a key part from a crate, and everything a trip is worth
pace = {s: crates[s, 3]["worth"]/C["crate_minutes"]["3"] for s in stages}
for s in stages[1:]:
    for m in spots:
        for r in C["routes"]:
            cs = [crates[s, min(t, max(spots[m]))] for t in r["crates"]]; t = r["minutes"]+C["preparation_min"]; ok = r["success_pct"]/100
            worth = sum(chance(c, "key_part", m, "key_part")*item[c["rare"]["item"]]["value"] for c in cs if "rare" in c)
            worth += sum(chance(c, "machine_part", m)*sum(item[i]["value"] for i in c["machine_part"]["items"])/max(1, len(c["machine_part"]["items"])) for c in cs if "machine_part" in c)
            back = ok*(worth/pace[s]+sum(C["crate_minutes"][str(c["tier"])] for c in cs))/t
            rule(back <= .5, f"{m}, {s}, {r['name']}: goods and parts give back {back:.0%} of the time, at most 50% is the aim")
# weapons: a royal one is a story to tell
colour = lambda cs, m, col: 1-math.prod(1-chance(c, "weapon", m)*c["weapon"]["colour_pct"][col]/100 for c in cs)
for m in spots:
    deep = [crates[stages[-1], min(t, max(spots[m]))] for t in C["routes"][2]["crates"]]; p = colour(deep, m, "royal")*C["routes"][2]["success_pct"]/100; use = [crates[stages[-1], min(t, max(spots[m]))] for t in typical["crates"]]
    blue = sum(chance(c, "weapon", m)*sum(c["weapon"]["colour_pct"][k] for k in ("fine", "masterwork", "royal"))/100 for c in use)*out
    rule(p == 0 or 20 <= 1/p <= 300, f"{m}: a royal weapon every {1/p:.0f} deep trips, 20 to 300 is the aim" if p else ""); rule(1/blue <= 12, f"{m}: a fine or better weapon only every {1/blue:.0f} usual trips")
    print(f"{m}: a royal weapon about every {1/p:.0f} deep trips, a fine or better one every {1/blue:.0f} usual trips")
for t, odds in C["weapon_colour_pct"].items(): rule(sum(odds) == 100, f"weapon colours of tier {t} add up to {sum(odds)}")
# the drawings must not run out: a tenth of the time away, half of the trips succeed, four players
finds = {}
for f in (H/"data/unlocks").glob("*.json"):
    for u in J(f):
        if u["how"] == "found" and not u["id"].startswith("plan_"): finds[u["stage"]] = finds.get(u["stage"], 0)+1
hours = {"walls": 15.1, "windows": 22.3, "voices": 29.4, "heavens": 35.9}; stock = finds.get("settlement", 0)
for s, h in hours.items():
    trips = .1*h*4/(minutes/60); found = trips*out*sum(chance(crates[s, t], "recipe", "abbey") for t in typical["crates"]); stock += finds.get(s, 0)-found-1
    print(f"{s}: {trips:.0f} trips by a team of four find about {found:.0f} recipes and 1 at a clock, {stock:.0f} left"); rule(stock >= 0, f"{s}: no drawings left to find")
for b in bad: print(" -", b)
print(len(bad), "problems"); sys.exit(bool(bad))
