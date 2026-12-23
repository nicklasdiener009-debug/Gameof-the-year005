"""What stands about the team's start and stops a body: a woodshed, carts, a smith's corner, a well,
casks and crates, a fire place and rail fences, all as small upright boxes of the kinds that
abbey_blocks.py knows. Called by build_map.py.

Everything stands round the edge of the yard's level ground, which stays free for building.
Places are metres east and SOUTH of the yard's middle, as in shaped.json; inside one thing x goes
east, z north and y up from the ground under it.
"""
import random

import numpy as np

import abbey_blocks
import pack

# A thing on the ground reaches this far into it, or a hollow shows light under it.
ROOT = .3


class Thing(abbey_blocks.Place):
    def __init__(self, x, z, floor, seed):
        self.x, self.z, self.floor = x, z, floor
        self.blocks, self.spots = [], []
        self.rng = random.Random(seed)

    def at(self, kind, x, z, wide, deep, y0, y1):
        """A box by its middle; what starts on the ground is rooted in it."""
        self.box(kind, x - wide / 2, z - deep / 2, x + wide / 2, z + deep / 2, y0 - ROOT if y0 == 0 else y0, y1)

    def along(self, turned, kind, a0, b0, a1, b1, y0, y1):
        """A box given along and across a thing that faces east (`turned` False) or north."""
        if turned:
            a0, b0, a1, b1 = b0, a0, b1, a1
        self.box(kind, a0, b0, a1, b1, y0, y1)


def cask(t, x, z, high=.95, wide=.62, y=0.0):
    """Eight-sided by two crossed boxes, wider in the middle, with two hoops."""
    for kind, w, low, top in (("timber", wide, 0, high), ("cover", wide + .08, high * .3, high * .7),
                              ("roof", wide + .06, high * .14, high * .2), ("roof", wide + .06, high * .78, high * .84)):
        t.at(kind, x, z, w, w * .62, y + low, y + top)
        t.at(kind, x, z, w * .62, w, y + low, y + top)
    t.at("floor", x, z, wide * .5, wide * .5, y + high, y + high + .03)


def crate(t, x, z, side=.75, y=0.0):
    t.at("cover", x, z, side - .08, side - .08, y, y + side - .06)
    for a in (-1, 1):
        for b in (-1, 1):
            t.at("timber", x + a * (side / 2 - .05), z + b * (side / 2 - .05), .1, .1, y, y + side)
    t.at("floor", x, z, side, side, y + side - .08, y + side - .02)
    t.at("timber", x, z, side + .02, .1, y + side * .45, y + side * .57)
    t.at("timber", x, z, .1, side + .02, y + side * .45, y + side * .57)


def sack(t, x, z, y=0.0):
    w, d = t.rng.uniform(.5, .62), t.rng.uniform(.34, .42)
    t.at("pillar", x, z, w, d, y, y + .24)
    t.at("wall", x, z, w * .8, d * .85, y + .24, y + .36)
    t.at("fence", x + w * .4, z, .1, .14, y + .2, y + .3)


def wheel(t, turned, a, b, r=.62):
    """An upright wheel whose face looks across the cart: a stepped rim, spokes and a hub."""
    def bar(kind, a0, y0, a1, y1, thick=.1):
        t.along(turned, kind, a + a0, b - thick / 2, a + a1, b + thick / 2, r + y0, r + y1)

    rim, half, step = .11, r * .42, r * .72
    for s in (1, -1):
        bar("roof", -half, s * r - (rim if s > 0 else 0), half, s * r + (0 if s > 0 else rim))
        bar("roof", s * r - (rim if s > 0 else 0), -half, s * r + (0 if s > 0 else rim), half)
        for u in (1, -1):
            bar("roof", min(s * half, s * step), min(u * step, u * (r - .03)), max(s * half, s * step), max(u * step, u * (r - .03)))
            bar("roof", min(s * step, s * (r - .03)), min(u * half, u * step), max(s * step, s * (r - .03)), max(u * half, u * step))
    bar("timber", -r + rim, -.035, r - rim, .035, .06)
    bar("timber", -.035, -r + rim, .035, r - rim, .06)
    bar("floor", -.13, -.13, .13, .13, .2)


