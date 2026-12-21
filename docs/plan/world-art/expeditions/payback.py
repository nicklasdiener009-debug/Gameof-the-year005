#!/usr/bin/env python3
"""Does an expedition give back the time it costs? Uses the test tools' content checker as the player model.

    payback.py CHECKER_DIR CONTENT_DIR      (CHECKER_DIR holds the package content_checker)

Two finds save time: a survey map (you ride straight to a raw material instead of searching) and a master's
drawing (a tested layout, so new recipes take less planning). Key parts, weapons and goods are not counted."""
import json, sys
from concurrent.futures import ProcessPoolExecutor
RULES = {"trip_min": 25, "prepare_min": 5, "drawing_recipes": 2, "drawing_saves": 0.4, "survey_ride_min": 10, "finds_per_player_out": 0.6}

def run(args):
    checker, content, profile, share, success, group, finds = args
    sys.path.insert(0, checker)
    from content_checker import hours as h
    from content_checker.load import convert, read_folder
    a = h.load_assumptions(); a = {**a, **a["profiles"][profile]}; c, _ = convert(read_folder(content), a["gather_seconds"]); n, x = a["team_size"], a["team_exponent"]; team = n ** x
    cost = (1 - ((n - group) / n) ** x) * (RULES["trip_min"] + RULES["prepare_min"]) / 60 / group    # team hours lost per player-trip
    st = {"bank": 0.0, "covered": set(), "spent": 0.0, "surveys": 0, "drawings": 0, "trips": 0.0, "extra": 0.0}; plain, best = h.__dict__.setdefault("_plain", (h.effort, h._best_plan))
    h.effort = lambda c_, p: plain(c_, p) * (1 - RULES["drawing_saves"] if p in st["covered"] else 1)
    def goal_plan(c_, usable, goal, owned, known, found, a_, t):
        p = best(c_, usable, goal, owned, known, found, a_, t)
        if share:
            trips = share * p.hours * a["overhead"] * n / ((RULES["trip_min"] + RULES["prepare_min"]) / 60)   # player-trips
            st["trips"] += trips; st["spent"] += trips * cost; st["bank"] += trips * success * RULES["finds_per_player_out"] * finds
            seen = set(found)
            for r in sorted(p.raws - found):
                if st["bank"] >= 1: st["bank"] -= 1; st["surveys"] += 1; seen.add(r); st["extra"] += RULES["survey_ride_min"] / 60 / t
            new = sorted(p.used - known, key=lambda q: (-plain(c_, q), q))
            while st["bank"] >= 1 and new: st["bank"] -= 1; st["drawings"] += 1; st["covered"] |= set(new[:RULES["drawing_recipes"]]); new = new[RULES["drawing_recipes"]:]
            p = best(c_, usable, goal, owned, known, seen, a_, t); p.raws = p.raws | (seen - found)
        return p
    h._best_plan = goal_plan
    e = h.estimate(c, a, n, x)
    return {"profile": profile, "share": share, "success": success, "group": group, "finds": finds, "factory_h": float(sum(e.per_stage().values())) + st["extra"], "spent_h": st["spent"], "trips": st["trips"], "surveys": st["surveys"], "drawings": st["drawings"], "unused": st["bank"]}

if __name__ == "__main__":
    chk, con = sys.argv[1:3]; cases = [(p, 0, 0, 1, 0) for p in ("quick", "typical", "slow")]
    cases += [("typical", s, .5, 1, 1) for s in (.05, .1, .2, .3)] + [("typical", .1, .5, g, 1) for g in (2, 4)]
    cases += [("typical", .1, s, 1, 1) for s in (.3, .7)] + [("quick", .1, .5, 1, 1), ("slow", .1, .5, 1, 1)]
    with ProcessPoolExecutor(4) as pool: R = list(pool.map(run, [(chk, con, *k) for k in cases]))
    base = {r["profile"]: r["factory_h"] for r in R if not r["share"]}
    print(f"{'player':8} {'time away':>9} {'get out':>8} {'group':>5} {'trips':>6} {'maps':>5} {'drawings':>8} {'spent h':>8} {'saved h':>8} {'back per hour':>13} {'whole game h':>12}")
    for r in R:
        saved = base[r["profile"]] - r["factory_h"]; back = saved / r["spent_h"] if r["spent_h"] else 0; r.update(saved_h=round(saved, 1), back=round(back, 2))
        print(f"{r['profile']:8} {r['share']:9.0%} {r['success']:8.0%} {r['group']:5} {r['trips']:6.0f} {r['surveys']:5} {r['drawings']:8} {r['spent_h']:8.1f} {saved:8.1f} {back:13.2f} {r['factory_h'] + r['spent_h']:12.0f}")
    json.dump({"rules": RULES, "results": R}, open("/dev/stdout" if len(sys.argv) < 4 else sys.argv[3], "w"), indent=1)
