"""A small stand-in for the game server, so that bots can be written before the real one exists.

It follows the commands, answers and events in structure/INTERFACES.md, but its simulation is
deliberately simple: a belt is a link with a speed and a travel time, a power network slows
everything on it equally, and nothing has walls. It must never become a second game. Its
purpose is to try out the bots, and to find what the messages lack.

Everything the drafts do not say is collected in ASSUMED.
"""
import heapq
import json
from collections import Counter
from pathlib import Path

TICKS = 20                       # per second
ASSUMED = {
    "gather_ticks": 40,          # one raw item by hand, as in the content checker
    "bag_slots": 40,
    "reach_cm": 1000,
    "walk_cm_per_tick": 25,      # 5 m/s
    "belt_cm_per_item": 100,     # so a belt of 60 a minute moves 1 m/s
    "input_room": 2,             # a machine takes in this many cycles
    "output_room": 5,            # and stops when this many cycles wait to leave
    "power_retry_ticks": 20,
    "pipe_cm_per_tick": 25,      # and several pipes may end in one port, like shafts
    "body_stays_ticks": 5 * 60 * TICKS,
    "place_snap_cm": 20,
    "commands_per_s": 40,
}


class Refused(Exception):
    pass


def need(ok, why):
    if not ok:
        raise Refused(why)


def tables(folder):
    """Content folder to {kind: {id: entry}}. check_content.py has already judged it."""
    out = {}
    for d in sorted(Path(folder).iterdir()):
        if d.is_dir():
            out[d.name] = {e["id"]: e for f in sorted(d.glob("*.json")) for e in json.loads(f.read_text(encoding="utf-8"))}
    return out


def amounts(stacks, times=1):
    return {s["item"]: s["amount"] * times for s in stacks}


