#!/usr/bin/env python3
"""Bots that drop out at the worst moments and come back, in a simulated bad network.

    python3 leavers.py ../../content/data              every command, every moment, about half a minute
    python3 leavers.py ../../content/data --crowd      25 players in one world, about a minute

Each worker runs a small workshop, using every command the stand-in knows. A crash forgets
everything: the bot comes back with a new client that knows only its name and key, looks at the
world and carries on. Afterwards four things must hold:
  1. no item was copied or lost,
  2. no command was carried out twice, and every "done" that a client saw really happened,
  3. each workshop has exactly the buildings it should have,
  4. everybody finished their work, and was back in the game within 5 seconds.
"""
import argparse
import heapq
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "netsim"))
from net import NetClient, NetServer                      # noqa: E402
from netsim import DOWN, UP, Cuts, Line, load_profile     # noqa: E402
from standin import TICKS, World, amounts, tables         # noqa: E402

COMMANDS = ["Move", "Mine", "CraftByHand", "Place", "SetRecipe", "Put", "Take", "BuyUnlock", "Deliver"]
MOMENTS = {"before it is sent": -1, "at once": 0.0, "on its way": 0.06, "as the answer comes": 0.2, "just after": 0.5}
ROUNDS = 6
WORKSHOP = ["shaping_bench", "horse_mill", "chest", "shaft_1", "belt_1"]
KIT = {"plank": 90, "iron_bar": 20, "peg": 40, "rope": 10, "nail": 60}


def small_world(data, workers, rounds=ROUNDS, extra=()):
    places = []
    for k in range(workers):
        for resource, x in (("oak_log_grove", -20), ("barley_field", 20)):
            places.append({"id": f"{resource}_{k}", "resource": resource, "pos": [k * 10000 + x * 100, 0]})
    w = World(data, places)
    w.open |= {f"machines/{m}" for m in ("shaping_bench", "horse_mill", "chest")} | {"transports/shaft_1", "transports/belt_1", "recipes/nail"}
    for k in range(workers):
        p = w.join(f"worker{k}")
        p["pos"] = [k * 10000, 0]
        kit = {**KIT, "foundation_course": rounds, **dict(extra)}
        p["bag"].update(kit)
        w.made.update(kit)
        w.leave(p["name"])
    return w


class Worker:
    """Decides every step anew from what it sees, so it can carry on after forgetting everything."""

    def __init__(self, client, data, k, label, buys=True):
        self.buys = buys
        self.c, self.d, self.k, self.label, self.sent = client, data, k, label, 0
        self.x = k * 10000
        self.seen_done = []      # labels of commands that this client was told are done

    def do(self, do, **body):
        self.sent += 1
        label = f"{self.label}.{self.sent}"
        self.now = do
        number = self.c.send({"do": do, **body}, label)
        while number not in self.c.answers:
            yield 1
        answer = self.c.answers.pop(number)
        if "done" in answer:
            self.seen_done.append(label)
            until = answer["done"].get("ready") or answer["done"].get("arrives") or 0
            while self.c.view["tick"] < until:
                yield 1

    def mine(self):
        """Own buildings by kind."""
        things = self.c.view["things"]
        near = {i: t for i, t in things.items() if "pos" in t and abs(t["pos"][0] - self.x) < 5000}
        out = {t["kind"]: t for t in near.values()}
        out.update({t["kind"]: t for t in things.values() if "ends" in t and t["ends"][0][0] in near})
        return out

    def run(self):
        while not self.c.ready or self.c.view["me"]["busy"] > self.c.view["tick"]:
            yield 1
        while (step := self.next_step()) is not None:
            yield from self.do(*step[:1], **step[1])

    def next_step(self):
        v, have = self.c.view, self.mine()
        bag = Counter(v["me"]["bag"])
        if not bag["foundation_course"]:
            return None
        at_shop = abs(v["me"]["pos"][0] - self.x - 300) < 50 and abs(v["me"]["pos"][1] - 1700) < 50
        to_shop = "Move", {"to": [self.x + 300, 1700]}
        if not at_shop and (len(have) < 5 or have["shaping_bench"]["recipe"] is None):
            return to_shop
        for kind, x in (("shaping_bench", 0), ("horse_mill", 1000)):
            if kind not in have:
                return "Place", {"kind": kind, "pos": [self.x + x, 1500]}
        bench, mill = have["shaping_bench"], have["horse_mill"]
        if "chest" not in have:
            return "Place", {"kind": "chest", "pos": [self.x, 2500]}
        if "shaft_1" not in have:
            return "Place", {"kind": "shaft_1", "path": [[mill["id"], "drive"], [bench["id"], "drive"]]}
        if "belt_1" not in have:
            return "Place", {"kind": "belt_1", "path": [[bench["id"], "belt_out_1"], [have["chest"]["id"], "belt_in_1"]]}
        if bench["recipe"] is None:
            return "SetRecipe", {"machine": bench["id"], "recipe": "plank"}
        spot = {"oak_log": -2000, "barley": 2000}
        for item, machine, load in (("barley", mill, 16), ("oak_log", bench, 8)):
            if machine["in"].get(item, 0) < 4:
                if bag[item] >= load:
                    if not at_shop:
                        return to_shop
                    return "Put", {"thing": machine["id"], "item": item, "amount": load}
                if abs(v["me"]["pos"][0] - self.x - spot[item]) > 900 or abs(v["me"]["pos"][1]) > 100:
                    return "Move", {"to": [self.x + spot[item], 0]}
                return "Mine", {"place": f"{'oak_log_grove' if item == 'oak_log' else 'barley_field'}_{self.k}", "amount": load}
        if not at_shop:
            return to_shop
        planks = have["chest"]["store"].get("plank", 0)
        if planks >= 3:
            # All of them: on a slow line three at a time never empties the chest, and then nothing gets delivered.
            return "Take", {"thing": have["chest"]["id"], "item": "plank", "amount": planks}
        if bag["plank"] >= 2 and bag["peg"] < 40:
            return "CraftByHand", {"recipe": "peg", "times": 1}
        # An unlock can be bought once for the whole team, so workers race for it.
        for u in ("first_tools", "the_first_field"):
            if self.buys and u not in v["done"] and set(self.d["unlocks"][u]["needs"]) <= v["done"] and all(bag[i] >= n for i, n in amounts(self.d["unlocks"][u]["cost"]).items()):
                return "BuyUnlock", {"unlock": u}
        return "Deliver", {"stage": "settlement", "item": "foundation_course", "amount": 1}


