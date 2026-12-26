"""Stand-ins for the buildings of the Sunken Abbey: plain boxes with the right sizes, doors, floors,
stairs and cover, so that the map can be played before its buildings are modelled.

Called by build_abbey.py. All lengths are metres; x east, z north, y up from a building's floor.
A body is 0.6 wide and 1.8 high, takes steps of 0.5 and jumps 1.2, so walls to jump over are 1.1.
"""
import random

import pack

KINDS = ["wall", "floor", "roof", "stairs", "pillar", "cover", "stone", "fence", "timber"]
STEP, TREAD = .3, .5
COVER, FENCE = 1.2, 1.1


class Place:
    """One building with its yard; its middle is 0, 0."""
    kinds = KINDS

    def __init__(self, plan, floor, aside=0):
        self.name = plan["name"].lower().replace("'", "").replace(" ", "_")
        self.x, self.z, self.floor = plan["x"], plan["z"] + aside, floor
        self.w, self.d = plan["width_m"] / 2, plan["depth_m"] / 2
        self.tier, self.doors = plan["loot_tier"], plan.get("doors", "")
        self.blocks, self.spots = [], []

    def box(self, kind, x0, z0, x1, z1, y0, y1):
        if min(x1 - x0, z1 - z0, y1 - y0) > .01:
            low, high = (x0 + self.x, y0 + self.floor, z0 + self.z), (x1 + self.x, y1 + self.floor, z1 + self.z)
            self.blocks.append((self.kinds.index(kind), [round(v * 1000) for v in (*low, *high)]))

    def spot(self, kind, x, z, y=0.0):
        self.spots.append((kind, self.name, self.tier, [round(v * 1000) for v in (self.x + x, self.floor + y, self.z + z)]))

    def chests(self, *at, y=0.0):
        for x, z in at:
            self.spot("chest", x, z, y)

    def guards(self, *at, y=0.0):
        for x, z in at:
            self.spot("guard", x, z, y)

    def lamps(self, *at, y=2.6):
        for x, z in at:
            self.spot("lamp", x, z, y)

    def cover(self, *at, long=2.0, deep=.8, high=COVER, kind="cover"):
        """Something to crouch behind; a negative `long` turns it."""
        for one in at:
            x, z, length = (*one, long)[:3]
            a, b = (length / 2, deep / 2) if length > 0 else (deep / 2, -length / 2)
            self.box(kind, x - a, z - b, x + a, z + b, 0, high)

    def wall(self, x0, z0, x1, z1, high, gaps=(), thick=.6, y=0.0, kind="wall"):
        """Along x or z, with gaps (middle along the wall, width, height, sill)."""
        along = abs(x1 - x0) > abs(z1 - z0)
        start, end, middle = (x0, x1, z0) if along else (z0, z1, x0)

        def part(a, b, low, top):
            if along:
                self.box(kind, a, middle - thick / 2, b, middle + thick / 2, y + low, y + top)
            else:
                self.box(kind, middle - thick / 2, a, middle + thick / 2, b, y + low, y + top)

        at = start
        for gap in sorted(gaps):
            where, wide, tall, sill = (*gap, 0)[:4]
            part(at, where - wide / 2, 0, high)
            part(where - wide / 2, where + wide / 2, tall, high)
            part(where - wide / 2, where + wide / 2, 0, sill)
            at = where + wide / 2
        part(at, end, 0, high)

    def room(self, x0, z0, x1, z1, high, doors, thick=.6, y=0.0, kind="wall"):
        """Four walls. `doors`: {side: gaps}, along x for N and S, along z for E and W."""
        t = thick / 2
        self.wall(x0, z1 - t, x1, z1 - t, high, doors.get("N", ()), thick, y, kind)
        self.wall(x0, z0 + t, x1, z0 + t, high, doors.get("S", ()), thick, y, kind)
        self.wall(x1 - t, z0 + thick, x1 - t, z1 - thick, high, doors.get("E", ()), thick, y, kind)
        self.wall(x0 + t, z0 + thick, x0 + t, z1 - thick, high, doors.get("W", ()), thick, y, kind)

    def slab(self, kind, x0, z0, x1, z1, y0, y1, hole=None):
        if not hole:
            return self.box(kind, x0, z0, x1, z1, y0, y1)
        a0, b0, a1, b1 = hole
        self.box(kind, x0, z0, x1, b0, y0, y1)
        self.box(kind, x0, b1, x1, z1, y0, y1)
        self.box(kind, x0, b0, a0, b1, y0, y1)
        self.box(kind, a1, b0, x1, b1, y0, y1)

    def stairs(self, x, z, way, high, wide=1.6, y=0.0):
        """From (x, z), the middle of the lowest edge, up `high` metres; returns what the floor above leaves open."""
        many = round(high / STEP)
        dx, dz = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}[way]
        for k in range(many):
            a, b = k * TREAD, (k + 1) * TREAD
            xs = sorted((x + dx * a - abs(dz) * wide / 2, x + dx * b + abs(dz) * wide / 2))
            zs = sorted((z + dz * a - abs(dx) * wide / 2, z + dz * b + abs(dx) * wide / 2))
            self.box("stairs", xs[0], zs[0], xs[1], zs[1], y, y + high * (k + 1) / many)
        end = many * TREAD
        xs = sorted((x - abs(dz) * wide / 2, x + dx * end + abs(dz) * wide / 2))
        zs = sorted((z - abs(dx) * wide / 2, z + dz * end + abs(dx) * wide / 2))
        return xs[0], zs[0], xs[1], zs[1]

    def house(self, x0, z0, x1, z1, doors, upper=False, high=3.2):
        """A dwelling: doors 1.6 wide and windows to climb through, one or two floors."""
        middle = {"N": (x0 + x1) / 2, "S": (x0 + x1) / 2, "E": (z0 + z1) / 2, "W": (z0 + z1) / 2}
        gaps = {side: [(middle[side], 1.6, 2.3) if side in doors else (middle[side], 1.2, 2.1, .9)] for side in "NESW"}
        self.room(x0, z0, x1, z1, high, gaps, .4)
        top = high
        if upper:
            hole = self.stairs(x0 + 1.3, z0 + .8, "N", high + .3)
            self.slab("floor", x0, z0, x1, z1, high, high + .3, hole)
            self.room(x0, z0, x1, z1, 2.7, {side: [(middle[side], 1.2, 2.1, .9)] for side in "NESW"}, .4, high + .3)
            top = high + 3.0
            self.chests((x1 - 1.2, z1 - 1.2), y=high + .3)
        else:
            self.chests((x1 - 1.2, z1 - 1.2))
        self.box("roof", x0 - .4, z0 - .4, x1 + .4, z1 + .4, top, top + .4)

    def yard(self, high=FENCE, wide=5.0, kind="fence", thick=.5):
        """Round the whole place, open at the doors of the plan."""
        gap = [(0, wide, high)]
        self.room(-self.w, -self.d, self.w, self.d, high, {side: gap for side in self.doors}, thick, kind=kind)

    def stairhead(self, x=0.0, z=0.0, open_="S", deep=4.0):
        """Three walls and a roof over the way down, or up: land has no holes, so the round moves whoever walks in."""
        t = {side: [(x if side in "NS" else z, 2.4, 2.4)] for side in open_}
        self.room(x - 2, z - deep / 2, x + 2, z + deep / 2, 2.8, t, .5, kind="stone")
        self.box("roof", x - 2, z - deep / 2, x + 2, z + deep / 2, 2.8, 3.2)


