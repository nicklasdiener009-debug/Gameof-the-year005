"""A bot that plays stage 1 the way a player would: by hand first, then with lines of machines.

It knows only the content data and a client (client.py): what it sees and the commands it may
send. Every method that takes time is a generator that yields the number of ticks to wait.

A line makes one product from raw goods: one machine for every step, one belt to every
entrance, and a chest at the end. Long ways get a chest in between. All machines share one
power network.
"""
from collections import Counter

from standin import ASSUMED, TICKS, amounts, distance

HAND_LIMIT_S = 240          # more hand work than this for one product, and a line is worth it
FIRST_LINES = ["plank", "peg", "nail", "timber_beam", "iron_strap", "rope"]     # needed for every building
POWER_SHARE = 0.6           # power for this part of all machines, because they rarely all work
GAP_CM = 200


class Stuck(Exception):
    pass


class StageBot:
    def __init__(self, client, data, stage, log=None):
        self.c, self.d, self.stage = client, data, stage
        self.log = log or (lambda *a: None)
        self.lines = {}                      # item -> chests at the end of its lines
        self.reserved = set()                # chests that belong to a line, not for collecting
        self.making = []                     # items whose line is being built right now
        self.time = Counter()                # ticks spent on each kind of work
        self.refusals = Counter()
        self.raw = {r["item"]: r["id"] for r in data["resources"].values()}
        self.depths = {}

    # ---- seeing and doing ----
    @property
    def v(self):
        return self.c.view

    @property
    def bag(self):
        return self.v["me"]["bag"]

    def wait(self, ticks, why):
        self.time[why] += ticks
        yield ticks

    def do(self, do, **body):
        """Sends one command, waits for its answer and until the hands are free again."""
        number = self.c.send({"do": do, **body})
        while number not in self.c.answers:
            yield from self.wait(1, "answers")
        answer = self.c.answers.pop(number)
        if "refused" in answer:
            self.refusals[f"{do}: {answer['refused']}"] += 1
            return None
        done = answer["done"]
        until = done.get("ready") or done.get("arrives")
        if until:
            while (left := until - self.v["tick"]) > 0:
                yield from self.wait(left, "walking" if do == "Move" else "hands")
        return done

    def must(self, do, **body):
        done = yield from self.do(do, **body)
        if done is None:
            raise Stuck(f"{do} {body}: {list(self.refusals)[-1]}")
        return done

    def go(self, pos):
        for _ in range(3):
            if distance(self.v["me"]["pos"], pos) <= ASSUMED["reach_cm"] * 0.8:
                return
            yield from self.do("Move", to=[int(pos[0]) + 300, int(pos[1])])

    # ---- what the content says ----
    def is_open(self, kind, i):
        return f"{kind}/{i}" in self.v["open"]

    def recipe(self, item):
        """The open recipe of which this item is the first product."""
        return next((r for r in self.d["recipes"].values() if r["outputs"][0]["item"] == item and self.is_open("recipes", r["id"])), None)

    def depth(self, item):
        if item not in self.depths:
            r = None if item in self.raw else self.recipe(item)
            if r is None:
                return 0
            self.depths[item] = 1 + max(self.depth(s["item"]) for s in r["inputs"])
        return self.depths[item]

    def hand_seconds(self, item, n):
        """Hand work for n of an item from nothing, or None when it takes a machine."""
        if item in self.raw:
            return n * ASSUMED["gather_ticks"] / TICKS if self.d["items"][item]["form"] == "solid" else None
        r = self.recipe(item)
        if not r or not r.get("by_hand"):
            return None
        times = n / r["outputs"][0]["amount"]
        parts = [self.hand_seconds(s["item"], s["amount"] * times) for s in r["inputs"]]
        return None if None in parts else times * r["duration_ms"] / 1000 + sum(parts)

    def machine_for(self, item):
        """(machine kind, recipe or None) that makes an item, if it can be built now."""
        if item in self.raw:
            kinds = [m for m in self.d["machines"].values() if self.raw[item] in m.get("extracts", ())]
            r = None
        else:
            r = self.recipe(item)
            kinds = [self.d["machines"][m] for m in r["machines"]] if r else []
        m = next((m for m in kinds if self.is_open("machines", m["id"])), None)
        return (m, r) if m else None

    def tree(self, item):
        """Everything needed for a line: {item, machine, recipe, parts}, or None."""
        found = self.machine_for(item)
        if not found:
            return None
        m, r = found
        parts = [self.tree(s["item"]) for s in r["inputs"]] if r else []
        return None if None in parts else {"item": item, "machine": m, "recipe": r, "parts": parts}

    def can_line(self, item):
        return self.is_open("transports", "belt_1") and self.is_open("machines", "chest") and item not in self.making and self.tree(item) is not None

    @staticmethod
    def nodes(tree):
        for part in tree["parts"]:
            yield from StageBot.nodes(part)
        yield tree

    def per_minute(self, tree):
        """What a line with one machine a step makes: the slowest step or belt decides."""
        def most(t):
            if not t["recipe"]:
                return min(60, t["machine"]["extract_per_min"])
            r = t["recipe"]
            cycles = 60000 / r["duration_ms"]
            for s, part in zip(r["inputs"], t["parts"]):
                cycles = min(cycles, most(part) / s["amount"])
            return min(60, cycles * r["outputs"][0]["amount"])
        return most(tree)

    # ---- getting things ----
    def missing(self, needs):
        bag = self.bag
        return {i: n - bag.get(i, 0) for i, n in needs.items() if bag.get(i, 0) < n}

    def obtain(self, needs):
        """Gets everything into the bag at once, by whatever way is quickest."""
        for _ in range(3000):
            short = self.missing(needs)
            if not short:
                return
            # The most complex first, because making it uses up the simple ones.
            for item in sorted(short, key=lambda i: (-self.depth(i), i)):
                if (yield from self.get(item, short[item])):
                    break
            else:
                yield from self.keep_going()
                yield from self.wait(5 * TICKS, "waiting for lines")
        raise Stuck(f"could not get {needs}")

    def get(self, item, n):
        """One step towards n more of an item. False when only waiting helps."""
        chests = self.lines.get(item, [])
        stock = {c: self.v["things"][c]["store"].get(item, 0) for c in chests}
        if chests and sum(stock.values()) >= min(n, 50 * len(chests)):
            chest = max(stock, key=stock.get)
            yield from self.go(self.v["things"][chest]["pos"])
            extra = 100 if item in FIRST_LINES else 0
            return bool((yield from self.do("Take", thing=chest, item=item, amount=n + extra)))
        seconds = self.hand_seconds(item, n)
        # Building a line pays only for things that are needed often or in numbers.
        if not chests and not self.making and seconds is not None and seconds > HAND_LIMIT_S and self.can_line(item) or not chests and seconds is None and self.can_line(item):
            yield from self.build_line(item)
            return True
        if chests and (seconds is None or seconds > 60 * (n - sum(stock.values())) / self.per_minute(self.tree(item)) / len(chests)):
            return False
        if seconds is None:
            raise Stuck(f"no way to get {item}")
        if item in self.raw:
            yield from self.gather(item, n)
            return True
        r = self.recipe(item)
        times = min(-(-n // r["outputs"][0]["amount"]), 50)
        cost = amounts(r["inputs"], times)
        yield from self.obtain(cost)
        yield from self.do("CraftByHand", recipe=r["id"], times=times)
        return True

    def gather(self, item, n):
        here = self.v["me"]["pos"]
        spots = [p for p in self.v["places"].values() if p["resource"] == self.raw[item] and p["taken"] is None]
        if not spots:
            raise Stuck(f"no free place with {item}")
        spot = min(spots, key=lambda p: (distance(p["pos"], here), p["id"]))
        yield from self.go(spot["pos"])
        yield from self.do("Mine", place=spot["id"], amount=min(n, 50))

    # ---- building ----
    def free_spot(self, spec, ends, ok=lambda x, z: True):
        """The free place nearest to the given points, in steps of 2 m, that `ok` accepts."""
        w, _, d = spec["size_cm"]
        cx, cz = (sum(e[k] for e in ends) // len(ends) // 100 * 100 for k in (0, 1))
        boxes = [t["box"] for t in self.v["things"].values() if "box" in t]
        boxes += [(p["pos"][0] - 600, p["pos"][0] + 600, p["pos"][1] - 600, p["pos"][1] + 600) for p in self.v["places"].values() if p["taken"] is None]
        far = 6000
        boxes = [b for b in boxes if b[0] < cx + far + w and b[1] > cx - far - w and b[2] < cz + far + d and b[3] > cz - far - d]
        steps = [k * 200 for k in range(-far // 200, far // 200 + 1)]
        spots = sorted(((max(distance((cx + a, cz + b), e) for e in ends), cx + a, cz + b) for a in steps for b in steps))
        for _, x, z in spots:
            x0, x1, z0, z1 = x - w // 2 - GAP_CM, x + w // 2 + GAP_CM, z - d // 2 - GAP_CM, z + d // 2 + GAP_CM
            if ok(x, z) and all(x1 <= b[0] or b[1] <= x0 or z1 <= b[2] or b[3] <= z0 for b in boxes):
                return [x, z]
        raise Stuck("no free place to build")

    def build(self, kind, ends=None, pos=None, **more):
        spec = self.d["machines"][kind]
        yield from self.obtain(amounts(spec["build_cost"]))
        pos = pos or self.free_spot(spec, ends, **more)
        yield from self.go(pos)
        return (yield from self.must("Place", kind=kind, pos=pos))["id"]

    def port_at(self, thing, port):
        t = self.v["things"][thing]
        q = next(q for q in self.d["machines"][t["kind"]]["ports"] if q["id"] == port)
        return [t["pos"][0] + q["pos_cm"][0], t["pos"][1] + q["pos_cm"][2]]

    def ports(self, thing, kind, flow):
        return [q["id"] for q in self.d["machines"][self.v["things"][thing]["kind"]]["ports"] if q["kind"] == kind and q["flow"] == flow]

    def lay(self, kind, a, b):
        spec = self.d["transports"][kind]
        xa, xb = self.port_at(*a), self.port_at(*b)
        long = abs(xa[0] - xb[0]) + abs(xa[1] - xb[1])
        yield from self.obtain(amounts(spec["build_cost"], max(1, -(-long // spec["cost_per_cm"]))))
        yield from self.go(xb)
        yield from self.must("Place", kind=kind, path=[list(a), list(b)])

    def belt(self, a, b):
        """A belt from exit a to entrance b, with chests in between when it is far."""
        most = self.d["transports"]["belt_1"]["max_length_cm"]
        while True:
            xa, xb = self.port_at(*a), self.port_at(*b)
            long = abs(xa[0] - xb[0]) + abs(xa[1] - xb[1])
            if long <= most:
                break
            step = [round(xa[k] + (xb[k] - xa[k]) * most * 0.7 / long) for k in (0, 1)]
            # The entrance of the chest is 1.5 m from its middle, so stay a little below the longest belt.
            chest = yield from self.build("chest", [step], ok=lambda x, z, xa=xa: abs(x - xa[0]) + abs(z - xa[1]) < most - 200)
            yield from self.lay("belt_1", a, (chest, "belt_in_1"))
            a = (chest, "belt_out_1")
        yield from self.lay("belt_1", a, b)

    def on_power(self):
        out = set()
        for t in self.v["things"].values():
            if "ends" in t and self.d["transports"][t["kind"]]["kind"] == "shaft":
                out |= {e[0] for e in t["ends"]}
        return out

    def join_power(self, thing):
        """A shaft to the nearest machine that has power already."""
        me = self.port_at(thing, "drive")
        others = [i for i in self.on_power() if i != thing]
        others = others or [i for i, t in self.v["things"].items() if i != thing and self.d["machines"].get(t["kind"], {}).get("kind") == "generator"]
        near = min(others, key=lambda i: (distance(self.port_at(i, "drive"), me), i))
        yield from self.lay("shaft_1", (near, "drive"), (thing, "drive"))

    def capacity(self):
        """(power of all generators, power of all machines)"""
        have = use = 0
        for t in self.v["things"].values():
            m = self.d["machines"].get(t["kind"], {})
            have += m.get("generates_w", 0)
            use += m.get("power_w", 0)
        return have, use

    def ensure_power(self, more):
        while True:
            have, use = self.capacity()
            if have and have >= POWER_SHARE * (use + more):
                return
            wheel = self.d["machines"]["water_wheel"]
            easy = all(i in self.lines or self.hand_seconds(i, 1) is not None for i in amounts(wheel["build_cost"]))
            rivers = [p for p in self.v["places"].values() if p["resource"] == "river" and p["taken"] is None]
            if self.is_open("machines", "water_wheel") and easy and rivers and have:
                spot = min(rivers, key=lambda p: (distance(p["pos"], self.home), p["id"]))
                yield from self.join_power((yield from self.build("water_wheel", pos=spot["pos"])))
            else:
                yield from self.horse_power()

    def horse_power(self):
        """A barley field that feeds one horse mill, which drives the field and more."""
        fields = [p for p in self.v["places"].values() if p["resource"] == self.raw["barley"] and p["taken"] is None]
        if not fields:
            raise Stuck("no barley field left for power")
        spot = min(fields, key=lambda p: (distance(p["pos"], self.home), p["id"]))
        first = not self.on_power()
        farm = yield from self.build("farmstead", pos=spot["pos"])
        mill = yield from self.build("horse_mill", [spot["pos"]])
        yield from self.join_power(farm)
        if not first:
            yield from self.join_power(mill)
        yield from self.belt((farm, "belt_out_1"), (mill, "belt_in_1"))
        yield from self.feed(mill)

    def feed(self, mill):
        yield from self.obtain({"barley": 15})
        yield from self.go(self.v["things"][mill]["pos"])
        yield from self.do("Put", thing=mill, item="barley", amount=15)

    def keep_going(self):
        """Starts the horses again when the whole network has come to a stop."""
        mills = [t for t in self.v["things"].values() if t["kind"] == "horse_mill"]
        if mills and not any(t["busy"] or t["in"] for t in mills) and not any(t["kind"] == "water_wheel" for t in self.v["things"].values()):
            self.log("power had stopped", self.v["tick"])
            yield from self.feed(mills[0]["id"])

    def choose_places(self, tree):
        """The nearest free ore place for every extractor, around the best middle."""
        leaves = [n for n in self.nodes(tree) if not n["recipe"]]
        free = [p for p in self.v["places"].values() if p["taken"] is None]
        best = None
        for middle in [p["pos"] for p in free if p["resource"] == self.raw[leaves[0]["item"]]]:
            used, total = {}, distance(middle, self.home) * 0.3
            for k, leaf in enumerate(leaves):
                spots = [p for p in free if p["resource"] == self.raw[leaf["item"]] and p["id"] not in used.values()]
                if not spots:
                    raise Stuck(f"no free place left with {leaf['item']}")
                spot = min(spots, key=lambda p: (distance(p["pos"], middle), p["id"]))
                used[k] = spot["id"]
                total += distance(spot["pos"], middle)
            if best is None or total < best[0]:
                best = (total, used)
        return [self.v["places"][best[1][k]]["pos"] for k in range(len(leaves))]

    def build_line(self, item):
        started = self.v["tick"]
        self.making.append(item)
        tree = self.tree(item)
        nodes = list(self.nodes(tree))
        yield from self.ensure_power(sum(n["machine"].get("power_w", 0) for n in nodes))
        cost = Counter()
        for n in nodes:
            cost.update(amounts(n["machine"]["build_cost"]))
        # In rounds, because everything together would not fit in the bag.
        yield from self.obtain({i: min(n, 300) for i, n in cost.items()})
        places = iter(self.choose_places(tree))
        spot_of = {id(n): next(places) for n in nodes if not n["recipe"]}
        for n in nodes:
            if n["recipe"]:
                n["id"] = yield from self.build(n["machine"]["id"], [self.port_at(p["id"], "belt_out_1") for p in n["parts"]])
                yield from self.must("SetRecipe", machine=n["id"], recipe=n["recipe"]["id"])
                for part, port in zip(n["parts"], self.ports(n["id"], "belt", "in")):
                    yield from self.belt((part["id"], "belt_out_1"), (n["id"], port))
                for extra, port in list(zip(n["recipe"]["outputs"], self.ports(n["id"], "belt", "out")))[1:]:
                    chest = yield from self.build("chest", [self.port_at(n["id"], port)])
                    yield from self.belt((n["id"], port), (chest, "belt_in_1"))
            else:
                n["id"] = yield from self.build(n["machine"]["id"], pos=spot_of[id(n)])
            yield from self.join_power(n["id"])
        chest = yield from self.build("chest", [self.port_at(tree["id"], "belt_out_1")])
        yield from self.belt((tree["id"], "belt_out_1"), (chest, "belt_in_1"))
        self.lines.setdefault(item, []).append(chest)
        self.making.remove(item)
        self.log(f"line for {item}: {len(nodes)} machines, {self.per_minute(tree):.0f} a minute, built in {(self.v['tick'] - started) / TICKS / 60:.0f} min", self.v["tick"])

    # ---- the plan ----
    def run(self):
        self.home = list(self.v["me"]["pos"])
        stage = self.d["stages"][self.stage]
        steps = sorted((u for u in self.d["unlocks"].values() if u["how"] == "milestone" and u["stage"] == self.stage), key=lambda u: u["order"])
        while left := [u for u in steps if u["id"] not in self.v["done"]]:
            u = next(u for u in left if all(n in self.v["done"] for n in u.get("needs", ())))
            yield from self.first_lines()
            yield from self.obtain(amounts(u["cost"]))
            yield from self.do("BuyUnlock", unlock=u["id"])
            self.depths.clear()
            self.log(f"unlocked {u['id']}", self.v["tick"])
        want = amounts(stage["delivery"])
        while self.stage not in self.v["stages_done"]:
            got = self.v["delivered"].get(self.stage, {})
            short = {i: n - got.get(i, 0) for i, n in want.items() if n > got.get(i, 0)}
            for item in short:
                if item not in self.lines:
                    yield from self.build_line(item)
            yield from self.obtain({i: min(n, 50) for i, n in short.items()} if len(short) == 1 else dict([min(((i, min(n, 50)) for i, n in short.items()), key=lambda x: -self.stock(x[0]))]))
            for item, n in short.items():
                if have := self.bag.get(item, 0):
                    yield from self.do("Deliver", stage=self.stage, item=item, amount=min(n, have))
        self.log("stage finished", self.v["tick"])

    def stock(self, item):
        return sum(self.v["things"][c]["store"].get(item, 0) for c in self.lines[item])

    def first_lines(self):
        for item in FIRST_LINES:
            if item not in self.lines and self.can_line(item):
                yield from self.build_line(item)