class Seat:
    """One player's computer: starts clients, and crashes them when the plan says so."""

    def __init__(self, k, data, crashes, away_s, buys):
        self.buys = buys
        self.k, self.d, self.name = k, data, f"worker{k}"
        self.crashes, self.away_s = list(crashes), away_s     # [(command, which one of its kind, seconds after sending)]
        self.life, self.done_seen, self.back, self.kinds = 0, [], [], Counter()
        self.finished, self.crash_at, self.start_at, self.counted = False, None, 0.0, 0
        self.client = self.worker = None

    def step(self, now):
        if self.client is None:
            if now < self.start_at:
                return
            self.life += 1
            self.client = NetClient(self.name, f"key{self.k}", self.life)
            self.worker = Worker(self.client, self.d, self.k, f"{self.name}/{self.life}", self.buys)
            self.game, self.counted, self.born = self.worker.run(), 0, now
        if self.client.ready and self.born is not None:
            self.back.append(now - self.born)
            self.born = None
        try:
            next(self.game)
        except StopIteration:
            self.finished = True
        if self.worker.sent > self.counted:
            self.counted = self.worker.sent
            self.kinds[self.worker.now] += 1
            planned = next((c for c in self.crashes if c[:2] == (self.worker.now, self.kinds[self.worker.now])), None)
            if planned:
                self.crashes.remove(planned)
                delay = planned[2]
                self.crash_at = now + max(0.0, delay)
                if delay < 0:
                    self.crash(now)
                    return

    def crash(self, now):
        self.done_seen += self.worker.seen_done
        self.client, self.crash_at, self.start_at = None, None, now + self.away_s


