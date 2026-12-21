"""Water Wheel, 3 x 9 m, 9 m high.

A wooden channel on tall trestles brings the water from the north and drops it into the buckets just before the
top; the wheel sinks on that side, and the water runs off to the south through a stone pit with pointed arches.
On the same axle a cog wheel of 48 teeth drives the 12 teeth of the output shaft: four turns for each of the wheel.
"""
import math

from kit.shapes import vec

from .shaping_bench import barrel, bow, curved, lantern

AX, OUT = 4.12, 1.5                         # heights of the wheel's axle and of the output shaft
T1, T2 = 48, 12
R1, R2 = (AX - OUT) * T1 / (T1 + T2), (AX - OUT) * T2 / (T1 + T2)      # pitch circles that touch between the shafts
R, SOLE, BUCKETS = 3.52, 3.08, 36           # wheel: outside, bottom of the buckets
X0, X1 = .10, 1.0                           # its two sides
XG = -.72                                   # cog wheels
WET, MOSS = (.50, .47, .42), (.36, .47, .20)
WATER = .86
WALLS = ((-.36, -.04, -1), (1.10, 1.42, 1))         # stone walls of the pit: from, to, side that looks outwards


def make(m):
    if m.lod == 3:
        m.tube((X0, 0, AX), (X1, 0, AX), R, sides=27, strip="oak_dark", cap="oak")
        m.box((1.8, 8.9, 1.15), (.56, 0, .575), "masonry", skip="z", along="y")
        return
    pit(m)
    water(m)
    wheel(m)
    output(m)
    trestles(m)
    channel(m)
    yard(m)
    for s in (-1, 1):                           # the foot of the walls is wet; the marks stay clear of what turns
        for y in (1.5, 2.3, 3.1, 3.9):
            m.soot((-.62, s * y, .05), .95, .62)
            m.soot((1.72, s * y, .05), .95, .62)


def pit(m):
    m.paving(-1.47, -.36, -4.47, 4.47, size=.9)
    m.box((1.2, 8.9, .1), (.55, 0, .05), "rock", tint=(.3, .33, .28), skip="zxX", along="y")
    for x0, x1, s in WALLS:
        turn, w, out = 90 * s, x1 - x0, x0 if s < 0 else x1
        with m.at((out, 0, 0), (0, 0, 1), turn):        # from here on x runs along the wall, -y looks outwards
            if not m.near(2):
                m.box((3.0, w, AX - .3), (0, w / 2, (AX - .3) / 2), "masonry", along="x", skip="zZ", taper=.84)
                for t in (-1, 1):
                    m.box((3.0, w, 1.2), (t * 2.95, w / 2, .6), "masonry", along="x", skip="z")
                continue
            # the pier: a tall pointed arch that carries the axle
            m.arch(2.5, AX - .43, 1.26, 1.7, w, pointed=True, sides=10, back=True, trim_out=.05)
            for t in (-1, 1):
                m.box((.02, w, 2.6), (t * 1.24, w / 2, 2.4), "masonry", along="y", bevel=0, skip="yYzZ" + ("X" if t < 0 else "x"))
            m.box((2.66, w + .08, .16), (0, w / 2, AX - .36), "stone", bevel=.03, tint=(.88, .85, .79))
            if m.near(1):
                m.box((.95, w + .06, .1), (0, w / 2, AX - .27), "stone", bevel=.02, tint=(.7, .67, .62))
            m.stones(5, 2.5, 1.2, 3.5, keep=lambda x, z: abs(x) > .85 or z > 3.15)
            # low walls with blind arches on both sides of it
            for t in (-1, 1):
                if m.near(1):
                    for k in range(2):
                        m.arch(1.6, 1.12, .74, .27, .16, (t * (2.05 + 1.6 * k), 0, 0), pointed=True, sides=6, back=False, trim_out=.045)
                    m.box((3.2, .02, 1.1), (t * 2.85, .15, .55), "masonry", tint=(.42, .45, .34), along="x", bevel=0, skip="xXYzZ")
                    m.box((3.2, .02, 1.1), (t * 2.85, w, .55), "masonry", tint=WET, along="x", bevel=0, skip="xXyzZ")
                else:
                    m.box((3.2, w, 1.12), (t * 2.85, w / 2, .56), "masonry", along="x", bevel=0, skip="zZ")
                n = 5 if m.near(1) else 1
                for i in range(n):                      # coping stones, some of them mossy
                    q, l = m.rand(), 3.2 / n
                    g = q[0] > .62 and n > 1
                    m.box((l - .012 * (n > 1), w + .08, .13), (t * (1.25 + l * (i + .5)), w / 2 - .01, 1.17 + .012 * q[1]), "stone",
                          along="x", bevel=0, taper=.96, skip="z", tint=[c * 1.5 for c in MOSS] if g else (.82, .79, .73))
                shoulder(m, t, w)
                if m.near(2):                           # end pier
                    m.box((.36, w + .06, 1.42), (t * 4.29, w / 2, .71), "masonry", along="x", bevel=0, skip="zZ")
                    m.box((.44, w + .08, .14), (t * 4.24, w / 2, 1.48), "stone", bevel=.03, tint=(.88, .85, .79), taper=.86)
    # north end of the pit, and the lip over which the water leaves
    m.box((1.2, .3, 1.2), (.55, 4.3, .6), "masonry", along="x", bevel=0, skip="xXz", tint=(.75, .75, .68))
    m.box((1.2, .28, .7), (.55, -4.3, .35), "stone", along="x", bevel=0, skip="xXz", tint=WET)


