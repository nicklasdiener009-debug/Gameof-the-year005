"""The simple shapes of the chest for greater distances, see ../far.py. Metres; x east, y north, z up."""
import math

from mathutils import Vector

from chest import body as b
from parts.belt_straight import AXLE, OUT, TALL, TOP

SIZE, GRID, MARKS, INSIDE = 1024, .6, {}, {}
OWN = {"lid": 900, "gauge": 0}
POINTS = {"port_belt_in_1": ((0, -1.5, TOP), {}), "way_in_1_1": ((0, -1.32, TOP), {"wait": True}), "way_in_1_2": ((0, -.62, TOP), {"at": .1}),
          "way_out_1_1": ((0, .62, TOP), {"at": .1}), "port_belt_out_1": ((0, 1.5, TOP), {})}
LOW = .400                                   # underside of the lower ring


def near(area, node, low, high, size):
    """How far the surface of a part may move in level 0."""
    if size < 1e-5:
        return None
    return .0018 if max(high - low) < .15 else .0026


def body(d, level):
    """The slanted box. In level 1 the two rings stand out from it."""
    def ring(z, out=0.0):
        t = (z - b.LOW) / (b.HIGH - b.LOW) * b.LEAN + out
        w, y = b.WIDE + t, b.DEEP + t
        return [(-w, -y, z), (w, -y, z), (w, y, z), (-w, y, z)]
    heights = [(LOW, .025), (LOW + .11, .025), (LOW + .11, 0), (b.HIGH - .02, 0), (b.HIGH - .02, .02), (b.RIM, .012)] if level == 1 else [(LOW, .02), (b.RIM, .012)]
    rings = [ring(*h) for h in heights]
    for i in range(4):
        j = (i + 1) % 4
        d.skin([[r[i], r[j]] for r in rings], closed=False, reach=.05, deep=.16)
    if level < 3:
        d.face(*rings[0][::-1], reach=.05, deep=.1)


def lid(d, steps):
    deep = b.DEEP + b.LEAN + .034
    line = [(x, z + .008) for x, _, z in b.arc(0, b.ROUND, steps=steps)]
    d.skin([[(x, deep, z), (x, -deep, z)] for x, z in line], closed=False, reach=.05, deep=.1)
    for s in (-1, 1):
        edge = [(x, s * deep, z) for x, z in line]
        d.face(*(edge if s > 0 else edge[::-1]), reach=.04, deep=.1)


def feet(d, sides, level):
    for x in (-1, 1):
        for y in (-1, 1):
            c = (x * (b.WIDE - .11), y * (b.DEEP - .11), 0)
            if level == 1:
                d.lathe([(.10, .07), (.166, .18), (.166, .225), (.10, .31), (.13, .36), (.13, .41)], c, sides=sides, reach=.03)
                d.box((c[0] - .21, c[1] - .21, 0), (c[0] + .21, c[1] + .21, .07), "d", reach=.03)
            else:
                d.bar([(c[0], c[1], 0), (c[0], c[1], LOW)], .31, .31, (1, 0, 0), sides, reach=.06, deep=.16)


def beds(d, level):
    for s in (-1, 1):
        y0, y1 = s * 1.02, s * 1.495
        turn = lambda *line: line if s > 0 else line[::-1]
        for t in (-1, 1):
            side = [(t * OUT, y0, AXLE - TALL), (t * OUT, y1, AXLE - TALL), (t * OUT, y1, AXLE + TALL), (t * OUT, y0, AXLE + TALL)]
            d.face(*(side if t * s > 0 else side[::-1]), reach=.03, deep=.08)
        d.face(*turn((OUT, y0, TOP), (OUT, y1, TOP), (-OUT, y1, TOP), (-OUT, y0, TOP)), reach=.03, deep=.1)
        d.face(*turn((OUT, y1, TOP), (OUT, y1, AXLE - TALL), (-OUT, y1, AXLE - TALL), (-OUT, y1, TOP)), reach=.03, deep=.1)
        if level < 3:
            d.face(*turn((-OUT, y0, AXLE - TALL), (-OUT, y1, AXLE - TALL), (OUT, y1, AXLE - TALL), (OUT, y0, AXLE - TALL)), reach=.03, deep=.1)


def one(d):
    body(d, 1)
    feet(d, 8, 1)
    d.node = "lid"
    lid(d, 14)
    d.node = "gauge"
    p = Vector(b.wall("s") @ Vector((.905, .33, .02)))
    d.face(*((p.x + x, p.y, p.z + z) for x, z in ((-.075, -.013), (.075, -.013), (.075, .013), (-.075, .013))), reach=.02, deep=.04)
    d.node = ""


def two(d):
    body(d, 2)
    lid(d, 6)
    feet(d, 5, 2)
    beds(d, 2)


def three(d):
    body(d, 3)
    lid(d, 3)
    beds(d, 3)


LEVELS = {1: (one, 4500, 1, .008), 2: (two, 500, 1, .02), 3: (three, 0, 1, 0)}
