"""Grand Workshop, ROUGH CONCEPT: three gabled bays, the wheel window that is a gear, one line shaft, four tools,
crane and round table. No moves, no clash checks.

Changed from the design: the wheel window stands in the middle gable of the SOUTH front, where the player sees it,
with open framing behind so that it is seen from inside too.
"""
from workshops.shared import *
from workshops.portal import lifted_shaft
from parts import belt_straight
from parts.shared import peg, timber

LINE = 4.4
FRONT_Y = -6.6
BAYS = ((-11.0, -3.8, 5.9, 8.7), (-3.8, 3.8, 6.9, 10.0), (3.8, 11.0, 5.9, 8.7))      # from, to, eaves, ridge
TOOLS = (-8.5, -3.0, 3.0, 8.5)
AT = -2.4                    # y of the four tools


def slope(a, b, y0, y1):
    """One side of a roof: courses of tiles from the eave a (x, z) up to the ridge b."""
    a, b = V((a[0], 0, a[1])), V((b[0], 0, b[1]))
    up = (b - a).normalized()
    n = up.cross(V((0, 1, 0))).normalized()
    if n.z < 0:
        n = -n
    count = 12
    for i in range(count):
        p, q = a.lerp(b, i / count), a.lerp(b, (i + 1.12) / count)
        pts = []
        for y in (y0, y1):
            for v in (p + n * .09, q + n * .04, q, p + n * .03):
                pts.append((v.x, y, v.z))
        finish(raw(pts, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]), "tile_laid", None, .008, rounds=1, grain=1)


def house():
    for x0, x1, eave, ridge in BAYS:
        mid = (x0 + x1) / 2
        for x in (x0 + .02, x1 - .02):
            slope((x, eave), (mid, ridge), -6.85, 7.9)
        timber("oak_dark", (mid, -6.95, ridge + .02), (mid, 7.95, ridge + .02), .18, .14, .02)
        for y in (FRONT_Y, -2.2, 2.6, 7.6):            # trusses
            timber("oak", (x0, y, eave - .1), (x1, y, eave - .1), .22, .30, .03)
            for x in (x0, x1):
                timber("oak", (x, y, eave - .05), (mid, y, ridge - .1), .18, .22, .03)
            if y != FRONT_Y or x0 != -3.8:
                timber("oak", (mid, y, eave), (mid, y, ridge - .15), .18, .18, .025)
                for s in (-1, 1):
                    timber("oak", (mid, y, eave + .15), (mid + s * (x1 - x0) * .25, y, (eave + ridge) / 2 - .1), .14, .14, .02)
    for x in (-10.75, -5.75, 0, 5.75, 10.75):           # piers and posts
        wide = .55 if abs(x) > 10 else .45
        for y in (FRONT_Y, -2.2, 2.6, 7.6):
            if (x == 0 and y != FRONT_Y) or (abs(x) == 5.75 and y == -2.2):
                continue
            box("stone_cut", (wide, wide + .05, .9), (x, y, .45), edge=.04)
            timber("oak", (x, y, .9), (x, y, 5.85 if x else 3.0), .30, .30, .05)
    for a, b in ((-10.75, -5.75), (-5.75, 0), (0, 5.75), (5.75, 10.75)):       # four pointed arches of oak
        mid, wide = (a + b) / 2, b - a - .3
        line = pointed(wide, 2.5, 18, .68)
        sweep("oak", [(mid + x, FRONT_Y, z) for x, z in line], rect(.28, .30), edge=.02)
        sweep("oak_dark", [(mid + x * .93, FRONT_Y, z - .2) for x, z in line], rect(.12, .14), edge=.01)
        for s in (-1, 1):
            peg((mid + s * wide / 2, FRONT_Y - .16, 2.5), (0, -1, 0), .06, .05)
    timber("oak", (-10.9, FRONT_Y, 5.85), (10.9, FRONT_Y, 5.85), .34, .36, .05)
    for s in (-1, 1):                                    # brick ends with stone plinth, windows left open
        box("stone_cut", (.45, 14.2, 1.0), (s * 10.76, .5, .5), edge=.04)
        for y, long in ((-4.4, 2.0), (.2, 2.2), (5.1, 2.4)):
            box("brick_laid", (.30, long, 1.2), (s * 10.76, y, 1.6), edge=.02)
            box("stone_cut", (.40, long + .1, .14), (s * 10.76, y, 2.27), edge=.03)
            for d in (-long / 4, long / 4):              # pointed windows in brick frames
                line = pointed(long / 2 - .16, 4.3, 12, .9)
                half = long / 4 - .08
                sweep("brick_laid", [(s * 10.76, y + d - half, 2.3)] + [(s * 10.76, y + d + u, z) for u, z in line] + [(s * 10.76, y + d + half, 2.3)], rect(.16, .24), edge=.01)
    for x in range(-10, 11):                             # north wall, the way out open
        if abs(x) > 1:
            box("brick_laid", (1.0, .3, 3.4), (x, 7.75, 1.7), edge=.02)


