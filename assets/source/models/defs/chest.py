"""Goods Chest, 3 x 3 m, 3 m high: a huge iron-bound chest on a stone plinth. Belts run through a hatch in the
front and out of one in the back; the round lid opens when somebody looks inside."""
import math

from defs.storehouse import sack
from kit.shapes import vec

X, Y, FLOOR, TOP = 1.22, 1.0, .3, 1.84     # half width, half depth, underside and upper edge of the box


def make(m):
    if m.lod == 3:
        m.box((2.6, 2.2, 1.8), (0, 0, .9), "oak_dark", ends="oak_dark", skip="z")
        m.box((2.5, 2.1, .8), (0, 0, 2.2), "oak", ends="oak", taper=.6, skip="z")
        m.belt_stub(0, -1.5, -1.0)
        return
    m.box((2.96, 2.4, .16), (0, 0, .08), "masonry", tint=(.9, .9, .9), skip="z", bevel=.03, along="x")
    m.box((2.7, 2.2, .16), (0, 0, .23), "stone", tint=(.66, .64, .6), skip="z", bevel=.03, along="x")
    box(m)
    lid(m)
    m.belt_stub(0, -1.5, -.78, legs=(-1.38,))
    m.belt_stub(0, .78, 1.5, legs=(1.38,))


def box(m):
    height = TOP - FLOOR
    side = m.lod < 2
    for s in (-1, 1):
        # long sides with a hatch in the middle, one metre wide
        rows = 5 if m.near(1) else 1
        h = height / rows
        for i in range(rows):
            z0, z1 = FLOOR + h * i, FLOOR + h * (i + 1)
            for t in (-1, 1):
                m.box((X - .52, .1, h - (.008 if rows > 1 else 0)), (t * (X + .52) / 2, s * Y, (z0 + z1) / 2),
                      "oak" if rows > 1 else "planks", along="x")
        m.box((1.04, .1, .5), (0, s * Y, FLOOR + .25), "planks", along="x")
        m.box((1.04, .1, .2), (0, s * Y, TOP - .1), "oak", along="x")
        for i in range(rows):
            m.box((.1, 2 * Y - .08, h - (.008 if rows > 1 else 0)), (s * (X - .02), 0, FLOOR + h * (i + .5)),
                  "oak" if rows > 1 else "planks", along="y")
        # iron frame of the hatch, with a leather curtain in strips
        out = s * (Y + .065)
        if side:
            for t in (-1, 1):
                m.box((.08, .05, .92), (t * .54, out, 1.2), "iron", along="z", bevel=.008)
            m.box((1.16, .05, .08), (0, out, 1.68), "iron", bevel=.008)
        if m.near(1):
            for i in range(5):
                m.box((.19, .025, .3 + .03 * (i % 2)), (-.4 + i * .2, s * (Y + .02), 1.5), "plaster", along="z",
                      tint=(.46, .26, .16), bevel=.006)
            for t in (-1, 1):
                for z in (.95, 1.3, 1.6):
                    m.bolt((t * .54, out + s * .025, z), (0, s, 0), .024)
    m.box((2 * X - .1, 2 * Y - .08, .06), (0, 0, FLOOR + .62), "planks", along="x")          # floor you see from above
    # upper rim and iron corners
    if side:
        for s in (-1, 1):
            m.box((2 * X + .1, .14, .09), (0, s * Y, TOP - .02), "oak_dark", along="x")
            m.box((.14, 2 * Y - .14, .09), (s * (X - .02), 0, TOP - .02), "oak_dark", along="y")
            for t in (-1, 1):
                m.box((.26, .025, height), (t * (X - .09), s * (Y + .06), FLOOR + height / 2), "iron", along="z", bevel=.006)
                m.box((.025, .26, height), (t * (X + .04), s * (Y - .07), FLOOR + height / 2), "iron", along="z", bevel=.006)
                for z in (FLOOR + .12, FLOOR + .75, TOP - .16):
                    m.bolt((t * (X - .09), s * (Y + .072), z), (0, s, 0), .03)
                    m.bolt((t * (X + .052), s * (Y - .07), z), (t, 0, 0), .03)
            m.box((.025, 2 * Y - .2, .1), (s * (X + .04), 0, FLOOR + .12), "iron", along="y", bevel=.006)
    if m.near(1):           # carrying rings
        for s in (-1, 1):
            m.box((.04, .3, .14), (s * (X + .05), 0, 1.38), "iron", along="y")
            with m.at((s * (X + .1), 0, 1.24)):
                m.ring(.11, .145, .035, 14, "iron", "x")
        goods(m)


