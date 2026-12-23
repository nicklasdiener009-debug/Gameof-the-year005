"""Grand Workshop, concept: three gabled bays, the wheel window that is a gear, one line shaft, four tools, crane and
round table, with movement. Nothing finished for Unreal.

Changed from the design: the wheel window stands in the middle gable of the SOUTH front, where the player sees it.
The four tools stand just behind a high open front, two lanterns between them. Every tool has an axle of its own with a
pulley of the line shaft's size, so it turns once for a turn of the drive: the saw sash runs on a slotted crank, two
wipers for each trip hammer, the lathe turns the wheel, the drill goes over a pair of bevels. Window: bevels to a
shaft forward, spurs up to an 18-tooth pinion, 72 teeth, so once in four turns. Table and crane stand still.
All tools keep above z 1.6 over the way of the goods.
"""
from workshops.shared import *
from workshops.portal import lifted_shaft
from parts import belt_straight
from parts.shared import peg, timber

LINE = 4.4
FRONT_Y = -6.6
BAYS = ((-11.0, -3.8, 5.9, 8.7), (-3.8, 3.8, 6.9, 10.0), (3.8, 11.0, 5.9, 8.7))      # from, to, eaves, ridge
TOOLS = (-8.5, -3.0, 3.0, 8.5)
AT = -4.6                    # y of the four tools
PIVOT, HELVE = 2.2, 1.55     # trip hammers: height of the pivot, reach to the head
CAM_Y, CAM_Z = 2.07, 2.38    # cam axle behind them: from the tool, height
ZP = 7.5 - 72 * .025 - 18 * .025    # axle of the window's pinion
WY = FRONT_Y - .35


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
        spring = 5.62 - (tip(wide, 0, .68))
        line = pointed(wide, spring, 18, .68)
        sweep("oak", [(mid + x, FRONT_Y, z) for x, z in line], rect(.28, .30), edge=.02)
        for s in (-1, 1):
            peg((mid + s * wide / 2, FRONT_Y - .16, spring), (0, -1, 0), .06, .05)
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


def window_wheel():
    m, z = .05, 7.5
    with moving("window", (0, WY, z), spin="y", ratio=-.25):
        with placed(turn=X90):
            gear("bronze", 72, m, .14, spokes=0, bore=1.52, hub=1.62)
            lathe("bronze", [(.10, -.12), (.34, -.12), (.34, .12), (.10, .12), (.10, -.12)], sides=36)
            lathe("iron_forged", [(1.02, -.04), (1.09, -.04), (1.09, .04), (1.02, .04), (1.02, -.04)], sides=60)
            for i in range(12):
                a = 2 * pi * i / 12
                d, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
                rod("iron_forged", d * .3, d * 1.55, .045, 10)
                half = 1.05 * math.sin(pi / 12)
                arc = [d * (1.07 + .40 * math.sin(pi * k / 12)) + t * (half * (1 - k / 6)) for k in range(13)]
                sweep("iron_forged", arc, rect(.06, .08), edge=.006)
    with placed((0, WY, z), X90):
        lathe("stone_cut", [(1.93, -.10), (2.08, -.10), (2.08, .10), (1.93, .10), (1.93, -.10)], (0, 0, .14), sides=72, start=math.radians(290), end=math.radians(610))
    rod("iron_forged", (0, WY - .14, z), (0, -6.35, z), .095, 12)
    timber("oak", (-2.9, -6.35, z), (2.9, -6.35, z), .18, .24, .02)


def window_drive():
    gap = (ZP - LINE) / 24 * .97
    y = -6.25
    with moving("stub", (0, 0, LINE), spin="y", ratio=-1.0):
        rod("iron_forged", (0, y - .08, 0), (0, -.19, 0), .055, 8)
        drive.bevel("bronze", 24, 24, .02, (0, 0, 0), (0, -1, 0), (-1, 0, 0), gap=True, bore=.056)
        with placed((0, y, 0), X90):
            gear("iron_forged", 24, gap, .10, spokes=4, bore=.056)
    with moving("pinion", (0, 0, ZP), spin="y", ratio=1.0):
        rod("iron_forged", (0, WY - .1, 0), (0, y + .08, 0), .055, 8)
        with placed((0, y, 0), X90):
            gear("iron_forged", 24, gap, .10, spokes=4, bore=.056, phase=pi / 24)
        with placed((0, WY, 0), X90):
            gear("iron_forged", 18, .05, .14, spokes=6, bore=.056)
    for yy, z in ((-5.9, LINE), (-2.2, LINE), (-6.5, ZP)):
        lathe("bronze", [(.058, -.07), (.12, -.07), (.12, .07), (.058, .07), (.058, -.07)], (0, yy, z), X90, 24)
        for side in (-1, 1):
            sweep("iron_forged", [(side * .11, yy, z), (side * .55, yy, z + .3), (side * .6, yy, BAYS[1][2] - .12)], rect(.06, .07), edge=.004)
    timber("oak", (-3.8, -5.9, BAYS[1][2] - .1), (3.8, -5.9, BAYS[1][2] - .1), .18, .2, .02)
    timber("oak", (-3.8, -6.5, BAYS[1][2] - .1), (3.8, -6.5, BAYS[1][2] - .1), .14, .16, .02)