def mill(p):
    p.yard()
    p.house(-18, 2, -4, 13, "SE", upper=True)
    p.box("timber", -21.5, 4, -19, 11, 0, 5)                                  # the wheel
    p.house(6, 6, 16, 14, "S")
    p.cover((-8, -8), (4, -10, -3), (12, -6), (-16, -10, -3), (0, -2), (18, -14))
    p.chests((-16, -14))
    p.guards((0, -6))


def farm(p):
    p.yard()
    p.room(-24, 4, 2, 17, 5, {"E": [(10.5, 3.6, 3.4)], "W": [(10.5, 3.6, 3.4)], "S": [(-11, 1.6, 2.3)]}, .4, kind="timber")
    p.box("roof", -24.4, 3.6, 2.4, 17.4, 5, 5.4)
    p.cover((-18, 14, -3), (-12, 14, -3), (-6, 14, -3), deep=1.6, high=2.0, kind="timber")
    p.house(10, 2, 24, 14, "SW", upper=True)
    p.cover((-20, -12, 3), (-8, -8, 3), (4, -12, -3), (14, -8, 3), (22, -14, -3), deep=1.4)
    p.chests((-22, 15), (0, 6), (24, -16))
    p.guards((-2, -4))


def charcoal_camp(p):
    for x, z in ((-14, 8), (-2, 12), (-16, -8), (0, -6), (10, -14)):
        p.box("stone", x - 2.2, z - 2.2, x + 2.2, z + 2.2, 0, 2.4)            # kilns
    p.house(12, 2, 20, 9, "SW")
    p.cover((-8, 2, 4), (6, 0, -4), (-8, -14, 4), (18, -8, 4), (4, 17, 4))
    p.chests((-20, 16), (2, -18))
    p.guards((-6, -2))


