"""Stock pen, 9 x 5 x 9 m. x east, y north, z up. A belt brings fodder from the south to the long trough. In the middle
stands the fodder tower: four oak posts that make pointed arches, open to the animals below, on them an eight-cornered hay
rack with the loft under a tall thatched cap, a hoist gable over the trough and a louvred lantern with a gear for a vane.
The drive shaft runs through from west to east. It turns a knife drum under the hay chute and two great chaff wheels beside
the tower, each under its own pointed iron arch. Behind, two belts take what the pen gives away to the north. A wattle
fence goes round, with straw on the ground.
"""
import math
import random

from farmfar.yard import bucket, straw_litter, wattle
from parts.house import *
from parts.machine import *
from workshops.shared import heart

pi = math.pi
BEARINGS = (-4.265, -1.6, 1.6, 4.265)
EDGE = 4.38                 # where the fence stands
PX, PY = 1.6, 1.1           # the four posts of the tower
BEAM = 2.30                 # underside of the loft's floor beams
FLOOR = 2.52                # top of its boards
RACK_TOP, PLATE, EAVE = 3.14, 3.36, 3.40
WHEEL = 2.42                # the chaff wheels, along the shaft
# the thatch: (half width, half depth, height of its lower edge)
LOWER, UPPER = ((2.08, 1.64, 3.36), (1.14, .90, 4.02)), ((1.28, 1.02, 3.90), (.56, .48, 4.24))


def eight(a, b, z, cut=.34):
    """The eight corners of the loft, turning left, starting on the south side. cut: share of the shorter half."""
    c = min(a, b) * cut * 1.6
    return [V((x, y, z)) for x, y in ((-a + c, -b), (a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c))]


def ring(points):
    return list(zip(points, points[1:] + points[:1]))


# ------------------------------------------------------------------------------------------------ fence and gates

def fence():
    e = EDGE
    # open where the belts go through and where the shaft comes in
    wattle([(-.75, -e), (-e, -e), (-e, -.55)], high=1.05, seed=2)
    wattle([(.75, -e), (e, -e), (e, -.55)], high=1.05, seed=3)
    wattle([(-e, .55), (-e, e), (-3.25, e)], high=1.05, seed=4)
    wattle([(e, .55), (e, e), (3.25, e)], high=1.05, seed=5)
    wattle([(-1.75, e), (1.75, e)], high=1.05, seed=6)
    for x, y in ((-e, -e), (e, -e), (-e, e), (e, e), (-.75, -e), (.75, -e), (-3.25, e), (-1.75, e), (1.75, e), (3.25, e),
                 (-e, -.55), (-e, .55), (e, -.55), (e, .55)):
        box("oak_dark", (.16, .16, 1.30), (x, y, .65), edge=.02)
        lathe("oak", [(.12, 0), (.12, .035), (.0, .14)], (x, y, 1.30), turned(0, 0, pi / 4), sides=4, edge=.004)
        box("iron_forged", (.18, .18, .05), (x, y, 1.18), edge=.004)
    # the way in of the fodder: a forged pointed arch between the two posts of the south gate, a wheel in its head
    with placed((0, -e, 1.30)):
        pointed_frame("iron_forged", 1.42, .30, .055, .06, (0, 0, 0), X90, sharp=.9, edge=.006)
        gear("bronze", 20, .022, .035, (0, 0, .95), X90, spokes=6, bore=.025)
        rod("iron_forged", (0, 0, 1.15), (0, 0, 1.62), .014, 8)
        for s in (-1, 1):
            rod("iron_forged", (s * .20, 0, .95), (s * .62, 0, .72), .012, 8)


# ------------------------------------------------------------------------------------------------ the tower's frame

