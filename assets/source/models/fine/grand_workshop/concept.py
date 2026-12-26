"""The works of the Grand Workshop: line shaft, gear window, four tools, round table with its crane, belts.

The four tools stand open behind the front arches. Every tool has an axle of its own with a pulley of the line shaft's
size, so it turns once for a turn of the drive: the saw sash runs on a slotted crank, two wipers for each trip hammer,
the lathe turns the wheel, the drill goes over a pair of bevels. Gear window: bevels on the line shaft to a shaft north,
spurs up to an 18-tooth pinion, 72 teeth, so once in four turns. All tools keep above z 1.6 over the way of the goods.
"""
from workshops.shared import *
from workshops.portal import lifted_shaft
from parts.shared import many, peg, timber
from grand_workshop import belts

LINE = 4.4
FRONT_Y = -6.6
TOOLS = (-8.5, -3.0, 3.0, 8.5)
AT = -4.6                    # y of the four tools
PIVOT, HELVE = 2.2, 1.55     # trip hammers: height of the pivot, reach to the head
CAM_Y, CAM_Z = 2.07, 2.38    # cam axle behind them: from the tool, height
WHEEL_M, WHEEL_Z = .044, 7.1
ZP = WHEEL_Z - (72 + 18) * WHEEL_M / 2      # axle of the window's pinion
WY = 1.75                    # plane of the gear window, before the tower


def window_wheel():
    m, z, k = WHEEL_M, WHEEL_Z, WHEEL_M / .05
    with moving("window", (0, WY, z), spin="y", ratio=-.25):
        with placed(turn=X90):
            gear("bronze", 72, m, .14, spokes=0, bore=1.52 * k, hub=1.62 * k)
            lathe("bronze", [(.10, -.12), (.30, -.12), (.30, .12), (.10, .12), (.10, -.12)], sides=36)
            lathe("iron_forged", [(1.02 * k, -.04), (1.09 * k, -.04), (1.09 * k, .04), (1.02 * k, .04), (1.02 * k, -.04)], sides=60)
            for i in range(12):
                a = 2 * pi * i / 12
                d, t = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
                rod("iron_forged", d * .26, d * 1.55 * k, .04, 10)
                half = 1.05 * k * math.sin(pi / 12)
                arc = [d * (1.07 * k + .40 * k * math.sin(pi * j / 12)) + t * (half * (1 - j / 6)) for j in range(13)]
                sweep("brass", arc, rect(.05, .07), edge=.006)
    with placed((0, WY, z), X90):
        lathe("stone_cut", [(1.66, -.10), (1.80, -.10), (1.80, .10), (1.66, .10), (1.66, -.10)], (0, 0, -.02), sides=72, start=math.radians(290), end=math.radians(610))
    rod("iron_forged", (0, WY - .14, z), (0, 2.55, z), .085, 12)


def window_drive():
    gap = (ZP - LINE) / 24 * .985
    y = 2.0
    with moving("stub", (0, 0, LINE), spin="y", ratio=1.0):
        rod("iron_forged", (0, .19, 0), (0, y + .5, 0), .055, 8)
        drive.bevel("bronze", 24, 24, .02, (0, 0, 0), (0, 1, 0), (-1, 0, 0), gap=True, bore=.056)
        with placed((0, y, 0), X90):
            gear("iron_forged", 24, gap, .10, spokes=4, bore=.056)
    with moving("pinion", (0, 0, ZP), spin="y", ratio=-1.0):
        rod("iron_forged", (0, WY - .1, 0), (0, 2.5, 0), .055, 8)
        with placed((0, y, 0), X90):
            gear("iron_forged", 24, gap, .10, spokes=4, bore=.056, phase=pi / 24)
        with placed((0, WY, 0), X90):
            gear("iron_forged", 18, WHEEL_M, .14, spokes=6, bore=.056)
    for yy, z, seat in ((2.35, LINE, ZP - .4), (2.35, ZP, ZP - .4)):
        lathe("bronze", [(.058, -.07), (.12, -.07), (.12, .07), (.058, .07), (.058, -.07)], (0, yy, z), X90, 24)
        for side in (-1, 1):
            sweep("iron_forged", [(side * .11, yy, z), (side * .36, yy, (z + seat) / 2), (side * .42, yy, seat)], rect(.06, .07), edge=.004)
    timber("oak", (-3.9, 2.35, ZP - .4), (3.9, 2.35, ZP - .4), .20, .22, .03)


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
    if name:
        mark(name, (x, y - .35, z))


