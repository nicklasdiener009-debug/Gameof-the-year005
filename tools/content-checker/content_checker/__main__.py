"""Checks a content folder: can every product be made, are there dead ends, how many hours?

Exit code: 0 = fine (warnings allowed), 1 = errors in the content, 2 = could not read it.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from .checks import run_checks
from .hours import check_hours, check_pace, check_solo, check_team_sizes, estimate, load_assumptions
from .load import LoadError, convert, read_folder


def main(argv=None):
    ap = argparse.ArgumentParser(prog="content_checker", description=__doc__.splitlines()[0])
    ap.add_argument("content", help="content folder with format.json in it")
    ap.add_argument("--no-hours", action="store_true", help="only the yes/no checks")
    ap.add_argument("--team", type=int, help="players in the simulated team")
    ap.add_argument("--assumptions", help="another assumptions file")
    ap.add_argument("--min-total", type=float, help="minimum hours for the whole game; 0 = off")
    ap.add_argument("--format-checker", help="path of check_content.py")
    ap.add_argument("--json", help="also write the full result to this file")
    o = ap.parse_args(argv)
    if o.team is not None and o.team < 1:
        ap.error("--team must be at least 1")
    a = load_assumptions(o.assumptions)
    try:
        c, findings = convert(read_folder(o.content, o.format_checker), a["gather_seconds"])
    except LoadError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2
    findings += run_checks(c)
    print(f"{len(c.items)} items, {len(c.parts)} buildings, {len(c.processes)} processes, "
          f"{len(c.stages)} stages, {len(c.goals)} goals")
    hours = {}
    if o.no_hours:
        pass
    elif any(f.code == "GOAL_BLOCKED" for f in findings):
        print("Hours: skipped, because the player gets stuck (see below)")
    else:
        team = o.team or a["team_size"]
        with ProcessPoolExecutor(mp_context=get_context("spawn")) as pool:  # one estimate per player type, side by side
            jobs = {n: pool.submit(estimate, c, p, team, a["team_exponent"]) for n, p in a["profiles"].items()}
            smaller = {n: pool.submit(estimate, c, a["profiles"]["typical"], n, a["team_exponent"]) for n in range(1, team)}
            smaller = {n: j.result() for n, j in smaller.items()}
            ests = {n: j.result() for n, j in jobs.items()}
        findings += check_hours(c, ests["typical"], a["tolerance"],
                                a["min_total_hours"] if o.min_total is None else o.min_total)
        if team == a["team_size"]:
            findings += check_pace(c, ests["typical"], a["longest_unlock_hours"], a["longest_delivery_share"], a["landmarks"])
            findings += check_solo(c, smaller[1], a["solo_longest_factor"])
            findings += check_team_sizes(smaller, ests["typical"])
        print_hours(c, ests, team)
        for n, e in smaller.items():
            print(f"{f'typical, team of {n}':28}" + " / ".join(f"{h:.0f}" for h in e.per_stage().values()) + f" = {sum(e.per_stage().values()):.0f} h")
        hours = {n: [dict(vars(g), hours=g.hours) for g in e.goals] for n, e in ests.items()}
    for f in sorted(findings, key=lambda f: ("error", "warning", "info").index(f.level)):
        print(f"{f.level.upper():7} {f.code:18} {f.subject}: {f.text}")
    count = {level: sum(f.level == level for f in findings) for level in ("error", "warning")}
    print(f"{count['error']} errors, {count['warning']} warnings")
    if o.json:
        with open(o.json, "w", encoding="utf-8") as fh:
            json.dump({"findings": [vars(f) for f in findings], "hours": hours}, fh, indent=1)
    return 1 if count["error"] else 0


def print_hours(c, ests, team):
    print(f"\nHours for a team of {team}. The model is a guess until playtests; see assumptions.json.")
    print(f"{'stage':20}{'planned':>8}" + "".join(f"{n:>9}" for n in ests) + f"{'machines':>10}   typical: plan/explore/build/wait/haul")
    for s in c.stages:
        typical = [g for g in ests["typical"].goals if g.stage == s.id]
        split = "/".join(f"{sum(getattr(g, k) for g in typical):.1f}" for k in ("design", "explore", "build", "wait", "haul"))
        print(f"{s.id:20}{s.planned_hours:8g}" + "".join(f"{e.per_stage().get(s.id, 0):9.1f}" for e in ests.values())
              + f"{typical[-1].machines_total if typical else 0:10}   {split}")
    print(f"{'total':20}{sum(s.planned_hours for s in c.stages):8g}"
          + "".join(f"{sum(e.per_stage().values()):9.1f}" for e in ests.values()) + "\n")


if __name__ == "__main__":
    sys.exit(main())