def shoulder(m, t, w):
    """Sloping buttress on both sides of the pier, with cap stones laid up the slope."""
    a, b = vec(t * 2.25, 0, 1.22), vec(t * 1.22, 0, 3.25)
    for y, k in ((.03, 1), (w - .03, -1)):
        tri = [vec(t * 1.2, y, 1.15), vec(t * 2.25, y, 1.15), vec(t * 1.2, y, 3.2)]
        if (t > 0) != (k > 0):
            tri.reverse()
        m.face(tri, "masonry", (1, 0, 0))
    n = 4 if m.near(1) else 1
    for i in range(n):
        p, q = a + (b - a) * (i + .02) / n, a + (b - a) * (i + .98) / n
        c = .74 + .2 * m.rand()[0]
        m.beam(p + (0, w / 2, 0), q + (0, w / 2, 0), w + .07, .13, "stone", bevel=.02, tint=(c, c * .97, c * .91), up=(t, 0, .5))


def water(m):
    if not m.near(2):
        m.box((1.2, 8.7, .1), (.55, 0, WATER - .05), "plaster", tint=(.25, .42, .45), skip="zxX", along="y")
        return
    with m.part("water", (.55, 0, WATER), motion="scroll", axis="y", sign=-1):
        for i in range(3):
            x = -.6 + .4 * i
            m.face([(x, -4.44, 0), (x + .4, -4.44, 0), (x + .4, 4.2, 0), (x, 4.2, 0)], "plaster", (0, 1, 0), (.22, .40, .44), shift=(.31 * i, .5))
    with m.part("water_out", (.55, -4.45, .45), motion="scroll", axis="z", sign=-1):
        m.face([(-.58, 0, -.38), (.58, 0, -.38), (.58, 0, .41), (-.58, 0, .41)], "plaster", (0, 0, 1), (.55, .72, .75), shift=(.2, .3))
    with m.part("water_in", (.55, 2.3, 8.0), motion="scroll", axis="y", sign=-1):
        m.face([(-.31, -1.55, -.1), (.31, -1.55, -.1), (.31, 2.15, .12), (-.31, 2.15, .12)], "plaster", (0, 1, 0), (.34, .54, .58))
    # the fall from the channel into the buckets: a bent sheet, seen from both sides
    with m.part("water_fall", (.55, .74, 7.9), motion="scroll", axis="z", sign=-1):
        p = [(.04, .06), (-.12, .02), (-.24, -.12), (-.26, -.6)]
        for (y0, z0), (y1, z1) in zip(p, p[1:]):
            f = [vec(-.30, y1, z1), vec(.30, y1, z1), vec(.30, y0, z0), vec(-.30, y0, z0)]
            m.face(f, "plaster", (0, 0, 1), (.72, .86, .88), shift=(.3, .2))
            m.face(f[::-1], "plaster", (0, 0, 1), (.6, .75, .78), shift=(.3, .2))


