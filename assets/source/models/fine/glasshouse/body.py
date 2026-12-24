"""The Glasshouse, 12 x 16 m, 8 high, stage 3. x east, y north, z up.

A brick wall to the knee, over it an oak frame with walls and roof of clear panes in lead. Four raised beds, a path between
them. Seed and what feeds it come in on two belts through hatches in the south, the harvest leaves on the belt in the north.
Drive: the shaft runs from side to side at breast height. In the middle a bevel pinion turns the upright spindle of a wide
paddle fan under the ridge, a third as fast. In the east a leather belt runs up to a counter shaft; its pinion turns the
wheels of two endless ropes, one for each half of the house. A peg on the rope carries the watering boom along, up the bed on
one strand and back on the other, sixty turns of the shaft for one round.
Water: the pipe fills an open gutter that hangs along the house, and each boom drinks from it with a siphon.
States: `bare` raked soil, `sprouting` small leaves, `grown` tall plants with ripe heads and vines up the walls.
"""
import math
import random

from mathutils import Vector as V

from blast_works.thrift import diet
from hearth.drive import bevel
from parts.house import *
from parts.machine import *
from power.common import pipe, pipe_end

STATES = ("bare", "sprouting", "grown")
SAME = {"steel": "iron_forged", "bronze": "iron_forged", "brass": "iron_forged", "iron_cast": "iron_forged", "copper": "iron_forged",
        "copper_old": "iron_forged", "oak_dark": "oak", "leather": "oak", "rope": "straw", "tile_clay": "brick_laid", "glass": "glass_clear",
        "fire": "straw", "slate": "stone_cut", "linen": "straw"}

X, Y = 5.60, 7.35                       # half the frame
WALL, SILL, EAVES, RIDGE = .75, .83, 3.60, 7.28
PITCH = math.atan2(RIDGE - EAVES, X)
FRAMES = tuple(-Y + 2 * Y * i / 5 for i in range(6))
ROWS = (0, .42, .76, .955)              # panes up the slope, as shares of it
VENTS = ((-1, 1), (-1, 3))              # slope, bay
GABLE = (-X, -4.15, -1.85, -.80, .80, 1.85, 4.15, X)
HATCH = .62                             # half its width

FLOOR = .10
BED_X, BED_Y, SOIL = (1.15, 4.95), (.78, 5.90), .52

COUNTER = 3.25                          # height of the counter shaft and of the rope wheels
INNER, WHEEL = .42, .20                 # y of the inner rope wheels, their radius
TURNS = 60                              # of the shaft, for one round of the rope
SPEED = 2 * math.pi * WHEEL / 6         # metres of rope to a turn
OUTER = INNER + (TURNS * SPEED - 2 * math.pi * WHEEL) / 2
ROPE_X, RAIL, GUTTER, BOOM = 4.30, 4.62, -4.15, 2.88


def ring_way(side, u):
    """(y, z) of the peg on the rope of the north (1) or the south (-1) half after u rounds. The upper strand runs south."""
    s, straight, bow = (u % 1) * TURNS * SPEED, OUTER - INNER, pi * WHEEL
    low, high = (INNER, OUTER) if side > 0 else (-OUTER, -INNER)
    if s < straight:                    # south on the upper strand
        return high - s, COUNTER + WHEEL
    s -= straight
    if s < bow:
        a = s / WHEEL
        return low - WHEEL * math.sin(a), COUNTER + WHEEL * math.cos(a)
    s -= bow
    if s < straight:
        return low + s, COUNTER - WHEEL
    a = (s - straight) / WHEEL
    return high + WHEEL * math.sin(a), COUNTER - WHEEL * math.cos(a)


def slope(side, u, y, up=0.0):
    """A point on the roof, u from the eaves to the ridge, `up` out of it."""
    return V((side * (X * (1 - u) + up * math.sin(PITCH)), y, EAVES + (RIDGE - EAVES) * u + up * math.cos(PITCH)))


def lead(a, b):
    rod("lead", a, b, .009, 4, edge=0)


SAME["lead"] = "iron_forged"