def wheel_window():
    m, z = 3.6 / 72, 7.5
    y = FRONT_Y - .05
    with placed((0, y, z), X90):
        gear("bronze", 72, m, .14, spokes=0, bore=1.52, hub=1.62)
        lathe("stone_cut", [(1.93, -.10), (2.08, -.10), (2.08, .10), (1.93, .10), (1.93, -.10)], (0, 0, .14), sides=72)
        lathe("bronze", [(.10, -.12), (.34, -.12), (.34, .12), (.10, .12)], sides=36)
        lathe("iron_forged", [(1.02, -.04), (1.09, -.04), (1.09, .04), (1.02, .04), (1.02, -.04)], sides=60)
        for i in range(12):
            a = 2 * pi * i / 12
            d, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            rod("iron_forged", d * .3, d * 1.55, .045, 10)
            half = 1.05 * math.sin(pi / 12)
            arc = [d * (1.07 + .40 * math.sin(pi * k / 12)) + t * (half * (1 - k / 6)) for k in range(13)]
            sweep("iron_forged", arc, rect(.06, .08), edge=.006)
    rp = 27 * m / 2
    return z - 1.8 - rp, rp


def pinion():
    z, r = 7.5 - 1.8 - 27 * .025, 27 * .025
    with placed((0, FRONT_Y - .05, z), X90):
        gear("iron_forged", 27, .05, .16, spokes=6, bore=.07)
    rod("iron_forged", (0, FRONT_Y - .15, z), (0, -.45, z), .07, 8)
    rod("iron_forged", (0, -.45, LINE), (0, -.45, z), .07, 8)
    for y in (FRONT_Y + .45, -2.2):
        box("iron_cast", (.26, .2, .26), (0, y, z), edge=.03)
        timber("oak", (0, y, z), (0, y, BAYS[1][2]), .14, .14, .02)
    for turn, place in ((X90, (0, -.3, z)), (Y90, (-.45, 0, LINE))):   # pair of bevels to the line shaft
        with placed(place, turn):
            gear("iron_forged", 24, .032, .14, spokes=4, bore=.06)


def pulley(x, y, z, r, turn=Y90):
    with placed((x, y, z), turn):
        lathe("oak", [(r - .07, -.14), (r, -.14), (r + .015, 0), (r, .14), (r - .07, .14), (r - .07, -.14)], sides=36, edge=.006)
        lathe("iron_forged", [(.05, -.11), (.13, -.11), (.13, .11), (.05, .11)], sides=20)
        for i in range(6):
            a = pi / 3 * i
            rod("iron_forged", (.1 * math.cos(a), .1 * math.sin(a), 0), ((r - .05) * math.cos(a), (r - .05) * math.sin(a), 0), .028, 8)


def band_(x, y, z, r0=.45, r1=.55):
    """Flat leather belt from the line shaft to the tool's pulley."""
    a, b = V((0, 0, LINE)), V((0, y, z))
    way = (b - a).normalized()
    side = V((0, -way.z, way.y))
    for s in (-1, 1):
        sweep("leather", [(x, *(a + side * s * r0)[1:]), (x, *(b + side * s * r1)[1:])], rect(.2, .018))
    pulley(x, y, z, r1)
    for s in (-1, 1):
        timber("oak", (x + s * .42, y + .1, 0), (x + s * .24, y, z), .16, .18, .02)
    rod("iron_forged", (x - .42, y, z), (x + .42, y, z), .045, 10)


