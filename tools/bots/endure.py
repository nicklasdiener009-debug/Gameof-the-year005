"""Does a world stay healthy over many days? By the rules of the server, without its clock.

    python3 tools/bots/endure.py [--grow 4] [--hold 8] [--players 10] [--modules 10]

`ff-endure` (tools/player) lets a factory grow for some days and then keeps its size, while the
players go on serving, rebuilding, crafting, leaving and coming back. From then on the memory,
the save and the time for one update have to stay what they are: whatever still grows is
something the world forgets to clean up, and a server that runs for weeks would choke on it.
"""
import argparse
import json
import subprocess
from pathlib import Path
from statistics import median

from real import ROOT, Broken, environment


def program():
    words = ["--release", "--locked", "--bin", "ff-endure", "--manifest-path", "tools/player/Cargo.toml"]
    subprocess.run(["cargo", "build", "--quiet", *words], cwd=ROOT, env=environment(), check=True)
    return Path(environment()["CARGO_TARGET_DIR"]) / "release/ff-endure"


def judge(days, grow):
    """What got worse although the factory kept its size. Empty when all is well."""
    hold, wrong = days[grow:], []
    first, last = hold[0], hold[-1]
    if len({d["things"] for d in hold}) > 1:
        wrong.append("the factory didn't keep its size, so nothing can be compared")
    if any(d["running"] * 4 < d["machines"] for d in hold):
        wrong.append("less than a quarter of the machines run, so this proves little")
    # The first day still fills chests and belts.
    if last["save_bytes"] > hold[1]["save_bytes"] * 1.02:
        wrong.append(f"the save grows: {hold[1]['save_bytes']} to {last['save_bytes']} bytes")
    if last["memory_kb"] > hold[1]["memory_kb"] * 1.05 + 1024:
        wrong.append(f"the memory grows: {hold[1]['memory_kb']} to {last['memory_kb']} kB")
    half = len(hold) // 2
    before, after = (median(d["tick_us"] for d in part) for part in (hold[:half], hold[half:]))
    if after > before * 1.5:
        wrong.append(f"an update gets slower: {before:.1f} to {after:.1f} us")
    return wrong


def play(grow=4, hold=8, players=10, modules=10, say=print):
    if hold < 4:
        raise ValueError("less than 4 days without growth can't be compared")
    sizes = dict(grow=grow, hold=hold, players=players, modules=modules)
    words = [str(w) for name, n in sizes.items() for w in (f"--{name}", n)]
    game = subprocess.Popen([program(), *words], stdout=subprocess.PIPE, text=True)
    days = []
    for line in game.stdout:
        days.append(d := json.loads(line))
        say(f"day {d['day']:3}: {d['machines']:5} machines, {d['running']:5} running, {d['memory_kb'] / 1024:6.1f} MB of memory, "
            f"save {d['save_bytes'] / 1024:7.1f} kB in {d['save_ms']:.1f} ms, update {d['tick_us']:.1f} us, slowest {d['worst_tick_ms']:.1f} ms")
    if game.wait():
        raise Broken("the world broke, see above")
    if wrong := judge(days, grow):
        raise Broken("; ".join(wrong))
    return days


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name, usual in dict(grow=4, hold=8, players=10, modules=10).items():
        p.add_argument(f"--{name}", type=int, default=usual)
    play(**vars(p.parse_args()))
