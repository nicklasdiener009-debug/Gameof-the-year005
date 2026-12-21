"""Expedition Gate, 6 x 3 m, 6 m high: a free-standing stone arch with two oak doors. Light falls through the
fan above the doors, and signs glow in the pillars. The doors open when a group leaves."""
import math

from kit.shapes import vec

HOLE, SPRING, FOOT, TOP = 2.7, 2.75, .36, 4.95
PALE = (.72, .70, .66)


def make(m):
    if m.lod == 3:
        for s in (-1, 1):
            m.box((1.4, 1.2, 4.9), (s * 2.0, 0, 2.45), "masonry", skip="z")
        m.box((2.6, 1.0, 1.2), (0, 0, 4.4), "masonry", skip="xX")
        return
    r = HOLE / 2
    # two steps up to the gate
    m.box((5.96, 2.96, .18), (0, 0, .09), "masonry", along="x", skip="z", bevel=.03)
    m.box((5.5, 2.3, .18), (0, 0, .27), "plaster", tint=PALE, along="x", skip="z", bevel=.03)
    # wall with the arch, the outside on both faces
    with m.at((0, -.5, FOOT)):
        m.arch(3.4, TOP - FOOT, HOLE, SPRING - FOOT, 1.0, sides=16, trim_out=.09)
    if m.near(2):
        with m.at((0, 0, 0), deg=180):
            m.voussoirs(r, SPRING, .09, front=-.5, count=13)
    for s in (-1, 1):
        m.box((.1, .98, .5), (s * 1.648, 0, TOP - .25), "masonry", along="y", bevel=0, skip="zZyY")
        pillar(m, s)
        brazier(m, s)
    crown(m)
    fan(m, r)
    doors(m, r)
    m.point("portal", (0, 0, 1.7), (0, -1, 0))


def pillar(m, s):
    """Buttress in three set-backs, with corner stones and a sloping cap."""
    for w, d, a, b in ((1.06, 1.7, FOOT, 1.7), (.9, 1.46, 1.7, 3.3), (.72, 1.24, 3.3, 4.7)):
        x = s * (1.62 + w / 2)
        m.box((w, d, b - a), (x, 0, (a + b) / 2), "masonry", along="x", bevel=0, skip="zZ")
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.quoins(x + sx * w / 2, sy * d / 2, a + .02, b - .02, sx, sy)
        m.box((w + .14, d + .14, .12), (x, 0, b), "plaster", tint=PALE, bevel=.03, along="y")
    if m.near(3):
        x = s * 1.98
        m.box((.66, 1.1, .5), (x, 0, 5.0), "plaster", tint=PALE, taper=.3, skip="z", bevel=.02, along="y")
        m.tube((x, 0, 5.2), (x, 0, 5.42), .15, .12, 8, "plaster", tint=PALE)
    if m.near(2):           # glowing signs, cut into a dark slab on both faces of the pillar
        for y in (-1, 1):
            x, yy = s * 2.07, y * .74
            m.box((.44, .06, 1.2), (x, yy, 2.5), "rock", tint=(.5, .5, .55), along="z")
            for k, shape in enumerate(((0, 1, 2), (0, 2, 3), (1, 2, 3))):
                z = 2.88 - k * .38
                pts = [(-.1, .13), (.1, .13), (.0, 0), (0, -.14)]
                a, b, c = (pts[i] for i in shape)
                for p, q in ((a, b), (b, c)):
                    m.beam((x + p[0] * s, yy + y * .032, z + p[1]), (x + q[0] * s, yy + y * .032, z + q[1]), .03, .02,
                           "ember", up=(0, y, 0), ends="ember", bevel=0, vary=0)
    if m.near(1):
        x = s * 2.07           # banner rings
        for y in (-1, 1):
            m.bolt((x, y * .66, 3.95), (0, y, 0), .05)
            with m.at((x, y * .69, 3.86)):
                m.ring(.07, .095, .025, 12, "iron", "y")


def brazier(m, s):
    """Fire basket on an iron stand in front of each pillar."""
    x, y, z = s * 2.62, -1.12, .36
    if m.near(2):
        for i in range(3):
            a = math.radians(90 + 120 * i)
            c, d = math.cos(a), math.sin(a)
            m.beam((x + c * .22, y + d * .22, z - .16 if i == 0 else z - .02), (x - c * .06, y - d * .06, z + .85), .035, strip="iron")
        m.tube((x, y, z + .82), (x, y, z + 1.02), .12, .27, 10, "iron")
    if m.near(1):
        for i in range(8):
            a = math.radians(45 * i)
            m.beam((x + math.cos(a) * .25, y + math.sin(a) * .25, z + 1.0), (x + math.cos(a) * .29, y + math.sin(a) * .29, z + 1.26),
                   .025, strip="iron", bevel=0)
        with m.at((x, y, z + 1.22)):
            m.ring(.27, .3, .04, 14, "iron", "z")
        for i in range(5):
            r = m.rand()
            m.beam((x - .16 + r[0] * .1, y - .16 + r[1] * .32, z + 1.02), (x + .06 + r[2] * .1, y - .16 + r[3] * .32, z + 1.2),
                   .08, strip="ember", ends="ember", vary=0)
        m.tube((x, y, z + 1.03), (x, y, z + 1.1), .25, .2, 10, "ember", vary=0)
    m.point(f"fire_{1 if s < 0 else 2}", (x, y, z + 1.35), (0, 0, 1))


