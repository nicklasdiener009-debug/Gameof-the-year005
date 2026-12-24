"""The Waste-Heat Forge, 6 x 6 m, 6 high, stage 2. x east, y north, z up.

A brick hearth with its hood and stack stands in the north west. An iron flue runs through the hood and ends in open
collars at the west, east and north edge: a hot furnace may stand on any of these sides, and its heat comes in there.
Drive: one shaft from side to side. Four cams press down the tail of a hammer; when a cam slips off, the head falls on the
anvil in the north east. A bronze flywheel keeps the shaft even. Goods come in over two chutes in the south, are heated,
struck, and go over a short roller table to the belt in the north.
States: `alone` has a small fire, dark collars and shut flaps on the flue; `heated` a large fire, red collars and flaps
that stand open over glowing slits.
"""
from blast_works.thrift import diet
from parts.house import paving
from parts.machine import *

STATES = ("alone", "heated")
SAME = {"steel": "iron_forged", "iron_cast": "iron_forged", "brass": "bronze", "oak_dark": "oak", "leather": "oak",
        "brick_fire": "brick_laid", "copper_old": "bronze"}
HX, HY = -1.75, 1.75            # middle of the hearth
SOOT = [((HX, HY, 2.2), 1.3, .8), ((HX, HY, 5.7), .9, .9)]
FLOOR = .06
BEARINGS = (-2.765, .62, 2.765)
# the hammer: its pivot, the length of its tail, the top of the tail over the pivot, the cams
X = 1.5
PIVOT = V((X, .95, 1.42))
TAIL, ABOVE = .79, .045
CAM, THICK = .35, .035
HEAD = 1.15                     # from the pivot to the head
FLUE, PIPE = 3.42, .30          # height and radius of the flue
ENDS = ((-1, 0), (1, 0), (0, 1))        # the sides where it opens


def ring(surface, half, z0, high, course=.13, long=.3, thick=.16):
    """Square courses of single stones round the hearth's middle."""
    n = max(1, round(high / course))
    for k in range(n):
        z = z0 + high / n * (k + .5)
        h = half(z) if callable(half) else half
        for s in (-1, 1):
            flat_wall(surface, 2 * h, high / n, thick, high / n, long if k % 2 else long * 1.3, (HX, HY + s * (h - thick / 2), z - high / n / 2), edge=.01)
            flat_wall(surface, 2 * (h - thick), high / n, thick, high / n, long, (HX + s * (h - thick / 2), HY, z - high / n / 2), turned(0, 0, pi / 2), edge=.01)


def hood(z):
    return 1.06 - (z - 2.5) / 1.4 * .66


def hearth():
    ring("stone_cut", 1.14, 0, .28, course=.28, long=.45, thick=.3)
    ring("brick_laid", 1.09, .28, .74, thick=.24)
    ring("stone_cut", 1.16, 1.02, .14, course=.14, long=.5, thick=.6)
    box("brick_laid", (1.2, 1.2, .12), (HX, HY, 1.02), edge=.01)
    with placed((HX, HY - 1.09, .32)):          # ash door in the south
        pointed_stones("stone_cut", .5, .2, .12, .10, stones=4)
        plate("iron_forged", [(-.25, 0)] + pointed(.5, .2) + [(.25, 0)], .03, (0, .0, 0), X90)
        for z in (.08, .22):
            box("iron_forged", (.44, .02, .035), (0, -.022, z), edge=.003)
        rod("iron_forged", (.17, -.04, .15), (.17, -.075, .15), .018, sides=10)
    for k in range(9):                          # back wall in the west, two piers in the east
        box("brick_laid", (.30, 2.1, .12), (HX - .92, HY, 1.22 + .125 * k), edge=.012)
        for s in (-1, 1):
            box("stone_cut", (.30, .30, .12), (HX + .92, HY + s * .90, 1.22 + .125 * k), edge=.016)
    ring("stone_cut", 1.16, 2.29, .21, course=.21, long=.55, thick=.3)
    ring("brick_laid", hood, 2.5, 1.4, thick=.2)
    ring("stone_cut", .47, 3.9, .14, course=.14, thick=.18)
    ring("brick_laid", .37, 4.04, 1.62, long=.24, thick=.14)
    ring("stone_cut", .47, 5.66, .15, course=.15, thick=.18)
    ring("stone_cut", .40, 5.81, .10, course=.10, thick=.14)
    for z in (4.55, 5.2):
        ring("iron_forged", .39, z, .07, course=.07, long=1, thick=.03)