def frame():
    for x in (-PX, PX):
        for y in (-PY, PY):
            post(x, y, 0, BEAM + .02, .21, stone=.26)
    for y in (-PY, PY):
        tie("oak_dark", (-PX - .36, y, BEAM + .09), (PX + .36, y, BEAM + .09), .17, .18)
        for s in (-1, 1):       # half a pointed arch from either post: a whole one under the loft
            brace((s * (PX - .105), y, BEAM), (-s, 0, 0), 1.50, 1.02, .13, .09)
            brace((s * (PX + .105), y, BEAM), (s, 0, 0), .26, .46, .09, .08)
    for x in (-PX, PX):
        tie("oak_dark", (x, -PY - .34, BEAM + .09), (x, PY + .34, BEAM + .09), .17, .17)
        for s in (-1, 1):
            brace((x, s * (PY - .105), BEAM), (0, -s, 0), 1.0, .72, .12, .085)
    tie("oak", (-PX, 0, BEAM + .11), (PX, 0, BEAM + .11), .13, .14, pegs=False)
    # boards of the loft, cut to its eight corners
    floor = eight(1.95, 1.50, 0)
    outline = [(p.x, p.y) for p in floor]
    boards(outline, at((0, 0, FLOOR)), thick=.04, each=.22, upright=True, seed=9)
    for a, b in ring(eight(1.93, 1.48, BEAM + .17)):
        beam("oak_dark", a, b, .11, .12, edge=.012)


# ------------------------------------------------------------------------------------------------ the rack and the hay

def hay(sides, seed=5):
    """Loose stalks, a few hand lengths, standing out of points round the given (place, outward) pairs."""
    d, points, faces = random.Random(seed), [], []
    for p, out in sides:
        way = (V(out) + V((d.uniform(-.7, .7), d.uniform(-.7, .7), d.uniform(-.9, .5)))).normalized() * d.uniform(.07, .19)
        side = way.cross(V((0, 0, 1))).normalized() * .006
        k = len(points)
        points += [p - side, p + side, p + way + side * .2, p + way - side * .2]
        faces += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 1, k)]
    coarse(sheet("thatch", points, faces))


def rack():
    """Eight sides of pointed staves that lean outwards, the hay behind them: it shows how the loft is fed."""
    low, high = eight(1.58, 1.14, FLOOR + .06), eight(1.90, 1.46, RACK_TOP)
    d, stalks = random.Random(3), []
    for (a, b), (c, e) in zip(ring(low), ring(high)):
        beam("iron_forged", a, b, .045, .06, edge=.006)
        beam("oak_dark", c, e, .085, .085, edge=.01)
        n = max(2, round((b - a).length / .19))
        out = (b - a).cross(V((0, 0, 1))).normalized()
        for i in range(n):
            t = (i + .5) / n
            p, q = a.lerp(b, t), c.lerp(e, t)
            beam("oak", p, q, .038, .038, edge=.006)
            lathe("iron_forged", [(.022, 0), (.028, .015), (0, .075)], q + V((0, 0, .04)), sides=4)
        for i in range(int((b - a).length * 90)):
            t, u = d.random(), d.random() ** .7
            p = a.lerp(b, t).lerp(c.lerp(e, t), u * .93)
            stalks.append((p - out * .06, out))
    hay(stalks)
    # the heap inside: rows of an eight-cornered mound, a little uneven
    rows = [(1.40, .97, FLOOR), (1.64, 1.20, FLOOR + .24), (1.73, 1.29, RACK_TOP - .10), (1.45, 1.05, RACK_TOP + .10), (.6, .45, RACK_TOP + .28)]
    cuts, points, faces = 5, [], []
    for r, (a, b, z) in enumerate(rows):
        for p, q in ring(eight(a, b, z)):
            for i in range(cuts):
                wob = V((d.uniform(-1, 1), d.uniform(-1, 1), d.uniform(-1, 1))) * (.035 if r else 0)
                points.append(p.lerp(q, i / cuts) + wob)
    m = 8 * cuts
    for r in range(len(rows) - 1):
        faces += [(r * m + i, r * m + (i + 1) % m, (r + 1) * m + (i + 1) % m, (r + 1) * m + i) for i in range(m)]
    faces.append(tuple(range((len(rows) - 1) * m, len(rows) * m)))
    coarse(sheet("thatch", points, faces)).data.shade_flat()
    # posts at the corners up to the plate, with small pointed arches between them
    corners = eight(1.94, 1.50, 0)
    for p in corners:
        timber("oak_dark", (p.x, p.y, FLOOR - .04), (p.x, p.y, PLATE), .11, .11, .012, .1)
        for z in (FLOOR + .03, RACK_TOP):
            box("iron_forged", (.135, .135, .045), (p.x, p.y, z), edge=.004)
    for a, b in ring([V((p.x, p.y, PLATE)) for p in corners]):
        beam("oak_dark", a, b, .11, .11, edge=.012)
        way, long = (b - a).normalized(), (b - a).length
        for s, c in ((1, a), (-1, b)):
            brace((c.x + s * way.x * .05, c.y + s * way.y * .05, PLATE - .05), (s * way.x, s * way.y), long / 2 - .05, .24, .05, .05)