def pane(corners, across=1, up=1):
    """One sheet of glass with leads. corners: low left, low right, high right, high left."""
    a, b, c, d = map(V, corners)
    if (b - a).cross(d - a).dot((a + c) / 2 - V((0, 0, 3))) < 0:        # its front looks out of the house
        a, b, c, d = b, a, d, c
    u, w = (across // 2 + .5) / across, (up // 2 + .5) / up     # a point clear of the leads: in its corners a pane counts as hidden
    middle = a.lerp(b, u).lerp(d.lerp(c, u), w)
    coarse(sheet("glass_clear", [a, b, c, d, middle], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]))
    for i in range(1, across):
        lead(a.lerp(b, i / across), d.lerp(c, i / across))
    for i in range(1, up):
        lead(a.lerp(d, i / up), b.lerp(c, i / up))


# ------------------------------------------------------------------------------------------------ the house

def walls():
    paving(-X - .22, X + .22, -Y - .22, Y + .22, top=FLOOR, size=1.0, seed=14)
    for x in (-X, X):
        flat_wall("brick_laid", 2 * Y - .24, WALL - FLOOR, .24, .108, .33, (x, 0, FLOOR), turned(0, 0, pi / 2))
        box("stone_cut", (.34, 2 * Y + .34, SILL - WALL), (x, 0, (SILL + WALL) / 2), edge=.014, rounds=1)
        for y in FRAMES:
            post(x, y, SILL, EAVES, .15, stone=0, iron=False)
        tie("oak", (x, -Y - .1, EAVES), (x, Y + .1, EAVES), .16, .16, pegs=False)
        side = 1 if x > 0 else -1
        for i, (a, b) in enumerate(zip(FRAMES, FRAMES[1:])):
            a, b = a + .075, b - .075
            if i == 2:                  # the bay of the shaft: a panel of boards with an iron plate round the opening
                for q in (-.42, .42):
                    beam("oak", (x, q, SILL), (x, q, EAVES - .08), .09, .10, edge=.006)
                beam("oak", (x, -.42, 2.0), (x, .42, 2.0), .09, .10, edge=.006)
                for q in range(6):
                    y = -.31 + .124 * q
                    low = 1.63 if abs(y) < .1 else SILL
                    box("oak", (.05, .12, 1.95 - low), (x, y, (low + 1.95) / 2), edge=.004)
                    if low > 1:
                        box("oak", (.05, .12, 1.37 - SILL), (x, y, (SILL + 1.37) / 2), edge=.004)
                tube("iron_forged", (x + side * .025, 0, SHAFT), (x + side * .045, 0, SHAFT), .24, .10, 20)
                pane(((x, a, SILL), (x, -.42, SILL), (x, -.42, EAVES), (x, a, EAVES)), 2, 5)
                pane(((x, .42, SILL), (x, b, SILL), (x, b, EAVES), (x, .42, EAVES)), 2, 5)
                pane(((x, -.42, 2.0), (x, .42, 2.0), (x, .42, EAVES), (x, -.42, EAVES)), 2, 3)
                continue
            with placed((x, (a + b) / 2, 0), turned(0, 0, pi / 2) @ X90):
                pointed_frame_flat("oak", b - a, SILL, EAVES - 1.55, .07, .07, 0, .62)
            pane(((x, a, SILL), (x, b, SILL), (x, b, EAVES), (x, a, EAVES)), 5, 5)