def wheel(m):
    dark = (.60, .55, .46)
    with m.part("wheel", (0, 0, AX), motion="spin", axis="x", turns=-T2 / T1):
        m.tube((-1.33, 0, 0), (1.44, 0, 0), .2, sides=14, strip="oak_dark")
        if not m.near(2):
            m.ring(SOLE, R, X1 - X0, 42, "oak_dark", "x", z=(X0 + X1) / 2)
            m.ring(R1 - .3, R1, .16, 24, "oak", "x", z=XG)
            for i in range(3):
                with m.at((.3, 0, 0), (1, 0, 0), 60 * i):
                    m.box((.14, 2 * SOLE, .16), (0, 0, 0), "oak", along="y", skip="yY")
            return
        for x in (-1.24, -.95, -.45, .55, 1.34) if m.near(1) else ():
            m.tube((x - .035, 0, 0), (x + .035, 0, 0), .218, sides=14, strip="iron", caps=False)
        for x, s in ((X0, -1), (X1, 1)):
            m.ring(SOLE - .06, R, .09, 36, "oak", "x", z=x, joints=True, tint=(.68, .60, .52))
            if m.near(1):                               # iron tyre on each rim, iron band along the joints
                m.tube((x - .055, 0, 0), (x + .055, 0, 0), R + .016, sides=36, strip="iron", caps=False, around=True)
                m.ring(SOLE - .03, SOLE + .05, .014, 24, "iron", "x", z=x + s * .05)
            m.tube((x - .1, 0, 0), (x + .1, 0, 0), .40, sides=12, strip="oak_dark")
            if m.near(1):
                m.tube((x + s * .03, 0, 0), (x + s * .09, 0, 0), .415, sides=12, strip="iron", caps=False)
            for i in range(12 if m.near(1) else 6):
                a = math.pi * (i + .5) / (6 if m.near(1) else 3)
                d = vec(0, math.cos(a), math.sin(a))
                m.beam(d * .34 + (x, 0, 0), d * (SOLE + .1) + (x, 0, 0), .12, .15, "oak", up=(1, 0, 0), ends="oak", bevel=0, skip="xX",
                       tint=(.95, .87, .78))
                if m.near(1):
                    p = d * (SOLE + .06) + vec(x + s * .055, 0, 0)
                    m.beam(p - d * .3, p + d * .2, .13, .02, "iron", up=(1, 0, 0), bevel=0, skip="z" if s > 0 else "Z")
        mid, w = (X0 + X1) / 2, X1 - X0 - .06
        m.ring(SOLE - .04, SOLE, w, 36, "planks", "x", z=mid, joints=True, tint=dark)
        for i in range(BUCKETS):                        # open towards the side that rises, so they hold the water while they sink
            with m.at((mid, 0, 0), (1, 0, 0), 360 * i / BUCKETS):
                a, b, c = (SOLE - .01, 0), (SOLE + .2, .02), (R - .01, .24)
                for (r0, t0), (r1, t1) in ((a, b), (b, c)) if m.near(1) else ((a, c),):
                    m.beam((0, r0, t0), (0, r1, t1), w, .035, "planks", bevel=0, tint=dark, skip="yYx", ends="planks")
        cogs(m)


def cogs(m):
    with m.at((XG, 0, 0), (1, 0, 0), 180 / T1):
        if not m.near(1):
            m.gear(R1, T1, .17, "x", peg=.11, spokes=3, hub=.3)
            return
        m.gear(R1, T1, .17, "x", peg=.11, spokes=3, hub=.36)
        m.ring(R1 - .37, R1 - .20, .12, 24, "oak_dark", "x", joints=True)
        m.ring(R1 * .46, R1 * .46 + .13, .13, 24, "oak", "x", joints=True)
        for i in range(6):
            a = math.radians(60 * i + 15)
            m.bolt((-.09, (R1 - .14) * math.cos(a), (R1 - .14) * math.sin(a)), (-1, 0, 0), .04)