def flue():
    """Three arms from the hood to the edges, each with a riveted band, a bolted collar and what carries it."""
    r = PIPE
    for dx, dy in ENDS:
        out = V((dx, dy, 0))
        middle = V((HX, HY, FLUE))
        begin = hood(FLUE) - .12
        end = 3.0 - (middle.dot(out))
        side = V((-dy, dx, 0))
        a, b = middle + out * begin, middle + out * end
        tube("iron_forged", a, b - out * .03, r, r - .03, sides=32)
        long = end - begin
        for k in range(max(1, round(long / .95))):          # bands over the joints of the sheets
            t = begin + .20 + k * .95
            if t > end - .3:
                break
            p = middle + out * t
            tube("iron_forged", p - out * .045, p + out * .045, r + .014, r - .002, sides=32)
            for i in range(12):
                w = side * math.cos(2 * pi * i / 12) + V((0, 0, math.sin(2 * pi * i / 12)))
                rivet(p + w * (r + .012), towards(w), .015)
        tube("iron_forged", b - out * .09, b, .47, r - .03, sides=36)
        tube("iron_forged", b - out * .20, b - out * .09, r + .05, r - .002, sides=32)
        for i in range(10):
            w = side * math.cos(2 * pi * (i + .5) / 10) + V((0, 0, math.sin(2 * pi * (i + .5) / 10)))
            nut(b - out * .09 + w * .41, towards(-out), .034)
    # what carries the short arms: brackets on the walls below
    for x, y, dx, dy in ((HX - 1.06, HY, -1, 0), (HX, HY + 1.06, 0, 1)):
        for s in (-.17, .17):
            foot = V((x + s * dy, y + s * dx, 2.42))
            head = V((HX, HY, 0)) + V((dx, dy, 0)) * 1.12 + V((s * dy, s * dx, FLUE - math.sqrt(r * r - s * s) - .02))
            beam("iron_forged", foot, head, .045, .045, edge=.004)
    # the long arm rests on a trestle in the east
    for y in (HY - .62, HY + .62):
        box("stone_cut", (.32, .32, .16), (2.62, y, FLOOR + .06), edge=.02)
        beam("oak", (2.62, y, FLOOR + .13), (2.62, y, 3.16), .16, edge=.014)
        s = 1 if y < HY else -1
        beam("oak", (2.62, y + s * .02, 2.45), (2.62, y + s * .42, 2.99), .09, .10, edge=.008)
    beam("oak", (2.62, HY - .80, 3.07), (2.62, HY + .80, 3.07), .16, .10, edge=.012)
    for y in (HY - .62, HY + .62):
        nut((2.53, y, 3.07), towards((-1, 0, 0)), .03)
    sweep("iron_forged", [(2.62, HY - .345, 3.12)] + [(2.62, HY + .325 * math.cos(t), FLUE + .325 * math.sin(t)) for t in (pi - pi * i / 14 for i in range(15))] + [(2.62, HY + .345, 3.12)],
          rect(.012, .07), edge=0)


# places of the slits in the long arm: x, the angle round it
SLITS = tuple((x, a) for x in (-.585, .365, 1.315, 2.24) for a in (math.radians(-155), math.radians(-25)))


def flaps(open_):
    for x, a in SLITS:
        w = V((0, math.cos(a), math.sin(a)))
        up = V((0, -math.sin(a), math.cos(a)))
        up = up if up.z > 0 else -up
        p = V((x, HY, FLUE))
        turn = towards(w)
        hinge = p + w * (PIPE + .016) + up * .085
        if open_:
            way = (w * .95 + up * .3).normalized()
            c = hinge + way * .085
            normal = V((1, 0, 0)).cross(way)
            m = Matrix((V((1, 0, 0)), way, normal)).transposed().to_4x4()
            box("iron_forged", (.36, .17, .012), c, m, edge=0)
            m = Matrix((V((1, 0, 0)), up, V((1, 0, 0)).cross(up))).transposed().to_4x4()
            box("hot_red", (.30, .11, .02), p + w * (PIPE + .000), m, edge=0)
        else:
            m = Matrix((V((1, 0, 0)), up, V((1, 0, 0)).cross(up))).transposed().to_4x4()
            box("iron_forged", (.36, .17, .012), p + w * (PIPE + .018), m, edge=0)
        rod("iron_forged", hinge - V((.20, 0, 0)), hinge + V((.20, 0, 0)), .012, sides=6)


def collars(surface):
    for dx, dy in ENDS:
        out = V((dx, dy, 0))
        b = V((HX, HY, FLUE)) + out * (3.0 - V((HX, HY, 0)).dot(out))
        rod(surface, b - out * .12, b - out * .10, PIPE - .035, sides=24, edge=0)