def gable(y):
    south = y < 0
    top = lambda x: EAVES + (X - abs(x)) * math.tan(PITCH)
    for s in (-1, 1):                   # the wall, lower under the hatches
        middle, wide = s * (X + .80) / 2, X - .80
        flat_wall("brick_laid", wide, WALL - FLOOR, .24, .108, .33, (middle, y, FLOOR),
                  keep=(lambda x, z, m=middle: abs(abs(x + m) - 3) > HATCH or z < .42) if south else None)
        for a, b in (((.80, 3 - HATCH), (3 + HATCH, X)) if south else ((.80, X),)):
            box("stone_cut", (b - a, .34, SILL - WALL), (s * (a + b) / 2, y, (SILL + WALL) / 2), edge=.014, rounds=1)
        if south:
            box("stone_cut", (2 * HATCH, .30, .06), (s * 3, y, .55), edge=.012, rounds=1)
            for q in (-HATCH, HATCH):
                beam("oak", (s * 3 + q, y, .58), (s * 3 + q, y, 1.75), .10, .12, edge=.006)
            beam("oak", (s * 3 - HATCH - .05, y, 1.75), (s * 3 + HATCH + .05, y, 1.75), .10, .14, edge=.006)
    for x in GABLE[1:-1]:
        post(x, y, FLOOR if abs(x) < 1 else SILL, top(x) - .06, .14, stone=0, iron=False)
    tie("oak", (-X, y, EAVES), (X, y, EAVES), .16, .18, pegs=False)
    for a, b in zip(GABLE, GABLE[1:]):
        if a < 0 < b:                   # the doorway
            pane(((a, y, 2.55), (b, y, 2.55), (b, y, EAVES), (a, y, EAVES)), 3, 2)
            beam("oak", (a, y, 2.55), (b, y, 2.55), .10, .12, edge=.006)
        elif south and abs(abs(a + b) / 2 - 3) < .1:
            for p, q in ((a, (a + b) / 2 - HATCH), ((a + b) / 2 + HATCH, b)):
                pane(((p, y, SILL), (q, y, SILL), (q, y, 1.75), (p, y, 1.75)), 1, 2)
            pane(((a, y, 1.75), (b, y, 1.75), (b, y, EAVES), (a, y, EAVES)), 4, 4)
        else:
            n = max(2, round((b - a) / .55))
            pane(((a, y, SILL), (b, y, SILL), (b, y, EAVES), (a, y, EAVES)), n, 5)
        pane(((a, y, EAVES), (b, y, EAVES), (b, y, top(b)), (a, y, top(a))), max(2, round((b - a) / .7)), 1)
        for z in (4.5, 5.4, 6.3):       # leads across, as far as the roof lets them
            half = X - (z - EAVES) / math.tan(PITCH)
            p, q = max(a, -half), min(b, half)
            if q - p > .1:
                lead((p, y, z), (q, y, z))
    with placed((0, y, 0), X90):
        pointed_frame_flat("oak", 1.46, FLOOR, 1.75, .10, .10, 0, .62)
    if south:                           # a rosette where the pipe comes in
        tube("iron_forged", (-3, y - .03, 2.5), (-3, y + .03, 2.5), .29, .19, 20)


def roof():
    for s in (-1, 1):
        for y in FRAMES:
            beam("oak", slope(s, -.02, y, -.05), slope(s, 1, y, -.05), .11, .15, edge=.008)
        for i, (a, b) in enumerate(zip(FRAMES, FRAMES[1:])):
            ys = [a + (b - a) * k / 4 for k in range(5)]
            for y in ys[1:-1]:
                beam("oak", slope(s, 0, y, -.01), slope(s, .985, y, -.01), .045, .06, edge=0)
            for k in range(4):
                for u, w in zip(ROWS, ROWS[1:]):
                    if (s, i) in VENTS and k in (1, 2) and u == ROWS[2]:
                        continue
                    low = (slope(s, u, ys[k], .035), slope(s, u, ys[k + 1], .035))
                    high = (slope(s, w, ys[k + 1], .035), slope(s, w, ys[k], .035))
                    pane((*low, *high) if s > 0 else (low[1], low[0], high[1], high[0]), 1, 2 if u < ROWS[2] else 1)
            for u in ROWS[1:3]:
                lead(slope(s, u, a, .035), slope(s, u, b, .035))
        for u in (.42, .76):            # purlins
            beam("oak", slope(s, u, -Y - .1, -.10), slope(s, u, Y + .1, -.10), .11, .13, edge=.008)
    beam("oak", (0, -Y - .15, RIDGE), (0, Y + .15, RIDGE), .15, .20, edge=.012)
    half_round("tile_clay", (0, -Y - .16, RIDGE + .10), (0, Y + .16, RIDGE + .10), radius=.13, each=.49)
    for y in (-Y - .10, Y + .10):
        lathe("bronze", [(0, 0), (.09, .06), (.03, .16), (.06, .25), (0, .44)], (0, y, RIDGE + .20), sides=10)
    for y in FRAMES[1:-1]:              # ties, with a collar higher up
        beam("oak", (-X, y, EAVES), (X, y, EAVES), .14, .17, edge=.010)
        half = X - (5.15 - EAVES) / math.tan(PITCH) - .06
        beam("oak", (-half, y, 5.15), (half, y, 5.15), .11, .14, edge=.008)
        for x in (-half * .72, half * .72):
            rod("iron_forged", (x, y, EAVES + .05), (x, y, 5.12), .016, 6)
    for n, (s, i) in enumerate(VENTS):  # flaps for air
        y0, y1 = (FRAMES[i] + (FRAMES[i + 1] - FRAMES[i]) * k / 4 for k in (1, 3))
        hinge, foot = slope(s, ROWS[3], (y0 + y1) / 2, .075), slope(s, ROWS[2], 0, 0) - slope(s, ROWS[3], 0, 0)
        half, long = (y1 - y0) / 2 + .02, foot.length + .05
        with moving(f"vent_{n + 1}", hinge, turned(0, -PITCH), motion="open", axis="y", amplitude=32):
            for q in (-half, half):
                beam("oak", (0, q, 0), (-long, q, 0), .06, .045, edge=.004)
            for x in (0, -long):
                beam("oak", (x, -half, 0), (x, half, 0), .06, .045, edge=.004)
            pane(((-long, half, 0), (-long, -half, 0), (0, -half, 0), (0, half, 0)), 4, 2)