def saw(x):
    y = AT
    for s in (-1, 1):
        timber("oak", (x + s * .85, y, 0), (x + s * .85, y, 3.5), .24, .28, .04)
    timber("oak", (x - 1.0, y, 3.5), (x + 1.0, y, 3.5), .28, .3, .04)
    for s in (-1, 1):
        timber("oak_dark", (x + s * .6, y, 1.0), (x + s * .6, y, 2.9), .13, .15, .02)
    for z in (1.02, 2.9):
        timber("oak_dark", (x - .66, y, z), (x + .66, y, z), .15, .18, .02)
    for i in range(-2, 3):
        teeth = [(-.045, 1.05), (.045, 1.05), (.045, 2.86), (-.045, 2.86)]
        for k in range(14):
            teeth += [(-.045, 2.75 - k * .12), (-.085, 2.70 - k * .12)]
        plate("steel", teeth, .012, (x + i * .17, y, 0), turned(pi / 2, 0, pi / 2), edge=0)
    lathe("oak_dark", [(0, -1.0), (.24, -1.0), (.24, 1.0), (0, 1.0)], (x, y - .2, 1.34), X90, 20, edge=.02)      # log
    band_(x, y + .9, 2.2)
    rod("iron_forged", (x, y + .75, 2.45), (x, y + .1, 1.05), .04, 10)


def hammers(x):
    y = AT
    box("stone_cut", (1.1, .8, .8), (x, y - .2, .4), edge=.06)
    lathe("iron_cast", [(0, .8), (.34, .8), (.30, 1.0), (.36, 1.08), (0, 1.1)], (x, y - .2, 0), sides=24)
    for s, lift in ((-1, .65), (1, .1)):
        hx = x + s * .2
        timber("oak", (hx, y + 1.35, 2.0), (hx, y - .2, 1.55 + lift), .17, .2, .03)
        box("iron_forged", (.28, .36, .5), (hx, y - .2, 1.42 + lift), edge=.05)
    for s in (-1, 1):
        timber("oak", (x + s * .6, y + 1.0, 0), (x + s * .6, y + 1.0, 2.5), .22, .26, .04)
    rod("iron_forged", (x - .65, y + 1.0, 2.0), (x + .65, y + 1.0, 2.0), .05, 10)
    band_(x, y + 2.0, 2.4)
    for i in range(6):
        a = pi / 3 * i
        rod("steel", (x - .45, y + 2.0, 2.4), (x - .45, y + 2.0 + .65 * math.cos(a), 2.4 + .65 * math.sin(a)), .05, 10)


def lathe_tool(x):
    y = AT
    for s in (-1, 1):
        box("oak", (.3, .7, 1.2), (x + s * 1.0, y, .6), edge=.04)
        box("iron_cast", (.22, .5, .8), (x + s * .9, y, 1.6), edge=.05)
    timber("oak", (x - 1.2, y, 1.15), (x + 1.2, y, 1.15), .3, .2, .03)
    pulley(x - .45, y, 1.9, .75)                          # the wheel in the lathe
    rod("steel", (x - .9, y, 1.9), (x + .9, y, 1.9), .06, 16)
    box("iron_forged", (.18, .5, .14), (x - .45, y - .65, 1.55), edge=.02)
    band_(x + .55, y + .0, 1.9, .45, .35)


def drill(x):
    y = AT
    for s in (-1, 1):
        timber("oak", (x + s * .75, y + .3, 0), (x + s * .75, y + .3, 4.0), .22, .24, .04)
    for z in (2.9, 3.9):
        timber("oak", (x - .9, y + .3, z), (x + .9, y + .3, z), .22, .24, .03)
    box("oak", (1.1, .9, .18), (x, y - .1, .9), edge=.03)
    box("stone_cut", (.6, .5, .82), (x, y - .1, .41), edge=.04)
    rod("steel", (x, y - .1, 1.45), (x, y - .1, 4.1), .05, 12)
    lathe("steel", [(0, 1.05), (.07, 1.3), (.09, 1.48), (.05, 1.5), (0, 1.5)], (x, y - .1, 0), sides=12)
    with placed((x, y - .1, 3.45)):
        gear("bronze", 36, .033, .12, spokes=6, bore=.05)
    with placed((x, y + .53, 3.45), X90):
        gear("iron_forged", 24, .033, .1, spokes=4, bore=.05)
    band_(x, y + .9, 3.45, .45, .45)


