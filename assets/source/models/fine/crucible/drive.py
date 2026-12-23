"""Lifted shaft, the wheels to the bellows, bevels to the moulds and the crank, the three bellows."""
from workshops.shared import *
from workshops.portal import lifted_shaft, upper_bearing
from parts.shared import many
from crucible.const import *
from crucible.slim import slim

SOOT = []


def stand(x, y, top):
    """Slim forged stand with a bearing seat at top - .10."""
    for s in (-1, 1):
        beam("iron_forged", (x + .0, y + s * .24, 0), (x, y + s * .08, top - .13), .045, .045)
    beam("iron_forged", (x, y - .18, top * .5), (x, y + .18, top * .5), .03, .03)
    box("iron_forged", (.10, .26, .03), (x, y, top - .115))
    box("stone_cut", (.22, .66, .08), (x, y, .04), edge=.012)


def upper():
    """With the upper shaft: the wheel for the bellows and the two small bevels."""
    with placed((-1.15, 0, 0), Y90):
        gear("iron_forged", 36, 1.5 / 36, .06, spokes=6, bore=.05, rounds=1)
    with placed((CHAIN_X, 0, 0), Y90):
        gear("iron_forged", 24, .02, .03, spokes=5, bore=.046, rounds=1)
    bevel("bronze", 12, 36, .02, (-1.8, 0, 0), (-1, 0, 0), (0, 0, -1))
    bevel("bronze", 12, 36, .02, (CRANK[0], 0, 0), (-1, 0, 0), (0, 1, 0), bore=.03)


def bevels():
    with moving("upright", (-1.8, 0, 0), spin="z", ratio=-1 / 3):
        bevel("iron_cast", 36, 12, .02, (0, 0, UP), (0, 0, -1), (-1, 0, 0), gap=True, bore=.04)
        rod("steel", (0, 0, .25), (0, 0, 2.93), .042, 12)
        m = 2 * 1.02 / 144
        gear("iron_forged", 12, m, .08, (0, 0, 1.15), spokes=0, bore=.02, rounds=1, phase=pi / 12)
    for z in (1.6, 2.55):
        tube("iron_forged", (-1.8, 0, z - .06), (-1.8, 0, z + .06), .08, .046, 20)
        for s in (-1, 1):
            beam("iron_forged", (-1.8, .06, z), (-1.8 + s * .22, .62, z), .04, .04)
    for s in (-1, 1):
        beam("iron_forged", (-1.8 + s * .22, .62, 0), (-1.8 + s * .22, .62, 2.6), .06, .06)
    box("stone_cut", (.70, .30, .10), (-1.8, .62, .05), edge=.012)
    box("stone_cut", (.20, .20, .28), (-1.8, 0, .14), edge=.012)
    x, z = CRANK
    with moving("crankwheel", (x, 0, z), spin="y", ratio=1 / 3):
        bevel("iron_cast", 36, 12, .02, (0, 0, 0), (0, 1, 0), (-1, 0, 0), gap=True, bore=.04)
        rod("steel", (0, .08, 0), (0, .66, 0), .04, 12)
        with placed((0, .60, 0), X90):
            gear("iron_forged", 48, (THROW + .10) * 2 / 48, .05, spokes=6, bore=.04, rounds=1)
        rod("steel", (THROW, .40, 0), (THROW, .60, 0), .030, 12)
        lathe("bronze", [(0, 0), (.05, 0), (.04, .025), (0, .035)], (THROW, .40, 0), X90, sides=14)
    tube("iron_forged", (x, .30, z), (x, .44, z), .085, .042, 20)
    for s in (-1, 1):
        beam("iron_forged", (x + s * .30, .31, 0), (x + s * .04, .31, z - .07), .06, .06)
        box("stone_cut", (.22, .22, .10), (x + s * .30, .31, .05), edge=.012)
    with moving("rod", (x + THROW, .522, z), tip="rod"):     # at rest along -x
        beam("iron_forged", (-.06, 0, 0), (-ROD + .06, 0, 0), .035, .055)
        for q in (0, -ROD):
            tube("bronze", (q, -.028, 0), (q, .028, 0), .065, .031, 18)


def countershaft():
    y, z = CTR
    with moving("counter", (0, y, z), spin="x", ratio=-1.0):
        rod("steel", (-1.3, 0, 0), (1.02, 0, 0), .045, 14)
        with placed((-1.15, 0, 0), Y90):
            gear("iron_forged", 36, 1.5 / 36, .06, spokes=6, bore=.05, phase=pi / 36, rounds=1)
        for i, x in enumerate(BELLOWS):
            a = 2 * pi * i / 3
            tube("iron_cast", (x - .04, ECC * math.cos(a), ECC * math.sin(a)), (x + .04, ECC * math.cos(a), ECC * math.sin(a)), .17, 0.001, 24)
            tube("bronze", (x - .055, ECC * math.cos(a), ECC * math.sin(a)), (x + .055, ECC * math.cos(a), ECC * math.sin(a)), .075, .001, 16)
    for x in (-1.0, 1.0):
        stand(x, y + .0, z - .0)
        upper_bearing_at(x, y, z)


def upper_bearing_at(x, y, z):
    with placed((0, y, 0)):
        upper_bearing(x, z)