def output(m):
    with m.part("drive_shaft", (0, 0, OUT), motion="spin", axis="x", turns=1.0):
        m.tube((-1.5, 0, 0), (-.08, 0, 0), .1, sides=12, strip="oak_dark")
        if m.near(1):
            m.tube((-1.46, 0, 0), (-1.4, 0, 0), .118, sides=12, strip="iron")
        with m.at((XG, 0, 0)):
            if m.near(1):
                m.gear(R2, T2, .2, "x", peg=.11, spokes=1, strip="iron", tooth="iron", hub=.16)
                m.tube((-.08, 0, 0), (.08, 0, 0), R2 - .16, sides=12, strip="oak_dark")
            elif m.near(2):
                m.gear(R2, T2, .2, "x", peg=.11, spokes=1, strip="iron", tooth="iron", hub=.16)
    m.bearing((-1.18, 0, OUT), "x", .1, foot=.1)
    m.tube((-.34, 0, OUT), (-.1, 0, OUT), .13, sides=10, strip="bronze")
    m.box((.3, .36, 1.42), (-.2, 0, .71), "masonry", along="y", skip="zZ", bevel=0)


def trestles(m):
    """Shears that carry the outer end of the axle, bearings on the stone piers."""
    x = -1.27
    for s in (-1, 1):
        curved(m, bow((x, s * 1.75, .2), (x, s * .16, AX + .28), (0, s * .1, 0)), .2, [.3, .28, .26, .24, .22], side=(1, 0, 0), tint=(.95, .88, .8))
        m.box((.36, .56, .3), (x, s * 1.75, .2), "stone", bevel=.04, tint=(.85, .82, .76), skip="z", taper=.86)
        m.band((.21, .35), (x, s * 1.575, .75), .08, "z")
    m.box((.15, 2.1, .2), (x - .02, 0, 2.42), "oak_dark", along="y")
    for s in (-1, 1):
        m.bolt((x - .11, s * .86, 2.42), (-1, 0, 0), .045)
    if m.near(1):
        m.box((.24, .66, .2), (x, 0, AX - .32), "oak_dark", along="y")
    m.bearing((x, 0, AX), "x", .2)
    for x0, x1, s in WALLS:
        m.bearing(((x0 + x1) / 2, 0, AX), "x", .2)


POSTS = ((3.72, 8.02), (1.78, 7.84))            # north of the wheel: how far, height of the channel's floor there


