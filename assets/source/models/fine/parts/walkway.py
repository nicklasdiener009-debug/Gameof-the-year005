"""Raised walkway, 4 m along x and 1.2 m deep, top of the planks at z 0, its middle at 0, 0.

It hangs on the wall at its +y side: the brackets' feet lie on y 0.74, at x -1.92, -0.70, 0.70 and 1.92 where the wall
has timbers. The gap of 0.14 m leaves room for the rain pipe.
"""
from parts.shared import *

WALL = .74
JOIST, HIGH = (-.46, .46), .130
UNDER = -.040


def joist(y):
    """Cast joist: two flanges, a web pierced by a row of pointed arches."""
    top, low = UNDER, UNDER - HIGH
    for z in (top - .005, low + .005):
        box("iron_cast", (3.996, .060, .010), (0, y, z), edge=.002, grain=0)
    holes, n = [], 20
    each = 3.96 / n
    for i in range(n):
        x = -1.98 + each * (i + .5)
        if min(abs(x - b) for b in (-1.92, -.70, .70, 1.92)) < .075:
            continue
        holes.append([(x + p, low + q) for p, q in arch_outline(.140, .024, .045, .62, 8)])
    plate("iron_cast", [(-1.998, low + .009), (1.998, low + .009), (1.998, top - .009), (-1.998, top - .009)], .010, (0, y, 0), FRONT, holes=holes, edge=.0015)


def make():
    n = 24
    each = 4 / n
    for i in range(n):
        x = -2 + each * (i + .5)
        box("oak", (each - .004, 1.2 + dice().uniform(-.002, .002), .040 - dice().uniform(0, .001)), (x, 0, -.0202), edge=.005, grain=1)
        for y in JOIST:
            for s in (-1, 1):
                rivet((x + s * .045, y + s * .016, -.0004), radius=.0085)
    # Edge irons keep the ends of the planks in line.
    for s in (-1, 1):
        box("iron_forged", (3.996, .006, .048), (0, s * .6045, -.022), edge=.0015, grain=0)
        for i in range(12):
            lathe("iron_forged", [(.008, 0), (.007, .003), (.003, .0045), (0, .0045)], (-2 + 4 * (i + .5) / 12, s * .6075, -.020), towards((0, s, 0)), sides=14)
    for y in JOIST:
        joist(y)
    low = UNDER - HIGH
    for x in (-1.31, 0, 1.31):           # cross ties between the joists
        rod("iron_forged", (x, JOIST[0], low + .062), (x, JOIST[1], low + .062), .009, 14)
        for y, s in ((JOIST[0], -1), (JOIST[1], 1)):
            for t in (-1, 1):
                nut((x, y + t * .005, low + .062), towards((0, t, 0)), size=.018)
    for x in (-1.92, -.70, .70, 1.92):
        # Bracket of three pieces: pierced plate, wall plate, top flange.
        reach, drop = WALL - .010 + .52, .56
        bracket("iron_cast", reach, drop, .030, .016, (x, WALL - .010, low - .010), turned(0, 0, pi) @ SIDE, bar=.026, edge=.003)
        inner = quarter(reach - .030, drop - .026, 18)[0]
        sweep("iron_cast", [(x, WALL - .010 - p - .030, low - .036 + q) for p, q in inner], rect(.008, .048), edge=.002)
        box("iron_cast", (.060, reach + .01, .010), (x, WALL - (reach + .01) / 2, low - .005), edge=.002, grain=1)
        plate("iron_cast", [(-.045, low - drop + .02), (0, low - drop - .025), (.045, low - drop + .02), (.045, low + .10), (-.045, low + .10)], .014, (x, WALL - .007, 0), FRONT, edge=.003)
        for s in (-1, 1):
            for z in (low + .065, low - .20, low - drop + .055):
                bolt((x + s * .029, WALL - .014, z), towards((0, -1, 0)), size=.018)
        for y in JOIST:
            for t in (-1, 1):
                bolt((x + t * .019, y + t * .019, low + .010), size=.014)
        ball = [(.020, 0), (.022, .004), (.014, .010), (.009, .016), (.016, .026), (.017, .034), (.010, .044), (0, .048)]
        lathe("iron_cast", ball, (x, -.52 + .020, low - .010), towards((0, 0, -1)), sides=20, edge=.001)