def bellows():
    y0, z0 = HINGE
    long = 1.45
    board = [(-.14, 0), (.14, 0), (.28, .45), (.28, long - .20), (.14, long), (-.14, long), (-.28, long - .20), (-.28, .45)]
    for i, x in enumerate(BELLOWS):
        plate("oak", board, .06, (x, y0, z0 - .03), edge=.006)
        for q in (.45, 1.2):
            box("iron_forged", (.57, .04, .072), (x, y0 + q, z0 - .03), edge=.003)
        with moving(f"board_{i}", (x, y0, z0 + .03), tip="board", i=i):
            with placed(turn=turned(OPEN, 0, 0)):
                plate("oak", board, .05, (0, 0, .03), edge=.006)
                for q in (.45, 1.2):
                    box("iron_forged", (.57, .04, .062), (0, q, .03), edge=.003)
                    for s in (-1, 1):
                        rivet((s * .22, q, .061), None, .016)
                box("iron_forged", (.07, .10, .08), (0, ARM, .09))
        with moving(f"skin_{i}", (x, y0, z0), tip="skin", i=i):
            d = math.tan(OPEN)
            for s in (-1, 1):       # folds of the side, then the end
                pts = [(s * .14, 0), (s * .28, .45), (s * .28, long - .20), (s * .14, long)]
                for k in range(3):
                    f0, f1 = k / 3, (k + 1) / 3
                    quads = []
                    for (px, py), (qx, qy) in zip(pts, pts[1:]):
                        m = (f0 + f1) / 2
                        a = [(px, py, py * d * f0), (qx, qy, qy * d * f0), (qx - s * .045, qy, qy * d * m), (px - s * .045, py, py * d * m)]
                        b = [a[3], a[2], (qx, qy, qy * d * f1), (px, py, py * d * f1)]
                        quads += [a, b]
                    for q in quads:
                        finish(raw(q, [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)]), "leather", edge=0)
            finish(raw([(-.14, long, 0), (.14, long, 0), (.14, long, long * d), (-.14, long, long * d)], [(3, 2, 1, 0)]), "leather", edge=0)
        with moving(f"conrod_{i}", (x, CTR[0], CTR[1]), tip="conrod", i=i):     # from the eccentric down
            end = (x, y0 + ARM * math.cos(OPEN), z0 + ARM * math.sin(OPEN) + .09)
            long_ = CTR[1] - end[2]
            tube("iron_forged", (-.03, 0, 0), (.03, 0, 0), .205, .17, 24)
            beam("iron_forged", (0, 0, -.18), (0, 0, -long_), .035, .05)
            rod("steel", (-.06, 0, -long_), (.06, 0, -long_), .022, 10)
        # air pipe down into the pit
        sweep("iron_cast", [(x, y0 + .02, z0), (x, y0 - .30, z0 - .10), (x * .55, -.10, 1.30), (x * .40, -.45, 1.24)], .065, round_=2)
        for q in ((x, y0 - .12, z0 - .045),):
            tube("iron_forged", (q[0], q[1] - .03, q[2] + .01), (q[0], q[1] + .03, q[2] - .01), .085, .062, 16)
    for q in (1.15, 2.35):
        beam("oak", (-.96, q, z0 - .13), (.96, q, z0 - .13), .12, .14, edge=.012)
        for x in (-.93, -.31, .31, .93):
            beam("oak", (x, q, 0), (x, q, z0 - .19), .10, .10, edge=.01)


def lift_drive():
    """Chain from the upper shaft to the lift's head: the flights run as fast as the sprockets ask."""
    a, b = V((CHAIN_X, 0, UP)), V((CHAIN_X, *LIFT_HEAD))
    big, small = CHAIN_R
    y = (b - a).normalized()
    x = V((1, 0, 0))
    z = x.cross(y)
    lean = math.asin((big - small) / (b - a).length)
    space = 2 * pi * big / 8 / 2
    w, h = .020, .045
    oval = [(0, h + w * math.sin(t), w * math.cos(t)) for t in (pi * i / 4 for i in range(5))]
    oval = [(p[0], p[1], p[2]) for p in oval] + [(0, -p[1], -p[2]) for p in oval]
    for k, s in enumerate((-1, 1)):
        p, q = a + z * s * big, b + z * s * small
        run = (q - p).normalized()
        turn = Matrix((x, run, x.cross(run))).transposed().to_4x4()
        n = int((q - p).length / space) - 1
        with moving(f"chain_{k}", p, turn, slide="y", way=-s, pitch=2 * space):
            many(lambda: sweep("iron_forged", oval, .009, closed=True, round_=0),
                 [at((0, space * (i + .5), 0), turned(0, pi / 2 * (i % 2))) for i in range(n)])
    with moving("lift_axle", (0, *LIFT_HEAD), spin="x", ratio=big / small):
        rod("steel", (3.40, 0, 0), (4.22, 0, 0), .032, 12)
        with placed((CHAIN_X, 0, 0), Y90):
            gear("iron_forged", 10, .02, .03, spokes=0, bore=.03, rounds=1)
    for x_ in (3.40, 4.13):
        tube("iron_forged", (x_ - .03, *LIFT_HEAD), (x_ + .03, *LIFT_HEAD), .065, .033, 16)


def make():
    lift_drive()
    lifted_shaft(5.5, UP, 4.40, bearings=(), carried=upper)
    for x, y in ((-2.45, 0), (1.15, 0)):
        stand(x, y, UP)
        upper_bearing(x, UP)
    bevels()
    countershaft()
    bellows()
    slim()