def goods():
    belts.slats("n", [(x, -8, long) for x, long in zip(TOOLS, (3.4, 2.8, 3.4, 2.8))] + [(x, y, 3.6 - y) for x, y in zip(TOOLS, (-4.4, -4.2, -4.4, -4.2))] + [(0, 5.4, 2.6)])
    belts.slats("e", [(-8.0, 4.1, 4.0), (-2.0, 4.1, .7)])
    belts.slats("w", [(8.0, 4.1, 4.0), (2.0, 4.1, .7)])
    for a, b in ((-9.0, -8.0), (-4.0, -2.0), (2.0, 4.0), (8.0, 9.0)):       # plain tables where the belts meet
        box("oak", (b - a, 1.0, .08), ((a + b) / 2, 4.1, .955), edge=.01)
        for xx in (a + .1, b - .1):
            for dy in (-.4, .4):
                timber("oak_dark", (xx, 4.1 + dy, 0), (xx, 4.1 + dy, .92), .1, .1, .012)
    sweep("copper", [(-5.5, -8, 2.5), (-5.5, 2.6, 2.5), (-4.0, 3.4, 2.5), (-1.3, 3.8, 1.8)], .1)
    for y in (-7.9, -5.0, -1.0, 2.2):
        lathe("bronze", [(.095, -.06), (.17, -.06), (.17, .06), (.095, .06)], (-5.5, y, 2.5), X90, 20)


def marks():
    for i, x in enumerate(TOOLS):
        n = i + 1
        mark(f"port_belt_in_{n}", (x, -8, 1.0))
        side = -1 if x < 0 else 1
        for j, p in enumerate(((x, -6.6), (x, AT), (x, 4.1), (side * .9, 4.1))):
            mark(f"way_in_{n}_{j + 1}", (*p, 1.0))
    mark("port_pipe_in_1", (-5.5, -8, 2.5))
    mark("port_belt_out_1", (0, 8, 1.0))
    mark("way_out_1_1", (0, 5.5, 1.0))
    mark("way_out_1_2", (0, 8, 1.0))
    mark("port_drive", (-11, 0, SHAFT))
    mark("port_drive_2", (11, 0, SHAFT))
    mark("slot_drive", (-10.2, 0, SHAFT))
    mark("slot_tool", (0, 3.0, 2.0))
    mark("slot_mount", (.0, FRONT_Y - .2, 3.3))
    mark("slot_key_part", (0, FRONT_Y - .5, 2.2))


def table_and_crane():
    y = 4.1
    lathe("stone_cut", [(0, 0), (1.0, 0), (.85, .2), (.45, .35), (.45, .65), (0, .65)], (0, y, 0), sides=32, edge=.02)
    with placed((0, y, .78)):
        gear("oak", 72, 2.5 / 72, .2, spokes=8, bore=.1)
    lathe("iron_forged", [(1.16, .88), (1.22, .88), (1.22, 1.0), (1.16, 1.0), (1.16, .88)], (0, y, 0), sides=48)
    lathe("copper", [(.85, 1.25), (.78, 1.55), (.5, 1.82), (.14, 1.93), (0, 1.94)], (0, y, 0), sides=32)        # bonnet
    for x in (-3.9, 3.9):
        timber("oak", (x, 2.35, 4.3), (x, 6.0, 4.3), .26, .3, .04)
    for dy in (-.45, .45):
        timber("oak", (-4.0, y + dy, 4.55), (4.0, y + dy, 4.55), .2, .26, .03)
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
    window_wheel()
    window_drive()
    lifted_shaft(11.0, LINE, 10.0, carried=line_shaft)
    for x in (-5.75, 5.75):
        box("stone_cut", (.55, .55, .5), (x, 0, .25), edge=.05)
        box("iron_cast", (.2, .3, .2), (x, 0, LINE - .14), edge=.03)
        timber("oak", (x, -.2, .5), (x, -.2, LINE - .2), .28, .28, .04)
        for side in (-1, 1):
            sweep("oak", [(x + side * .12, -.2, 3.0), (x + side * .35, -.2, 3.7), (x + side * .8, -.2, 4.05)], rect(.12, .14), edge=.012)
        timber("oak", (x - .9, -.2, 4.1), (x + .9, -.2, 4.1), .18, .14, .02)
    saw(TOOLS[0])
    hammers(TOOLS[1])
    lathe_tool(TOOLS[2])
    drill(TOOLS[3])
    goods()
    table_and_crane()
    lantern("light_2", -5.75, -7.25, 3.3)
    lantern("", 5.75, -7.25, 3.3)
    heart((0, FRONT_Y - .17, 2.2), pi / 2)
    marks()
    for x in TOOLS:                                          # a pale stone floor marks each station
        box("stone_cut", (2.6, 2.6, .12), (x, AT + .5, .06), edge=.03)
