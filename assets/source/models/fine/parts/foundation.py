"""Floor of a building, 4 x 4 m and 0.5 m high, its middle at 0, 0 and its top at z 0.

Dressed blocks round the edge, held by iron cramps set in lead; cut slabs on a bed of lime; one drain along y with
cast grates, open at both ends, so that it runs on through the next foundation.
"""
from parts.shared import *

H, GAP, RIM = 2.0, .004, .36       # half the side; joint; how wide the edge stones are on top
DRAIN = .095                       # half the drain


def block(low, high, side, edge=.007, margin=0):
    """A block of stone. margin: its outer face keeps a smooth frame round a raised, pointed panel. side: which way it looks."""
    size = [b - a for a, b in zip(low, high)]
    middle = [(a + b) / 2 for a, b in zip(low, high)]
    box("stone_cut", size, middle, edge=edge, grain=0 if side[1] else 1)
    if margin:
        across = 0 if side[1] else 1
        w, h = size[across] / 2 - margin, size[2] / 2 - margin
        face = [middle[0], middle[1], middle[2]]
        out = 1 - across
        face[out] += side[out] * size[out] / 2
        ring = [(-w, 0), (-w + h * .8, -h), (w - h * .8, -h), (w, 0), (w - h * .8, h), (-w + h * .8, h)]
        plate("stone_cut", ring, .016, face, towards((side[0], side[1], 0)), edge=.006)


def course(z0, z1, back, deep, parts_, margin=0, edge=.007, drain=False):
    """One course round all four sides. The corners change from the one side to the other with every course."""
    f = H - back
    for s in (-1, 1):
        for turn_, n in ((0, parts_), (1, parts_)):
            corner = (turn_ + n) % 2 == 0           # this side holds the corner stones
            reach = f if corner else f - deep - GAP
            cuts = [-reach + 2 * reach * i / n for i in range(n + 1)]
            for a, b in zip(cuts, cuts[1:]):
                spans = [(a, b)]
                if drain and turn_ == 0 and a < 0 < b:
                    spans = [(a, -DRAIN - GAP / 2), (DRAIN + GAP / 2, b)]
                for p, q in spans:
                    p, q = p + GAP / 2, q - GAP / 2
                    if turn_ == 0:
                        block((p, min(s * f, s * (f - deep)), z0 + GAP / 2), (q, max(s * f, s * (f - deep)), z1 - GAP / 2), (0, s), edge, margin)
                    else:
                        block((min(s * f, s * (f - deep)), p, z0 + GAP / 2), (max(s * f, s * (f - deep)), q, z1 - GAP / 2), (s, 0), edge, margin)


def cramp(x, y, along):
    """Iron cramp across a joint: two wide ends in lead."""
    turn = Matrix() if along == "x" else turned(0, 0, pi / 2)
    shape = [(-.085, -.021), (-.052, -.021), (-.034, -.010), (.034, -.010), (.052, -.021), (.085, -.021)]
    bigger = [(-.092, -.028), (-.049, -.028), (-.031, -.017), (.031, -.017), (.049, -.028), (.092, -.028)]
    plate("steel", bigger + [(x_, -y_) for x_, y_ in bigger[::-1]], .010, (x, y, -.0042), turn, edge=0)
    plate("iron_forged", shape + [(x_, -y_) for x_, y_ in shape[::-1]], .012, (x, y, -.0040), turn, edge=.002, rounds=1)
    for s in (-1, 1):
        with placed((x, y, .002), turn):
            lathe("iron_forged", [(.008, 0), (.006, .0035), (0, .005)], (s * .066, 0, 0), sides=10)