# ------------------------------------------------------------------------------------------------ the beds

def quarters():
    for s in (-1, 1):
        for t in (-1, 1):
            yield s, t


def beds():
    d = random.Random(21)
    for s, t in quarters():
        x0, x1 = sorted((s * BED_X[0], s * BED_X[1]))
        y0, y1 = sorted((t * BED_Y[0], t * BED_Y[1]))
        for k in range(2):
            z = FLOOR + .12 + .24 * k
            for x in (x0, x1):
                box("oak", (.07, y1 - y0, .225), (x, (y0 + y1) / 2, z), edge=.010, rounds=1)
            for y in (y0, y1):
                box("oak", (x1 - x0 + .07, .07, .225), ((x0 + x1) / 2, y, z), edge=.010, rounds=1)
        for x in (x0, x1):
            for y in (y0, (y0 + y1) / 2, y1):
                e = .06 if x == x1 else -.06
                box("oak", (.07, .10, .54), (x + e, y, FLOOR + .27), edge=.008, rounds=1)
        box("earth", (x1 - x0 - .07, y1 - y0 - .07, .36), ((x0 + x1) / 2, (y0 + y1) / 2, SOIL - .20), edge=0)
        for i in range(9):              # raked ridges
            x = x0 + .22 + (x1 - x0 - .44) * i / 8
            path = [(x + d.uniform(-.015, .015), y0 + .12 + (y1 - y0 - .24) * k / 6, SOIL - .02) for k in range(7)]
            sweep("earth", path, [(-.13, -.02), (.13, -.02), (.045, .055), (-.045, .055)])
    for x, y0, y1 in strings():
        for y in (y0, y1):
            rod("straw", (x, y, SILL + .02), (x, y, EAVES - .1), .006, 4, edge=0)
    for x in (-X + .17, X - .17):       # tubs for the vines
        for y in tubs():
            lathe("oak", [(0, FLOOR), (.13, FLOOR), (.17, FLOOR + .34), (.15, FLOOR + .34), (.14, FLOOR + .29), (0, FLOOR + .29)], (x - math.copysign(.12, x), y, 0), sides=12)
            lathe("iron_forged", [(.152, FLOOR + .20), (.160, FLOOR + .20), (.166, FLOOR + .24), (.158, FLOOR + .24)], (x - math.copysign(.12, x), y, 0), sides=12)


def tubs():
    return [y for y in (-5.88, -2.94, 2.94, 5.10)]


def strings():
    return [(x, y - .22, y + .22) for x in (-X + .22, X - .22) for y in tubs()]


def blade(points, faces, p, a, long, wide, high, droop):
    """A leaf in two faces, from p outwards in the direction a."""
    e, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
    n = len(points)
    mid, end = p + e * long * .5 + V((0, 0, high)), p + e * long + V((0, 0, high - droop))
    points += [p, mid + s * wide, mid - s * wide, end]
    faces += [(n, n + 1, n + 2), (n + 1, n + 3, n + 2)]


def places(d, across, along):
    for s, t in quarters():
        for i in range(across):
            for k in range(along):
                yield V((s * (BED_X[0] + .22 + (BED_X[1] - BED_X[0] - .44) * i / (across - 1) + d.uniform(-.04, .04)),
                         t * (BED_Y[0] + .24 + (BED_Y[1] - BED_Y[0] - .48) * k / (along - 1) + d.uniform(-.06, .06)), SOIL + .02))


