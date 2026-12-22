"""Raised walkway, 4 m along x and 1.32 m deep, top of the planks at z 0, its middle at 0, 0.

It hangs on the posts of the wall at its +y side: the brackets' feet lie on y WALL at x -1.92 and 1.92. The gap of
0.18 m between planks and wall leaves room for the rain pipe.
"""
from parts.shared import *

HALF = .66                               # half the depth
WALL = .84
THICK = .045
BEAMS, WIDE, HIGH = (-.50, .50), .14, .22
ARM = (-THICK - HIGH - .130, -THICK - HIGH)      # arm of the bracket, under the beams


def support(x):
    """Bracket: a piece on the wall post, an arm with a carved end, between them half a pointed arch. Pegged."""
    low, high = ARM
    drop, wide = .98, .115
    foot = high - drop - .13
    # Wall piece; its foot is carved to a hanging point.
    line = [(WALL, high), (WALL - .085, high), (WALL - .085, foot + .10), (WALL - .078, foot + .085), (WALL - .078, foot + .070)]
    line += [(WALL - .078 * math.cos(t), foot + .070 - .070 * math.sin(t)) for t in (pi / 2 * i / 6 for i in range(1, 7))]
    plate("oak", flat(line), wide, (x, 0, 0), SIDE, edge=.005, rounds=1, grain=1)
    # Arm: hollow and round at its end, as the carpenter ends a beam.
    e, h = -HALF + .010, high - low
    end = [(e, high), (e, high - h * .34)]
    end += [(e + .050 * math.sin(t), high - h * .34 - h * .28 * (1 - math.cos(t))) for t in (pi / 2 * i / 5 for i in range(1, 6))]
    end += [(e + .062 + .070 * (1 - math.cos(t)), high - h * .62 - h * .38 * math.sin(t)) for t in (pi / 2 * i / 6 for i in range(7))]
    plate("oak", flat(end + [(WALL - .086, low), (WALL - .086, high)]), wide, (x, 0, 0), SIDE, edge=.005, rounds=1, grain=0)
    # Brace.
    run, rise, band = 1.06, drop - (high - low) - .02, .095
    outer = quarter(run, rise, 14)[0]
    inner = outward(outer, -band)
    top = max(i for i, p in enumerate(inner) if p[1] < 0)
    ring = [(p, z) for p, z in outer] + [(outer[-1][0], 0)] + [(inner[top][0], 0)] + inner[top::-1]
    ring = [(max(0, p), min(0, z)) for p, z in ring]
    start = WALL - .086
    plate("oak", flat([(start - p, low - .001 + z) for p, z in ring]), .080, (x, 0, 0), SIDE, edge=.005, rounds=1, grain=1)
    for s in (-1, 1):
        for y, z, out in ((WALL - .045, high - .045, wide), (WALL - .045, high - .095, wide), (start - .040, low - rise + .080, .080), (start - run + .115, low - .028, .080)):
            peg((x + s * out / 2, y, z), (s, 0, 0), .012, .006)
    # Forged strap over the wall piece: it goes through to the post and is wedged there.
    for z in (high - .28, foot + .22):
        box("iron_forged", (wide + .036, .008, .036), (x, WALL - .089, z), edge=.002, rounds=1)
        for s in (-1, 1):
            box("iron_forged", (.008, .089, .036), (x + s * (wide / 2 + .0045), WALL - .0445, z), edge=.002, rounds=1)
            lathe("iron_forged", [(.0, 0), (.011, 0), (.009, .007), (0, .010)], (x + s * .030, WALL - .093, z), towards((0, -1, 0)), sides=6)


def make():
    n = 20
    each = 4 / n
    for i in range(n):
        x = -2 + each * (i + .5)
        box("oak", (each - .006, 2 * HALF + dice().uniform(-.006, .002), THICK - dice().uniform(0, .0015)), (x, 0, -THICK / 2 - .0005), turned(0, dice().uniform(-.0015, .0015)), edge=.005, rounds=1, grain=1)
        for y in BEAMS:
            for s in (-1, 1):
                nail((x + s * .055, y + s * .018, -.0012), (0, 0, 1), .014)
    for y in BEAMS:
        z = -THICK - HIGH / 2 - .001
        timber("oak", (-1.999, y, z), (1.999, y, z), WIDE, HIGH, .016, .24)
    for s in (-1, 1):                    # edge strip
        box("iron_forged", (3.998, .006, .040), (0, s * (HALF + .0035), -.0240), edge=.0015, rounds=1, grain=0)
        for i in range(10):
            nail((-2 + .4 * (i + .5) + .1 * (i % 2 - .5), s * (HALF + .0065), -.024), (0, s, 0), .013)
    for x in (-1.92, 1.92):
        support(x)