def grate(y, long):
    """Cast grate in the drain: a row of pointed slots, a gear-shaped rose in the middle."""
    w, h = DRAIN - .0045, long / 2 - .0025
    holes, count = [], 13
    for i in range(count):
        t = -h + .030 + (2 * h - .060) * (i + .5) / count
        if abs(t) < .055:
            continue
        for s in (-1, 1):
            tall = [(.010, t - .0085), (.050, t - .0085), (.068, t), (.050, t + .0085), (.010, t + .0085)]
            holes.append(tall if s > 0 else [(-x, q) for x, q in tall[::-1]])
    for i in range(8):
        a, b = 2 * pi * i / 8 + .13, 2 * pi * (i + 1) / 8 - .13
        holes.append([(r * math.cos(t), r * math.sin(t)) for r, ts in ((.040, (a, (a + b) / 2, b)), (.020, (b - .1, a + .1))) for t in ts])
    plate("iron_cast", rect(2 * w, 2 * h), .016, (0, y, -.0095), holes=holes, edge=.0015, rounds=1)
    lathe("iron_cast", [(.013, 0), (.012, .002), (.004, .003), (0, .003)], (0, y, -.0015), sides=16)
    for x in (-.0712, 0, .0712):       # ribs under the grate
        box("iron_cast", (.009, 2 * h - .01, .022), (x, y, -.0285), edge=0)


def make():
    course(-.50, -.325, .0, .30, 5, edge=.010)
    course(-.325, -.150, .018, .28, 6, margin=.022, edge=.006)
    course(-.150, 0, .0, RIM, 5, edge=.010, drain=True)
    box("lime", (3.44, 3.44, .10), (0, 0, -.20), edge=0)
    # Cramps over the joints of the edge stones.
    f = H
    for s in (-1, 1):
        for turn_ in (0, 1):
            corner = (turn_ + 5) % 2 == 0
            reach = f if corner else f - RIM - GAP
            for i in range(1, 5):
                p = -reach + 2 * reach * i / 5
                cramp(*((p, s * (f - .13)) if turn_ == 0 else (s * (f - .13), p)), "x" if turn_ == 0 else "y")
        for t in (-1, 1):
            cramp(s * (H - RIM - GAP / 2), t * (H - .22), "x")
    # Slabs: rows across, their joints moved by half a stone, a narrow border at the drain.
    near, far = DRAIN + GAP, H - RIM - GAP / 2
    curb = near + .13
    for s in (-1, 1):
        n = 6
        for i in range(n):
            a, b = -far + 2 * far * i / n, -far + 2 * far * (i + 1) / n
            box("stone_cut", (curb - near - GAP, b - a - GAP, .15), (s * (near + curb - GAP) / 2, (a + b) / 2, -.075), edge=.006, grain=1)
        rows = 8
        for r in range(rows):
            a, b = -far + 2 * far * r / rows, -far + 2 * far * (r + 1) / rows
            shares = (0, .37, .70, 1) if r % 2 else (0, .22, .55, 1)
            for p, q in zip(shares, shares[1:]):
                p, q = curb + (far - curb) * p, curb + (far - curb) * q
                size = (q - p - GAP, b - a - GAP, .149)
                sink = dice().uniform(0, .0015)
                box("stone_cut", size, (s * (p + q) / 2, (a + b) / 2, -.0745 - sink), turned(dice().uniform(-.0012, .0012), dice().uniform(-.0012, .0012)), edge=.005, rounds=1, grain=dice().choice((0, 1)))
    # Drain: a stone channel with cast grates on an iron frame.
    d = DRAIN + .001
    path = [(-d, -.1495), (d, -.1495), (d, -.105), (.060, -.118), (.030, -.131), (0, -.135), (-.030, -.131), (-.060, -.118), (-d, -.105)]
    for i in range(4):
        plate("stone_cut", path, 1.0 - .002, (0, -1.5 + i, 0), FRONT, edge=.002)
    for s in (-1, 1):
        ledge = [(DRAIN - .018, -.0235), (DRAIN, -.0235), (DRAIN, -.0008), (DRAIN - .003, -.0008), (DRAIN - .003, -.0178), (DRAIN - .018, -.0178)]
        plate("iron_forged", [(s * x, z) for x, z in ledge][::s], 2 * H, turn=FRONT, edge=0)
    for i in range(8):
        grate(-1.75 + .5 * i, .5)