def hunters_lodge(p):
    p.yard(2.6, 4.0, "timber")
    p.house(-6, -10, 12, 4, "NW", upper=True, high=3.6)
    p.wall(3, -9.6, 3, 3.6, 3.6, [(-5, 1.6, 2.3)], .4, kind="timber")
    p.cover((-14, 10, 3), (-14, -12, -3), (4, 12, 3), (16, 8, -3), (-12, 0))
    p.chests((10, -8), (18, -16))
    p.guards((-10, 8))


def village(p):
    # Two rows along a street, a green with the well, gaps to slip through everywhere.
    for x0, z0, x1, z1, doors, upper in ((-54, 8, -42, 18, "SE", True), (-36, 8, -26, 17, "S", False), (-24, 9, -14, 19, "SW", False),
                                         (14, 11, 28, 21, "SW", True), (36, 8, 48, 18, "S", False),
                                         (-50, -20, -38, -10, "N", False), (-30, -22, -16, -10, "NE", True), (-6, -20, 6, -10, "N", False),
                                         (16, -20, 26, -9, "NW", False), (34, -22, 50, -10, "NE", True)):
        p.house(x0, z0, x1, z1, doors, upper)
    p.stairhead(-10, 21, "SE")                                                 # over the well
    p.cover((-46, 0, 3), (-34, 1, -3), (-22, -2, 3), (-10, 3), (6, -3, 3), (18, 2, -3), (30, -1, 3), (44, 1, -3), deep=1.2)
    p.chests((54, 22), (-56, -24), (8, -26))
    p.guards((-28, 0), (12, 0), (40, 3))


def graveyard(p):
    p.yard(1.6, 5.0, "stone")
    dice = random.Random(9)
    for x in range(-48, 50, 6):
        for z in range(-20, 24, 7):
            if abs(x) > 5 and not (abs(x) > 24 and 5 < z < 20) and dice.random() < .75:
                p.cover((x + dice.uniform(-.6, .6), z + dice.uniform(-.8, .8)), long=1.0, deep=.3, high=1.1, kind="stone")
    for x in (-34, 34):                                                        # two tombs and a chapel
        p.room(x - 5, 8, x + 5, 18, 4, {"S": [(x, 1.8, 2.4)]}, .7, kind="stone")
        p.box("roof", x - 5, 8, x + 5, 18, 4, 4.6)
        p.cover((x, 14, 2.4), deep=1.2, high=1.0, kind="stone")
        p.chests((x - 3, 16), (x + 3, 16))
    p.room(-7, 12, 7, 24, 5, {"S": [(0, 2.4, 3)], "E": [(18, 1.6, 2.3)], "W": [(18, 1.6, 2.3)]}, .7)
    p.box("roof", -7.3, 11.7, 7.3, 24.3, 5, 5.6)
    p.chests((0, 22), (-50, -24), (50, -24))
    p.guards((-20, 0), (20, 0))


def bell_tower(p):
    p.yard(2.2, 5.0, "stone")
    # Four floors, the way up along the walls, the way down in the yard before the door.
    x0, z0, x1, z1 = 3, -12, 14, 1
    p.room(x0, z0, x1, z1, 4, {"W": [(-9, 1.8, 2.4)], "N": [(11.5, 1.8, 2.4)]}, 1.0, kind="stone")
    for k in range(3):
        y = k * 4.3
        # The ways up lie side by side, so that none ends below the next one.
        hole = p.stairs(x0 + 2.0 + 2.2 * k, z0 + 3.2, "N", 4.3, 1.8, y)
        p.slab("floor", x0, z0, x1, z1, y + 4, y + 4.3, hole)
        look = [(8.5, 1.4, 2.2, 1.0)], [(-5.5, 1.4, 2.2, 1.0)]
        p.room(x0, z0, x1, z1, 4 if k < 2 else 1.1, {} if k == 2 else {"N": look[0], "S": look[0], "E": look[1], "W": look[1]}, 1.0, y + 4.3, "stone")
    p.chests((x1 - 2, z0 + 2), y=4.3)
    p.chests((x1 - 2, z0 + 2), (x1 - 2, z1 - 2), y=12.9)
    p.stairhead(0, 0, "SW")
    p.cover((-10, 9, 3), (6, 8, -3), (-10, -8, -3), (-2, -10))
    p.guards((-8, 5), (8, 6))