def coal_bed(surface, radius, high, seed, count):
    lathe(surface, [(radius, 1.15), (radius * .75, 1.16 + high * .55), (radius * .35, 1.16 + high * .92), (0, 1.16 + high)], (HX + .05, HY, 0), sides=18)
    import random
    d = random.Random(seed)
    for i in range(count):
        a, r = d.uniform(0, 2 * pi), radius * d.uniform(.55, 1.25)
        s = d.uniform(.05, .09)
        z = 1.165 + max(0, high * (1 - (r / radius) ** 2)) * .8
        box("slate" if r > radius * .8 else surface, (s * 1.3, s, s), (HX + .05 + r * math.cos(a), HY + r * math.sin(a), z + s * .3), turned(d.random(), d.random(), d.random() * 6), edge=.008)


def looks():
    with moving("states_mark", (HX, HY, .6), states=" ".join(STATES)):
        box("brick_laid", (.1, .1, .1))
    with moving("look_alone", state="alone"):
        coal_bed("hot_red", .26, .09, 3, 26)
        flaps(False)
        collars("slate")
    with moving("look_heated", state="heated"):
        coal_bed("fire", .54, .26, 4, 40)
        flaps(True)
        collars("hot_red")


def drive():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(3.0, BEARINGS)
        gear("bronze", 44, .022, .11, (-.62, 0, 0), Y90, spokes=6, bore=.045)
        rod("iron_forged", (X - .10, 0, 0), (X + .10, 0, 0), .115, sides=20)
        for i in range(4):
            a = pi / 2 * i
            c, s = math.cos(a), math.sin(a)
            beam("iron_forged", (X, .09 * c, .09 * s), (X, (CAM - THICK) * c, (CAM - THICK) * s), .10, THICK * 2, edge=.008)
            rod("iron_forged", (X - .06, (CAM - THICK) * c, (CAM - THICK) * s), (X + .06, (CAM - THICK) * c, (CAM - THICK) * s), THICK, sides=14)
    for x in BEARINGS:
        stand(x, FLOOR, braced=True)


def hammer():
    y, z = PIVOT.y, PIVOT.z
    for s in (-1, 1):
        x = X + s * .30
        beam("oak", (x, y - .52, FLOOR + .06), (x, y + .52, FLOOR + .06), .16, .14, edge=.012)
        for q in (-.40, .40):
            beam("oak", (x, y + q, FLOOR + .12), (x, y + q * .22, z + .04), .13, edge=.012)
        box("oak", (.14, .32, .36), (x, y, z + .04), edge=.016)
        beam("oak", (x, y - .33, .62), (x, y + .33, .62), .09, .11, edge=.008)
        tube("bronze", (x - .078, y, z), (x + .078, y, z), .068, .044, sides=20)
        box("iron_forged", (.15, .335, .035), (x, y, z + .20), edge=.004)
        nut((x + s * .085, y, z), towards((s, 0, 0)), .06)
    beam("oak", (X - .30, y + .33, .36), (X + .30, y + .33, .36), .10, edge=.008)
    with moving("helve", PIVOT, lifts="helve"):
        rod("iron_forged", (-.375, 0, 0), (.375, 0, 0), .043, sides=18)
        beam("oak", (0, -TAIL + .02, ABOVE - .10), (0, HEAD + .16, ABOVE - .10), .17, .176, edge=.014)
        box("iron_forged", (.18, .24, .012), (0, -TAIL + .12, ABOVE - .006), edge=.002)      # what the cams rub on
        for q in (-.62, -.24, .24, .80):
            box("iron_forged", (.194, .06, .192), (0, q, ABOVE - .10 - (.002 if q > -.6 else .012)), edge=.004)
        box("iron_forged", (.24, .30, .34), (0, HEAD, ABOVE - .10), edge=.022)
        box("iron_forged", (.18, .22, .085), (0, HEAD, -.2755), edge=.014)
        plate("bronze", circle(.06, 20), .02, (0, HEAD + .155, ABOVE - .10), X90, edge=.004)


def anvil():
    y = PIVOT.y + HEAD
    lathe("oak", [(0, 0), (.36, 0), (.31, .66), (0, .66)], (X, y, 0), sides=14, edge=.02)
    for z, r in ((.14, .354), (.52, .328)):
        lathe("iron_forged", [(r, z - .03), (r + .012, z - .03), (r + .009, z + .03), (r - .003, z + .03)], (X, y, 0), sides=28)
    plate("iron_forged", [(-.26, .66), (.26, .66), (.17, .76), (.14, .84), (.30, .90), (.58, .95), (.30, .98), (-.34, .98), (-.34, .90), (-.14, .83), (-.17, .76)],
          .28, (X, y, 0), X90, edge=.014)
    box("hot_red", (.52, .10, .095), (X - .04, y, 1.052), edge=.014)
    # rollers from the anvil to the belt
    for q in (-.27, .27):
        beam("oak", (.45, y + q, .84), (1.13, y + q, .84), .08, .15, edge=.008)
        for x in (.56, 1.02):
            beam("oak", (x, y + q, FLOOR), (x, y + q, .78), .09, edge=.008)
    beam("oak", (.56, y - .27, .36), (.56, y + .27, .36), .07, edge=.006)
    for k in range(5):
        x = .51 + .137 * k
        rod("iron_forged", (x, y - .30, .93), (x, y + .30, .93), .055, sides=14)


