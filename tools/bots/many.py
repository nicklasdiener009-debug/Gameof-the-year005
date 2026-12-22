"""Many players on the real server at once, who drop out at the worst moments and come back.

    python3 tools/bots/many.py [--players 25] [--connections mobile,awful] [--seconds 90] [--seed 1]

Teams of up to four mine, make planks, lay floors and take them up again. Again and again one of
them is gone, often right after a wish. In the end nobody was sent away, everybody came back,
every wish has at most one answer, those in one place see the same floors, there are as many as
were laid, and nobody took up another team's.
Every save adds up, and every log gives the same world again.
"""
import argparse
import json
import os
import random
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from real import BadLine, Broken, RealClient, Server, build
from together import hurried, need, of


class Worker:
    def __init__(self, programs, server, k, line, seed, calm=False):
        self.calm = calm
        self.chance = random.Random(seed * 1000 + k)
        self.told = Counter()                             # how wishes were answered
        self.laid = Counter()                             # (what, x, z) of floors, answered with yes
        self.open = Counter()                             # the same, but a crash left the answer open
        self.taken = set()                                # floors that were taken up for certain
        self.crashes, self.slowest = 0, 0.0
        self.me = RealClient(programs, server, f"player{k}", team=k // 4, address=line.address, patience=4)

    def wish(self, what, at=None, **words):
        """Sends a wish. One time in eight I am gone (unless calm) before the answer can be back. `at` is where a floor is."""
        ticket = self.me.send(what, **words)
        if self.chance.random() < 1 / 8 and not self.calm:
            time.sleep(self.chance.choice([0, 0.05, 0.3]))
            self.open[what, at] += 1
            self.crash()
            return "gone"
        why = self.me.answer(ticket)
        self.told[what if why is None else f"{what}: {why}"] += 1
        self.laid[what, at] += why is None
        if what == "Remove" and why is None:
            self.taken.add(words["entity"])
        return why

    def crash(self):
        self.me.crash()
        time.sleep(self.chance.uniform(0, 2))
        begin = time.monotonic()
        self.me.start()
        self.crashes += 1
        self.slowest = max(self.slowest, time.monotonic() - begin)

    def work(self, end):
        seen = self.me.look()
        x, _, z = seen["pos"]
        oak = min((d for d in seen["deposits"] if d["item"] == "oak_log"),
                  key=lambda d: (d["pos"][0] - x) ** 2 + (d["pos"][2] - z) ** 2)
        self.oak = oak["id"]
        beside = [oak["pos"][0] + self.chance.randint(-4000, 4000), oak["pos"][2] + self.chance.randint(-4000, 4000)]
        while time.monotonic() < end:
            seen = self.me.look()
            bag = seen["bag"]
            floors = of(seen, "plank_floor")
            if not seen["arrived"] or (seen["pos"][0] - beside[0]) ** 2 + (seen["pos"][2] - beside[1]) ** 2 > 2500 ** 2:
                self.me.ask(walk=beside, near=2000)
                time.sleep(0.5)
            elif bag.get("plank", 0) >= 2 and self.chance.random() < 0.7:
                if self.chance.random() < 0.3 and floors:
                    floor = self.chance.choice(floors)
                    self.wish("Remove", at=ground(seen["things"][str(floor)]["pos"]), entity=floor)
                    continue
                spot = self.spot(seen["pos"])
                if self.wish("Place", at=ground(spot), structure="plank_floor", turn=0, pos=spot) == "NotUnlocked":
                    self.wish("GiveForUnlock", unlock="first_tools", item="plank", amount=min(5, bag["plank"]))
            elif bag.get("oak_log", 0) >= 2 and not bag.get("plank"):
                self.wish("CraftByHand", recipe="plank", times=1)
                time.sleep(0.6)
            else:
                self.wish("Mine", deposit=oak["id"])
                time.sleep(1)

    def spot(self, pos):
        """A place near me, on a grid that all share, so that many want the same one."""
        return [round(pos[i] / 4000 + self.chance.randint(-2, 2)) * 4000 if i != 1 else pos[1] for i in range(3)]


def ground(pos):
    return pos[0], pos[2]


def check_floors(workers, floors):
    """`floors` are those that stand in the end. In each place there is one or none, and that fits what was answered."""
    laid, unsure = (sum((getattr(w, name) for w in workers), Counter()) for name in ("laid", "open"))
    need(not {int(e) for e in floors} & set().union(*(w.taken for w in workers)), "a floor that was taken up is back")
    stand = Counter(ground(pos) for pos in floors.values())
    certain = 0
    for at in {at for _, at in [*laid, *unsure] if at} | set(stand):
        there = laid["Place", at] - laid["Remove", at]
        least, most = max(0, there - unsure["Remove", at]), min(1, there + unsure["Place", at])
        need(least <= stand[at] <= most, f"{stand[at]} floors at {at}, but it must be {least} to {most}")
        certain += least == most
    return certain


def busy_seconds(server):
    """Processor time of the server so far. Only Linux tells it this easily."""
    stat = Path(f"/proc/{server.process.pid}/stat")
    return sum(map(int, stat.read_text().rsplit(")", 1)[1].split()[11:13])) / os.sysconf("SC_CLK_TCK") if stat.exists() else 0


def cheap_start(folder):
    """Planks alone pay for the first unlock, because here nobody goes for iron."""
    for file in (folder / "unlocks").glob("*.json"):
        entries = json.loads(file.read_text("utf-8"))
        for entry in entries:
            if entry["id"] == "first_tools":
                entry["cost"] = [{"item": "plank", "amount": 5}]
        file.write_text(json.dumps(entries), "utf-8")
    return folder


def play(folder, programs, players=25, connections=("mobile", "awful"), seconds=90, seed=1, calm=False, say=print):
    server = Server(programs, folder / "world", cheap_start(hurried(folder / "content")))
    lines = [BadLine(server, name, seed + n, homes=1 + n) for n, name in enumerate(connections)]
    workers = []
    # The server lets in only a few from one address, so each player comes from another one.
    try:
        with ThreadPoolExecutor(players) as pool:
            joined = time.monotonic()

            def join(k):
                workers.append(Worker(programs, server, k, lines[k % len(lines)], seed, calm))
            list(pool.map(join, range(players)))
            say(f"{players} players are in")
            begin, busy = time.monotonic(), busy_seconds(server)
            end = begin + seconds
            list(pool.map(lambda w: w.work(end), workers))
            time.sleep(2)
            say(f"the server used {(busy_seconds(server) - busy) / (time.monotonic() - begin):.0%} of one core")
            say(json.dumps(sum((w.told for w in workers), Counter()), sort_keys=True))
            views = list(pool.map(lambda w: w.me.look(), workers))
        told = sum((w.told for w in workers), Counter())
        crashes, slowest = sum(w.crashes for w in workers), max(w.slowest for w in workers)
        floors = {e: t["pos"] for seen in views for e, t in seen["things"].items() if t["kind"] == "plank_floor"}
        for seen in views:
            for e, thing in seen["things"].items():
                need(floors.get(e, thing["pos"]) == thing["pos"], f"floor {e} stands in two places")
        # Everybody gets only what is near, so those at the same oaks must see the same.
        for grove in {w.oak for w in workers}:
            sights = {tuple(sorted(of(seen, "plank_floor"))) for w, seen in zip(workers, views) if w.oak == grove}
            need(len(sights) == 1, f"players in one place see different floors: {sights}")
        certain = check_floors(workers, floors)
        need((calm or crashes > players) and told["Place"] > players, f"too little happened: {crashes} drop-outs, {told}")
        say(f"{crashes} drop-outs, slowest return {slowest:.1f} s; {len(floors)} floors stand; in {certain} places it is certain what must be there")
        for w in workers:
            w.me.crash()
        took = time.monotonic() - joined
        for name, line in zip(connections, lines):
            totals = line.stop()
            # Everything that goes over the line: 28 bytes of addresses around each packet too.
            use = {d: sum(t[d]["bytes"] + 28 * t[d]["packets"] for t in totals) * 8 / 1000 / took for d in ("up", "down")}
            crew = len(workers[connections.index(name)::len(lines)])
            say(f"{name}: each player {use['down'] / crew:.0f} kbit/s down, {use['up'] / crew:.0f} up")
        server.stop()
        say(server.check())
        return crashes, slowest
    finally:
        for process in [server.process, *(w.me.process for w in workers), *(line.process for line in lines)]:
            process.kill()
            process.wait()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--players", type=int, default=25)
    p.add_argument("--connections", default="mobile,awful", help="names from tools/netsim/profiles.json")
    p.add_argument("--seconds", type=float, default=90)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--calm", action="store_true", help="nobody drops out, to measure what a player costs")
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        play(Path(folder), build(), a.players, a.connections.split(","), a.seconds, a.seed, a.calm)
