"""Which guesses matter most, and what expeditions and team size do to the length of the game.

    python3 -m content_checker.study CONTENT
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

from .hours import estimate, load_assumptions
from .load import LoadError, convert, read_folder


def cases(a):
    """(name, player numbers, team size, team exponent, expeditions)"""
    typical, team, power = a["profiles"]["typical"], a["team_size"], a["team_exponent"]
    yield "typical", typical, team, power, None
    for key, ends in a["ranges"].items():
        for which, value in zip(("low", "high"), ends):
            if key == "team_exponent":
                yield f"{key} {which}", typical, team, value, None
            else:
                yield f"{key} {which}", {**typical, key: value}, team, power, None
    for size in range(1, 6):
        yield f"team of {size}", typical, size, power, None
    trips = a["expeditions"]
    for share in trips["shares"]:
        yield f"expeditions {share:.0%}", typical, team, power, {**trips, "share": share}
        yield f"expeditions {share:.0%}, nothing found", typical, team, power, {**trips, "share": share, "finds_per_success": 0}


def study(c, a):
    """{case name: Estimate}"""
    with ProcessPoolExecutor(mp_context=get_context("spawn")) as pool:
        jobs = {name: pool.submit(estimate, c, *rest) for name, *rest in cases(a)}
        return {name: j.result() for name, j in jobs.items()}


def main(argv):
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    a = load_assumptions()
    try:
        c, _ = convert(read_folder(argv[0]), a["gather_seconds"])
    except LoadError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2
    found = study(c, a)
    if found["typical"].blocked:
        print(f"the player gets stuck at {found['typical'].blocked}; run the content checker first")
        return 1
    total = {n: sum(e.per_stage().values()) for n, e in found.items()}
    base = total["typical"]
    print(f"Typical team of {a['team_size']}: {base:.0f} hours. Which guess moves that most:")
    rows = [(key, *ends, total[f"{key} low"], total[f"{key} high"]) for key, ends in a["ranges"].items()]
    for key, low, high, at_low, at_high in sorted(rows, key=lambda r: -abs(r[4] - r[3])):
        print(f"  {key:27} {low:>5g} to {high:<5g} {at_low:5.0f} to {at_high:.0f} hours")
    print("\nHours per stage:")
    stages = [s.id for s in c.stages]
    print(f"  {'':32}" + "".join(f"{s[:10]:>11}" for s in stages) + f"{'total':>8}")
    print(f"  {'planned':32}" + "".join(f"{s.planned_hours:11g}" for s in c.stages) + f"{sum(s.planned_hours for s in c.stages):8g}")
    for name, e in found.items():
        if name == "typical" or name.startswith(("team of", "expeditions")):
            print(f"  {name:32}" + "".join(f"{e.per_stage().get(s, 0):11.1f}" for s in stages) + f"{total[name]:8.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
