"""The heart: fire pit, pot in its rings, quadrant and rack, the twelve moulds, the running metal."""
from workshops.shared import *
from parts.shared import many
from crucible.const import *
from crucible.slim import slim

SOOT = [((0, POT_Y, 2.2), 1.1, .7), ((0, POT_Y, 1.3), .8, .5)]


def pit():
    round_wall("stone_cut", lambda t: (.74, 1.30 * t), 6, 14, (0, POT_Y, 0), deep=.20, bow=2)
    lathe("stone_cut", [(.52, 1.30), (.78, 1.30), (.80, 1.36), (.77, 1.42), (.55, 1.42), (.52, 1.30)], (0, POT_Y, 0), sides=28)
    tube("iron_forged", (0, POT_Y, 1.14), (0, POT_Y, 1.20), .755, .72, 36, edge=0)
    lathe("brick_fire", [(0, 1.22), (.54, 1.22), (.54, 1.30), (0, 1.30)], (0, POT_Y, 0), sides=20)
    d = dice()
    for i in range(34):
        r, a = .46 * math.sqrt(d.random()), d.random() * 6.3
        s = .07 + .07 * d.random()
        box("hot" if i % 3 else "hot_red", (s, s * .8, s * .6), (r * math.cos(a), POT_Y + r * math.sin(a), 1.32 + .05 * d.random()), turned(d.random(), d.random(), a), edge=0)
    for i in range(9):
        a = 2 * pi * i / 9
        r = .28 if i % 2 else .14
        lathe("fire", [(0, 0), (.075, .06), (.045, .15), (0, .28 + .16 * d.random())], (r * math.cos(a), POT_Y + r * math.sin(a), 1.34), sides=6)
    with placed((0, POT_Y, 0), turned(0, 0, -.55)):
        pointed_frame("iron_forged", .34, .72, .06, .06, (0, -.775, .26), X90, steps=6)
        plate("hot_red", [(-.17, 0), (.17, 0)] + pointed(.34, .46, 6)[::-1][1:-1], .02, (0, -.755, .26), X90, edge=0)
        for x in (-.08, 0, .08):
            rod("iron_forged", (x, -.79, .28), (x, -.79, .96), .012, 6, edge=0)
        for z in (.40, .66):
            box("iron_forged", (.42, .03, .035), (0, -.79, z), edge=.002)
    mark("fire_1", (0, POT_Y, 1.5))
    mark("light_1", (0, POT_Y, 2.1))


def pot():
    """Tips about y; origin on the axle at the pot's middle."""
    with moving("pot", (0, POT_Y, AXLE_Z), tip="pot"):
        lathe("bronze", [(0, -.70), (.30, -.68), (.52, -.55), (.68, -.30), (.73, 0), (.70, .30), (.66, .45), (.76, .60), (.80, .66), (.70, .66), (.60, .48), (.62, .30), (0, .28)], sides=36)
        lathe("hot", [(0, .50), (.60, .50)], sides=28)
        for z, r in ((-.38, .655), (.02, .735), (.40, .665)):
            tube("iron_forged", (0, 0, z - .035), (0, 0, z + .035), r + .022, r - .02, 36, edge=0)
            for i in range(20):
                a = 2 * pi * (i + .5) / 20
                rivet(((r + .022) * math.cos(a), (r + .022) * math.sin(a), z), towards((math.cos(a), math.sin(a), 0)), .018)
        for s in (-1, 1):           # pouring lips
            plate("bronze", [(s * .68, -.20), (s * .92, -.05), (s * .92, .05), (s * .68, .20)][::s], .035, (0, 0, .62), edge=.004)
            for t in (-1, 1):
                beam("bronze", (s * .70, t * .19, .66), (s * .91, t * .055, .66), .035, .08, edge=.004)
            box("hot", (.22, .09, .012), (s * .79, 0, .643), edge=0)
        # equator ring and meridian ring of the sphere
        tube("iron_forged", (0, 0, -.06), (0, 0, .04), .95, .87, 56, edge=.004)
        tube("iron_forged", (0, -.03, 0), (0, .03, 0), 1.16, 1.09, 72, edge=.004)
        for i in range(48):
            a = 2 * pi * (i + .5) / 48
            rivet((1.125 * math.cos(a), -.03, 1.125 * math.sin(a)), towards((0, -1, 0)), .012 if i % 4 else .022, "bronze")
        for s in (-1, 1):
            rod("iron_forged", (s * .70, 0, -.01), (s * 1.19, 0, -.01), .05, 16)
            collar(s * 1.19, 0, -.01, (1, 0, 0), .05, .04, .02)
            lathe("bronze", [(0, 0), (.085, 0), (.07, .03), (0, .045)], (s * 1.215, 0, -.01), towards((s, 0, 0)), sides=16)
        # behind: the boss on the axle, three arms to the equator ring, the axle and the quadrant
        rod("iron_forged", (0, .93, 0), (0, 2.15, 0), .075, 20)
        lathe("iron_cast", [(0, -.09), (.15, -.09), (.17, -.05), (.17, .05), (.15, .09), (0, .09)], (0, 1.02, 0), X90, sides=24)
        for a in (.0, pi / 2, pi):
            e = (.91 * math.cos(a), .91 * math.sin(a), -.01)
            forged([(e[0] * .12, 1.0, e[2]), (e[0] * .55, .98, -.01), (e[0] * .88, .72 if a != pi / 2 else .94, -.01), e], (0, 0, 1), .07, .035)
        quadrant()