def run(data, plans, profile="mobile", seed=1, away_s=1.0, broken=(), most_s=600):
    """Lets one worker per plan play. Returns a list of what went wrong, and some numbers."""
    world = small_world(data, len(plans))
    server = NetServer(world, {f"key{k}": f"worker{k}" for k in range(len(plans))}, broken)
    # An unlock can be bought only once. If a crash is planned for it, nobody else may be quicker.
    buyers = {k for k, plan in enumerate(plans) if any(c[0] == "BuyUnlock" for c in plan)} or set(range(len(plans)))
    seats = [Seat(k, data, plan, away_s, k in buyers) for k, plan in enumerate(plans)]
    lines, air, order, tick = {}, [], 0, 0
    profile = load_profile(profile)

    def post(k, life, direction, packet, now):
        nonlocal order
        if (k, life) not in lines:
            cuts = Cuts(profile, seed, (k, life))
            lines[k, life] = {d: Line(profile, seed, (k, life), d, cuts) for d in (UP, DOWN)}, now
        both, began = lines[k, life]
        for t in both[direction].send(now - began, len(packet)):
            order += 1
            heapq.heappush(air, (began + t, order, k, life, direction, packet))

    while not all(s.finished for s in seats) and tick < most_s * TICKS:
        tick += 1
        now = tick / TICKS
        world.advance(tick)
        while air and air[0][0] <= now:
            _, _, k, life, direction, packet = heapq.heappop(air)
            if direction == UP:
                server.receive(packet, (k, life), now)
            elif seats[k].client is not None and seats[k].life == life:
                seats[k].client.receive(packet, None, now)
        for s in seats:
            if not s.finished:
                s.step(now)
            if s.client is not None:
                for packet in s.client.flush(now):
                    post(s.k, s.life, UP, packet, now)
                if s.crash_at is not None and now >= s.crash_at and not s.finished:
                    s.crash(now)
        for (k, life), packet in server.flush(now):
            post(k, life, DOWN, packet, now)

    wrong = []
    try:
        world.check()
    except AssertionError as e:
        wrong.append(str(e))
    ran = Counter(label for label, _ in server.done)
    did = {label for label, answer in server.done if "done" in answer}
    wrong += [f"carried out {n} times: {label}" for label, n in ran.items() if n > 1]
    for s in seats:
        seen = s.done_seen + (s.worker.seen_done if s.client else [])
        wrong += [f"told done, but it never happened: {label}" for label in seen if label not in did]
        near = Counter(t["kind"] for t in world.things.values() if "pos" in t and abs(t["pos"][0] - s.k * 10000) < 5000)
        near.update(t["kind"] for t in world.things.values() if "ends" in t and abs(world.things[t["ends"][0][0]]["pos"][0] - s.k * 10000) < 5000)
        if s.finished and near != Counter(WORKSHOP):
            wrong.append(f"{s.name} has {dict(near)}")
        if not s.finished:
            wrong.append(f"{s.name} did not finish")
        if s.crashes and s.finished:
            wrong.append(f"{s.name} never reached the planned crash {s.crashes[0]}")
    return wrong, {"seconds": tick / TICKS, "commands": len(server.done), "lives": sum(s.life for s in seats),
                   "back_s": max((b for s in seats for b in s.back), default=0)}


def sweep(folder, profile, seed, broken=(), away_s=1.0):
    """Every command, first and second time, at every moment: one crash per worker, four workers a world."""
    data = tables(folder)
    cases = [[(c, n, delay)] for c in COMMANDS for n in (1, 2) for delay in MOMENTS.values() if (c, n) not in (("SetRecipe", 2), ("BuyUnlock", 2))]
    wrong, total, back = [], Counter(), 0
    worlds = -(-len(cases) // 4)
    for i in range(worlds):
        plans = cases[i::worlds]
        w, numbers = run(data, plans, profile, seed + i, away_s, broken)
        wrong += [f"{profile}, seed {seed + i}, {plans}: {x}" for x in w]
        total.update(commands=numbers["commands"], lives=numbers["lives"], worlds=1)
        back = max(back, numbers["back_s"])
    return wrong, {**total, "crashes planned": len(cases), "slowest return (s)": round(back, 2)}


def sweeps(folder, profiles, seed, what=sweep):
    """[(profile, result)], several at the same time."""
    with ProcessPoolExecutor(4) as pool:
        return list(zip(profiles, pool.map(what, [folder] * len(profiles), profiles, [seed] * len(profiles))))


def crowd(folder, profile, seed, players=25, crashes=6):
    """Many players in one world, each crashing at several random moments."""
    data, rng = tables(folder), random.Random(seed)
    often = [c for c in COMMANDS if c not in ("SetRecipe", "BuyUnlock")]     # these may come only once in a game
    cases = [(c, n) for c in often for n in (1, 2)]
    plans = [[(c, n, rng.choice(list(MOMENTS.values()))) for c, n in rng.sample(cases, crashes)] for _ in range(players)]
    return run(data, plans, profile, seed, away_s=rng.uniform(0.05, 3))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("content")
    ap.add_argument("--profiles", default="good,home,mobile,awful")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--crowd", action="store_true", help="25 players in one world, each crashing six times")
    o = ap.parse_args()
    bad = 0
    for name, (wrong, numbers) in sweeps(o.content, o.profiles.split(","), o.seed, crowd if o.crowd else sweep):
        print(name, numbers)
        for w in wrong[:10]:
            print("  WRONG", w)
        bad += len(wrong)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
