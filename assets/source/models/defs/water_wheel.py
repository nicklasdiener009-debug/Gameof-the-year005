"""Water Wheel, 3 x 9 m, 9 m high: undershot wheel in a stone race. A large cog wheel on its axle turns a
lantern wheel below it, so the output shaft makes 50 turns for 11 turns of the wheel."""
import math

from kit.shapes import vec

AXLE, OUT = 4.45, 1.5                       # heights of the wheel's axle and of the output shaft
TEETH, BARS = 50, 11
R1 = (AXLE - OUT) * TEETH / (TEETH + BARS)  # pitch circles that touch between the two shafts
R2 = (AXLE - OUT) * BARS / (TEETH + BARS)
WHEEL, XG = 4.05, -.62                      # radius of the wheel, place of the cog wheel


def make(m):
    if m.lod == 3:
        m.tube((.14, 0, AXLE), (1.18, 0, AXLE), WHEEL, sides=24, strip="oak_dark", cap="oak")
        m.box((1.6, 8.9, 1.0), (.68, 0, .5), "masonry", skip="z")
        return
    race(m)
    wheel(m)
    gearing(m)
    frames(m)
    sluice(m)
    m.box((.16, .16, 3.0), (-1.36, -4.2, 1.5), "oak", along="z", skip="z")
    m.band((.16, .16), (-1.36, -4.2, 2.8), .06, "z")
    m.signal((-1.36, -4.2, 3.0), 1.3)
    if m.near(2):
        m.beam((-1.36, -4.2, 2.1), (-1.36, -3.55, .16), .1, strip="oak_dark")


def race(m):
    m.box((1.36, 8.96, .14), (-.81, 0, .07), "rock", tint=(.62, .55, .46), skip="zX")
    m.box((1.5, 8.96, .12), (.68, 0, .06), "rock", tint=(.35, .38, .36), skip="z")
    if m.near(2):
        m.box((.24, 8.96, .2), (-1.38, 0, .1), "masonry", bevel=.03, skip="z")
    for x, w in ((-.03, .18), (1.38, .22)):
        m.box((w, 8.96, .92), (x, 0, .46), "masonry", along="y", bevel=0, skip="zZ")
        n = 7 if m.near(1) else 1           # coping stones
        for i in range(n):
            l = 8.96 / n
            m.box((w + .04, l - .015 * (n > 1), .1), (x - (.02 if x > 1 else 0), -4.48 + l * (i + .5), .97), "plaster",
                  along="y", tint=(.70, .68, .64), bevel=.02)
    # The water runs south. Its own node, so that the game can give it a real water surface.
    with m.part("water", (.67, 0, .74), last_lod=1, motion="scroll", axis="y", sign=-1):
        for i in range(3 if m.near(2) else 1):
            w = 1.22 / (3 if m.near(2) else 1)
            x = -.61 + w * i
            m.face([(x, -4.48, 0), (x + w, -4.48, 0), (x + w, 4.48, 0), (x, 4.48, 0)], "plaster", (0, 1, 0),
                   (.34, .52, .56), shift=(.31 * i, .5))


def wheel(m):
    x0, x1 = .20, 1.12
    paddles, arms = (24, 8) if m.near(2) else (10, 4)
    with m.part("wheel", (0, 0, AXLE), last_lod=2, motion="spin", axis="x", turns=-BARS / TEETH):
        m.tube((-1.12, 0, 0), (1.24, 0, 0), .26, sides=10 if m.near(2) else 12, strip="oak_dark")
        for x in (-1.05, -.25, .02, 1.2):
            if m.near(1):
                m.ring(.25, .285, .07, 10, "iron", "x", z=x)
        for x, s in ((-1.12, -1), (1.24, 1)):
            m.tube((x, 0, 0), (x + s * .24, 0, 0), .1, sides=10, strip="iron")
        for x in (x0, x1):
            if m.near(2):
                m.ring(WHEEL - .42, WHEEL - .12, .12, 40, "oak", "x", z=x, joints=True)
                s = -1 if x == x0 else 1
                if m.near(1):
                    m.ring(WHEEL - .32, WHEEL - .24, .02, 40, "iron", "x", z=x + s * .062)
            else:
                m.ring(WHEEL - .42, WHEEL - .12, .12, 25, "oak", "x", z=x)
            for i in range(arms if m.near(2) or x == x0 else 0):
                t = 2 * math.pi * (i + .5) / arms
                d = vec(0, math.cos(t), math.sin(t))
                m.beam(d * .2 + (x, 0, 0), d * (WHEEL - .16) + (x, 0, 0), .15, .11, "oak", up=(1, 0, 0))
                if m.near(1):               # iron shoes at both ends of the arm
                    s = -1 if x == x0 else 1
                    for r, l in ((WHEEL - .32, .34), (.52, .3)):
                        m.beam(d * (r - l / 2) + (x + s * .066, 0, 0), d * (r + l / 2) + (x + s * .066, 0, 0),
                               .12, .02, "iron", up=(1, 0, 0), bevel=0)
                        m.bolt(d * r + vec(x + s * .078, 0, 0), (s, 0, 0), .035)
        for i in range(paddles):
            t = 2 * math.pi * i / paddles
            with m.at((0, 0, 0), (1, 0, 0), math.degrees(t)):
                m.box((x1 - x0 + .2, .62, .05), ((x0 + x1) / 2, WHEEL - .26, 0), "planks", along="x", bevel=.01,
                      skip="" if m.near(2) else "xXyY")
                if m.near(1):               # the two pegs that hold a paddle against the push of the water
                    for x in (x0, x1):
                        m.box((.08, .34, .08), (x, WHEEL - .25, .06), "oak_dark", along="y", bevel=0, skip="z")
        big_cog(m)


