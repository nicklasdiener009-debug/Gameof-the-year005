"""Two players go on after the first great delivery, by the real rules: the second stage.

    python3 tools/bots/walls.py [--until crucible_craft]

The factory of the first stage goes on. For each unlock Anna works out what it takes, orders the
goods from the cells and has new cells built where a recipe has none. Kilns, cisterns and vats that
pass liquids on stand behind each other in the north. Anna builds the extractors too; Bert brings
what they dig, and barley for the horses.
"""
import argparse
import json
from collections import Counter

from alone import HOUR, SECOND, Alone
from pair import Partner, Plan, Turns
from real import ROOT, Broken, build
from standin import amounts, tables
from works import CORRIDOR, M, RAW, ROWS, Cell

SOUTH = (-140 * M, -165 * M, -190 * M, -215 * M)
YARD = 115 * M                              # north of here stand the lines with liquids
GAP = 14 * M                                # between two machines of such a line, with chests on both sides
MORE_RAW = {"copper_ore": "mine_head_1", "coal": "mine_head_1", "tin_ore": "mine_head_1", "lead_ore": "mine_head_1",
            "hide": "pasture"}
LIQUIDS = {"water", "coal_tar", "tannin", "paper_pulp", "dirty_water"}
# Behind each other from south to north, with the place east of the start. None is a cistern.
LINES = {"pitch": (80 * M, ("coke", None, "pitch")),
         "leather": (-80 * M, ("water", "tannin", "leather", None)),
         "potash": (-40 * M, ("water", "potash", None)),
         "paper": (0, ("water", "paper_pulp", "paper", None))}
NOT_ASKED = {"settled_water", "lime_reburning"}
LONGEST_PIPE = 50                           # the foil for one; how long it gets shows only when it is laid


class Order(Plan):
    """What both know."""

    def __init__(self):
        super().__init__()
        self.goal = Counter()      # still to be brought together
        self.goes_on = self.all_over = False