def pulley(x, y, z, r, turn=Y90):
    with placed((x, y, z), turn):
        lathe("oak", [(r - .07, -.14), (r, -.14), (r + .015, 0), (r, .14), (r - .07, .14), (r - .07, -.14)], sides=36, edge=.006)
        lathe("iron_forged", [(.05, -.11), (.13, -.11), (.13, .11), (.05, .11)], sides=20)
        for i in range(6):
            a = pi / 3 * i
            rod("iron_forged", (.1 * math.cos(a), .1 * math.sin(a), 0), ((r - .05) * math.cos(a), (r - .05) * math.sin(a), 0), .028, 8)


def band_(x, y, z, name):
    """Flat leather belt from the line shaft to a pulley of the same size; the pulley turns on the node of the tool."""
    a, b = V((0, 0, LINE)), V((0, y, z))
    way = (b - a).normalized()
    side = V((0, -way.z, way.y))
    for s in (-1, 1):
        sweep("leather", [(x, *(a + side * s * .46)[1:]), (x, *(b + side * s * .46)[1:])], rect(.2, .018))


def axle(name, x0, x1, y, z, pulley_x, radius=.05):
    rod("steel", (x0, 0, 0), (x1, 0, 0), radius, 12)
    pulley(pulley_x, 0, 0, .45)


def bearing(x, y, z, post_y=None):
    lathe("bronze", [(.053, -.05), (.10, -.05), (.10, .05), (.053, .05), (.053, -.05)], (x, y, z), Y90, 20)


def saw(x):
    y, z = AT, 3.95
    for s in (-1, 1):
        timber("oak", (x + s * .95, y, 0), (x + s * .95, y, 4.62), .22, .26, .04)
    bearing(x - .72, y, z)
    rod("iron_forged", (x - .95, y, z - .12), (x - .73, y, z - .09), .035, 8)
    timber("oak", (x - 1.1, y, 4.66), (x + 1.1, y, 4.66), .26, .3, .04)
    with moving("saw_axle", (x, y, z), spin="x", ratio=1.0):
        axle("saw", -.95, -.11, 0, 0, -.45)
        lathe("iron_forged", [(0, -.04), (.17, -.04), (.17, .04), (0, .04)], (-.11, 0, 0), Y90, 28)
        rod("bronze", (-.1, .10, 0), (.09, .10, 0), .03, 12)
    band_(x - .45, y, z, "saw")
    with moving("sash", (x, y, 0), slide="z", amount=.10, ratio=1.0, phase=0.0):
        for s in (-1, 1):
            box("brass", (.12, .14, 1.40), (s * .6, 0, 2.45), edge=.02)
        for zz in (1.80, 3.10):
            box("brass", (1.32, .16, .13), (0, 0, zz), edge=.02)
        for i in range(-2, 3):
            teeth = [(-.045, 1.83), (.045, 1.83), (.045, 3.07), (-.045, 3.07)]
            for k in range(9):
                teeth += [(-.045, 2.98 - k * .12), (-.085, 2.93 - k * .12)]
            plate("steel", teeth, .012, (i * .17, 0, 0), turned(pi / 2, 0, pi / 2), edge=0)
        rod("steel", (0, 0, 3.14), (0, 0, z - .075), .035, 10)          # stem to the slotted crosshead
        for zz in (z - .055, z + .055):
            box("brass", (.07, .36, .045), (.04, 0, zz), edge=.006)
        for s in (-1, 1):
            box("brass", (.07, .04, .16), (.04, s * .19, z), edge=.006)
    for s in (-1, 1):                                                   # guides of the sash
        for zz in (2.2, 2.9):
            box("iron_forged", (.2, .06, .08), (x + s * .76, y + .10, zz), edge=.008)