def big_cog(m):
    """Cog wheel with oak teeth, on the axle of the water wheel."""
    n = TEETH if m.near(2) else 24
    rim = R1 - .075
    m.ring(rim - .30, rim, .17, n if m.near(1) else 32 if m.near(2) else 25, "oak", "x", z=XG, joints=m.near(1))
    if m.near(1):
        for s in (-1, 1):
            m.ring(rim - .19, rim - .11, .015, 40, "iron", "x", z=XG + s * .09)
    for i in range(6 if m.near(2) else 2):
        t = math.pi * i / 3 if m.near(2) else math.pi * i / 2
        d = vec(0, math.cos(t), math.sin(t))
        m.beam(d * .2 + (XG, 0, 0), d * (rim - .06) + (XG, 0, 0), .16, .13, "oak", up=(1, 0, 0))
        if m.near(1):
            for s in (-1, 1):
                m.bolt(d * (rim - .15) + vec(XG + s * .096, 0, 0), (s, 0, 0), .04)
    if m.near(2):
        m.tube((XG - .13, 0, 0), (XG + .13, 0, 0), .37, sides=12, strip="oak_dark")
    if m.near(2):
        for i in range(TEETH):
            with m.at((XG, 0, 0), (1, 0, 0), 360 * i / TEETH):
                m.box((.13, .2, .13), (0, R1 - .01, 0), "oak_dark", along="y", bevel=0, skip="y", vary=.2)


def gearing(m):
    with m.part("drive_shaft", (-1.0, 0, OUT), motion="spin", axis="x", turns=1.0):
        m.tube((-.5, 0, 0), (.82, 0, 0), .1, sides=12, strip="oak_dark")
        for x in (-.42, .02) if m.near(1) else ():
            m.ring(.095, .115, .06, 12, "iron", "x", z=x)
        xc = XG + 1.0
        # a bar has to stand in the gap between two teeth when they meet at the top
        with m.at((xc, 0, 0), (1, 0, 0), 90 - 2.5 * 360 / BARS):
            for s in (-1, 1) if m.near(2) else (0,):
                m.tube((s * .17 - .035, 0, 0), (s * .17 + .035, 0, 0), R2 + .09, sides=20, strip="oak")
                if m.near(1):
                    m.ring(R2 + .085, R2 + .1, .035, 20, "iron", "x", z=s * .17)
            for b in range(BARS if m.near(2) else 0):
                a = 2 * math.pi * (b + .5) / BARS
                y, z = R2 * math.cos(a), R2 * math.sin(a)
                m.tube((-.17, y, z), (.17, y, z), .055, sides=8, strip="oak_dark", caps=False)
    m.bearing((-1.12, 0, OUT), "x", .1, foot=.14)
    m.bearing((-.255, 0, OUT), "x", .1, foot=.14)


def frames(m):
    """Two trestles that carry the axle."""
    for x, foot, w in ((-1.31, .18, .17), (1.39, 1.02, .15)):
        for s in (-1, 1):
            m.beam((x, s * 2.05, foot), (x, s * .27, AXLE - .3), w, .24, "oak")
            if m.near(2):
                m.box((w + .05, .5, .16), (x, s * 2.05, foot + .02), "stone", tint=(.62, .6, .56), bevel=.02, along="y")
        z = 2.75
        m.beam((x, -1.25, z), (x, 1.25, z), w * .8, .18, "oak_dark")
        m.box((w, .95, .2), (x, 0, AXLE - .32), "oak", along="y")
        if m.near(1):
            for s in (-1, 1):
                y = s * (2.05 - 1.78 * (z - foot) / (AXLE - .3 - foot))
                o = -1 if x < 0 else 1
                m.bolt((x + o * (w / 2 + .004), y, z), (o, 0, 0), .035)
                m.beam((x + o * (w / 2 + .004), s * .52, AXLE - .78), (x + o * (w / 2 + .004), s * .24, AXLE - .2),
                       .09, .012, "iron", up=(1, 0, 0), bevel=0)
        m.bearing((x, 0, AXLE), "x", .1)


def sluice(m):
    """Gate at the upstream end. Its board is lifted, so the water runs."""
    y = 4.3
    for x in (-.03, 1.38):
        m.box((.14, .16, 1.9), (x, y, 1.0 + .95), "oak", along="z", skip="z")
        m.band((.14, .16), (x, y, 1.25), .06, "z")
    m.box((1.66, .2, .18), (.67, y, 2.92), "oak", along="x")
    m.box((1.24, .07, .8), (.67, y, 1.36), "planks", along="x")
    if m.near(2):
        for x in (.3, 1.04):
            m.box((.1, .05, 1.5), (x, y - .06, 1.85), "oak_dark", along="z")
    if m.near(1):
        for z in (1.12, 1.6):
            m.box((1.2, .02, .06), (.67, y - .045, z), "iron", bevel=.004)
        for x in (.3, 1.04):                # pin holes with an iron pin that keeps the board up
            for i in range(5):
                m.box((.04, .06, .04), (x, y - .063, 1.95 + i * .14), "iron", tint=(.3, .3, .3), bevel=0)
            m.tube((x, y - .16, 2.79), (x, y + .02, 2.79), .025, sides=6, strip="iron")


MODELS = {"water_wheel": (make, "water_wheel")}