def crown(m):
    """Moulding and battlement over the arch, and a compass wheel of iron and brass."""
    m.box((3.5, 1.24, .14), (0, 0, TOP), "plaster", tint=PALE, bevel=.03, along="x")
    m.box((2.8, .8, .3), (0, 0, TOP + .2), "masonry", along="x", bevel=.02, skip="zZ")
    m.box((2.86, .86, .06), (0, 0, TOP + .36), "plaster", tint=PALE, bevel=.015, along="x", skip="z")
    for i in range(3):
        m.box((.52, .84, .42), ((i - 1) * 1.12, 0, TOP + .55), "masonry", along="x", bevel=.03, skip="z")
        if m.near(2):
            m.box((.6, .92, .09), ((i - 1) * 1.12, 0, TOP + .8), "plaster", tint=PALE, bevel=.02, along="x")


def fan(m, r):
    """Half-round light over the doors: spokes of iron-bound oak in front of the glow."""
    n = 14 if m.near(1) else 8 if m.near(2) else 5
    ro = r - .02
    for y, sg in ((-.03, -1), (.03, 1)):
        pts = [vec(-ro * math.cos(math.pi * i / n), y, SPRING + ro * math.sin(math.pi * i / n)) for i in range(n + 1)]
        # the strip is a quarter metre high, so the glow is laid in rings
        rings = (.0, .34, .67, 1.) if m.near(2) else (0., 1.)
        for k0, k1 in zip(rings, rings[1:]):
            for i in range(n):
                c = vec(0, y, SPRING)
                p = [c + (pts[i] - c) * k0, c + (pts[i + 1] - c) * k0, c + (pts[i + 1] - c) * k1, c + (pts[i] - c) * k1]
                if k0 == 0:
                    p = p[1:]
                if np_dot(p, sg) < 0:
                    p.reverse()
                m.face(p, "ember", pts[i + 1] - pts[i], shift=(m.rand()[0], .4))
    m.box((HOLE, .3, .2), (0, 0, SPRING - .02), "oak_dark", along="x", bevel=.02)
    if not m.near(2):
        return
    for i in range(1, 8):
        a = math.pi * i / 8
        d = vec(-math.cos(a), 0, math.sin(a))
        c = vec(0, 0, SPRING)
        m.beam(c + d * .3, c + d * ro, .13, .07, "oak_dark", up=(0, 1, 0))
    steps = 14 if m.near(1) else 8
    for rad, w in ((.34, .1), (.86, .07), (ro - .02, .09)):
        for i in range(steps):
            a0, a1 = math.pi * i / steps, math.pi * (i + 1) / steps
            p, q = vec(-math.cos(a0) * rad, 0, SPRING + math.sin(a0) * rad), vec(-math.cos(a1) * rad, 0, SPRING + math.sin(a1) * rad)
            m.beam(p, q, .17, w, "iron", up=unit_out(a0, a1), bevel=0)


def np_dot(p, sign):
    a, b = p[1] - p[0], p[2] - p[0]
    return (a[2] * b[0] - a[0] * b[2]) * sign


def unit_out(a0, a1):
    a = (a0 + a1) / 2
    return vec(-math.cos(a), 0, math.sin(a))


def doors(m, r):
    """Two leaves that swing to the north side."""
    h, w, z = SPRING - .14 - FOOT, r - .03, FOOT + .02
    for s in (-1, 1):
        # the pivot is the hinge post; a leaf reaches from there to the middle
        with m.part("door_west" if s < 0 else "door_east", (s * (r - .02), .02, z), last_lod=1, motion="open", axis="z",
                    amplitude=86.0 if s < 0 else -86.0):
            boards = 5 if m.near(1) else 1
            for i in range(boards):
                b = w / boards
                m.box((b - .008, .07, h), (-s * b * (i + .5), 0, h / 2), "oak" if boards > 1 else "planks", along="z")
            if m.near(2):
                for zz in (.3, 1.15, h - .28):
                    for y in (-.05, .05):
                        m.box((w - .1, .025, .12), (-s * (w / 2), y, zz), "iron", along="x", bevel=.005)
                    m.tube((0, 0, zz - .1), (0, 0, zz + .1), .05, sides=8, strip="iron")
                    for i in range(5):
                        m.bolt((-s * (.13 + i * .26), -.062, zz), (0, -1, 0), .026)
                m.beam((-s * .1, .06, .36), (-s * (w - .1), .06, h - .34), .13, .06, "oak_dark", up=(0, 1, 0))
            if m.near(1):
                m.box((.12, .03, .3), (-s * (w - .14), -.05, 1.32), "bronze", bevel=.008)
                with m.at((-s * (w - .14), -.09, 1.26)):
                    m.ring(.09, .12, .03, 14, "iron", "y")


MODELS = {"expedition_gate": (make, "expedition_gate")}