def channel(m):
    za, zb, y0, y1 = 7.78, 8.10, .72, 4.47      # floor of the channel at its mouth and at its north end
    dark = (.74, .68, .60)

    def z(y):
        return za + (zb - za) * (y - y0) / (y1 - y0)
    xm = .55
    m.beam((xm, y0, z(y0)), (xm, y1, z(y1)), .8, .06, "planks", tint=dark, bevel=0)
    for s in (-1, 1):
        for k in range(2 if m.near(1) else 1):
            h = .19 if m.near(1) else .38
            m.beam((xm + s * .37, y0 - .05 * k, z(y0) + .11 + h * k), (xm + s * .37, y1, z(y1) + .11 + h * k), .07, h - .008, "oak", bevel=.01,
                   tint=(.95, .88, .8) if k else dark)
    for i in range(6 if m.near(1) else 0):      # yokes around the channel
        y = y0 + .16 + i * .69
        m.box((1.06, .1, .11), (xm, y, z(y) - .08), "oak_dark", along="x", bevel=.012)
        for s in (-1, 1):
            m.box((.08, .1, .56), (xm + s * .45, y, z(y) + .18), "oak_dark", along="z", bevel=0)
        m.box((1.06, .08, .07), (xm, y, z(y) + .47), "oak", along="x", bevel=0)
    legs = (-.2, 1.3)
    for y, top in POSTS:
        top = z(y) - .14
        for j, x in enumerate(legs):
            s = -1 if j == 0 else 1
            foot = vec(x, y + .08 * s, 1.2)
            curved(m, bow(foot, (x - .12 if j == 0 else x + .06, y, top), (s * .03, .05, 0), 3), .19, .2, strip="oak" if j else "oak_dark")
            if m.near(1):                       # the foot is dark and wet
                m.box((.235, .235, .62), foot + (s * .012, .01, .3), "oak_dark", along="z", tint=(.42, .42, .32), bevel=.01, skip="z")
            for h in (2.0, 6.9):
                m.band((.2, .2), (x + s * .01, y + .03 + .05 * s * (h < 3), h), .07, "z")
        m.beam((-.42, y, top + .02), (1.46, y, top + .02), .2, .22, "oak")
        if m.near(1):
            for s, x in ((1, legs[0]), (-1, legs[1])):
                m.beam((x, y, top - .85), (x + s * .5, y, top - .08), .1, .12, "oak_dark")
    for x in legs:                              # crossed braces between the two trestles
        a, b = POSTS[1][0], POSTS[0][0]
        for lo, hi in ((1.7, 4.3), (4.4, 7.2)):
            m.beam((x - .10, a, lo), (x - .10, b, hi), .07, .15, "oak", bevel=0)
            if m.near(1):
                m.beam((x + .10, b, lo), (x + .10, a, hi), .07, .15, "oak_dark", bevel=0)
        m.beam((x, a, 4.36), (x, b, 4.36), .12, .15, "oak_dark")
    if m.near(2):                               # strut that carries the mouth of the channel
        for x, s in ((-.12, -1), (1.22, 1)):
            m.beam((x, POSTS[1][0], 6.75), (x, .95, 7.6), .11, .13, "oak")
    # gate at the mouth of the stream
    if m.near(1):
        for s in (-1, 1):
            m.box((.1, .12, .95), (xm + s * .43, 4.3, 8.38), "oak", along="z", bevel=.01, skip="z")
        m.box((1.1, .14, .13), (xm, 4.3, 8.83), "oak", along="x")
        m.box((.62, .05, .34), (xm, 4.3, 8.55), "planks", along="x", bevel=0)
        for i in range(6):                      # drips of moss under the leaking boards
            q = m.rand()
            y = 1.1 + 3.1 * q[0]
            x = xm + (.38 if q[1] > .5 else -.38)
            m.tube((x, y, z(y)), (x + .01, y, z(y) - .22 - .3 * q[2]), .055, .008, 4, "thatch", tint=MOSS, caps=False)


def yard(m):
    if m.near(1):
        # cushions of moss where it is always wet
        for i in range(11):
            q = m.rand()
            y = (-1) ** i * (1.5 + 2.7 * q[0])
            side = i % 4 == 3
            x, z = (1.33, .30) if side else (-.40, .12 if q[1] > .5 else 1.24)
            if z > 1:
                x = -.2 + .2 * (q[2] - .5)
            m.lump(.26 + .22 * q[3] if not side else .2, (x, y, z), "thatch", tint=[c * (1.1 + .6 * q[4]) for c in MOSS], flat=.42, rough=.2)
        # ladder to the channel
        a, b = vec(-.95, 3.35, .1), vec(-.52, 3.0, 7.5)
        for s in (-1, 1):
            m.beam(a + (0, s * .2, 0), b + (0, s * .17, 0), .05, .07, "oak", bevel=0)
        for i in range(14):
            p = a + (b - a) * (i + .8) / 14.6
            m.beam(p - (0, .19, 0), p + (0, .19, 0), .03, .035, "oak_dark", bevel=0, skip="xX")
    barrel(m, -.85, 2.35, .1)
    if m.near(1):
        m.tube((-1.2, 2.75, .1), (-1.2, 2.75, .36), .13, .16, 9, "planks")
    lantern(m, -1.27, -.98, 2.32)
    m.signal((-1.36, -3.6, .1), 3.4)


MODELS = {"water_wheel": (make, "water_wheel")}