# ------------------------------------------------------------------------------------------------ the thatched cap

def coat(low, high, thick, seed, points_=3):
    """One coat of straw from the ring `low` up to the ring `high`: thick, its lower edge cut into points, hazel rods on it."""
    d = random.Random(seed)
    base, top = eight(*low), eight(*high)
    lean = V((0, 0, thick))
    for (a, b), (c, e) in zip(ring(base), ring(top)):
        n, rows = max(2, round((b - a).length / .16)), 6
        even = lambda i: 0 < i < n
        out = (b - a).cross(V((0, 0, 1))).normalized()

        def place(i, r):
            t, u = i / n, r / rows
            p = a.lerp(b, t).lerp(c.lerp(e, t), u)
            p += (lean + out * .02) * (1 - .35 * u) + V((0, 0, -.06 * math.sin(pi * u)))         # a soft hollow
            if r == 0:
                p += V((0, 0, -.09 * abs((i % points_) / points_ * 2 - 1) - d.uniform(0, .02)))
            if even(i):
                p += V((0, 0, d.uniform(-.018, .018))) + out * d.uniform(-.012, .012)
            return p
        grid = [place(i, r) for i in range(n + 1) for r in range(rows + 1)]
        w = rows + 1
        faces = [(i * w + r, (i + 1) * w + r, (i + 1) * w + r + 1, i * w + r + 1) for i in range(n) for r in range(rows)]
        uvs = [[((q // w) * .16 + seed, (q % w) * .22) for q in f] for f in faces]
        coarse(sheet("thatch", grid, faces, uv=uvs)).data.shade_flat()
        # the cut edge below and the boards behind it
        edge = [grid[i * w] for i in range(n + 1)]
        back = [a.lerp(b, i / n) + V((0, 0, -.05)) - out * .03 for i in range(n + 1)]
        coarse(sheet("thatch", edge + back, [(i, n + 1 + i, n + 2 + i, i + 1) for i in range(n)]))
        coarse(sheet("oak_dark", [a, b, e, c], [(3, 2, 1, 0)]))
        stalks = [(edge[i].lerp(edge[i + 1], d.random()) + V((0, 0, .02)), V((out.x * .4, out.y * .4, -1))) for i in range(n) for _ in range(5)]
        hay(stalks, seed + 1)
        # a rod of split hazel along the coat, held down with crossed pegs
        line = [place(i, 1) + V((0, 0, .035)) + out * .025 for i in range(n + 1)]
        coarse(sweep("oak_dark", line, circle(.014, 6)))
        for i in range(n):
            p, q = line[i], line[i + 1].lerp(place(i + 1, 2) + V((0, 0, .04)), .9)
            coarse(sweep("oak_dark", [p, q], circle(.010, 5)))
    # the hips: bound rolls of straw
    for p, q in zip(base, top):
        away = V((p.x, p.y, 0)).normalized() * .03
        middle = p.lerp(q, .5) + lean + away + V((0, 0, -.04))
        coarse(sweep("thatch", [p + lean * .9 + away, middle, q + lean * .7], circle(.055, 8)))
        for t in (.22, .5, .78):
            c = (p + lean * .9 + away).lerp(q + lean * .7, t) + V((0, 0, -.04 * math.sin(pi * t)))
            way = (q - p).normalized()
            tube("iron_forged", c - way * .018, c + way * .018, .064, .050, 12)


def gablet():
    """The hoist gable over the trough: a pointed door in the thatch, hay in it, a beam with its wheel and a bale on the rope."""
    y, wide, low, spring, sharp = -1.76, .90, 3.06, 3.46, 1.6
    line = [(-wide / 2, low)] + pointed(wide, spring, 10, sharp) + [(wide / 2, low)]
    top = tip(wide, spring, sharp)
    with placed((0, y, 0)):
        pointed_frame("oak_dark", wide, spring - low, .11, .14, (0, 0, low), X90, sharp=sharp, edge=.012)
        pointed_frame("iron_forged", wide + .23, spring - low, .025, .17, (0, 0, low), X90, sharp=sharp, edge=.004)
        box("oak_dark", (wide + .42, .24, .11), (0, 0, low - .02), edge=.015)
        plate("thatch", line, .06, (0, .30, 0), X90, edge=0)
        for x in (-.22, .22):       # the two halves of the door stand open
            s = 1 if x > 0 else -1
            with placed((s * wide / 2, -.07, low + .04), turned(0, 0, -s * 2.2)):
                for i in range(3):
                    box("oak", (.135, .04, .58 - .04 * i), (-s * (.075 + .14 * i), 0, .29 - .02 * i), edge=.006)
                for z in (.12, .44):
                    box("iron_forged", (.40, .016, .045), (-s * .22, -.028, z), edge=.003)
    d = random.Random(12)
    hay([(V((d.uniform(-.40, .40), y + d.uniform(.02, .2), low + d.uniform(.02, .34) ** 1.0)), V((0, -1, -.3))) for _ in range(340)], 13)
    # its little roof: two pointed cheeks of straw that run back into the cap
    out = [(x, z) for x, z in outward(pointed(wide, spring, 10, sharp), .20)]
    out = [(-wide / 2 - .24, spring - .16)] + out + [(wide / 2 + .24, spring - .16)]
    under = [(-wide / 2 - .14, spring - .16)] + outward(pointed(wide, spring, 10, sharp), .09) + [(wide / 2 + .14, spring - .16)]
    n = len(out)
    ys = [y - .14, y + .30, y + .75, y + 1.15]
    points = [V((x, q, z + (d.uniform(-.014, .014) if 0 < k < 3 else 0))) for k, q in enumerate(ys) for x, z in out]
    faces = [(k * n + i + 1, k * n + i, (k + 1) * n + i, (k + 1) * n + i + 1) for k in range(len(ys) - 1) for i in range(n - 1)]
    coarse(sheet("thatch", points, faces)).data.shade_flat()
    rim = [V((x, ys[0], z)) for x, z in out] + [V((x, ys[0], z)) for x, z in under]
    coarse(sheet("thatch", rim, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]))
    for q in (ys[0] + .03, ys[0] + .30):
        coarse(sweep("oak_dark", [V((x, q, z + .02)) for x, z in out], circle(.016, 6)))
    lathe("iron_forged", [(.045, 0), (.02, .06), (.012, .16), (.032, .20), (0, .30)], (0, y - .09, top + .14), sides=10)
    # the hoist
    z = top + .05
    beam("oak_dark", (0, y + .5, z), (0, -2.42, z), .12, .13, edge=.012)
    beam("iron_forged", (0, y - .02, z - .42), (0, -2.22, z - .07), .035, .035, edge=.004)
    with placed((0, -2.33, z - .17)):
        gear("bronze", 24, .010, .05, (0, 0, 0), Y90, spokes=6, bore=.022)
        for s in (-1, 1):
            box("iron_forged", (.014, .06, .22), (s * .045, 0, .06), edge=.003)
        rod("steel", (-.07, 0, 0), (.07, 0, 0), .018, 10)
    rod("rope", (0, -2.45, z - .17), (0, -2.45, 3.02), .012, 8)
    with placed((0, -2.45, 2.66), turned(0, 0, .35)):
        box("thatch", (.46, .34, .30), (0, 0, 0), edge=.07)
        for x in (-.12, .12):
            box("rope", (.028, .356, .316), (x, 0, 0), edge=.012)
        for x in (-.12, .12):
            rod("rope", (x, 0, .15), (0, 0, .37), .010, 6)
        tube("iron_forged", (0, -.008, .39), (0, .008, .39), .036, .022, 14)


def lantern():
    """The louvred lantern that airs the hay, its little spire and the gear that turns as a vane."""
    a, b, z = .46, .40, 4.22
    box("oak_dark", (2 * a + .14, 2 * b + .14, .10), (0, 0, z + .01), edge=.02)
    for x in (-a, a):
        for y in (-b, b):
            box("oak", (.075, .075, .36), (x, y, z + .23), edge=.01)
    for wide, turn, off in ((2 * a - .07, X90, (0, -b, 0)), (2 * a - .07, X90, (0, b, 0)),
                            (2 * b - .07, turned(0, 0, pi / 2) @ X90, (-a, 0, 0)), (2 * b - .07, turned(0, 0, pi / 2) @ X90, (a, 0, 0))):
        with placed((off[0], off[1], z + .05), turn):
            for t in (-1, 1):       # two lancets a side
                pointed_frame("iron_forged", wide / 2 - .075, .05, .024, .03, (t * wide / 4, 0, 0), sharp=.8, edge=.003)
            for i in range(4):
                box("oak_dark", (wide, .016, .06), (0, .04 + .07 * i, -.02), turned(.7), edge=.003)
    with placed((0, 0, z + .42), turned(0, 0, pi / 4)):
        lathe("thatch", [(0, 0), (.76, 0), (.71, .05), (.41, .12), (.18, .21), (.07, .30), (0, .30)], sides=4)
    rod("iron_forged", (0, 0, z + .70), (0, 0, 4.95), .016, 8)
    gear("bronze", 16, .011, .022, (0, 0, 4.95), X90, spokes=4, bore=.02)


# ------------------------------------------------------------------------------------------------ what the shaft moves

def drive():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(4.5, BEARINGS)
    for x in BEARINGS:
        stand(x, 0, braced=True)
    for i, x in enumerate((-WHEEL, WHEEL)):     # the great chaff wheels, outside the tower
        s = -1 if x < 0 else 1
        with moving(f"wheel_{i + 1}", (x, 0, SHAFT), spin="x", ratio=-1.0):
            gear("iron_forged", 40, .036, .09, turn=Y90, spokes=6, bore=.05)
            tube("bronze", (s * .046, 0, 0), (s * .062, 0, 0), .56, .50, 64, .004)
            lathe("bronze", [(0, 0), (.15, 0), (.13, .06), (.075, .09), (0, .09)], (s * .045, 0, 0), towards((s, 0, 0)), sides=24)
            for k in range(4):
                with placed((s * .085, 0, 0), turned(k * pi / 2, 0, 0)):
                    # a curved knife on an arm
                    blade = [(.02, .13), (.09, .24), (.17, .40), (.19, .54), (.15, .66), (.07, .46), (0, .28), (-.035, .14)]
                    plate("steel", blade, .014, turn=turned(0, 0, pi / 2) @ X90, edge=.003)
                    for z in (.20, .34):
                        bolt((s * .007, .05, z), towards((s, 0, 0)), .03, "bronze")
        with placed((x + s * .20, 0, 0)):       # its pointed arch of iron, with a bead of bronze
            turn = turned(0, 0, pi / 2) @ X90
            pointed_frame("iron_forged", 1.66, 1.36, .075, .08, (0, 0, .06), turn, sharp=.82, edge=.008)
            pointed_frame("bronze", 1.66, 1.36, .018, .10, (0, 0, .06), turn, sharp=.82, edge=.003)
            for t in (-1, 1):
                lathe("stone_cut", [(0, 0), (.17, 0), (.14, .14), (0, .14)], (0, t * .87, 0), sides=8)
            top = .06 + tip(1.66, 1.36, .82)
            lathe("iron_forged", [(.05, 0), (.025, .06), (.014, .14), (.036, .19), (0, .30)], (0, 0, top + .05), sides=10)
            gear("bronze", 20, .014, .03, (0, 0, top - .30), turn, spokes=5, bore=.02)
            rod("iron_forged", (0, 0, top - .18), (0, 0, top + .02), .012, 8)
        straw_litter(x - .3, x + .3, -.6, .6, 260, z=.02, seed=20 + i)
    # the knife drum in the middle and the chute that feeds it from the loft
    with moving("drum", (0, 0, SHAFT), spin="x", ratio=-1.0):
        for x in (-.30, .30):
            gear("bronze", 30, .024, .045, (x, 0, 0), Y90, spokes=5, bore=.05)
        for k in range(5):
            with placed(turn=turned(k * 2 * pi / 5, 0, 0)):
                beam("steel", (-.28, -.05, .30), (.28, .05, .30), .02, .11, edge=.004)


def chute():
    """An oak funnel from the loft, iron bound, its pointed hood over the drum; the chaff falls into a basket below."""
    top, low, z1, z0 = (.55, .46), (.35, .30), BEAM + .08, 1.96
    for s in (-1, 1):
        for axis in (0, 1):
            def p(t, deep, z):
                return V((t, s * deep, z)) if axis == 0 else V((s * deep, t, z))
            w1, d1 = (top[0], top[1]) if axis == 0 else (top[1], top[0])
            w0, d0 = (low[0], low[1]) if axis == 0 else (low[1], low[0])
            for i in range(4):
                a, b = -1 + i / 2, -.5 + i / 2
                corners = [p(a * w0, d0, z0), p(b * w0, d0, z0), p(b * w1, d1, z1), p(a * w1, d1, z1)]
                inner = [c - p(0, .03, 0) + p(0, 0, 0) for c in corners]
                sheet("oak", corners + inner, [(0, 1, 2, 3), (7, 6, 5, 4), (1, 0, 4, 5), (0, 3, 7, 4), (2, 1, 5, 6)] if (s > 0) == (axis == 1)
                      else [(3, 2, 1, 0), (4, 5, 6, 7), (5, 4, 0, 1), (4, 7, 3, 0), (6, 5, 1, 2)], edge=.004)
            beam("iron_forged", p(-w0 - .02, d0 + .012, z0 + .02), p(w0 + .02, d0 + .012, z0 + .02), .02, .05, edge=.004)
    d = random.Random(31)
    hay([(V((d.uniform(-.32, .32), d.uniform(-.27, .27), d.uniform(2.09, 2.14))), V((0, 0, -1))) for _ in range(160)], 32)
    basket((0, 0, 0), .46, .50, "oak", rows=6, sides=18)
    d = random.Random(33)
    hay([(V((d.uniform(-.3, .3), d.uniform(-.3, .3), d.uniform(.42, .55))), V((0, 0, .5))) for _ in range(360)], 34)
    lathe("thatch", [(0, .40), (.40, .42), (.24, .52), (0, .58)], sides=12)


# ------------------------------------------------------------------------------------------------ the rest of the yard

def trough():
    """Along the south, filled by the belt."""
    y = -2.35
    for s in (-1, 1):
        box("oak", (5.0, .08, .42), (0, y + s * .3, .56), turned(-s * .22, 0, 0), edge=.012)
        box("oak_dark", (5.04, .10, .06), (0, y + s * .347, .77), edge=.012)
    box("oak_dark", (5.0, .52, .07), (0, y, .34), edge=.012)
    for x in (-2.5, -.85, .85, 2.5):
        box("oak_dark", (.12, .76, .1), (x, y, .29), edge=.012)
        for s in (-1, 1):
            box("oak_dark", (.1, .1, .3), (x, y + s * .28, .15), edge=.012)
        box("iron_forged", (.05, .76, .04), (x, y, .81), edge=.006)
    for x in (-2.55, 2.55):         # pointed end boards with a little bronze wheel
        with placed((x, y, .30), turned(0, 0, pi / 2) @ X90):
            plate("oak_dark", [(-.38, 0), (.38, 0)] + pointed(.76, .48, 8)[::-1], .08, edge=.012)
            for s in (-1, 1):
                gear("bronze", 16, .012, .02, (0, .66, s * .05), spokes=4, bore=.015)
    straw_litter(-2.4, 2.4, y - .2, y + .2, 500, z=.42, seed=8)


def ladder():
    for x in (.75, 1.17):
        beam("oak_dark", (x, 2.02, 0), (x, 1.50, FLOOR + .30), .06, .09, edge=.01)
    for i in range(1, 10):
        t = i * .275 / (FLOOR + .30)
        rod("oak", (.75, 2.02 - .52 * t, t * (FLOOR + .30)), (1.17, 2.02 - .52 * t, t * (FLOOR + .30)), .022, 8)


def things():
    for x, y in ((-3.3, 2.4), (-2.6, 2.9)):
        bucket(x, y)
    for x, y, z in ((3.1, 2.2, .24), (3.62, 2.72, .24), (3.35, 2.45, .70)):      # bales, tied with rope
        with placed((x, y, z), turned(0, 0, (x - 3) * .4)):
            box("thatch", (.8, .5, .46), edge=.08)
            for q in (-.2, .2):
                box("rope", (.03, .515, .475), (q, 0, 0), edge=.015)
    straw_litter(-4.1, 4.1, -4.1, 4.1, 1300, seed=3)
    box("earth", (8.7, 8.7, .03), (0, 0, -.008), edge=0)


def marks_():
    mark("slot_drive", (-3.4, 0, SHAFT))
    mark("slot_mount", (PX, -PY - .12, 1.55))
    mark("slot_key_part", (-1.50, -PY - .42, 1.85))


def make():
    fence()
    frame()
    rack()
    coat(LOWER[0], LOWER[1], .17, 41)
    coat(UPPER[0], UPPER[1], .15, 57)
    gablet()
    lantern()
    drive()
    chute()
    trough()
    ladder()
    heart((-PX, -PY - .105, 1.85), pi / 2)
    things()
    marks_()
    belt_in("belt_in_1", 0, -4.5, 1.75)
    belt_out("belt_out_1", -2.5, 4.5, 1.75)
    belt_out("belt_out_2", 2.5, 4.5, 1.75)
    # the openings, as content/data has them, and where goods go out of and come into sight
    mark("port_belt_in_1", (0, -4.5, 1.0))
    mark("way_in_1_1", (0, -2.75, 1.0))
    mark("port_belt_out_1", (-2.5, 4.5, 1.0))
    mark("way_out_1_1", (-2.5, 2.75, 1.0))
    mark("port_belt_out_2", (2.5, 4.5, 1.0))
    mark("way_out_2_1", (2.5, 2.75, 1.0))