def goods(m):
    """What lies in the chest once the lid is open."""
    z = FLOOR + .65
    for x, y, r in ((-.75, .35, .24), (-.72, -.3, .22), (.78, .38, .23)):
        sack(m, (x, y, z), r * 2)
    for i in range(5):
        m.box((.13, .5, .09), (.55 + (i % 3) * .16, -.42, z + .05 + .095 * (i // 3)), "iron", along="y", taper=.8, skip="z")


def lid(m):
    """A barrel of staves over the box. Pivot = the hinges on the back edge."""
    pivot, r, flat = (0, Y + .05, TOP + .045), Y + .05, .74
    n = 9 if m.near(1) else 6 if m.near(2) else 4
    arc = [(-math.cos(math.pi * i / n) * r - r, math.sin(math.pi * i / n) * r * flat) for i in range(n + 1)]
    with m.part("lid", pivot, last_lod=1, motion="open", axis="x", amplitude=-58.0):
        for (y0, z0), (y1, z1) in zip(arc, arc[1:]):
            d = vec(0, y1 - y0, z1 - z0)
            up = vec(0, -d[2], d[1])
            length = math.hypot(d[1], d[2])
            up /= length
            mid = vec(0, (y0 + y1) / 2, (z0 + z1) / 2) - up * .035
            m.beam(mid - vec(X, 0, 0), mid + vec(X, 0, 0), length - (.006 if m.near(1) else 0), .07, "oak", up=up)
            if m.near(2):
                for x in (-1.02, -.42, .42, 1.02) if m.near(1) else (-1.02, 1.02):
                    c = vec(x, (y0 + y1) / 2, (z0 + z1) / 2) + up * .012
                    m.beam(c - d / length * (length / 2 + .004), c + d / length * (length / 2 + .004), .11, .026, "iron", up=up,
                           bevel=.004)
                    m.bolt(c + up * .012, up, .022)
        for s in (-1, 1):       # closed ends: boards cut to the curve
            for (y0, z0), (y1, z1) in zip(arc, arc[1:]):
                for x, sg in ((s * (X - .02), s), (s * (X - .1), -s)):
                    p = [vec(x, y0, -.0), vec(x, y1, 0), vec(x, y1, z1 - .03 if z1 > .03 else 0), vec(x, y0, z0 - .03 if z0 > .03 else 0)]
                    if sg < 0:
                        p.reverse()
                    m.face(p, "planks", (0, 1, 0), shift=(.3 + s * .2, .2))
        for y in (-.02, -2 * r + .02):
            m.box((2 * X + .06, .1, .1), (0, y, .04), "oak_dark", along="x")
        if m.near(2):           # lock plate that falls over the front
            m.box((.3, .04, .3), (0, -2 * r - .035, .0), "bronze", along="x", bevel=.012)
            m.box((.12, .05, .2), (0, -2 * r - .07, -.04), "iron", along="z")
            m.tube((0, -2 * r - .09, -.02), (0, -2 * r - .105, -.02), .03, sides=8, strip="bronze")
    if m.near(1):
        for x in (-1.02, -.42, .42, 1.02):
            m.tube((x - .09, Y + .1, TOP + .04), (x + .09, Y + .1, TOP + .04), .035, sides=8, strip="iron")
            m.box((.11, .03, .34), (x, Y + .066, TOP - .16), "iron", along="z", bevel=.006)


MODELS = {"chest": (make, "chest")}