QY = 1.55                   # plane of quadrant and rack, seen from the pot (world y .45)


def quadrant():
    span, n = .66, 72
    m = MOD
    r = QR
    line = []
    for i in range(-8, 9):
        a = -pi / 2 + 2 * pi * i / n
        for f, q in ((-.55, r - 1.2 * m), (-.20, r + m), (.20, r + m), (.55, r - 1.2 * m)):
            t = a + pi / n * f
            line.append((q * math.cos(t), q * math.sin(t)))
    inner = [((r - .14) * math.cos(-pi / 2 + span * i / 8), (r - .14) * math.sin(-pi / 2 + span * i / 8)) for i in range(8, -9, -1)]
    with placed((0, QY, 0), X90):
        plate("iron_cast", line + inner, .07, edge=.003)
        for a in (-span * .92, 0, span * .92):
            forged([(0, 0, 0), ((r - .10) * math.sin(a), -(r - .10) * math.cos(a), 0)], (0, 0, 1), .06, .04)
        lathe("iron_cast", [(0, -.07), (.14, -.07), (.14, .07), (0, .07)], sides=24)


def rack():
    """Slides along x under the quadrant; origin at the middle of the machine."""
    p = 2 * pi * QR / 72
    with moving("rack", (0, POT_Y + QY, AXLE_Z - QR), tip="rack"):
        box("iron_forged", (1.20, .07, .075), (0, 0, -.075), edge=.004)
        line = []
        for k in range(-6, 7):
            c = (k + .5) * p
            line += [(c - .34 * p, -.040), (c - .18 * p, MOD), (c + .18 * p, MOD), (c + .34 * p, -.040)]
        plate("steel", line + [(line[-1][0], -.05), (line[0][0], -.05)], .065, turn=X90, edge=0)
        z = PIN_Z - (AXLE_Z - QR)
        beam("iron_forged", (.55, 0, -.075), (MID, 0, z), .05, .06)
        rod("steel", (MID, -.08, z), (MID, .13, z), .028, 12)
    for x in (-.80, .80):               # rollers that carry the rack, on brackets of the frame
        rod("steel", (x * .4, POT_Y + QY - .07, 2.535), (x * .4, POT_Y + QY + .07, 2.535), .052, 16)
    for s in (-1, 1):
        x = s * .32
        beam("iron_forged", (x, .53, 2.535), (s * .56, .53, 2.30), .035, .035)
        rod("iron_forged", (x, .38, 2.535), (x, .53, 2.535), .018, 10)


def bearings():
    """Two forged arches that carry the axle behind the pot; open to the front."""
    for y in (.20, .92):
        line = [(-.56, y, .0)] + [(-.56, y, 2.7)] + [(x, y, z) for x, z in pointed(1.12, 2.7, 8, .8)][1:-1] + [(.56, y, 2.7), (.56, y, 0)]
        forged(line, (0, 1, 0), .06, .05)
        for s in (-1, 1):
            box("stone_cut", (.22, .22, .12), (s * .56, y, .06), edge=.015)
        box("iron_forged", (1.18, .08, .06), (0, y, 3.52), edge=.004)
        with placed((0, y, AXLE_Z)):
            tube("bronze", (0, -.06, 0), (0, .06, 0), .10, .077, 24)
            tube("iron_forged", (0, -.04, 0), (0, .04, 0), .135, .10, 24, edge=.003)
            box("iron_forged", (.20, .09, .05), (0, 0, -.125))
            for s in (-1, 1):
                nut((s * .08, 0, -.095), None, .03)
    for s in (-1, 1):
        for z in (.7, 2.30):
            beam("iron_forged", (s * .56, .20, z), (s * .56, .92, z), .04, .04)