def delivery(data, stage, pct):
    """What a team that delivers this share brings for a stage, rounded up like crates/progress does."""
    return {i: -(-n * pct // 100) for i, n in amounts(data["stages"][stage]["delivery"]).items()}


def distance(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


class World:
    def __init__(self, data, places=None, strict=False, delivery_pct=100):
        self.delivery_pct = delivery_pct
        self.strict = strict     # let mistakes in this file through, instead of calling the command unreadable
        self.data, self.tick, self.next_id = data, 0, 1
        self.things, self.players, self.events = {}, {}, []
        self.queue, self.order = [], 0
        self.places = {p["id"]: dict(p, taken=None) for p in (test_map(data) if places is None else places)}
        start = [u for u in data["unlocks"].values() if u["how"] == "start"]
        self.done = {u["id"] for u in start}
        self.open = {f"{k}/{i}" for u in start for k, ids in u["gives"].items() for i in ids}
        self.delivered, self.stages_done = {}, set()
        self.paid = {}                       # unlock -> what was brought for it so far
        self.made, self.used = Counter(), Counter()
        self.cells = {}          # 10 m squares -> machine ids, to find overlaps quickly
        self.nets, self.nets_stale = [], True
        self.net_of, self.loads = {}, []

    # ---- time ----
    def at(self, tick, what, *args):
        self.order += 1
        heapq.heappush(self.queue, (tick, self.order, what, args))

    def advance(self, tick):
        while self.queue and self.queue[0][0] <= tick:
            t, _, what, args = heapq.heappop(self.queue)
            self.tick = t
            getattr(self, what)(*args)
        self.tick = tick

    def tell(self, who, event, **more):
        self.events.append((who, {"event": event, "tick": self.tick, **more}))

    # ---- players ----
    def join(self, name):
        p = self.players.get(name)
        if p is None:
            p = self.players[name] = {"name": name, "pos": [0, 0], "bag": Counter(), "busy": 0, "last": 0, "answers": {}, "online": True,
                                      "walk": None, "second": -1, "sent": 0}
        p["online"], p["away_since"] = True, None
        return p

    def leave(self, name):
        self.stop(self.players[name])
        self.players[name].update(online=False, away_since=self.tick)

    def where(self, p):
        """Position now. Walking is one command with a number of steps instead of one a step."""
        if p["walk"]:
            start, begin, target, end = p["walk"]
            if self.tick >= end:
                p["pos"], p["walk"] = list(target), None
            else:
                f = (self.tick - begin) / (end - begin)
                return [round(start[k] + (target[k] - start[k]) * f) for k in (0, 1)]
        return p["pos"]

    def stop(self, p):
        p["pos"], p["walk"] = list(self.where(p)), None

    def command(self, name, number, body):
        """Carries out one command once. A number seen before gets its old answer again."""
        p = self.players[name]
        if number <= p["last"]:
            return p["answers"].get(number, {"refused": "answer no longer known"})
        need_order = number == p["last"] + 1
        second = self.tick // TICKS
        p["sent"] = p["sent"] + 1 if second == p["second"] else 1
        p["second"] = second
        try:
            need(need_order, "a command is missing before this one")
            need(p["sent"] <= ASSUMED["commands_per_s"], "too many commands")
            need(isinstance(body, dict) and isinstance(body.get("do"), str), "unreadable command")
            do = getattr(self, "do_" + body["do"].lower(), None)
            need(do, "unknown command")
            need(p["busy"] <= self.tick or body["do"] == "Move", "busy")
            try:
                answer = {"done": do(p, **{k: v for k, v in body.items() if k != "do"}) or {}}
            except (TypeError, KeyError, IndexError, ValueError, AttributeError):
                if self.strict:
                    raise
                raise Refused("unreadable command") from None
        except Refused as e:
            answer = {"refused": str(e)}
            if not need_order:
                return answer
        p["last"] = number
        p["answers"][number] = answer
        p["answers"].pop(number - 200, None)
        return answer

    # ---- bags ----
    def room(self, bag, slots, item):
        need(self.data["items"][item]["form"] == "solid", "liquids need a pipe")
        size = self.data["items"][item]["stack"]
        used = sum(-(-n // self.data["items"][i]["stack"]) for i, n in bag.items() if i != item and n)
        return max(0, (slots - used) * size - bag.get(item, 0))

    def near(self, p, pos, extra=0):
        need(distance(self.where(p), pos) <= ASSUMED["reach_cm"] + extra, "out of reach")

    @staticmethod
    def whole(n, low=1):
        need(type(n) is int and low <= n <= 10 ** 6, "bad amount")
        return n

    def pay(self, p, cost):
        for i, n in cost.items():
            need(p["bag"][i] >= n, f"not enough {i}")
        for i, n in cost.items():
            p["bag"][i] -= n
            self.used[i] += n
        p["bag"] = +p["bag"]

    # ---- commands ----
    def do_move(self, p, to, **_):
        need(len(to) == 2 and all(type(v) is int and abs(v) < 10 ** 7 for v in to), "bad place")
        self.stop(p)
        ticks = int(distance(p["pos"], to) / p.get("speed", ASSUMED["walk_cm_per_tick"])) + 1
        p["walk"] = (list(p["pos"]), self.tick, list(to), self.tick + ticks)
        return {"arrives": self.tick + ticks}

    def do_mine(self, p, place, amount):
        spot = self.places.get(place)
        need(spot, "no such place")
        self.near(p, spot["pos"])
        item = self.data["resources"][spot["resource"]]["item"]
        need(self.data["items"][item]["form"] == "solid", "can't be gathered by hand")
        n = min(self.whole(amount), 50, self.room(p["bag"], ASSUMED["bag_slots"], item))
        need(n > 0, "bag is full")
        p["busy"] = self.tick + n * ASSUMED["gather_ticks"]
        self.at(p["busy"], "hand_done", p["name"], {item: n})
        return {"ready": p["busy"]}

    def do_craftbyhand(self, p, recipe, times):
        r = self.data["recipes"].get(recipe)
        need(r and f"recipes/{recipe}" in self.open, "recipe not known")
        need(r.get("by_hand"), "needs a machine")
        self.whole(times)
        self.pay(p, amounts(r["inputs"], times))
        p["busy"] = self.tick + times * r["duration_ms"] * TICKS // 1000
        self.at(p["busy"], "hand_done", p["name"], amounts(r["outputs"], times))
        return {"ready": p["busy"]}

    def hand_done(self, name, items):
        # Goes into the bag even when it is overfull: throwing it away would be worse.
        self.players[name]["bag"].update(items)
        self.made.update(items)

    def do_place(self, p, kind, pos=None, path=None, **_):
        group = "machines" if kind in self.data["machines"] else "transports"
        spec = self.data[group].get(kind)
        need(spec and f"{group}/{kind}" in self.open, "not unlocked")
        if spec["kind"] == "mount":                  # always at hand, and it carries nothing yet
            self.pay(p, amounts(spec["build_cost"]))
            p["speed"] = spec["speed_cm_per_s"] // TICKS
            return {"rides": kind}
        return self.place_machine(p, spec, pos) if group == "machines" else self.place_line(p, spec, path)

    def place_machine(self, p, spec, pos):
        x, z = (self.whole(v, -10 ** 6) for v in pos)
        self.near(p, pos)
        w, _, d = spec["size_cm"]
        box = (x - w // 2, x + w // 2, z - d // 2, z + d // 2)
        squares = [(a, b) for a in range(box[0] // 1000, box[1] // 1000 + 1) for b in range(box[2] // 1000, box[3] // 1000 + 1)]
        for sq in squares:
            for other in self.cells.get(sq, ()):
                o = self.things[other]["box"]
                need(box[1] <= o[0] or o[1] <= box[0] or box[3] <= o[2] or o[3] <= box[2], "something is in the way")
        spot = None
        wants = spec.get("extracts") or (["river"] if spec.get("source") == "water" else None)
        if wants:
            spot = next((s for s in self.places.values() if s["resource"] in wants and s["taken"] is None
                         and distance(s["pos"], pos) <= ASSUMED["place_snap_cm"]), None)
            need(spot, "nothing to extract here")
        self.pay(p, amounts(spec["build_cost"]))
        t = self.new(kind=spec["id"], pos=[x, z], box=box, recipe=None, busy=False, links={}, store={}, **{"in": {}, "out": {}})
        if spot:
            spot["taken"], t["place"] = t["id"], spot["id"]
        for sq in squares:
            self.cells.setdefault(sq, []).append(t["id"])
        self.nets_stale = True
        self.wake(t["id"])
        self.tell(None, "Placed", id=t["id"], kind=spec["id"], pos=t["pos"], by=p["name"])
        return {"id": t["id"]}

    def new(self, **fields):
        t = {"id": self.next_id, **fields}
        self.things[self.next_id] = t
        self.next_id += 1
        return t

    def port(self, end):
        """[machine id, port id] to (machine, port, place in the world)."""
        t = self.things.get(end[0])
        need(t and "links" in t, "no such machine")
        port = next((q for q in self.data["machines"][t["kind"]]["ports"] if q["id"] == end[1]), None)
        need(port, "no such port")
        return t, port, [t["pos"][0] + port["pos_cm"][0], t["pos"][1] + port["pos_cm"][2]]

    def place_line(self, p, spec, path):
        need(spec["kind"] in ("belt", "shaft", "pipe"), "the stand-in knows only belts, pipes and shafts")
        need(2 <= len(path) <= 50, "a line goes from port to port, over posts [x, z] where it is long")
        (a, pa, xa), (b, pb, xb) = (self.port(e) for e in (path[0], path[-1]))
        points = [xa, *([self.whole(v, -10 ** 7) for v in q] for q in path[1:-1]), xb]
        need(a is not b, "both ends are on one machine")
        need(pa["kind"] == pb["kind"] == spec["kind"], "wrong kind of port")
        parts = [abs(q[0] - r[0]) + abs(q[1] - r[1]) for q, r in zip(points, points[1:])]
        need(max(parts) <= spec.get("max_length_cm", 10 ** 9), "too long")
        long = sum(parts)
        need(min(distance(self.where(p), x) for x in (xa, xb)) <= ASSUMED["reach_cm"], "out of reach")
        if spec["kind"] != "shaft":
            need(pa["flow"] == "out" and pb["flow"] == "in", "a belt or pipe goes from an exit to an entrance")
        if spec["kind"] == "belt":
            need(pa["id"] not in a["links"] and pb["id"] not in b["links"], "port is taken")
        self.pay(p, amounts(spec["build_cost"], max(1, -(-long // spec.get("cost_per_cm", 10 ** 9)))))
        t = self.new(kind=spec["id"], ends=[[a["id"], pa["id"]], [b["id"], pb["id"]]], moving={}, next=0)
        if spec["kind"] == "belt":
            t["travel"] = max(1, long * TICKS // (spec["per_min"] * ASSUMED["belt_cm_per_item"] // 60))
            t["most"], t["gap_60"] = 5, 3600 * TICKS // spec["per_min"]          # items at a time, and 1/60 ticks for each
            a["links"][pa["id"]] = b["links"][pb["id"]] = t["id"]
            self.pull(t["id"])
        elif spec["kind"] == "pipe":
            t["travel"] = max(1, long // ASSUMED["pipe_cm_per_tick"])
            t["most"], t["gap_60"] = 100, 3600 * TICKS // spec["litres_per_min"]
            a["links"][f"{pa['id']} {t['id']}"] = b["links"][f"{pb['id']} {t['id']}"] = t["id"]
            self.pull(t["id"])
        else:
            self.nets_stale = True
        self.tell(None, "Placed", id=t["id"], kind=spec["id"], ends=t["ends"], by=p["name"])
        return {"id": t["id"]}

    def do_setrecipe(self, p, machine, recipe):
        t = self.things.get(machine)
        need(t and "links" in t, "no such machine")
        self.near(p, t["pos"], 500)
        need(recipe in self.data["recipes"] and f"recipes/{recipe}" in self.open, "recipe not known")
        need(t["kind"] in self.data["recipes"][recipe]["machines"], "wrong machine for this recipe")
        need(not t["in"] and not t["busy"] and not t["out"], "empty the machine first")
        t["recipe"] = recipe
        self.wake(machine)

    def shelf(self, t, item, put):
        """The part of a machine from which a player takes, or into which they put."""
        spec = self.data["machines"][t["kind"]]
        if spec["kind"] == "storage":
            need("slots" in spec, "liquids need a pipe")
            return t["store"], self.room(t["store"], spec["slots"], item)
        return (t["in"], max(0, self.wants(t, item, by_hand=True))) if put else (t["out"], 0)

    def do_take(self, p, thing, item, amount):
        t = self.things.get(thing)
        need(t and "links" in t, "no such machine")
        self.near(p, t["pos"], 500)
        need(item in self.data["items"], "no such item")
        shelf, _ = self.shelf(t, item, False)
        n = min(self.whole(amount), shelf.get(item, 0), self.room(p["bag"], ASSUMED["bag_slots"], item))
        need(n > 0, "nothing to take, or the bag is full")
        self.change(shelf, item, -n)
        p["bag"][item] += n
        self.wake(thing)
        return {"amount": n}

    def do_put(self, p, thing, item, amount):
        t = self.things.get(thing)
        need(t and "links" in t, "no such machine")
        self.near(p, t["pos"], 500)
        need(item in self.data["items"], "no such item")
        shelf, room = self.shelf(t, item, True)
        n = min(self.whole(amount), room, p["bag"][item])
        need(n > 0, "no room for it, or you have none")
        p["bag"][item] -= n
        p["bag"] = +p["bag"]
        self.change(shelf, item, n)
        self.wake(thing)
        return {"amount": n}

    def do_buyunlock(self, p, unlock):
        u = self.data["unlocks"].get(unlock)
        need(u and u["how"] in ("milestone", "research"), "no such unlock")
        need(unlock not in self.done, "already unlocked")
        need(all(n in self.done for n in u.get("needs", ())), "something else comes first")
        order = {s["id"]: s["order"] for s in self.data["stages"].values()}
        need(all(s in self.stages_done for s, o in order.items() if o < order[u["stage"]]), "the stage before is not finished")
        # As in the real game, a price can be brought in several trips.
        paid = self.paid.setdefault(unlock, {})
        short = {i: n - paid.get(i, 0) for i, n in amounts(u.get("cost", ())).items() if n > paid.get(i, 0)}
        brings = {i: min(n, p["bag"][i]) for i, n in short.items() if p["bag"][i]}
        need(brings or not short, "none of it is in the bag")
        self.pay(p, brings)
        for i, n in brings.items():
            paid[i] = paid.get(i, 0) + n
        if any(brings.get(i, 0) < n for i, n in short.items()):
            return {"unlocked": False}
        del self.paid[unlock]
        self.done.add(unlock)
        self.open |= {f"{k}/{i}" for k, ids in u["gives"].items() for i in ids}
        self.tell(None, "Unlocked", unlock=unlock)
        return {"unlocked": True}

    def do_deliver(self, p, stage, item, amount):
        s = self.data["stages"].get(stage)
        need(s and stage not in self.stages_done, "nothing to deliver there")
        want, got = delivery(self.data, stage, self.delivery_pct), self.delivered.setdefault(stage, {})
        n = min(self.whole(amount), want.get(item, 0) - got.get(item, 0), p["bag"][item])
        need(n > 0, "not wanted, or you have none")
        self.pay(p, {item: n})
        got[item] = got.get(item, 0) + n
        if all(got.get(i, 0) >= k for i, k in want.items()):
            self.stages_done.add(stage)
            self.tell(None, "StageReached", stage=stage)
        return {"amount": n}

    # ---- machines ----
    @staticmethod
    def change(shelf, item, n):
        shelf[item] = shelf.get(item, 0) + n
        if not shelf[item]:
            del shelf[item]

    def cycle(self, t):
        """What one cycle of this machine takes and gives: (inputs, outputs, ticks, watts), or None."""
        spec = self.data["machines"][t["kind"]]
        if spec["kind"] == "extractor":
            item = self.data["resources"][self.places[t["place"]]["resource"]]["item"]
            n = max(1, spec["extract_per_min"] // 12)        # about 5 seconds of work at a time
            return {}, {item: n}, n * 60 * TICKS // spec["extract_per_min"], spec.get("power_w", 0)
        if spec["kind"] == "crafter" and t["recipe"]:
            r = self.data["recipes"][t["recipe"]]
            return amounts(r["inputs"]), amounts(r["outputs"]), r["duration_ms"] * TICKS // 1000, r.get("power_w", spec.get("power_w", 0))
        if spec.get("source") == "fuel":
            f = next((f for f in spec["fuels"] if t["in"].get(f["item"])), None)
            more = {n["item"]: n["per_min"] * f["duration_ms"] // 60000 for n in spec.get("needs", ())} if f else {}
            return ({f["item"]: 1, **more}, {}, f["duration_ms"] * TICKS // 1000, 0) if f else None
        return None

    def wants(self, t, item, by_hand=False):
        """How many more of an item fit into a machine. Below zero when it holds more than it needs."""
        spec = self.data["machines"][t["kind"]]
        stack = self.data["items"][item].get("stack", 0)
        if water := next((n for n in spec.get("needs", ()) if n["item"] == item), None):
            return water["per_min"] // 4 - t["in"].get(item, 0)
        if spec["kind"] == "crafter" and t["recipe"]:
            n = amounts(self.data["recipes"][t["recipe"]]["inputs"]).get(item, 0)
            most = max(stack if by_hand else 0, n * ASSUMED["input_room"]) if n else 0
        else:
            most = (stack if by_hand else 10) if any(f["item"] == item for f in spec.get("fuels", ())) else 0
        return most - t["in"].get(item, 0) if most else -10 ** 9

    def networks(self):
        """Groups of machines joined by shafts. Shafts that touch the same port are one network."""
        if self.nets_stale:
            parent = {}

            def root(i):
                while parent.setdefault(i, i) != i:
                    i = parent[i]
                return i

            for t in self.things.values():
                if "ends" in t and self.data["transports"][t["kind"]]["kind"] == "shaft":
                    parent[root(t["ends"][0][0])] = root(t["ends"][1][0])
            groups = {}
            for i in sorted(parent):
                groups.setdefault(root(i), []).append(i)
            self.nets = list(groups.values())
            self.net_of = {i: k for k, g in enumerate(self.nets) for i in g}
            self.loads = [[sum(x) for x in zip(*(self.share(self.things[i]) for i in g))] for g in self.nets]
            self.nets_stale = False
        return self.nets

    def share(self, t):
        """(power, use) in watts that a machine adds to its network right now."""
        spec = self.data["machines"][t["kind"]]
        if spec["kind"] == "generator":
            return (spec["generates_w"] if spec["source"] != "fuel" or t["busy"] else 0), 0
        return 0, spec.get("power_w", 0) if t["busy"] else 0

    def set_busy(self, t, busy):
        """Machines change this only here, so that the sums of the network stay right."""
        self.networks()
        load = self.loads[net] if (net := self.net_of.get(t["id"])) is not None else [0, 0]
        for sign, now in ((-1, t["busy"]), (1, busy)):
            t["busy"] = now
            supply, use = self.share(t)
            load[0] += sign * supply
            load[1] += sign * use

    def wake(self, i):
        """Starts a cycle if everything is there."""
        t = self.things.get(i)
        if t is None:
            return
        for link in list(t["links"].values()):
            self.pull(link)
        if t["busy"] or not (c := self.cycle(t)):
            return
        inputs, outputs, ticks, watts = c
        if any(t["in"].get(k, 0) < n for k, n in inputs.items()):
            return
        if any(t["out"].get(k, 0) >= n * ASSUMED["output_room"] for k, n in outputs.items()):
            return
        if watts:
            self.networks()
            net = self.net_of.get(i)
            supply, use = self.loads[net] if net is not None else (0, 0)
            share = min(1.0, supply / (use + watts))
            if share < 0.2:
                if not t.get("waits"):
                    t["waits"] = True
                    self.at(self.tick + ASSUMED["power_retry_ticks"], "try_again", i)
                return
            ticks = int(ticks / share)
        for k, n in inputs.items():
            self.change(t["in"], k, -n)
            self.used[k] += n
        self.set_busy(t, True)
        self.at(self.tick + ticks, "finish", i, outputs)
        for link in list(t["links"].values()):
            self.pull(link)

    def try_again(self, i):
        self.things[i]["waits"] = False
        self.wake(i)

    def finish(self, i, outputs):
        t = self.things[i]
        self.set_busy(t, False)
        for k, n in outputs.items():
            self.change(t["out"], k, n)
            self.made[k] += n
        self.wake(i)

    # ---- belts ----
    def leaving(self, t, port):
        """(shelf, item) that waits at this exit, or None. Belt exits belong to the solid
        outputs in recipe order, pipe exits to the liquid ones."""
        spec = self.data["machines"][t["kind"]]
        if spec["kind"] == "storage":
            return next(((t["store"], i) for i in t["store"]), None)
        kind = next(q["kind"] for q in spec["ports"] if q["id"] == port)
        exits = [q["id"] for q in spec["ports"] if q["kind"] == kind and q["flow"] == "out"]
        if spec["kind"] == "extractor":
            items = list(t["out"])
        else:
            items = list(amounts(self.data["recipes"][t["recipe"]]["outputs"])) if t["recipe"] else []
        items = [i for i in items if (self.data["items"][i]["form"] == "solid") == (kind == "belt")]
        k = exits.index(port)
        return (t["out"], items[k]) if k < len(items) and t["out"].get(items[k]) else None

    def pull(self, i):
        """Puts the next items on a belt, if there are any and the other end has room for them."""
        b = self.things[i]
        if b["next"] > self.tick:
            return
        (src, port), (dst, _) = b["ends"]
        found = self.leaving(self.things[src], port)
        if not found:
            return
        shelf, item = found
        t = self.things[dst]
        spec = self.data["machines"][t["kind"]]
        if "tank_l" in spec:
            room = spec["tank_l"] - sum(t["store"].values()) if not t["store"] or item in t["store"] else 0
        elif spec["id"] == "market_hall":
            room = 100 if "value" in self.data["items"][item] else 0
        else:
            room = self.room(t["store"], spec["slots"], item) if spec["kind"] == "storage" else self.wants(t, item) + b["travel"] * 60 // b["gap_60"]
        n = min(b["most"], shelf[item], room - b["moving"].get(item, 0))
        if n <= 0:
            return
        self.change(shelf, item, -n)
        self.change(b["moving"], item, n)
        b["next"] = self.tick + max(1, n * b["gap_60"] // 60)
        self.at(self.tick + b["travel"], "arrive", i, item, n)
        self.at(b["next"], "wake", src)

    def arrive(self, i, item, n):
        b = self.things[i]
        t = self.things[b["ends"][1][0]]
        storage = self.data["machines"][t["kind"]]["kind"] == "storage"
        self.change(b["moving"], item, -n)
        if t["kind"] == "market_hall":           # sold; the stand-in keeps no money
            self.used[item] += n
            return
        self.change(t["store"] if storage else t["in"], item, n)
        self.wake(t["id"])

    # ---- looking at the world ----
    def view(self, name):
        """All a player of the owning team may know. Real clients get this from the mirror."""
        p = self.players[name]
        return {"tick": self.tick, "me": {"pos": self.where(p), "bag": dict(p["bag"]), "busy": p["busy"], "last": p["last"], "rides": "speed" in p},
                "things": self.things, "places": self.places, "open": self.open, "done": self.done, "paid": self.paid,
                "delivered": self.delivered, "stages_done": self.stages_done, "delivery_pct": self.delivery_pct}

    def count(self):
        """Every item that exists, wherever it is."""
        total = Counter()
        for p in self.players.values():
            total.update(p["bag"])
        for t in self.things.values():
            for shelf in ("in", "out", "store", "moving"):
                total.update(t.get(shelf, {}))
        return +total

    def check(self):
        """Raises when an item was copied or lost."""
        should = Counter(self.made)
        should.subtract(self.used)
        have = self.count()
        wrong = {i: (have[i], should[i]) for i in should.keys() | have.keys() if have[i] != should[i]}
        if wrong or any(n < 0 for n in should.values()):
            raise AssertionError(f"items (there are, there should be): {wrong}")


def test_map(data, tiles=7, rivers=24, rich=False, rare=()):
    """Ore places in tiles of 70 m, each with one place of every basic solid, and a river in the south.

    `rich` adds water, a second place of the ores that later stages need most, and wider tiles.
    `rare` names more kinds, for the stages that need them.
    """
    solids = [r["id"] for r in data["resources"].values() if r["basic"] and data["items"][r["item"]]["form"] == "solid"]
    if rich:
        solids += ["water_spring", "oak_log_grove", "iron_ore_vein", "limestone_vein"]
    solids += rare
    size, edge = (133, 49) if rare else (105, 35) if rich else (70, 28)
    side = range(-edge, edge, 14)
    ring = [(v, -edge) for v in side] + [(edge, v) for v in side] + [(-v, edge) for v in side] + [(-edge, -v) for v in side]
    out = []
    half = tiles // 2
    for tx in range(-half, half + 1):
        for tz in range(-half, half + 1):
            for k, r in enumerate(solids):
                # Around the edge of the tile, so that the middle stays free for building.
                x, z = ring[k]
                again = ["", "b", "c", "d"][solids[:k].count(r)]
                out.append({"id": f"{r}{again}_{tx + half}_{tz + half}", "resource": r, "pos": [(tx * size + x) * 100, (tz * size + z) * 100]})
    for n in range(rivers):
        out.append({"id": f"river_{n}", "resource": "river", "pos": [(n - rivers // 2) * 1500, (half * size + 50) * 100]})
    return out
