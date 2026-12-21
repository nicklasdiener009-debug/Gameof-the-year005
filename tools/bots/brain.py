"""A bot that plays the first two stages the way a player would: by hand first, then with lines of machines.

It knows only the content data and a client (client.py): what it sees and the commands it may
send. Every method that takes time is a generator that yields the number of ticks to wait.

A line makes one product from raw goods: one machine for every step, one belt to every
entrance, and a chest at the end. Long ways get posts in between. All machines share one
power network. Every by-product gets its own way out: solids are sold or burned, coal tar becomes pitch,
and dirty water is cleaned and used up by a coal engine.
"""
from collections import Counter

from standin import ASSUMED, TICKS, amounts, distance

HAND_LIMIT_S = 240          # more hand work than this for one product, and a line is worth it
FIRST_LINES = ["plank", "peg", "nail", "timber_beam", "iron_strap", "rope"]     # needed for every building
POWER_SHARE = 0.4           # power for this part of all machines, because they rarely all work
GAP_CM = 200
AT_ONCE = 6                 # machines whose materials are fetched in one go
CROWD_CM = 150              # every machine nearby makes a building site this much less attractive


class Stuck(Exception):
    pass


class StageBot:
    def __init__(self, client, data, stage, log=None):
        self.c, self.d, self.stage = client, data, stage
        self.log = log or (lambda *a: None)
        self.lines = {}                      # item -> chests at the end of its lines
        self.reserved = set()                # chests that belong to a line, not for collecting
        self.booked = set()                  # ore places that a line under construction will use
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
        """The open recipe for this item: its own one, else one that has it as a by-product."""
        makes = [r for r in self.d["recipes"].values() if self.is_open("recipes", r["id"]) and any(o["item"] == item for o in r["outputs"])]
        return min(makes, key=lambda r: (r["id"] != item, r["outputs"][0]["item"] != item), default=None)

    @staticmethod
    def makes(r, item):
        return next(o["amount"] for o in r["outputs"] if o["item"] == item)

    def liquid(self, item):
        return self.d["items"][item]["form"] != "solid"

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
        times = n / self.makes(r, item)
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
            if "comes" not in part:
                yield from StageBot.nodes(part)
        yield tree

    def per_minute(self, tree):
        """What a line with one machine a step makes: the slowest step or belt decides."""
        def most(t):
            if not t["recipe"]:
                return min(3000 if self.liquid(t["item"]) else 60, t["machine"]["extract_per_min"])
            r = t["recipe"]
            cycles = 60000 / r["duration_ms"]
            for s, part in zip(r["inputs"], t["parts"]):
                cycles = min(cycles, most(part) / s["amount"])
            return min(3000 if self.liquid(t["item"]) else 60, cycles * self.makes(r, t["item"]))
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
        times = min(-(-n // self.makes(r, item)), 50)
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
    def free_spot(self, spec, ends):
        """The free place nearest to the given points, first close by, then
        against other machines, then further away."""
        for far, step, gap in ((6000, 200, GAP_CM), (6000, 100, 20), (20000, 500, GAP_CM)):
            if spot := self.free_within(spec, ends, far, step, gap):
                return spot
        raise Stuck(f"no free place to build a {spec['id']}")

    def free_within(self, spec, ends, far, step, gap):
        w, _, d = spec["size_cm"]
        cx, cz = (sum(e[k] for e in ends) // len(ends) // 100 * 100 for k in (0, 1))
        boxes = [t["box"] for t in self.v["things"].values() if "box" in t]
        boxes += [(p["pos"][0] - 600, p["pos"][0] + 600, p["pos"][1] - 600, p["pos"][1] + 600) for p in self.v["places"].values() if p["taken"] is None]
        boxes = [b for b in boxes if b[0] < cx + far + w and b[1] > cx - far - w and b[2] < cz + far + d and b[3] > cz - far - d]
        steps = range(-far, far + 1, step)
        spots = sorted(((max(distance((cx + a, cz + b), e) for e in ends), cx + a, cz + b) for a in steps for b in steps))
        for _, x, z in spots:
            x0, x1, z0, z1 = x - w // 2 - gap, x + w // 2 + gap, z - d // 2 - gap, z + d // 2 + gap
            if all(x1 <= b[0] or b[1] <= x0 or z1 <= b[2] or b[3] <= z0 for b in boxes):
                return [x, z]
        return None

    def build(self, kind, ends=None, pos=None):
        spec = self.d["machines"][kind]
        yield from self.obtain(amounts(spec["build_cost"]))
        pos = pos or self.free_spot(spec, ends)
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
        # Posts where it is longer than one stretch may be: first along x, then along z.
        posts, stretch = [], spec.get("max_length_cm", 10 ** 9)
        for far in range(stretch, long, stretch):
            along = min(far, abs(xa[0] - xb[0]))
            posts.append([xa[0] + (along if xb[0] > xa[0] else -along), xa[1] + (far - along if xb[1] > xa[1] else along - far)])
        yield from self.must("Place", kind=kind, path=[list(a), *posts, list(b)])

    def belt(self, a, b, kind="belt_1"):
        yield from self.lay(kind, a, b)

    def carry(self, item, a, b):
        """A belt for a solid, a pipe for a liquid."""
        yield from self.belt(a, b, "pipe_1" if self.liquid(item) else "belt_1")

    def exit_of(self, node, item=None):
        """The port at which a machine of a line gives an item."""
        item = item or node["item"]
        kind = "pipe" if self.liquid(item) else "belt"
        made = [o["item"] for o in node["recipe"]["outputs"]] if node["recipe"] else [item]
        same = [i for i in made if self.liquid(i) == self.liquid(item)]
        return node["id"], self.ports(node["id"], kind, "out")[same.index(item)]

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
            have += m.get("generates_w", 0) if t["kind"] != "coal_engine" else 0        # those run only now and then
            use += m.get("power_w", 0)
        return have, use

    def ensure_power(self, more):
        while True:
            have, use = self.capacity()
            if have and have >= POWER_SHARE * (use + more):
                return
            wheel = self.d["machines"]["water_wheel"]
            easy = all(i in self.lines or self.hand_seconds(i, 1) is not None for i in amounts(wheel["build_cost"]))
            mill = self.d["machines"]["windmill"]
            if self.is_open("machines", "windmill") and all(i in self.lines for i in amounts(mill["build_cost"])):
                yield from self.join_power((yield from self.build("windmill", [self.home])))
                continue
            rivers = [p for p in self.v["places"].values() if p["resource"] == "river" and p["taken"] is None]
            if self.is_open("machines", "water_wheel") and easy and rivers and have:
                spot = min(rivers, key=lambda p: (distance(p["pos"], self.home), p["id"]))
                yield from self.join_power((yield from self.build("water_wheel", pos=spot["pos"])))
            else:
                yield from self.horse_power()

    def horse_power(self):
        """A barley field that feeds one horse mill, which drives the field and more."""
        fields = [p for p in self.v["places"].values() if p["resource"] == self.raw["barley"] and p["taken"] is None and p["id"] not in self.booked]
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
        boxes = [t["box"] for t in self.v["things"].values() if "box" in t]
        free = []
        for p in self.v["places"].values():
            m = next((n["machine"] for n in leaves if p["taken"] is None and p["id"] not in self.booked and self.raw[n["item"]] == p["resource"]), None)
            if m:
                (x, z), (w, _, d) = p["pos"], m["size_cm"]
                if all(x + w // 2 <= b[0] or b[1] <= x - w // 2 or z + d // 2 <= b[2] or b[3] <= z - d // 2 for b in boxes):
                    free.append(p)
        best = None
        for middle in [p["pos"] for p in free if p["resource"] == self.raw[leaves[0]["item"]]]:
            # Every line gets room of its own: a crowded place counts as further away.
            crowd = sum(abs(b[0] - middle[0]) < 5000 and abs(b[2] - middle[1]) < 5000 for b in boxes)
            used, total = {}, distance(middle, self.home) * 0.3 + crowd * CROWD_CM
            for k, leaf in enumerate(leaves):
                spots = [p for p in free if p["resource"] == self.raw[leaf["item"]] and p["id"] not in used.values()]
                if not spots:
                    raise Stuck(f"no free place left with {leaf['item']}")
                spot = min(spots, key=lambda p: (distance(p["pos"], middle), p["id"]))
                used[k] = spot["id"]
                total += distance(spot["pos"], middle)
            if best is None or total < best[0]:
                best = (total, used)
        self.booked |= set(best[1].values())
        return [self.v["places"][best[1][k]]["pos"] for k in range(len(leaves))]

    def build_line(self, item):
        started = self.v["tick"]
        self.making.append(item)
        tree = self.tree(item)
        nodes = list(self.nodes(tree))
        yield from self.ensure_power(sum(n["machine"].get("power_w", 0) for n in nodes))
        yield from self.build_tree(tree)
        chest = yield from self.build("chest", [self.port_at(*self.exit_of(tree))])
        yield from self.belt(self.exit_of(tree), (chest, "belt_in_1"))
        self.lines.setdefault(item, []).append(chest)
        self.making.remove(item)
        self.log(f"line for {item}: {len(nodes)} machines, {self.per_minute(tree):.0f} a minute, built in {(self.v['tick'] - started) / TICKS / 60:.0f} min", self.v["tick"])

    def build_tree(self, tree):
        """Builds and joins all machines of a tree, with a way out for every by-product."""
        nodes = list(self.nodes(tree))
        places = iter(self.choose_places(tree) if any(not n["recipe"] for n in nodes) else ())
        spot_of = {id(n): next(places) for n in nodes if not n["recipe"]}
        extras = []
        for k, n in enumerate(nodes):
            if k % AT_ONCE == 0:         # the materials for all of them together would not fit in the bag
                cost = Counter()
                for m in nodes[k:k + AT_ONCE]:
                    cost.update(amounts(m["machine"]["build_cost"]))
                yield from self.obtain(cost)
            if n["recipe"]:
                n["id"] = yield from self.build(n["machine"]["id"], [self.port_at(*self.exit_of(p)) for p in n["parts"] if "id" in p]
                                             + ([self.port_at(*n["near"])] if "near" in n else []) or [self.home])
                yield from self.must("SetRecipe", machine=n["id"], recipe=n["recipe"]["id"])
                entrances = {k: iter(self.ports(n["id"], k, "in")) for k in ("belt", "pipe")}
                for part in n["parts"]:
                    port = next(entrances["pipe" if self.liquid(part["item"]) else "belt"])
                    if "comes" in part:
                        part["comes"] = (n["id"], port)          # whoever asked for this tree connects it
                    else:
                        yield from self.carry(part["item"], self.exit_of(part), (n["id"], port))
                extras += [(n, o["item"]) for o in n["recipe"]["outputs"] if o["item"] != n["item"]]
            else:
                n["id"] = yield from self.build(n["machine"]["id"], pos=spot_of[id(n)])
            yield from self.join_power(n["id"])
        for n, item in extras:
            yield from self.get_rid(n, item)

    def get_rid(self, node, item):
        """A way out for a by-product, so that it never stops the line."""
        out = self.exit_of(node, item)
        for by, more in (("coal_tar", "pitch"), ("dirty_water", "settled_water")):
            r = self.d["recipes"][more]
            if item == by and self.is_open("recipes", more):
                other = [self.tree(s["item"]) for s in r["inputs"] if s["item"] != by]
                given = {"item": by, "comes": None, "recipe": None, "machine": None, "parts": []}
                m = self.d["machines"][r["machines"][0]]
                after = {"item": r["outputs"][0]["item"], "machine": m, "recipe": r, "parts": [*other, given], "near": out}
                yield from self.ensure_power(m["power_w"])
                yield from self.build_tree(after)
                yield from self.carry(by, out, given["comes"])
                yield from self.use_up(after)
                return
        if self.liquid(item):
            tank = yield from self.build("cistern", [self.port_at(*out)])
            yield from self.carry(item, out, (tank, "pipe_in_1"))
        elif self.is_open("machines", "market_hall") and "value" in self.d["items"][item]:
            hall = yield from self.build("market_hall", [self.port_at(*out)])
            yield from self.belt(out, (hall, "belt_in_1"))
        elif burner := next((m for m in self.d["machines"].values() if self.is_open("machines", m["id"]) and not m.get("needs")
                             and any(f["item"] == item for f in m.get("fuels", ()))), None):
            mill = yield from self.build(burner["id"], [self.port_at(*out)])      # chaff feeds horses
            yield from self.belt(out, (mill, "belt_in_1"))
            yield from self.join_power(mill)
        else:
            chest = yield from self.build("chest", [self.port_at(*out)])
            yield from self.belt(out, (chest, "belt_in_1"))

    def use_up(self, node):
        """The end of a by-product's way: water drives an engine, the rest is sold."""
        if node["item"] != "water":
            yield from self.get_rid(node, node["item"])
            return
        coal = self.tree("coal")
        yield from self.ensure_power(coal["machine"]["power_w"])
        yield from self.build_tree(coal)
        engine = yield from self.build("coal_engine", [self.port_at(*self.exit_of(coal)), self.port_at(*self.exit_of(node))])
        yield from self.belt(self.exit_of(coal), (engine, "belt_in_1"))
        yield from self.carry("water", self.exit_of(node), (engine, "pipe_in_1"))
        yield from self.join_power(engine)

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
            for item, n in short.items():
                # Enough lines side by side to deliver everything in about six hours.
                while len(self.lines.get(item, ())) < min(3, max(1, n / self.per_minute(self.tree(item)) / 60 / 6)):
                    yield from self.build_line(item)
            yield from self.obtain({i: min(n, 50) for i, n in short.items()} if len(short) == 1 else dict([min(((i, min(n, 50)) for i, n in short.items()), key=lambda x: -self.stock(x[0]))]))
            for item, n in short.items():
                if have := self.bag.get(item, 0):
                    yield from self.do("Deliver", stage=self.stage, item=item, amount=min(n, have))
        self.log("stage finished", self.v["tick"])

    @classmethod
    def through(cls, client, data, stages, log=None):
        """One player who plays these stages one after the other and keeps the lines."""
        lines = {}
        for stage in stages:
            bot = cls(client, data, stage, log)
            bot.lines = lines
            yield from bot.run()

    def stock(self, item):
        return sum(self.v["things"][c]["store"].get(item, 0) for c in self.lines[item])

    def first_lines(self):
        for item in FIRST_LINES:
            if item not in self.lines and self.can_line(item):
                yield from self.build_line(item)