def lift_table():
    """Angle of a helve over a turn: the wipers press its tail down, then it falls. (angle for u in 0..1, 360 steps)"""
    Py, R, r, h, tail = CAM_Y - 1.35, .30, .032, .05, .55
    n = 360
    need = []
    for k in range(n):
        best = 0.0
        for p in (0, pi):
            a = 2 * pi * k / n + p
            py, pz = Py + R * math.cos(a), CAM_Z - PIVOT + R * math.sin(a)      # turning +x: (y, z)
            if 0 < py <= tail and pz - h < r:
                lo, hi = 0.0, .6
                for _ in range(30):
                    m = (lo + hi) / 2
                    lo, hi = (lo, m) if py * math.sin(m) + pz * math.cos(m) - h >= r else (m, hi)
                if hi < .59:
                    best = max(best, hi)
        need.append(best)
    out, now = [0.0] * n, 0.0
    for k in range(2 * n):
        now = max(need[k % n], now - .012)
        out[k % n] = now
    return out


def hammers(x):
    y = AT
    box("stone_cut", (1.1, .8, .72), (x, y - .2, .36), edge=.06)
    lathe("iron_cast", [(0, .72), (.34, .72), (.30, .86), (.36, .99), (0, .99)], (x, y - .2, 0), sides=24)
    for s, late in ((-1, 0.0), (1, .25)):
        hx = x + s * .22
        with moving(f"helve_{'we'[s > 0]}", (hx, y + 1.35, PIVOT), helve=late):
            timber("oak", (0, .55, 0), (0, -HELVE, 0), .15, .10, .02)
            box("brass", (.26, .34, .10), (0, -HELVE, .02), edge=.02)
            box("bronze", (.30, .38, .44), (0, -HELVE, -.25), edge=.05)
    for s in (-1, 1):
        timber("oak", (x + s * .66, y + 1.35, 0), (x + s * .66, y + 1.35, PIVOT + .15), .18, .22, .03)
        timber("oak", (x + s * .66, y + CAM_Y, 0), (x + s * .66, y + CAM_Y, CAM_Z + .1), .18, .2, .03)
    rod("iron_forged", (x - .7, y + 1.35, PIVOT), (x + .7, y + 1.35, PIVOT), .045, 10)
    with moving("cam_axle", (x, y + CAM_Y, CAM_Z), spin="x", ratio=1.0):
        axle("cam", -.8, 1.2, 0, 0, 1.05)
        for s, late in ((-1, 0.0), (1, .25)):
            lathe("iron_forged", [(0, -.03), (.12, -.03), (.12, .03), (0, .03)], (s * .34, 0, 0), Y90, 20)
            for p in (0, pi):
                a = p - 2 * pi * late
                q = (.30 * math.cos(a), .30 * math.sin(a))
                sweep("iron_forged", [(s * .34, 0, 0), (s * .34, *q)], rect(.05, .06))
                rod("steel", (s * .37, *q), (s * .15, *q), .03, 10)
    band_(x + 1.05, y + CAM_Y, CAM_Z, "cam")


def lathe_tool(x):
    y, z = AT, 2.45
    for s in (-1, 1):
        box("oak", (.3, .7, 1.8), (x + s * 1.05, y, .9), edge=.04)
        box("iron_cast", (.22, .42, .85), (x + s * 1.05, y, 2.17), edge=.05)
        lathe("bronze", [(.063, -.14), (.12, -.14), (.12, .14), (.063, .14), (.063, -.14)], (x + s * 1.05, y, z), Y90, 24)
    timber("oak", (x - 1.2, y - .2, .75), (x + 1.2, y - .2, .75), .3, .2, .03) if False else None
    with moving("lathe_axle", (x, y, z), spin="x", ratio=1.0):
        axle("lathe", -1.25, 1.55, 0, 0, 1.42, .06)
        pulley(-.5, 0, 0, .72)                                   # the wheel in the lathe
        lathe("brass", [(.73, -.05), (.76, -.05), (.76, .05), (.73, .05), (.73, -.05)], (-.5, 0, 0), Y90, 48)
    box("steel", (.14, .3, .10), (x - .5, y - .95, 2.3), edge=.02)
    timber("oak", (x - .5, y - .95, 0), (x - .5, y - .95, 2.28), .14, .14, .02)
    band_(x + 1.42, y, z, "lathe")