def plants():
    with moving("states_mark", (0, -3, .05), states=" ".join(STATES)):
        box("earth", (.05, .05, .04))
    d = random.Random(5)
    with moving("sprouts", state="sprouting"):
        points, faces = [], []
        for p in places(d, 9, 13):
            for k in range(4):
                blade(points, faces, p, pi / 2 * k + d.uniform(-.4, .4), d.uniform(.08, .14), .028, d.uniform(.07, .13), .03)
        coarse(sheet("oak_green", points, faces))
    with moving("crop", state="grown"):
        points, faces, heads, sides_ = [], [], [], []
        for p in places(d, 9, 12):
            high = d.uniform(.95, 1.35)
            lean = V((d.uniform(-.06, .06), d.uniform(-.06, .06), high))
            for w in (V((.010, 0, 0)), V((0, .010, 0))):        # the stalk, two crossed strips
                n = len(points)
                points += [p - w, p + w, p + lean + w * .5, p + lean - w * .5]
                faces.append((n, n + 1, n + 2, n + 3))
            turn = d.random() * 6
            for k in range(8):
                q = p + lean * (.05 + .10 * k)
                blade(points, faces, q, turn + 2.4 * k, d.uniform(.22, .34) * (1 - .05 * k), .045, d.uniform(.08, .20), d.uniform(.02, .14))
            for k in range(4):          # ripe heads
                a, c = turn + 1.7 * k, p + lean
                c = c + V((.05 * math.cos(a), .05 * math.sin(a), .05 * k - .04))
                axis = V((.03 * math.cos(a), .03 * math.sin(a), .12))
                u = axis.orthogonal().normalized() * .020
                w = axis.normalized().cross(u)
                n = len(heads)
                heads += [c, c + axis * .45 + u, c + axis * .45 + w, c + axis * .45 - u, c + axis * .45 - w, c + axis]
                for i in range(4):
                    j = (i + 1) % 4
                    sides_ += [(n, n + 1 + j, n + 1 + i), (n + 5, n + 1 + i, n + 1 + j)]
        for x, y0, y1 in strings():     # vines up the wall
            for y in (y0, y1):
                z = FLOOR + .32
                while z < EAVES - .3:
                    c = V((x - math.copysign(.02, x), y + .03 * math.sin(z * 7), z))
                    for k in range(3):
                        blade(points, faces, c, (pi if x > 0 else 0) + d.uniform(-1.4, 1.4), d.uniform(.10, .18), .05, d.uniform(-.02, .05), .06)
                    z += .13
        coarse(sheet("oak_green", points, faces))
        coarse(sheet("straw", heads, sides_))


# ------------------------------------------------------------------------------------------------ the drive