def moulds():
    with moving("moulds", (*WHEEL, 0), spin="z", ratio=1 / 36):
        lathe("iron_cast", [(.52, 1.18), (1.00, 1.18), (1.00, 1.34), (.96, 1.34), (.95, 1.24), (.57, 1.24), (.56, 1.34), (.52, 1.34), (.52, 1.18)], sides=48)
        m = 2 * 1.02 / 144
        outline = []
        for i in range(144):
            for f, q in ((-.55, 1.02 - 1.2 * m), (-.2, 1.02 + m), (.2, 1.02 + m), (.55, 1.02 - 1.2 * m)):
                a = 2 * pi * (i + f / 2) / 144
                outline.append((q * math.cos(a), q * math.sin(a)))
        plate("iron_forged", outline, .05, (0, 0, 1.15), holes=[circle(.95, 72)], edge=0)
        for i in range(12):
            a = 2 * pi * i / 12
            with placed(turn=turned(0, 0, a)):
                for t in (-1, 1):
                    box("iron_cast", (.40, .035, .11), (.76, t * .10, 1.29), edge=.006)
                    box("iron_cast", (.035, .235, .11), (.76 + t * .19, 0, 1.29), edge=.006)
                box("hot" if i < 3 else "hot_red" if i < 6 else "iron_cast", (.34, .165, .06), (.76, 0, 1.29 if i < 6 else 1.275), edge=.012)
                rod("iron_forged", (.07, 0, 1.20), (.54, 0, 1.20), .022, 8, edge=0)
        lathe("iron_cast", [(0, 1.06), (.14, 1.06), (.15, 1.16), (.09, 1.26), (.05, 1.34), (0, 1.38)], sides=20)
    rod("steel", (*WHEEL, .3), (*WHEEL, 1.08), .07, 16)
    lathe("stone_cut", [(0, 0), (.45, 0), (.45, .14), (.30, .22), (.24, .88), (.34, .96), (.34, 1.05), (0, 1.05)], (*WHEEL, 0), sides=12)


def streams():
    """Running metal. Each hangs from its lip and is stretched to its length; at rest 1 m long."""
    for name, mat, r in (("metal", "hot", .040), ("slag", "hot_red", .032)):
        with moving(name, (-1.0 if name == "metal" else 1.0, POT_Y, 3.9), tip=name):
            lathe(mat, [(0, -1.0), (r * .55, -1.0), (r * .7, -.6), (r, -.15), (r * 1.2, 0), (0, .01)], sides=8)


def yard():
    """Flags round the pit and the wheel, and the founder's things at the western corner."""
    d = dice()
    for i in range(9):
        for j in range(5):
            x, y = -2.9 + .46 * i + (.23 if j % 2 else 0), -2.45 + .46 * j
            if math.hypot(x, y - POT_Y) < .80 or math.hypot(x - WHEEL[0], y - WHEEL[1]) < .50 or (x < -2.5 and y > -.3):
                continue
            box("stone_cut", (.44, .44, .06), (x, y, .012 + .008 * d.random()), turned(0, 0, d.uniform(-.015, .015)), edge=.01)
    # rack with two ladles and a rake, south-west
    for x in (-4.9, -3.95):
        beam("oak", (x, -2.6, 0), (x, -2.6, 1.05), .09, .09, edge=.008)
    beam("oak", (-5.02, -2.6, .98), (-3.83, -2.6, .98), .10, .07, edge=.008)
    for i, x in enumerate((-4.68, -4.42, -4.16)):
        rod("iron_forged", (x, -2.95, .12), (x, -2.55, 1.12), .014, 8)
        if i < 2:
            lathe("iron_cast", [(0, -.09), (.08, -.07), (.11, 0), (.095, 0), (.07, -.055), (0, -.07)], (x, -2.99, .10), sides=14)
        else:
            box("iron_forged", (.22, .05, .09), (x, -2.96, .08))
    # spare moulds, stacked crosswise
    for k in range(4):
        for t in (-1, 1):
            turn = turned(0, 0, (k % 2) * pi / 2)
            with placed((-4.45, -1.75, .05 + .09 * k), turn):
                box("iron_cast", (.46, .15, .085), (0, t * .12, 0), edge=.012)


def make():
    yard()
    pit()
    pot()
    rack()
    bearings()
    moulds()
    streams()
    slim()