def halls(p, high, rooms, gates):
    """One long roof over a middle way with rooms to both sides."""
    w, d = p.w - 3, p.d - 3
    p.lamps((-w / 2, 0), (w / 2, 0))
    p.room(-w, -d, w, d, high, gates, .8)
    p.box("roof", -w - .4, -d - .4, w + .4, d + .4, high, high + .5)
    for side in (-1, 1):
        step = 2 * w / rooms
        middles = [-w + step * (k + .5) for k in range(rooms)]
        p.wall(-w + .8, side * 4.5, w - .8, side * 4.5, high, [(x, 2.0, 2.6) for x in middles], .5)
        for k in range(1, rooms):
            x = -w + step * k
            low, top = sorted((side * 4.75, side * (d - .8)))
            # Every second wall has a way through, so that no room is a trap.
            p.wall(x, low, x, top, high, [((low + top) / 2, 1.6, 2.3)] if k % 2 else [], .5)
        yield side, middles, d


def infirmary(p):
    for side, middles, d in halls(p, 4.2, 4, {"W": [(0, 3, 3)], "S": [(0, 2.4, 2.8)], "E": [(0, 2, 2.6)], "N": [(-18, 1.2, 2.4, .9), (18, 1.2, 2.4, .9)]}):
        for k, x in enumerate(middles):
            if (side, k) != (1, 1):
                p.cover((x - 3, side * (d - 4), -2), (x + 3, side * (d - 4), -2), deep=.9, high=.8, kind="timber")      # beds
                p.chests((x + 4, side * (d - 2)))
    p.stairhead(0, 0, "EW", 3.6)
    p.cover((-14, 0), (14, 0))
    p.guards((-18, 1), (18, 1))


def workshop(p):
    for side, middles, d in halls(p, 5, 3, {"N": [(0, 3, 3.4)], "E": [(0, 3, 3.4)], "W": [(0, 2, 2.6)], "S": [(-17, 1.2, 2.4, .9)]}):
        for x in middles:
            p.cover((x, side * 10, 4), deep=1.2, high=1.0, kind="timber")
            p.chests((x + 5, side * (d - 2)))
    p.cover((-12, 1.5, 3), (10, -1.5, 3))
    p.guards((0, 0))


def brewhouse(p):
    for side, middles, d in halls(p, 5, 3, {"N": [(0, 3, 3.4)], "W": [(0, 3, 3.4)], "E": [(0, 2, 2.6)], "S": [(17, 1.2, 2.4, .9)]}):
        for x in middles:
            p.box("timber", x - 5, side * 10 - 1.5, x - 2, side * 10 + 1.5, 0, 2.6)       # vats
            p.box("timber", x + 1, side * 10 - 1.5, x + 4, side * 10 + 1.5, 0, 2.6)
            p.chests((x, side * (d - 2)))
    p.cover((-14, -1.5, 3), (12, 1.5, 3))
    p.guards((0, 0))