def drive():
    bearings = (-5.15, -1.05, 1.05, 3.45, 5.15)
    pinion, wheel_, module = 12, 36, .017
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(6.0, bearings)
        bevel("bronze", pinion, wheel_, module, (0, 0, 0), (1, 0, 0), (0, 0, 1), bore=.046, hub=.075)
        lathe("oak", [(.046, -.05), (.066, -.05), (.067, 0), (.066, .05), (.046, .05)], (4.0, 0, 0), Y90, 24)
    for x in bearings:
        stand(x, FLOOR, braced=False)
    # spindle and fan
    with moving("fan", (0, 0, 0), spin="z", ratio=pinion / wheel_):
        bevel("bronze", wheel_, pinion, module, (0, 0, SHAFT), (0, 0, 1), (1, 0, 0), gap=True, bore=.030, hub=.070)
        rod("iron_forged", (0, 0, SHAFT + .075), (0, 0, 6.05), .030, 12)
        for z in (EAVES + .10, 5.15 + .09):
            lathe("iron_forged", [(.03, z), (.060, z), (.060, z + .05), (.03, z + .05)], sides=14)
        lathe("iron_forged", [(.03, 5.72), (.12, 5.74), (.12, 5.94), (.05, 6.05), (0, 6.09)], sides=16)
        for k in range(4):
            with placed((0, 0, 5.84), turned(0, 0, pi / 2 * k)):
                beam("iron_forged", (.10, 0, 0), (.62, 0, 0), .05, .016, edge=0)
                box("oak", (1.05, .26, .022), (.95, 0, .02), turned(math.radians(16)), edge=.006)
    for z, wide in ((EAVES, .13), (5.15, .11)):     # two beams along the house carry it
        for x in (-.15, .15):
            beam("oak", (x, FRAMES[2] + .07, z), (x, FRAMES[3] - .07, z), .11, wide, edge=.008)
        tube("iron_forged", (0, 0, z + .065), (0, 0, z + .095), .085, .033, 16)
        box("iron_forged", (.42, .06, .025), (0, .115, z + .078), edge=0)
        box("iron_forged", (.42, .06, .025), (0, -.115, z + .078), edge=0)
    # counter shaft: belt pulley, pinion of 14
    with moving("counter", (0, 0, COUNTER), spin="x", ratio=-1 / 3):
        rod("iron_forged", (3.86, 0, 0), (4.45, 0, 0), .022, 12)
        lathe("oak", [(.15, -.045), (.200, -.045), (.202, 0), (.200, .045), (.15, .045), (.15, -.045)], (4.0, 0, 0), Y90, 32)
        for k in range(2):
            with placed((4.0, 0, 0), turned(pi / 2 * k)):
                box("oak", (.05, .32, .06), edge=.006)
        gear("bronze", 14, .02, .05, (4.15, 0, 0), Y90, spokes=0, bore=.022)
    line = []                           # the leather belt round both pulleys
    lean = math.asin((.204 - .069) / (COUNTER - SHAFT))
    for z, r, a0, a1 in ((COUNTER, .204, -lean, pi + lean), (SHAFT, .069, pi + lean, 2 * pi - lean)):
        line += [(4.0, r * math.cos(a), z + r * math.sin(a)) for a in (a0 + (a1 - a0) * i / 16 for i in range(17))]
    points, faces, n = [], [], len(line)
    for x, y, z in line:
        points += [(x - .035, y, z), (x + .035, y, z)]
    for k in range(n):
        q = (k + 1) % n
        faces += [(2 * k, 2 * k + 1, 2 * q + 1, 2 * q)]
    m = len(points)                     # with an inside, a hair thinner
    points += [(x, y * .985, z) for x, y, z in points]
    faces += [tuple(m + i for i in f[::-1]) for f in faces]
    coarse(sheet("leather", points, faces))
    for t, half in ((1, "north"), (-1, "south")):
        rope_half(t, half)
    # what carries the wheels
    for x in (3.88, 4.44):
        beam("oak", (x, FRAMES[2] + .07, EAVES), (x, FRAMES[3] - .07, EAVES), .09, .13, edge=.008)
        plate("iron_forged", [(-.52, -.06), (.52, -.06), (.56, 0), (.50, .10), (-.50, .10), (-.56, 0)], .018, (x, 0, COUNTER), SIDE_, edge=0)
        for y in (-.47, .47):
            beam("iron_forged", (x, y, COUNTER + .08), (x, y, EAVES - .06), .05, .014, edge=0)


SIDE_ = turned(0, 0, pi / 2) @ X90      # x runs north, y up


