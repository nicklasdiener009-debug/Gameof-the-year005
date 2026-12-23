"""Fire rings, vats, liquid and froth, spouts and the drawing basin."""
from workshops.shared import *
from parts.shared import many
from boiling_vat.const import *
from boiling_vat.slim import slim

HOLES = [(180, 228), (180, 228), (180, 228)]    # fire holes of each ring, degrees
SOOT = [((-1.5, y, .9), .7, .7) for y in VATS]


def ring(y, holes):
    def gone(a, z):
        return z < .70 and any(abs((math.degrees(a) - h + 180) % 360 - 180) < 11 for h in holes)
    round_wall("brick_fire", lambda f: (R_RING, .12 + .84 * f), 7, 32, (0, y, 0), leave=gone, bow=2, deep=.16, edge=.004)
    round_wall("stone_cut", lambda f: (R_RING + .07, .0 + .12 * f), 1, 24, (0, y, 0), bow=2, deep=.3)
    round_wall("stone_cut", lambda f: (R_RING + .045 - .02 * f, .96 + .11 * f), 1, 24, (0, y, 0), bow=3, deep=.27)
    lathe("hot", [(0, .12), (1.0, .12), (.9, .2), (.45, .42), (0, .5)], (0, y, 0), sides=20)
    for h in holes:
        a = math.radians(h)
        with placed((math.cos(a) * (R_RING + .02), y + math.sin(a) * (R_RING + .02), .12), turned(0, 0, a + pi / 2)):
            pointed_stones("stone_cut", .50, .30, .12, .14, (0, 0, 0), stones=7)
            for s in (-1, 1):
                for i in range(2):
                    box("stone_cut", (.12, .14, .148), (s * .31, 0, .075 + .15 * i))
            box("iron_forged", (.56, .05, .03), (0, -.03, .015))
            for s in (-.16, -.053, .053, .16):
                rod("iron_forged", (s, -.01, .02), (s, -.01, .2), .009, sides=6)


def vat(y):
    o = [(0, .76), (.7, .78), (1.14, .90), (1.33, 1.12), (R_VAT, 1.45), (R_VAT, RIM - .07), (1.455, RIM - .045), (1.455, RIM - .005),
         (1.43, RIM), (1.34, RIM - .01), (1.33, RIM - .08), (1.33, 1.45), (1.2, 1.15), (.7, .9), (0, .86)]
    lathe("copper", o, (0, y, 0), sides=40)
    for z, r in ((1.36, 1.388), (RIM - .16, R_VAT + .004)):
        lathe("iron_forged", [(r - .02, z - .035), (r + .006, z - .035), (r + .014, z - .02), (r + .014, z + .02), (r + .006, z + .035), (r - .02, z + .035)], (0, y, 0), sides=40)
    for i in range(32):
        a = 2 * pi * (i + .5) / 32
        rivet((math.cos(a) * 1.454, y + math.sin(a) * 1.454, RIM - .025), towards((math.cos(a), math.sin(a), 0)), .016)
        rivet((math.cos(a) * (R_VAT - .002), y + math.sin(a) * (R_VAT - .002), 1.62), towards((math.cos(a), math.sin(a), 0)), .018, "bronze")
    lathe("slate", [(0, SURF - .02), (1.335, SURF - .02), (1.335, SURF), (0, SURF)], (0, y, 0), sides=40)


def froth(cx, cy, wide, deep, count, seed):
    r = random.Random(seed)
    spots = []
    for i in range(count):
        a, q = r.random() * 2 * pi, math.sqrt(r.random())
        s = r.uniform(.35, 1.0)
        spots.append(Matrix.Translation((cx + math.cos(a) * q * wide, cy + math.sin(a) * q * deep, SURF - .006)) @ Matrix.Scale(s, 4))
    many(lambda: lathe("lime", [(.085, 0), (.07, .022), (.04, .038), (0, .044)], sides=7), spots)


def spout(a, b, x=.45):
    """A copper lip from rim to rim: the way of the goods from one vat to the next."""
    long = b - a
    for part, size, off in (("floor", (.46, long, .025), (0, 0)), ("w", (.025, long, .12), (-.23, .055)), ("e", (.025, long, .12), (.23, .055))):
        box("copper", size, (x + off[0], (a + b) / 2, RIM - .01 + off[1]), edge=.004)
    box("lime", (.40, long - .04, .012), (x, (a + b) / 2, RIM + .012), edge=.003)
    for y in (a + .03, b - .03):
        box("iron_forged", (.53, .035, .02), (x, y, RIM - .032), edge=.002)


def basin():
    a, b, rim = BASIN
    mid, long = (a + b) / 2, b - a
    for s in (-1, 1):
        box("copper", (.04, long, rim - 1.05), (s * .60, mid, (rim + 1.05) / 2))
        box("copper", (1.24, .04, rim - 1.05), (0, mid + s * (long / 2 - .02), (rim + 1.05) / 2))
        box("iron_forged", (.07, long + .06, .05), (s * .60, mid, rim), edge=.006)
        box("iron_forged", (1.3, .07, .05), (0, mid + s * (long / 2 - .02), rim), edge=.006)
        for i in range(9):
            for z in (1.12, 1.64):
                rivet((s * .622, a + .1 + i * (long - .2) / 8, z), towards((s, 0, 0)), .015, "bronze")
    box("copper", (1.22, long, .04), (0, mid, 1.07))
    box("slate", (1.17, long - .06, .02), (0, mid, 1.60), edge=.002)
    for y in (a + .22, b - .22):            # brick piers
        flat_wall("brick_fire", 1.3, .96, .24, .12, .28, (0, y, 0), edge=.004)
        box("stone_cut", (1.4, .32, .09), (0, y, 1.005), edge=.01)


def make():
    for i, y in enumerate(VATS):
        ring(y, HOLES[i])
        vat(y)
        froth(-.1, y, 1.22, 1.22, 46, 3 + i)
        mark(f"fire_{i + 1}", (-1.1, y, .35))
    froth(0, 4.3, .5, .85, 22, 9)
    spout(VATS[0] + 1.34, VATS[1] - 1.34)
    spout(VATS[1] + 1.34, VATS[2] - 1.34)
    spout(VATS[2] + 1.34, BASIN[0] + .08)
    basin()
    slim()