class Waller(Partner):
    def __init__(self, *args, **more):
        super().__init__(*args, **more)
        self.lane = None                                # beside which line in the north
        self.digging = set()                            # raw goods whose extractor is being built

    def begin_walls(self):
        """From here on the recipes and the land of the second stage count."""
        ok = lambda r: not r["id"].startswith(("alt_", "empty_", "fill_")) and r["id"] not in NOT_ASKED
        both = [r for stage in ("walls", "settlement") for r in self.d["recipes"].values() if r["stage"] == stage and ok(r)]
        self.recipes = {o["item"]: r for main in (False, True) for r in both for k, o in enumerate(r["outputs"]) if main == (k == 0)}
        self.raw, self.rows_z = {**RAW, **MORE_RAW, "water": "water_intake"}, ROWS + SOUTH
        self.delivery = self.plan_.goal

    # ---- walking ----
    def zone(self, z):
        z -= self.home[2]
        return "south" if z < -YARD else "yard" if z > YARD + 3 * M else "home" if abs(z) < 50 * M else "ore"

    def to_corridor(self):
        hx, _, hz = self.home
        px, _, pz = self.look()["pos"]
        if self.zone(pz) == "yard" and self.lane is not None:
            self.go(self.lane, pz, 800)
            self.go(self.lane, hz + YARD, 800)
            self.lane = None
            east = 1 if px > hx else -1
            self.go(hx + east * CORRIDOR, hz + YARD, 800)   # from the foot of the lane, not the row left behind
            return east
        east = 1 if px > hx else -1
        if self.zone(pz) != "ore":
            self.go(hx + east * CORRIDOR, pz, 800)
        return east

    def to_aisle(self, x, z):
        hx, _, hz = self.home
        px, _, pz = self.look()["pos"]
        a, b, side = self.zone(pz), self.zone(z), 1 if x > hx else -1
        if a == b == "home":
            return super().to_aisle(x, z)
        if a == b and a == "south" and abs(pz - z) < 1500 and (px > hx) == (x > hx):
            return self.go(x, z, 800)
        if a == b == "yard" and self.lane is not None and abs(self.lane - x) < 20 * M:
            self.go(self.lane, pz, 800)
            self.go(self.lane, z, 800)
            return self.go(x, z, 800)
        if (east := self.to_corridor()) != side:
            across = {"south": -127 * M, "yard": YARD}.get(b, -50 * M if a == "south" else 50 * M)
            self.go(hx + east * CORRIDOR, hz + across, 1200)
            self.go(hx + side * CORRIDOR, hz + across, 1200)
        if b == "yard":
            lane = min((hx + east for east, _ in LINES.values()), key=lambda at: abs(at - x)) - 13 * M
            self.go(hx + side * CORRIDOR, hz + YARD, 1200)
            self.go(lane, hz + YARD, 800)
            self.go(lane, z, 800)
            self.lane = lane
        else:
            self.go(hx + side * CORRIDOR, z, 800)
        self.go(x, z, 800)

    def leave_aisle(self, to):
        if self.zone(self.look()["pos"][2]) in ("south", "yard"):
            self.to_corridor()
        super().leave_aisle(to)

    # ---- ordering ----
    def bring(self, goal, what):
        """Has the cells make this, and waits until it is in Anna's bag and put aside."""
        self.order(goal)
        self.plan_.goal.update(goal)
        idle, before = 0, None
        while +self.plan_.goal:
            self.round()
            self.put_aside()
            now = [dict(+self.plan_.goal), [c.fed for c in self.cells]]
            now = json.dumps(now, sort_keys=True)
            idle, before = (idle + 1 if now == before else 0), now
            self.hours(f"{what}: still {json.dumps(dict(+self.plan_.goal))}")
            if idle and idle % 5 == 0:
                self.make_good()
            if idle > 30:
                raise Broken(f"no {dict(+self.plan_.goal)}: {self.standstill()}")

    def make_good(self):
        """What was made for a cell and went elsewhere, such as into a machine that was built by
        hand, is made again. One step up the chain each time: the next standstill asks further."""
        short = Counter()
        for c in self.cells:
            for item, per_run in amounts(c.recipe["inputs"]).items():
                if item in c.fed:
                    short[item] += max(0, c.runs * per_run - c.fed[item])
        for item, n in short.items():
            maker = next((c for c in self.cells if item in amounts(c.recipe["outputs"])), None)
            n -= self.have(item)
            if maker and n > 0 and all(maker.fed[i] >= maker.runs * a for i, a in amounts(maker.recipe["inputs"]).items() if i in maker.fed):
                maker.runs += -(-n // amounts(maker.recipe["outputs"])[item])

    def put_aside(self):
        goal = self.plan_.goal
        for item in list(goal):
            n = min(goal[item], self.have(item))
            if n > 0:
                self.kept[item] += n
                goal[item] -= n
            if goal[item] <= 0:
                del goal[item]

    def order(self, goal):
        """More work for the cells, and new ones for recipes that have none or too few."""
        runs, _ = self.needs(goal)
        lines = {r for r in runs for _, line in LINES.values() if r in line}
        # A line comes whole, so its other recipes are there too.
        for name, (_, line) in LINES.items():
            if lines & set(line) and not any(c.recipe["id"] in line for c in self.cells):
                self.build_line(name)
        new = {}
        for name, n in runs.items():
            mine = [c for c in self.cells if c.recipe["id"] == name]
            if not mine:
                new[name] = n
            for k, c in enumerate(mine):
                c.runs += n // len(mine) + (k < n % len(mine))
        if new:
            for group, side, row, slot in self.rows(self.plan(new, 2)):
                self.build_group(group, side, row, slot)
                self.cells += group
                self.hours("cells for " + ", ".join(c.recipe["id"] for c in group))
        # Anna builds the extractors: only she can collect what the cells make, should their parts need it.
        for item in sorted({i for r in runs for i in amounts(self.d["recipes"][r]["inputs"])}):
            if item in self.raw and item != "water" and item not in self.wells and item not in self.digging:
                self.digging.add(item)
                self.extractor(item)

    def rows(self, groups):
        """Not where something stands already."""
        taken = {(t["pos"][0], t["pos"][2]) for t in self.look()["things"].values() if "pos" in t}
        flat = self.is_flat
        self.is_flat = lambda x, z: not any(abs(x - a) < 6 * M and abs(z - b) < 6 * M for a, b in taken) and flat(x, z)
        try:
            return super().rows(groups)
        finally:
            del self.is_flat

    def afford(self, kinds, more):
        """What only machines of the second stage or of many steps can make comes from the cells."""
        cost = Counter(more)
        for kind in kinds:
            cost += Counter(amounts(self.d["machines"][kind]["build_cost"]))
        have = {o for c in self.cells for o in amounts(c.recipe["outputs"])}
        ordered = Counter({i: n for i, n in cost.items() if i in have and i not in self.by_hand and self.plan_.stands})
        if ordered:
            self.bring(ordered, "to build with")
            self.kept -= ordered
        for item in sorted(cost - ordered, key=lambda i: (i == "plank", i == "peg", i)):
            self.obtain(item, cost[item])
            self.kept[item] += cost[item]
        self.kept -= cost - ordered

    # ---- lines with liquids ----
    def build_line(self, name):
        east, steps = LINES[name]
        x, z, last = self.home[0] + east, self.home[2] + 130 * M, None
        for step in steps:
            recipe = self.d["recipes"].get(step)
            kind = "cistern" if step is None else recipe["machines"][0] if recipe else self.raw[step]
            solids = [i for i in amounts(recipe["inputs"]) if i not in LIQUIDS] if recipe else []
            deep = 5 * self.d["machines"][kind]["size_cm"][2]
            chests = len(solids) + 2
            self.afford([kind, *["horse_mill"] * (step is not None), *["chest"] * chests],
                        {"plank": 4 * chests + 12, "peg": 6, "rope": 2 * chests, "copper_foil": LONGEST_PIPE * (last is not None)})
            if last:
                z += deep + GAP
                x = last[1] - self.spot_of(kind, "pipe_in_1")[0]
            lane = self.home[0] + east - 13 * M
            self.to_aisle(lane, z - deep - 6 * M)
            machine = (kind, self.put_up(kind, x, z))
            if last:
                self.pipe(last[0], machine)
            if step is not None:
                for item, port in zip(solids, reversed(self.belts(kind, "in"))):
                    chest = self.chest_at(machine, x, z, port, True)
                    cell_chests = {item: chest}
                half = 5 * self.d["machines"][kind]["size_cm"][0]
                for at in ((lane, z - deep - 7 * M), (x + half + 3 * M, z - deep - 7 * M)):   # within reach of the mill
                    self.go(*at, 800)
                mill = self.mill_at(x + half + 7 * M, z, machine)
                self.go(lane, z - deep - 7 * M, 800)
                self.mills.append((mill, (x + half + 7 * M, z - 12 * M)))
            if recipe:
                cell = Cell(recipe, 0)
                cell.fed = dict.fromkeys(solids, 0)
                cell.chests = cell_chests if solids else {}
                for at in ((lane, z - deep - 7 * M), (lane, z + deep + 7 * M), (x, z + deep + 7 * M)):
                    self.go(*at, 800)
                cell.outs = [self.chest_at(machine, x, z, port, False) for port in self.belts(kind, "out")
                             if any(i not in LIQUIDS for i in amounts(recipe["outputs"]))]
                cell.front, cell.back = (x, z - deep - 7 * M), (x, z + deep + 7 * M)
                self.go(lane, z, 800)
                self.go(x - half - 2 * M, z, 800)
                self.begin(machine, cell)
                self.go(lane, z, 800)
                self.cells.append(cell)
            last, z = (machine, x + self.spot_of(kind, "pipe_out_1")[0]), z + deep
            self.hours(f"{kind} of the line for {name}")

    def pipe(self, a, b):
        """West of the chests between the two machines."""
        ends = []
        for (kind, entity), name in ((a, "pipe_out_1"), (b, "pipe_in_1")):
            x, y, z = self.look()["things"][str(entity)]["pos"]
            port = next(p for p in self.d["machines"][kind]["ports"] if p["id"] == name)["pos_cm"]
            ends.append((x + 10 * port[0], y + 10 * port[1], z + 10 * port[2]))
        (x1, y1, z1), (x2, y2, z2) = ends
        x, steps = x1 - 3 * M, max(2, (z2 - z1) // (3 * M))
        zs = [z1 + M + (z2 - z1 - 2 * M) * k // steps for k in range(steps + 1)]
        ground = self.w.ask(ground=[[x, z] for z in zs])
        line = [y1 + (y2 - y1) * k // steps for k in range(steps + 1)]
        via = [[x, max(g + 2 * M, y), z] for g, y, z in zip(ground, line, zs)]   # pipes may not run through the land
        via = [[x1, y1, zs[0]], *via, [x2, y2, zs[-1]]]                             # straight out of the openings, and straight in
        self.join_up("pipe_1", a, "pipe_out_1", b, "pipe_in_1", via=via)

    # ---- the game ----
    def unlock(self, u):
        cost = Counter(self.w.ask(player=self.me, wants=u))
        self.bring(cost, u)
        for item, n in cost.items():
            self.kept[item] -= n
            while n > 0:
                part = min(100, n)
                self.do("GiveForUnlock", unlock=u, item=item, amount=part)
                n -= part
        self.hours(f"unlocked {u}")

    def anna(self):
        super().anna()
        while not self.plan_.goes_on:                   # Bert ends his round first
            self.w.wait(SECOND)
        self.begin_walls()
        for u in sorted((u for u in self.d["unlocks"].values() if u["how"] == "milestone" and u["stage"] == "walls"), key=lambda u: u["order"]):
            self.unlock(u["id"])
            if u["id"] == self.until:
                break
        if self.until == "coal_and_coke":
            self.bring(Counter({"coke": 30, "pitch": 4}), "the first coke and pitch")
        self.plan_.all_over = True
        self.add_up()

    def bert(self):
        super().bert()
        self.begin_walls()
        self.plan_.goes_on = True
        while not self.plan_.all_over:
            self.fetch()
            self.round()


def play(until, say=print):
    world = Alone(build(), more=["--map", "two-stages"])
    try:
        turns, plan, data = Turns(world), Order(), tables(ROOT / "content/data")
        anna, bert = (Waller(turns, data, name, plan, say=lambda what, name=name: say(f"{what}  ({name})")) for name in ("anna", "bert"))
        anna.until = bert.until = until
        turns.play({"anna": anna.anna, "bert": bert.bert})
        return turns.step / HOUR
    finally:
        world.close()


if __name__ == "__main__":
    words = argparse.ArgumentParser()
    words.add_argument("--until", default="crucible_craft")
    print(f"over after {play(words.parse_args().until, lambda s: print(s, flush=True)):.1f} hours")