def rope_half(t, half):
    for name, y in (("inner", INNER), ("outer", OUTER)):
        with moving(f"{name}_{half}", (0, t * y, COUNTER), spin="x", ratio=1 / 6):
            rod("iron_forged", (3.86 if name == "inner" else 4.12, 0, 0), (4.318, 0, 0), .018, 10)
            lathe("oak", [(.018, -.018), (WHEEL + .012, -.018), (WHEEL + .012, -.012), (WHEEL - .010, 0), (WHEEL + .012, .012), (WHEEL + .012, .018), (.018, .018)],
                  (ROPE_X, 0, 0), Y90, 24)
            for k in range(3):          # pale marks that show the turning
                a = 2 * pi * k / 3
                box("straw", (.040, .05, .05), (ROPE_X, .12 * math.cos(a), .12 * math.sin(a)), edge=0)
            if name == "inner":
                gear("bronze", 28, .02, .045, (4.15, 0, 0), Y90, spokes=5, bore=.018)
    path = [(ROPE_X, *ring_way(t, k / 60)) for k in range(60)]
    sweep("rope", path, circle(.010, 5), closed=True)
    # the outer wheel hangs from a beam between the last tie and the gable
    y = t * OUTER
    beam("oak", (4.16, t * (FRAMES[4] + .07), EAVES), (4.16, t * (Y - .07), EAVES), .10, .14, edge=.008)
    box("iron_forged", (.05, .10, .42), (4.14, y, COUNTER + .10), edge=0)
    # rails, one at each side, held from the outside
    for s in (-1, 1):
        x = s * RAIL
        low, high = sorted((t * .06, t * 6.72))
        box("iron_forged", (.022, high - low, .09), (x, (low + high) / 2, 3.12), edge=0)
        for q in (FRAMES[3], FRAMES[4]):
            beam("iron_forged", (x + s * .012, t * q, 3.12), (x + s * .11, t * q, 3.12), .04, .04, edge=0)
            beam("iron_forged", (x + s * .11, t * q, 3.10), (x + s * .11, t * q, EAVES - .07), .04, .02, edge=0)
    # the boom, where the peg stands at the start
    y, z = ring_way(t, 0)
    with moving(f"boom_{half}", (0, y, 0), boom=half):
        rod("copper", (-RAIL - .02, 0, BOOM), (RAIL + .02, 0, BOOM), .026, 10)
        for s in (-1, 1):
            for q in (-.13, .13):       # two small wheels on the rail, their fork inside it
                lathe("iron_forged", [(0, -.018), (.05, -.018), (.05, .018), (0, .018)], (s * RAIL, q, 3.165 + .051), Y90, 14)
                rod("iron_forged", (s * RAIL, q, 3.216), (s * (RAIL - .05), q, 3.216), .010, 6)
            plate("iron_forged", [(-.17, 3.25), (.17, 3.25), (.17, 3.18), (.04, BOOM - .04), (-.04, BOOM - .04), (-.17, 3.18)][::-1], .012, (s * (RAIL - .045), 0, 0), SIDE_, edge=0)
            if s < 0:                   # a stay; in the east the wheels are in its way
                rod("iron_forged", (s * (RAIL - .05), 0, 2.975), (s * 1.2, 0, BOOM + .015), .009, 6)
            for k in range(7):          # roses
                x = s * (1.35 + .54 * k)
                rod("copper", (x, 0, BOOM - .02), (x, 0, BOOM - .10), .010, 6)
                lathe("bronze", [(.012, -.09), (.045, -.13), (0, -.135)], (x, 0, BOOM), sides=8)
        for x in (ROPE_X + .045, ):     # the slot in which the peg goes up and down
            for q in (-.026, .026):
                box("iron_forged", (.012, .014, .60), (x, q, 3.19), edge=0)
            box("iron_forged", (.012, .066, .02), (x, 0, 3.49), edge=0)
        sweep("copper", [(GUTTER + .17, 0, BOOM), (GUTTER + .17, 0, 3.30), (GUTTER + .14, 0, 3.36), (GUTTER + .03, 0, 3.36), (GUTTER, 0, 3.30), (GUTTER, 0, 3.17)], circle(.018, 8))
    with moving(f"peg_{half}", (ROPE_X, y, z), peg=half):
        rod("iron_forged", (-.014, 0, 0), (.062, 0, 0), .011, 8)
        box("iron_forged", (.030, .055, .030), edge=0)


def water():
    pipe_end((-3, -8, 2.5), (0, -1, 0))
    pipe([(-3, -7.86, 2.5), (-3, -7.18, 2.5)], sides=20)
    pipe([(-3, -7.20, 2.5), (-3, -6.98, 2.5), (-3, -6.98, 3.42), (GUTTER, -6.98, 3.42), (GUTTER, -6.98, 3.27)], bend=.14, sides=14, radius=.075)
    lathe("copper", [(.20, -.03), (.212, -.03), (.212, .01), (.085, .09), (.076, .09)], (-3, -7.18, 2.5), towards((0, 1, 0)), sides=16)
    out, inner = [(-.11, .20), (-.09, .02), (.09, .02), (.11, .20)], [(.095, .20), (.078, .035), (-.078, .035), (-.095, .20)]
    plate("copper", (out + inner)[::-1], 13.9, (GUTTER, -.12, 3.06), X90, edge=0)
    for y in (-7.06, 6.82):
        plate("copper", out[::-1], .012, (GUTTER, y, 3.06), X90, edge=0)
    for y in FRAMES[1:-1]:              # hooks on its outer side
        beam("iron_forged", (GUTTER - .13, y, 3.06), (GUTTER - .13, y, EAVES - .07), .035, .014, edge=0)
        beam("iron_forged", (GUTTER - .13, y, 3.068), (GUTTER + .10, y, 3.068), .035, .014, edge=0)