def abbey_church(p):
    w, d, high = p.w, p.d, 12
    windows = [(z, 1.6, 7, 3) for z in (-45, -35, -25, 15, 25, 35, 45)]
    side = [*windows, (0, 5, 5)]
    p.room(-w, -d, w, d, high, {"N": [(0, 5, 5)], "S": [(0, 5, 5), (-26, 2, 2.6)], "E": side, "W": side}, 1.4)
    for z in range(-48, 54, 8):
        for x in (-14, 14):
            if abs(z) > 3:
                p.box("pillar", x - 1.1, z - 1.1, x + 1.1, z + 1.1, 0, high)
    # The roof still lies over the aisles and the choir; the nave is open to the sky.
    p.box("roof", -w, -d, -13, d, high, high + .6)
    p.box("roof", 13, -d, w, d, high, high + .6)
    p.box("roof", -13, 30, 13, d, high, high + .6)
    # A gallery over the west aisle to shoot from, with a way up at each end.
    lift = 4.5
    holes = p.stairs(-30, -50, "N", lift, 2.4), p.stairs(-30, 50, "S", lift, 2.4)
    p.slab("floor", -w + 1.4, -d + 1.4, -18, 0, lift - .4, lift, holes[0])
    p.slab("floor", -w + 1.4, 0, -18, d - 1.4, lift - .4, lift, holes[1])
    p.wall(-18, -d + 1.4, -18, d - 1.4, 1.1, [(-20, 2, 1.1), (20, 2, 1.1)], .4, lift)
    p.box("floor", -10, 38, 10, 50, 0, .45)                                     # the choir, one step up
    p.cover((0, 44, 4), deep=1.6, high=1.45, kind="stone")
    for z in (-40, -34, -28, -22, 14, 20, 26):                                  # pews and fallen stones
        for x in (-6.5, 6.5):
            p.cover((x, z, 6), deep=.7, high=.9, kind="timber")
    p.cover((0, -12, 3), (-8, -8, -3), (9, 6, -3), (24, -20, 3), (24, 22, -3), (-24, -30, -3), (24, -42), (-25, 34), deep=1.5, high=1.6, kind="stone")
    p.room(20, 38, w - 1.4, d - 1.4, 4, {"S": [(27, 1.8, 2.4)], "W": [(46, 1.8, 2.4)]}, .6, kind="stone")       # the sacristy
    p.stairhead(0, 0, "NS")
    p.chests((0, 48), y=.45)
    p.chests((31, 50), (24, 50), (30, -50), (-24, 50), (31, 30))
    p.chests((-24, 0), (-32, 20), y=lift)
    p.guards((0, 30), (-6, -16), (24, 0))


def cloister(p):
    w, d = p.w, p.d
    p.room(-w, -d, w, d, 5, {"S": [(0, 4, 3.6)], "E": [(0, 4, 3.6)], "W": [(0, 4, 3.6)], "N": [(0, 3, 3)]}, .9)
    # A garden with a walk round it; rooms along the south.
    p.room(-24, -13, 24, 17, 1.1, {side: [(at, 4, 1.1)] for side, at in (("N", 0), ("S", 0), ("E", 2), ("W", 2))}, .5, kind="stone")
    for x in range(-24, 25, 6):
        for z in (-13, 17):
            p.box("pillar", x - .4, z - .4, x + .4, z + .4, 1.1 if abs(x) > 2 else 0, 4)
    for side in (-1, 1):
        for z in (-7, -1, 5, 11):
            p.box("pillar", side * 24 - .4, z - .4, side * 24 + .4, z + .4, 1.1, 4)
        west, east = sorted((side * 23.5, side * (w - .9)))
        p.box("roof", west, -d + .9, east, d - .9, 5, 5.4)
    p.box("roof", -23.5, 16.5, 23.5, d - .9, 5, 5.4)
    p.box("roof", -23.5, -d + .9, 23.5, -12.5, 5, 5.4)
    p.wall(-w + .9, -20, w - .9, -20, 5, [(-30, 2, 2.6), (-14, 2, 2.6), (0, 4, 3.6), (14, 2, 2.6), (30, 2, 2.6)], .5)
    for x in (-22, -5, 5, 22):
        p.wall(x, -d + .9, x, -20.25, 5, [(-27, 1.6, 2.3)] if abs(x) == 22 else [], .5)
    p.box("stone", -2.5, -.5, 2.5, 4.5, 0, .9)                                   # the fountain
    p.cover((-14, 8, 4), (14, -4, 4), (-12, -6, -4), (12, 10, -4), deep=1.0)
    p.cover((-34, 10, 3), (34, -8, 3), (-30, -27, 4), (30, -27, 4), deep=1.0, kind="timber")
    p.chests((-37, -29), (-8, -29), (8, -29), (37, -29), (-37, 29))
    p.guards((-10, 0), (10, 4), (0, 24))