def cart(t, turned, long=2.4, wide=1.2, load="sacks", shafts=1):
    """A two- or four-wheeled cart: bed, side boards, stakes, shafts and what it carries."""
    a0, a1, b = -long / 2, long / 2, wide / 2
    for k in range(5):
        t.along(turned, ("floor", "timber", "cover")[k % 3], a0, -b + k * wide / 5 + .01, a1, -b + (k + 1) * wide / 5 - .01, .72, .82)
    for s in (-1, 1):
        for low, top in ((.86, 1.0), (1.08, 1.2)):
            t.along(turned, "timber", a0, s * b - .04, a1, s * b + .04, low, top)
        for k in range(4):
            at = a0 + .06 + k * (long - .12) / 3
            t.along(turned, "roof", at - .05, s * (b + .06) - .045, at + .05, s * (b + .06) + .045, .66, 1.28)
        t.along(turned, "timber", a1, s * b * .7 - .05, a1 + 1.5 * shafts, s * b * .7 + .05, .62, .72)
        for axle in ((0,) if long < 2.6 else (a0 + .65, a1 - .65)):
            wheel(t, turned, axle, s * (b + .2))
    t.along(turned, "roof", -.08, -b - .26, .08, b + .26, .55, .68)
    t.along(turned, "timber", a0 - .04, -b, a0 + .04, b, .82, 1.15)
    t.along(turned, "roof", a1 + 1.4 * shafts, -.08, a1 + 1.52 * shafts, .08, 0, .66)
    spots = [(a0 + .4 + i * .58, j) for i in range(int((long - .3) / .58)) for j in (-.27, .27)]
    for a, c in spots:
        x, z = (c, a) if turned else (a, c)
        if load == "sacks":
            sack(t, x, z, .82)
            if t.rng.random() < .4:
                sack(t, x, z, 1.17)
        elif load == "casks":
            cask(t, x, z, .6, .42, .82)


def woodshed(t):
    """A lean-to open to the east, stacked full of split wood."""
    for z in (-2.6, 0, 2.6):
        t.at("roof", .9, z, .18, .18, 0, 2.35)
        t.at("roof", -.9, z, .18, .18, 0, 1.85)
        t.at("timber", 0, z, 2.1, .12, 1.78, 1.9)
    t.at("timber", .9, 0, .14, 5.5, 2.3, 2.45)
    t.at("timber", -.9, 0, .14, 5.5, 1.82, 1.97)
    for k in range(7):
        x, y = -1.2 + k * .39, 1.93 + k * .095
        t.at(("roof", "roof", "timber")[t.rng.randrange(3)], x, t.rng.uniform(-.06, .06), .46, 5.9 + t.rng.uniform(-.15, .15), y, y + .07)
    for k in range(9):
        y = .02 + k * .2
        t.at(("timber", "floor")[k % 2], -1.0, 0, .06, 5.3, y, y + .18)
    for row in range(6):
        z = -2.45
        while z < 2.4:
            w = t.rng.uniform(.19, .29)
            if row < 4 or t.rng.random() < (.75 if row == 4 else .35):
                y, long = row * .235, t.rng.uniform(.62, .8)
                t.at("roof", -.38, z + w / 2, long, w * .96, y + (0 if row == 0 else .005), y + .22)
                end = -.38 + long / 2
                t.at(("cover", "floor", "cover", "timber")[t.rng.randrange(4)], end + .015, z + w / 2, .03, w * .78, y + .035, y + .19)
            z += w + .01


def chopping(t):
    for w, d in ((.62, .42), (.42, .62)):
        t.at("timber", 0, 0, w, d, 0, .5)
    t.at("cover", 0, 0, .44, .44, .5, .52)
    t.at("cover", .04, 0, .05, .05, .52, .95)
    t.at("roof", .04, .07, .06, .2, .52, .64)
    for _ in range(26):
        x, z = t.rng.uniform(-1.1, 1.1), t.rng.uniform(-1.1, 1.1)
        if abs(x) > .4 or abs(z) > .4:
            long = t.rng.uniform(.25, .5)
            a, b = (long, .12) if t.rng.random() < .5 else (.12, long)
            t.at(("cover", "floor", "timber")[t.rng.randrange(3)], x, z, a, b, 0, t.rng.uniform(.07, .14))


def anvil(t):
    for w, d in ((.66, .46), (.46, .66)):
        t.at("timber", 0, 0, w, d, 0, .5)
    t.at("roof", 0, 0, .5, .3, .5, .58)
    t.at("roof", 0, 0, .26, .18, .58, .72)
    t.at("roof", -.04, 0, .62, .26, .72, .88)
    t.at("roof", .36, 0, .18, .17, .76, .86)
    t.at("roof", .5, 0, .1, .09, .79, .85)
    t.at("fence", -.1, 0, .34, .2, .88, .895)
    t.at("cover", -.15, .02, .42, .045, .895, .94)
    t.at("roof", .1, .02, .11, .16, .895, .99)