def warmth():
    x, y = 4.85, 6.70                   # a stove in the north-east corner
    flat_wall("brick_laid", .90, 1.05, .12, .108, .3, (x, y - .32, FLOOR))
    for s in (-1, 1):
        flat_wall("brick_laid", .62, 1.05, .12, .108, .3, (x + s * .39, y + .02, FLOOR), turned(0, 0, pi / 2))
    box("stone_cut", (1.02, .84, .10), (x, y, 1.20), edge=.016, rounds=1)
    plate("iron_cast", [(-.22, 0)] + pointed(.44, .25, 6, .8) + [(.22, 0)], .04, (x, y - .39, .26), X90, edge=.006)
    tube("iron_cast", (x, y + .15, 1.24), (x, y + .15, 5.0), .11, .09, 16)
    lathe("iron_cast", [(.11, 0), (.24, .09), (.02, .24), (0, .25)], (x, y + .15, 5.0), sides=16)
    u = 1 - x / X
    lathe("iron_forged", [(.112, 0), (.20, 0), (.20, .02), (.112, .06)], slope(1, u, y + .15, .04), turned(0, PITCH), sides=16)
    for k in range(6):                  # split wood beside it
        rod("oak", (3.55, 6.62 + (k % 3) * .18, .19 + (k // 3) * .15), (4.10, 6.62 + (k % 3) * .18, .19 + (k // 3) * .15), .08, 7)


def goods():
    for i, x in enumerate((-3, 3)):
        belt_in(f"belt_in_{i + 1}", x, -8.0, 1.25)
        with placed((x, -6.215, 0)):     # a potting trough takes what falls off the belt
            for s in (-1, 1):
                box("oak", (.05, .60, .30), (s * .52, 0, .78), edge=.008)
                box("oak", (1.09, .05, .30), (0, s * .30, .78), edge=.008)
                for q in (-1, 1):
                    beam("oak", (s * .46, q * .24, FLOOR), (s * .46, q * .24, .66), .08, edge=.006)
            box("oak", (1.04, .58, .04), (0, 0, .66), edge=0)
            box("earth", (.98, .54, .12), (0, 0, .74), edge=.02)
        mark(f"port_belt_in_{i + 1}", (x, -8, 1.0))
        mark(f"way_in_{i + 1}_1", (x, -6.75, 1.0), wait=1)
        mark(f"way_in_{i + 1}_2", (x, -6.215, .84), at=.1)
    belt_out("belt_out_1", 0, 8.0, 1.65)
    with placed((0, 5.75, 0)):          # the table on which the harvest is bound
        box("oak", (1.0, .95, .05), (0, 0, .97), edge=.008)
        for a in (-1, 1):
            for b in (-1, 1):
                beam("oak", (a * .42, b * .40, FLOOR), (a * .42, b * .40, .95), .07, edge=.006)
        basket((-.22, -.22, .995), .17, .20)
    mark("port_belt_out_1", (0, 8, 1.0))
    mark("way_out_1_1", (0, 5.95, 1.0), at=.1)
    mark("port_pipe_in_1", (-3, -8, 2.5))
    mark("port_drive", (-6, 0, SHAFT))
    mark("port_drive_2", (6, 0, SHAFT))
    mark("smoke_1", (4.85, 6.85, 5.30))
    d = random.Random(8)
    for k in range(7):                  # clay pots by the door
        x, y = -.62 + .02 * k, -6.9 + .30 * k
        lathe("tile_clay", [(0, FLOOR), (.075, FLOOR), (.115, FLOOR + .18), (.13, FLOOR + .18), (.13, FLOOR + .22), (.10, FLOOR + .22), (.09, FLOOR + .16), (0, FLOOR + .16)],
              (x * (1 if k % 2 else -1) + d.uniform(-.03, .03), y, 0), sides=12)
    basket((.70, 4.6, FLOOR), .22, .28)
    crate((-.72, 4.35, FLOOR), (.46, .40, .32), .1, seed=4, lid=False)


def make():
    walls()
    gable(-Y)
    gable(Y)
    roof()
    beds()
    plants()
    drive()
    water()
    warmth()
    goods()
    diet(SAME, small=.25, thin=.006, grid=.5)
