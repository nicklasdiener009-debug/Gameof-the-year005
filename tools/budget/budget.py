#!/usr/bin/env python3
"""Is this version slower than main? Compares two programs on the same machine at the same time.

    python3 budget.py --limits limits.json --new "target/new/ff-server bench x.json" --old "target/old/ff-server bench x.json"
    python3 budget.py --limits limits.json --new "..."        only the fixed limits

Each program prints one line of JSON at the end: {"tick_ms_p99": 7.1, "save_bytes": 1200000}.
`limits.json` says for every measure what is allowed:

    {"tick_ms_p99": {"max": 15, "slower_pct": 10, "noisy": true},
     "save_bytes":  {"max": 30000000, "slower_pct": 10}}

How noise is kept out: the two programs run in turns, old new new old, and every new run is
compared only with the old run right beside it. A machine that becomes slower or faster for a
while changes both alike, so the ratio of such a pair stays. The middle ratio of all pairs counts,
and more pairs are run until it is clearly above or below what is allowed. Measures that are not
noisy, such as bytes, must be the same in every run.

A program should count its own processor time, not the clock on the wall: then waiting for its turn
on a busy machine doesn't count at all.
"""
import argparse
import json
import shlex
import statistics
import subprocess
import sys


class Broken(Exception):
    pass


def measure(command, names):
    """One run: {name: value}."""
    done = subprocess.run(command, text=True, capture_output=True)
    if done.returncode:
        raise Broken(f"{' '.join(command)} ended with {done.returncode}:\n{done.stderr[-2000:]}")
    try:
        values = json.loads(done.stdout.strip().splitlines()[-1])
        return {n: float(values[n]) for n in names}
    except (IndexError, ValueError, KeyError, TypeError) as e:
        raise Broken(f"{' '.join(command)} did not print every measure in its last line: {e!r}") from None


def in_turns(sides, rounds):
    """The order of runs: old new new old old new ..."""
    order = []
    for k in range(rounds):
        order += sides if k % 2 == 0 else sides[::-1]
    return order


class Comparison:
    def __init__(self, new, old, limits, run=measure):
        self.commands = {"new": new, **({"old": old} if old else {})}
        self.limits, self.run = limits, run
        self.runs = {side: [] for side in self.commands}

    def add(self, rounds):
        for side in in_turns(sorted(self.commands, reverse=True), rounds):
            self.runs[side].append(self.run(self.commands[side], list(self.limits)))

    def best(self, side, name):
        values = [r[name] for r in self.runs[side]]
        if not self.limits[name].get("noisy") and len(set(values)) > 1:
            raise Broken(f"{name} should be the same in every run, but was {min(values):g} to {max(values):g}")
        return min(values)

    def ratio(self, name):
        """(low, middle, high): the middle ratio new/old of all pairs, and between what it lies almost certainly."""
        old, new = ([r[name] for r in self.runs[side]] for side in ("old", "new"))
        pairs = sorted(n / o if o else (1.0 if n == o else float("inf")) for n, o in zip(new, old))
        # As many pairs above the true middle as below it, give or take 2.6 standard deviations.
        k = max(0, int((len(pairs) - 2.6 * len(pairs) ** 0.5) / 2))
        return pairs[k], statistics.median(pairs), pairs[-1 - k]

    def too_high(self):
        """[(name, sentence)] for every measure over its limit."""
        out = []
        for name, limit in self.limits.items():
            new = self.best("new", name)
            if new > limit["max"]:
                out.append((name, f"{name}: {new:g} is over the limit of {limit['max']:g}"))
            elif "old" in self.runs and "slower_pct" in limit:
                old, middle = self.best("old", name), self.ratio(name)[1]
                if middle > 1 + limit["slower_pct"] / 100:
                    out.append((name, f"{name}: {new:g} instead of {old:g} on main, {100 * (middle - 1):.0f}% more; {limit['slower_pct']}% is allowed"))
        return out

    def unclear(self):
        """Is any measure still too close to call?"""
        for name, limit in self.limits.items():
            if limit.get("noisy") and self.best("new", name) > limit["max"]:
                return True
            if "old" in self.runs and "slower_pct" in limit:
                low, _, high = self.ratio(name)
                if low <= 1 + limit["slower_pct"] / 100 < high:
                    return True
        return False

    def judge(self, rounds=10, again=5):
        """What is over its limit. On a shared machine a run meets a fast or a slow phase, and now and then
        one side meets most of the slow ones. So noisy numbers are red only when a second, fresh
        measurement says so too. A program that is really slower is caught both times."""
        first = self.measured(rounds, again)
        if not any(self.limits[name].get("noisy") for name, _ in first):
            return [sentence for _, sentence in first]
        self.runs = {side: [] for side in self.commands}
        names = {name for name, _ in first}
        return [sentence for name, sentence in self.measured(rounds, again) if name in names or not self.limits[name].get("noisy")]

    def measured(self, rounds, again):
        """Measures, and measures again as long as it is unclear."""
        self.add(rounds)
        for _ in range(again):
            if not self.unclear():
                break
            self.add(rounds)
        return self.too_high()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limits", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--old")
    ap.add_argument("--rounds", type=int, default=10)
    ap.add_argument("--again", type=int, default=5, help="how often an unclear measurement is repeated")
    o = ap.parse_args()
    with open(o.limits, encoding="utf-8") as f:
        limits = json.load(f)
    c = Comparison(shlex.split(o.new), shlex.split(o.old) if o.old else None, limits)
    try:
        wrong = c.judge(o.rounds, o.again)
        for name in limits:
            print(f"{name:<24}" + "".join(f" {side} {c.best(side, name):<12g}" for side in c.runs) + f" limit {limits[name]['max']:g}")
    except Broken as e:
        wrong = [str(e)]
    for w in wrong:
        print("RED  ", w)
    print("over budget" if wrong else f"within budget after {len(c.runs['new'])} runs")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