def rack(t):
    """Two posts and two rails with tongs, hammers and hoops hung on them; faces east."""
    for z in (-1.1, 1.1):
        t.at("timber", 0, z, .14, .14, 0, 1.85)
    t.at("timber", 0, 0, .1, 2.5, 1.6, 1.72)
    t.at("timber", 0, 0, .08, 2.3, .82, .9)
    z = -.9
    while z < .95:
        low = t.rng.uniform(.75, 1.15)
        t.at("cover", .09, z, .04, .05, low, 1.72)
        if t.rng.random() < .5:
            t.at("roof", .1, z, .09, .2, low - .12, low)
        else:
            for s in (-.05, .05):
                t.at("roof", .1, z + s, .04, .035, low - .28, low)
        z += t.rng.uniform(.24, .36)


def trough(t, long=2.0):
    for x in (-long / 2 + .06, long / 2 - .06):
        t.at("roof", x, 0, .12, .66, 0, .62)
    for z in (-.28, .28):
        t.at("timber", 0, z, long - .2, .09, .18, .58)
    t.at("floor", 0, 0, long - .2, .5, .12, .2)
    t.at("roof", 0, 0, long - .24, .46, .2, .46)


def well(t):
    ring = ((0, .75, .7, .28), (0, -.75, .7, .28), (.75, 0, .28, .7), (-.75, 0, .28, .7),
            (.52, .52, .42, .42), (-.52, .52, .42, .42), (.52, -.52, .42, .42), (-.52, -.52, .42, .42))
    for x, z, w, d in ring:
        top = .72 + t.rng.uniform(-.03, .03)
        t.at(("stone", "wall", "fence")[t.rng.randrange(3)], x, z, w, d, 0, top)
        t.at("pillar", x, z, w + .05, d + .05, top, top + .12)
    t.at("roof", 0, 0, 1.1, 1.1, 0, .12)
    for x in (-.82, .82):
        t.at("timber", x, 0, .16, .2, 0, 2.3)
    t.at("timber", 0, 0, 1.9, .14, 1.62, 1.76)
    t.at("fence", .1, 0, .035, .035, 1.05, 1.62)
    for w, low, top in ((.3, .84, 1.08), (.34, .98, 1.02)):
        t.at("floor", .1, 0, w, w, low, top)
    for k in range(4):
        z, y = .78 - k * .22, 2.2 + k * .14
        for s in (-1, 1):
            t.at("roof", 0, s * z, 2.2, .26, y, y + .08)
    t.at("timber", 0, 0, 2.3, .14, 2.7, 2.8)


def fire(t):
    """A burnt-down cooking fire in a ring of stones, a pot on an iron frame, two logs to sit on."""
    for k in range(13):
        a = k * 2 * np.pi / 13
        w = t.rng.uniform(.18, .28)
        t.at(("stone", "fence", "wall")[k % 3], .62 * np.cos(a), .62 * np.sin(a), w, w * t.rng.uniform(.8, 1.1), 0, t.rng.uniform(.14, .24))
    t.at("stairs", 0, 0, .8, .8, 0, .03)
    for x, z, w, d, low in ((0, 0, .8, .14, .05), (.05, .1, .13, .7, .12), (-.1, -.12, .55, .12, .15)):
        t.at("roof", x, z, w, d, low, low + .11)
    for x in (-.8, .8):
        t.at("roof", x, 0, .07, .07, 0, 1.35)
    t.at("roof", 0, 0, 1.75, .06, 1.3, 1.36)
    t.at("roof", 0, 0, .025, .025, .86, 1.3)
    t.at("roof", 0, 0, .42, .42, .52, .82)
    t.at("fence", 0, 0, .48, .48, .82, .87)
    for x, z, w, d in ((0, 1.7, 2.0, .36), (-1.75, .1, .36, 1.6)):
        t.at("timber", x, z, w, d, 0, .42)
        t.at("cover", x, z, w - .1 if w > d else w * .7, d * .7 if w > d else d - .1, .42, .46)


def logs(t, long=4.2):
    """Felled trunks in a pile along x, between stakes."""
    r = .36
    for row, many in enumerate((4, 3, 2)):
        for k in range(many):
            z = (k - (many - 1) / 2) * (r + .02)
            y, off = row * r * .9, t.rng.uniform(-.2, .2)
            t.at("roof", off, z, long, r * .94, y, y + r * .72)
            t.at("timber", off, z, long - .04, r * .66, y, y + r * .94)
            for s in (-1, 1):
                t.at("cover", off + s * long / 2, z, .03, r * .56, y + .06, y + r * .8)
    for x in (-long / 3, long / 3):
        for z in (-.86, .86):
            t.at("timber", x, z, .13, .13, 0, .95)


def casks(t):
    for x, z, h in ((0, 0, .98), (.72, .12, .92), (.3, .72, .95), (-.7, -.5, .8)):
        cask(t, x, z, h)
    cask(t, .34, .24, .7, .5, .96)
    for x, z in ((-.75, .5), (-.65, 1.05)):
        sack(t, x, z)
    sack(t, -.72, .72, .34)