def crypt(halls_):
    """Walls round all four halls together, one roof for each, pillars and tombs."""
    within = lambda x, z: any(abs(x - p.x) < p.w and abs(z - p.z) < p.d for p in halls_)
    hall = halls_[0]
    # Walls stand half a metre inside the rock, along every edge between hall and none.
    runs = {}
    xs = range(int(min(p.x - p.w for p in halls_)) - 2, int(max(p.x + p.w for p in halls_)) + 2, 2)
    zs = range(int(min(p.z - p.d for p in halls_)) - 2, int(max(p.z + p.d for p in halls_)) + 2, 1)
    for x in xs:
        for z in zs:
            if within(x + 1, z + .5):
                continue
            for dx in (-1, 1):
                if within(x + 1 + 2 * dx, z + .5):
                    runs.setdefault(("z", x + 1 + dx, dx), []).append((z, z + 1))
            for dz in (-1, 1):
                if within(x + 1, z + .5 + dz):
                    runs.setdefault(("x", z + .5 + .5 * dz, dz), []).append((x, x + 2))
    for (way, at, out), parts in runs.items():
        parts.sort()
        start, end = parts[0]
        whole = []
        for a, b in parts[1:]:
            if a > end:
                whole.append((start, end))
                start = a
            end = b
        for a, b in [*whole, (start, end)]:
            # `out` points into the hall.
            side = sorted((at, at + .6 * out))
            ends = (side[0], a, side[1], b) if way == "z" else (a, side[0], b, side[1])
            hall.box("stone", *(v - o for v, o in zip(ends, (hall.x, hall.z) * 2)), 0, 7)
    for p in halls_:
        high = 6.5 if p is hall else 4.5
        p.box("roof", -p.w - 2, -p.d - 2, p.w + 2, p.d + 2, high, 9)
    _, tunnel, west, east = halls_
    hall.lamps(*((x, z) for x in (-45, -15, 15, 45) for z in (-20, 20)), y=3.4)
    tunnel.lamps(*((0, z) for z in range(-90, 61, 30)))
    for vault in (west, east):
        vault.lamps((-45, 0), (-15, 0), (15, 0), (45, 0))
    for x in range(-50, 51, 10):
        for z in range(-25, 26, 10):
            if abs(x) > 5 or abs(z) > 10:
                hall.box("pillar", x - .9, z - .9, x + .9, z + .9, 0, 6.5)
    for x in range(-45, 46, 15):
        for z in (-20, 0, 20):
            if abs(x) > 5:
                hall.cover((x, z, 2.6 if (x + z) % 2 else -2.6), deep=1.2, high=1.1, kind="stone")       # tombs
    hall.box("floor", -8, 22, 8, 32, 0, .45)
    hall.cover((0, 27, 4), deep=2.0, high=1.55, kind="stone")
    hall.chests((0, 30), (-5, 30), (5, 30), y=.45)
    hall.chests((-55, 28), (55, 28), (-55, -29), (55, -29))
    hall.guards((-20, 14), (20, 14), (0, -20))
    for vault, sign in ((west, -1), (east, 1)):
        for x in range(-50, 51, 20):
            for z in (-5, 5):
                vault.box("pillar", x - .8, z - .8, x + .8, z + .8, 0, 4.5)
        vault.cover((-40, 0, -2.6), (-20, 7), (0, -7), (20, 7), (40, 0, -2.6), deep=1.2, high=1.1, kind="stone")
        vault.chests((sign * 57, 9), (sign * 57, -9), (sign * 35, 10))
        vault.guards((sign * 25, 0))
    for z in range(-95, 60, 14):
        for side in (-1, 1):
            tunnel.box("pillar", side * 8.5 - .8, z - .8, side * 8.5 + .8, z + .8, 0, 4.5)
    tunnel.cover((-9, -60, -2.4), (9, -40, -2.4), (-9, -18, -2.4), (9, 4, -2.4), (-9, 26, -2.4), deep=1.0, high=1.1, kind="stone")
    tunnel.chests((10, -90), (-10, -90), (10, -25), (-10, 10))
    tunnel.guards((9, -75), (-9, -5))


SHAPES = {one.__name__: one for one in (mill, farm, charcoal_camp, hunters_lodge, village, graveyard, bell_tower, infirmary, workshop, brewhouse, abbey_church, cloister)}


def build(plan, floor, crypt_floor, aside):
    """`floor(x, z)` is the height of the ground in metres. Returns the file's bytes and all blocks and spots."""
    places = [Place(one, floor(one["x"], one["z"])) for one in plan["buildings"]]
    for one in places:
        SHAPES[one.name](one)
    below = [Place(one, crypt_floor, aside) for one in plan["crypt"]]
    crypt(below)
    for one in plan["stairs"]:
        below[0].stairhead(one["x"] - below[0].x, one["z"] + aside - below[0].z, "NS")
    places += below
    blocks = [one for p in places for one in p.blocks]
    spots = [one for p in places for one in p.spots]
    data = b"FFBL" + (1).to_bytes(2, "little") + pack.many(map(pack.text, KINDS))
    data += pack.many(bytes([kind]) + pack.signed(at) for kind, at in blocks)
    data += pack.many(pack.text(kind) + pack.text(name) + bytes([tier]) + pack.signed(at) for kind, name, tier, at in spots)
    return data, blocks, spots