def drill(x):
    y, z = AT, 3.45
    for s in (-1, 1):
        timber("oak", (x + s * .75, y + .42, 0), (x + s * .75, y + .42, 4.3), .22, .24, .04)
    bearing(x + .5, y, z)
    rod("iron_forged", (x + .75, y + .42, z), (x + .53, y + .08, z), .035, 8)
    for zz in (2.6, 4.2):
        timber("oak", (x - .9, y + .42, zz), (x + .9, y + .42, zz), .2, .24, .03)
        lathe("bronze", [(.052, -.05), (.09, -.05), (.09, .05), (.052, .05), (.052, -.05)], (x, y, zz), sides=20)
        rod("iron_forged", (x, y + .08, zz), (x, y + .42, zz), .03, 8)
    box("oak", (1.1, .9, .15), (x, y - .1, .905), edge=.03)
    box("stone_cut", (.6, .5, .82), (x, y - .1, .41), edge=.04)
    with moving("drill_axle", (x, y, z), spin="x", ratio=1.0):
        axle("drill", .22, 1.2, 0, 0, 1.05)
        drive.bevel("bronze", 24, 24, .02, (0, 0, 0), (1, 0, 0), (0, 0, -1), bore=.051)
        lathe("brass", [(.23, -.05), (.30, -.05), (.30, .05), (.23, .05), (.23, -.05)], (.37, 0, 0), Y90, 36)
        for i in range(4):
            a = pi / 2 * i
            rod("brass", (.37, 0, 0), (.37, .25 * math.cos(a), .25 * math.sin(a)), .025, 8)
    with moving("spindle", (x, y, 0), spin="z", ratio=1.0):
        rod("steel", (0, 0, 2.05), (0, 0, 4.3), .045, 12)
        lathe("steel", [(0, 1.66), (.07, 1.9), (.09, 2.08), (.05, 2.1), (0, 2.1)], sides=12)
        sweep("steel", [(.09 * math.cos(a / 3), .09 * math.sin(a / 3), 1.80 + a * .012) for a in range(20)], .015)
        drive.bevel("bronze", 24, 24, .02, (0, 0, z), (0, 0, -1), (1, 0, 0), gap=True, bore=.046)
    band_(x + 1.05, y, z, "drill")


def lantern(name, x, y, z):
    lathe("heart", [(0, -.16), (.11, -.14), (.14, 0), (.11, .14), (0, .16)], (x, y, z), sides=12)
    lathe("brass", [(0, .18), (.23, .18), (.08, .34), (0, .36)], (x, y, z), sides=16)
    lathe("brass", [(0, -.23), (.17, -.23), (.19, -.18), (0, -.18)], (x, y, z), sides=16)
    for i in range(4):
        a = pi / 2 * i + .4
        rod("brass", (x + .17 * math.cos(a), y + .17 * math.sin(a), z - .2), (x + .17 * math.cos(a), y + .17 * math.sin(a), z + .2), .014, 6)
    sweep("iron_forged", [(x, y, z + .34), (x, y, z + .75), (x, FRONT_Y, z + .9)], rect(.04, .05))
    mark(name, (x, y - .35, z))


def belt(name, x, y, long, turn=0.0):
    with placed((x, y, 0), turned(0, 0, turn)):
        for i in range(math.ceil(long - .01)):
            with placed((0, i, 0)):
                belt_straight.make(f"{name}_{i}", "oak")
            for s in (-1, 1):
                timber("oak_dark", (s * .36, i + .5, 0), (s * .36, i + .5, .86), .09, .09, .012)


def stand_in(x, y):
    box("oak", (.45, .6, .28), (x, y, 1.15), edge=.03)


def goods():
    for i, x in enumerate(TOOLS):
        belt(f"in{i}", x, -8, 3.0)                           # ends at the tool
        belt(f"mid{i}", x, -4.4, 8.0)
        stand_in(x, -6.6)
    belt("west", -8.0, 4.1, 4, -pi / 2)                      # the inner belt, from both sides to the table
    belt("east", 8.0, 4.1, 4, pi / 2)
    belt("west_in", -2.0, 4.1, 1, -pi / 2)
    belt("east_in", 2.0, 4.1, 1, pi / 2)
    for a, b in ((-9.0, -8.0), (-4.0, -2.0), (2.0, 4.0), (8.0, 9.0)):       # plain tables where the belts meet
        box("oak", (b - a, 1.0, .08), ((a + b) / 2, 4.1, .955), edge=.01)
        for xx in (a + .1, b - .1):
            for dy in (-.4, .4):
                timber("oak_dark", (xx, 4.1 + dy, 0), (xx, 4.1 + dy, .92), .1, .1, .012)
    belt("out", 0, 5.0, 3.0)
    stand_in(0, 7.3)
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
    for x in (TOOLS[0] - .45, TOOLS[1] + 1.05, TOOLS[2] + 1.42, TOOLS[3] + 1.05):
        pulley(x, 0, 0, .45)
    drive.bevel("iron_forged", 24, 24, .02, (0, 0, 0), (-1, 0, 0), (0, -1, 0), bore=.048)


def make():
    house()
    window_wheel()
    window_drive()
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
    lantern("light_1", -5.75, -7.25, 3.3)
    lantern("light_2", 5.75, -7.25, 3.3)
    for x in TOOLS:                                          # a pale stone floor marks each station
        box("stone_cut", (2.6, 2.6, .12), (x, AT + .5, .06), edge=.03)
