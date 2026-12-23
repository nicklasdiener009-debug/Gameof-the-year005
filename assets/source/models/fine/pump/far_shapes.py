"""The simple shapes of the bellows pump for greater distances, see ../far.py. Metres; x east, y north, z up."""
import math

from pump import body as b

SIZE, GRID, MARKS, INSIDE = 1024, .6, {}, {}
OWN = {"shaft": 420, "crank": 800, "beam": 800, "north_plate": 240, "south_plate": 240, "north_pleats": 0, "south_pleats": 0, "north_strap": 0, "south_strap": 0}
POINTS = {"port_pipe_in_1": ((0, -1, 2.5), {}), "port_pipe_out_1": ((0, 1, 2.5), {}), "port_drive": ((-1, 0, b.SHAFT), {}), "port_drive_2": ((1, 0, b.SHAFT), {}),
          "slot_drive": ((-.95, 0, b.SHAFT), {})}
OUT = b.CLEAR / 2 + b.BAND / 2


def near(area, node, low, high, size):
    """How far the surface of a part may move in level 0."""
    if size < 1e-5:
        return None
    return .0018 if max(high - low) < .15 else .0026


def slab(d, level):
    if level == 1:
        ring = lambda q, z: [(-q, -q, z), (q, -q, z), (q, q, z), (-q, q, z)]
        d.skin([ring(.97, 0), ring(.97, .095), ring(.94, b.SLAB)], reach=.04)
        d.face(*ring(.94, b.SLAB), reach=.04)
    else:
        d.box((-.97, -.97, 0), (.97, .97, b.SLAB), "d", reach=.04)


def arches(d, steps, sides=4):
    line = b.pointed(b.CLEAR, b.SPRING, 14, b.SHARP)
    half = line[:15]
    for s in (-1, 1):
        for t in (-1, 1):
            path = [half[round(14 * i / steps)] for i in range(steps + 1)]
            path = [(path[0][0], b.SLAB)] + path
            out = b.outward(path, b.BAND / 2)
            out[0] = (path[0][0] - b.BAND / 2, b.SLAB)
            out[-1] = (0, out[-1][1])
            d.bar([(s * b.ARCH, -t * x, z) for x, z in out], b.THICK, b.BAND, (1, 0, 0), sides, reach=.04)


def leather(d, side, sides, folds):
    line = [(.262 if i % 2 else .342, b.STILL + (b.TOP - b.STILL) * i / (2 * folds)) for i in range(2 * folds + 1)] if folds else [(.32, b.STILL - .04), (.32, b.TOP + .08)]
    d.lathe(line, (0, side * b.X, 0), sides, reach=.05)


def pipe(d, s, sides, steps=0, wide=2 * b.WIDE, **more):
    """steps: points in each bend, or sharp corners."""
    way = b.way(s)
    way[0] = (*way[0][:2], b.SLAB)
    d.bar(b.bent(way, .170, steps) if steps else way, wide, wide, (0, 1, 0), sides, reach=.04, deep=.08, **more)


def mouth(d, s, sides):
    turn = lambda r, y: [(r * math.cos(2 * math.pi * k / sides), s * y, 2.5 - s * r * math.sin(2 * math.pi * k / sides)) for k in range(sides)]
    d.skin([turn(.105, .86), turn(.200, .955), turn(.226, .960), turn(.226, 1.0)], reach=.03, deep=.06)
    d.face(*turn(.226, 1.0), reach=.02, deep=.4)


def one(d):
    slab(d, 1)
    arches(d, 7)
    for s in (-1, 1):
        d.node = "north_pleats" if s > 0 else "south_pleats"
        leather(d, s, 16, 6)
        d.node = "north_strap" if s > 0 else "south_strap"
        d.bar([(0, s * (b.HEAD - .003), b.BEAM), (0, s * (b.HEAD - .003), b.TOP + .15)], .066, .008, (1, 0, 0), 4, reach=.02)
        d.node = ""
        d.lathe([(.12, .226), (.232, .29), (.27, .42), (.342, .436), (.342, .470)], (0, s * b.X, 0), 14, reach=.03)
        pipe(d, s, 12, 3)
        mouth(d, s, 14)
    d.lathe([(.105, .60), (.174, .70), (.186, .80), (.186, .90), (.174, .99), (.105, 1.09)], (b.RISER, b.SIDEWAYS, 0), 12, reach=.03)


def two(d):
    slab(d, 2)
    arches(d, 3)
    d.bar([(-1, 0, b.SHAFT), (1, 0, b.SHAFT)], .10, .10, (0, 1, 0), 4, reach=.05)
    for s in (-1, 1):
        d.bar([(s * .87, 0, b.SHAFT), (s, 0, b.SHAFT)][::s], .20, .20, (0, 1, 0), 6, ends=True, reach=.03)
    for s in (-1, 1):
        leather(d, s, 8, 2)
        d.disc(.33, (0, s * b.X, b.TOP + .06), 8, reach=.12, deep=.2)
        pipe(d, s, 6)
        mouth(d, s, 7)
        d.bar([(0, s * .10, b.BEAM), (0, s * .57, b.BEAM)], .10, .17, (1, 0, 0), 4, ends=True, reach=.05)
    d.lathe([(.105, .60), (.186, .78), (.186, .92), (.105, 1.09)], (b.RISER, b.SIDEWAYS, 0), 6, reach=.04)


def three(d):
    slab(d, 3)
    arches(d, 2, 3)
    for s in (-1, 1):
        d.lathe([(.34, .14), (.34, b.TOP + .08)], (0, s * b.X, 0), 4, reach=.1, deep=.3)
        pipe(d, s, 3, wide=.26)


LEVELS = {1: (one, 9000, 1, .008), 2: (two, 1500, 1, .02), 3: (three, 0, 1, 0)}