def belt(name, x, y, long, turn=0.0):
    with placed((x, y, 0), turned(0, 0, turn)):
        for i in range(math.ceil(long - .01)):
            with placed((0, i, 0)):
                belt_straight.make(f"{name}_{i}", "oak")
            for s in (-1, 1):
                timber("oak_dark", (s * .36, i + .5, 0), (s * .36, i + .5, .86), .09, .09, .012)


def goods():
    for i, x in enumerate(TOOLS):
        belt(f"in{i}", x, -8, 4.6)                           # ends at the tool
        belt(f"mid{i}", x, AT + 1.6 if i != 1 else 0.3, 2.3 if i != 1 else 3.6)
        box("oak_dark", (.45, .6, .28), (x, -6.6, 1.15), edge=.03)
    belt("west", -8.9, 4.1, 8, -pi / 2)                      # the inner belt, from both sides to the table
    belt("east", 8.9, 4.1, 8, pi / 2)
    belt("out", 0, 5.0, 3.0)
    box("oak", (.6, .6, .5), (0, 7.3, 1.25), edge=.05)
    sweep("copper", [(-5.5, -8, 2.5), (-5.5, 2.6, 2.5), (-4.0, 3.4, 2.5), (-1.3, 3.8, 1.8)], .1)
    for y in (-7.9, -5.0, -1.0, 2.2):
        lathe("bronze", [(.095, -.06), (.17, -.06), (.17, .06), (.095, .06)], (-5.5, y, 2.5), X90, 20)


def table_and_crane():
    y = 4.1
    lathe("stone_cut", [(0, 0), (1.0, 0), (.85, .2), (.45, .35), (.45, .65), (0, .65)], (0, y, 0), sides=32, edge=.02)
    with placed((0, y, .78)):
        gear("oak", 72, 2.5 / 72, .2, spokes=8, bore=.1)
    lathe("iron_forged", [(1.16, .88), (1.22, .88), (1.22, 1.0), (1.16, 1.0), (1.16, .88)], (0, y, 0), sides=48)
    lathe("copper", [(.85, 1.25), (.78, 1.55), (.5, 1.82), (.14, 1.93), (0, 1.94)], (0, y, 0), sides=32)        # bonnet
    for x in (-3.5, 3.5):
        for dy in (-1.3, 1.3):
            timber("oak", (x, y + dy, 0), (x, y + dy, 4.4), .24, .24, .04)
        timber("oak", (x, y - 1.4, 4.3), (x, y + 1.4, 4.3), .26, .3, .04)
    for dy in (-.45, .45):
        timber("oak", (-3.7, y + dy, 4.55), (3.7, y + dy, 4.55), .2, .26, .03)
    with placed((0, y, 4.95)):
        lathe("oak_dark", [(0, -.4), (.24, -.4), (.24, .4), (0, .4)], turn=Y90, sides=20)
        for s in (-1, 1):
            with placed((s * .46, 0, 0), Y90):
                gear("iron_forged", 36, .022, .07, spokes=6, bore=.05)
            timber("iron_forged", (s * .55, -.5, -.3), (s * .55, 0, .05), .07, .08, .01)
            timber("iron_forged", (s * .55, .5, -.3), (s * .55, 0, .05), .07, .08, .01)
    for s in (-1, 1):
        rod("leather", (s * .15, y, 4.75), (0, y, 3.0), .025, 8)
    lathe("iron_forged", [(0, 2.55), (.07, 2.6), (.13, 2.8), (.06, 3.0), (0, 3.02)], (0, y, 0), sides=16)
    for s in (-1, 1):
        sweep("iron_forged", [(0, y, 2.62), (s * .4, y, 2.3), (s * .42, y, 2.05)], .03)


def line_shaft():
    for x in TOOLS:
        pulley(x + (.55 if x == 3 else 0), 0, 0, .45)


def make():
    house()
    wheel_window()
    pinion()
    lifted_shaft(11.0, LINE, 10.0, carried=line_shaft)
    for x in (-5.75, 5.75):
        upper_bearing_at = x
        box("iron_cast", (.2, .3, .2), (x, 0, LINE - .14), edge=.03)
        timber("oak", (x, -.2, 0), (x, -.2, LINE - .2), .28, .28, .04)
    saw(TOOLS[0])
    hammers(TOOLS[1])
    lathe_tool(TOOLS[2])
    drill(TOOLS[3])
    goods()
    table_and_crane()