def chutes():
    """What the belts bring drops into iron chutes, which the smith empties under the shaft."""
    for x in (-X, X):
        with placed((x, 0, 0)):
            low, high = V((0, -.66, .46)), V((0, -1.36, .93))
            way = (high - low).normalized()
            for s in (-1, 1):
                plate("iron_forged", [(-1.38, .99), (-1.38, .80), (-.98, .40), (-.52, .30), (-.52, .56), (-.72, .70), (-1.20, 1.10)], .016, (s * .30, 0, 0), turned(0, 0, pi / 2) @ X90, edge=0)
                for k in range(5):
                    p = V((s * .309, -1.26 + k * .16, .86 - k * .095))
                    rivet(p, towards((s, 0, 0)), .014)
                for y in (-1.20, -.60):
                    beam("iron_forged", (s * .27, y, FLOOR), (s * .27, y, .66 if y < -1 else .34), .045, edge=.004)
            plate("iron_forged", [(-1.38, .80), (-.98, .40), (-.52, .30), (-.52, .285), (-.985, .385), (-1.38, .78)], .59, (0, 0, 0), turned(0, 0, pi / 2) @ X90, edge=0)
            box("iron_forged", (.60, .016, .26), (0, -.52, .43), edge=0)
            for k in range(5):
                box("iron_forged" if k % 2 else "slate", (.40, .055, .05), (.02 * (k % 3 - 1), -.90 + .075 * k, .43 - .012 * k), turned(0, 0, .12 * (k % 3 - 1)), edge=.006)


def trough():
    """Water between the posts of the trestle, and tongs on a rail over it."""
    x, y = 2.62, HY
    for s in (-1, 1):
        box("oak", (.05, .92, .34), (x + s * .19, y, FLOOR + .22), edge=.010)
        box("oak", (.33, .05, .34), (x, y + s * .435, FLOOR + .22), edge=.010)
        box("iron_forged", (.445, .04, .30), (x, y + s * .30, FLOOR + .22), edge=.003)
    box("oak", (.33, .82, .04), (x, y, FLOOR + .07), edge=.004)
    box("slate", (.32, .82, .02), (x, y, FLOOR + .33), edge=0)
    beam("iron_forged", (x - .10, y - .54, 1.62), (x - .10, y + .54, 1.62), .04, edge=.004)
    for k in range(5):
        q = y - .36 + .18 * k
        for w in (-1, 1):
            sweep("iron_forged", [(x - .125, q + w * .02, 1.70), (x - .13, q + w * .028, 1.35), (x - .13, q, 1.02), (x - .13, q - w * .035, .95), (x - .13, q - w * .012, .86)], .011, round_=0)
        rod("iron_forged", (x - .150, q, 1.02), (x - .110, q, 1.02), .018, sides=10)


def make():
    paving(-2.95, 2.95, -1.45, 2.95, top=FLOOR, size=.62, seed=8, border=.26)
    hearth()
    flue()
    looks()
    drive()
    hammer()
    anvil()
    chutes()
    trough()
    belt_in("belt_in_1", -X, -3.0, 1.45)
    belt_in("belt_in_2", X, -3.0, 1.45)
    belt_out("belt_out_1", 0, 3.0, 1.25)
    for i, x in enumerate((-X, X)):
        mark(f"port_belt_in_{i + 1}", (x, -3.0, 1.0))
        mark(f"way_in_{i + 1}_1", (x, -1.55, 1.0), wait=1)
        mark(f"way_in_{i + 1}_2", (x, -.85, .45), at=.1)
    mark("port_belt_out_1", (0, 3.0, 1.0))
    mark("way_out_1_1", (0, 2.05, 1.0), at=.1, hot=.6)
    mark("port_drive", (-3.0, 0, SHAFT))
    mark("port_drive_2", (3.0, 0, SHAFT))
    mark("fire_1", (HX + .05, HY, 1.55))
    mark("smoke_1", (HX, HY, 5.95))
    mark("sparks_1", (X, PIVOT.y + HEAD, 1.10), size=.7, per=96, at=.73)
    diet(SAME, small=.2, thin=.004, grid=.35)
