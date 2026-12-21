"""The real programs come later; here small ones do a known amount of work."""
import multiprocessing
import random
import sys

import pytest
from budget import Broken, Comparison, in_turns, measure

WORK = """
import json, sys, time
n = int(sys.argv[1]); laps = []
for _ in range(20):
    a = time.perf_counter(); x = 0
    for i in range(n): x += i * i
    laps.append((time.perf_counter() - a) * 1000)
print("some other line")
print(json.dumps({"ms": sorted(laps)[10], "bytes": int(sys.argv[2])}))
"""
LIMITS = {"ms": {"max": 1000, "slower_pct": 10, "noisy": True}, "bytes": {"max": 5000, "slower_pct": 10}}


def program(n=20000, size=1000):
    return [sys.executable, "-c", WORK, str(n), str(size)]


def judge(new, old=None, limits=LIMITS):
    return Comparison(new, old, limits).judge()


def busy():
    while True:
        sum(range(1000))


@pytest.fixture
def crowded():
    """Twice as many busy programs as there are cores."""
    others = [multiprocessing.Process(target=busy, daemon=True) for _ in range(2 * multiprocessing.cpu_count())]
    for p in others:
        p.start()
    yield
    for p in others:
        p.terminate()
        p.join()


def test_no_false_alarm_in_ten_comparisons():
    for _ in range(10):
        assert judge(program(), program()) == []


def test_a_fifth_slower_is_caught_every_time():
    for _ in range(5):
        found = judge(program(24000), program())
        assert len(found) == 1 and found[0].startswith("ms:")


def test_neither_changes_on_a_crowded_machine(crowded):
    assert judge(program(), program()) == []
    assert len(judge(program(30000), program())) == 1


def test_size_and_fixed_limit():
    assert "11% more" in judge(program(size=1110), program())[0]
    assert judge(program(size=1090), program()) == []
    assert "over the limit" in judge(program(size=6000))[0]


def test_a_size_that_changes_from_run_to_run_is_a_mistake():
    sizes = iter(range(1000, 2000))
    c = Comparison(["x"], None, LIMITS, run=lambda *_: {"ms": 1, "bytes": next(sizes)})
    with pytest.raises(Broken, match="same in every run"):
        c.judge()


def test_noise_on_paper():
    """20,000 comparisons with made-up noise: other work makes a run up to 60% slower, half of the time."""
    rng = random.Random(1)

    def noisy(true):
        return lambda command, _: {"ms": (true if command == ["new"] else 1.0) * (1 + 0.01 * rng.random() + (rng.random() * 0.6 if rng.random() < 0.5 else 0)), "bytes": 1}

    alarms = sum(bool(Comparison(["new"], ["old"], LIMITS, run=noisy(1.0)).judge()) for _ in range(10000))
    missed = sum(not Comparison(["new"], ["old"], LIMITS, run=noisy(1.2)).judge() for _ in range(10000))
    print(f"false alarms {alarms} and missed {missed} of 10,000 each")
    assert alarms <= 10 and missed <= 100


def test_a_program_that_fails_or_prints_nonsense():
    for command in ([sys.executable, "-c", "raise SystemExit(3)"], [sys.executable, "-c", "print('hello')"], [sys.executable, "-c", "print('{}')"]):
        with pytest.raises(Broken):
            measure(command, ["ms"])


def test_turns():
    assert in_turns(["old", "new"], 3) == ["old", "new", "new", "old", "old", "new"]