def crates(t):
    crate(t, 0, 0, .9)
    crate(t, .92, .05, .8)
    crate(t, .25, .88, .7)
    crate(t, .1, .05, .65, .88)
    crate(t, -.8, -.15, .55)
    cask(t, .98, .95)


# Each: what, metres east and south of the middle, and how it is called.
THINGS = [
    (woodshed, -36.2, 5.0), (chopping, -33.6, 9.6), (logs, -37.0, 15.5),
    (anvil, -33.6, -9.0), (rack, -36.4, -10.0), (trough, -34.2, -13.0), (casks, -36.4, -15.5),
    (well, -35.0, 25.0), (crates, -35.6, 36.0), (casks, -35.2, 44.0),
    (lambda t: cart(t, False, 3.2, 1.3, "sacks"), -21.0, -28.5), (casks, -13.0, -27.5), (logs, -30.0, -29.5),
    (lambda t: cart(t, False, 2.0, 1.1, "casks"), -12.0, 53.5), (crates, -18.0, 53.0),
    (fire, -26.0, 54.5), (chopping, -30.5, 52.5),
    (crates, 14.0, 54.0), (logs, 22.0, 55.5), (casks, 10.0, 53.0),
    (lambda t: cart(t, True, 2.2, 1.15, "sacks", -1), 39.5, -4.0), (crates, 40.0, 3.5), (trough, 39.5, 9.0),
    (logs, -36.5, -25.0), (crates, 18.0, -25.6),
]
# Rail fences: from and to, east and south; along one of the two axes each.
FENCES = [
    (-39.6, -20, -39.6, -2), (-39.6, 20, -39.6, 33), (-39.6, 35, -39.6, 50),
    (-34, 57.8, -20, 57.8), (-18, 57.8, -6, 57.8), (9, 57.8, 18, 57.8), (20, 57.8, 28, 57.8),
    (-37, -32.5, -25, -32.5), (-23, -32.5, -9, -32.5),
    (43.5, -16, 43.5, -1), (43.5, 1, 43.5, 14),
]


def fence(t, dx, dz, long):
    """From its own middle's start along x or z: posts every 2.2 m and two rails, here and there one down."""
    many = max(1, round(long / 2.2))
    for k in range(many + 1):
        a = long * k / many
        high = 1.18 + t.rng.uniform(-.08, .08)
        x, z = dx * a + t.rng.uniform(-.03, .03), dz * a + t.rng.uniform(-.03, .03)
        t.at("timber", x, z, .15, .15, 0, high)
    for k in range(many):
        a, b = long * k / many, long * (k + 1) / many
        for low in (.5, .92):
            if low > .9 and t.rng.random() < .12:
                continue
            y = low + t.rng.uniform(-.05, .05)
            x0, x1 = sorted((dx * a, dx * b))
            z0, z1 = sorted((dz * a, dz * b))
            t.box("floor" if t.rng.random() < .3 else "timber", x0 - .04 * abs(dz), z0 - .04 * abs(dx),
                  x1 + .04 * abs(dz), z1 + .04 * abs(dx), y, y + .12)


def build(yard, height):
    """`height(x, z)` of the ground in metres of the world. Returns the blocks, as abbey_blocks keeps them."""
    place = lambda e, s: (yard["x"] + e, yard["z"] - s)
    blocks = []
    for i, (make, e, s) in enumerate(THINGS):
        x, z = place(e, s)
        t = Thing(x, z, height(x, z), 100 + i)
        make(t)
        blocks += t.blocks
    for i, (e0, s0, e1, s1) in enumerate(FENCES):
        (x0, z0), (x1, z1) = place(e0, s0), place(e1, s1)
        long = abs(x1 - x0) + abs(z1 - z0)
        dx, dz = (x1 - x0) / long, (z1 - z0) / long
        t = Thing(x0, z0, 0, 500 + i)
        fence(t, dx, dz, long)
        # A fence follows the ground, every piece by the height under its middle.
        for kind, at in t.blocks:
            up = height((at[0] + at[3]) / 2000, (at[2] + at[5]) / 2000)
            blocks.append((kind, [at[0], at[1] + round(up * 1000), at[2], at[3], at[4] + round(up * 1000), at[5]]))
    return blocks


def encode(blocks):
    """The bytes that follow the land in a pack, and alone make its .ffblocks file."""
    data = b"FFBL" + (1).to_bytes(2, "little") + pack.many(map(pack.text, abbey_blocks.KINDS))
    data += pack.many(bytes([kind]) + pack.signed(at) for kind, at in blocks)
    return data + pack.many([])
