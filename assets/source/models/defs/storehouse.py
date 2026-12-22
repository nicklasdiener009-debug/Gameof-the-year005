"""Storehouse, 6 x 10 m, 6 m high.

An open arcade of bent timbers under a steep clay roof. Two belts ride in under pointed arches and drop their goods
into long bins, cleated belts lift them out again in the north. Racks in the middle and bins along the arcade fill up
in full view. In the south gable the slow clock of the guild: the pendulum lets a small wheel step, two pairs of
wheels slow it down, and the last one, as wide as a cart wheel, carries the single hand.

Also home of the goods that stand about in the other buildings: barrel, crate, sack."""
import math

from kit.shapes import vec

EAVES, RIDGE, PX = 3.30, 5.66, 2.62         # roof; middle of the outer posts
FRAMES = (-4.02, -1.34, 1.34, 4.02)
LANE, IX = 1.5, .46                         # belts; inner posts of the two fronts
YC, ZC = -4.32, 4.20                        # clock: plane of the great wheel, height
T1, T2, T3, T4 = 48, 12, 36, 12             # teeth of the train, from the hand to the escapement
R1, R2, R3, R4 = .66, .165, .42, .14
A1, A2 = 150.0, 236.0                       # directions from wheel to wheel, clockwise from the top
SLOW = 1 / 48


def barrel(m, pos, r=.3, h=.82, lying=False, tint=(1, 1, 1)):
    """Staves, four iron hoops and sunken heads. pos = middle of the foot, or of the underside when lying along y."""
    x, y, z = pos
    with m.at((x, y, z) if not lying else (x, y + h / 2, z + r), (1, 0, 0), 90 if lying else 0):
        if not m.near(2):
            m.tube((0, 0, 0), (0, 0, h), r, sides=12, strip="oak", vary=.2, tint=tint)
            return
        k = r * .84
        n = 12 if m.near(1) else 13
        for a, b, r0, r1 in ((0, .5, k, r), (.5, 1, r, k)):
            m.tube((0, 0, h * a), (0, 0, h * b), r0, r1, n, "oak", caps=False, tint=tint, vary=.12)
        m.tube((0, 0, .03), (0, 0, h - .03), k * .97, sides=n, strip="planks", cap="planks")
        for f in (.06, .3, .7, .94) if m.near(1) else (.3, .7):
            w = k + (r - k) * (1 - abs(f - .5) * 2) + .008
            m.tube((0, 0, h * f - .022), (0, 0, h * f + .022), w, sides=n, strip="iron", caps=False, around=True)


def crate(m, pos, size=(.62, .62, .56), turn=0, strip="planks"):
    """Boarded box with battens. pos = middle of the foot."""
    w, d, h = size
    with m.at(pos, deg=turn):
        m.box((w - .05, d - .05, h - .02), (0, 0, h / 2), strip, along="x", skip="z", bevel=.004)
        if m.near(1):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    m.box((.07, .07, h), (sx * (w / 2 - .035), sy * (d / 2 - .035), h / 2), "oak", along="z", bevel=0, skip="z")
            for s in (-1, 1):
                for z in (.045, h - .045):
                    m.box((w - .14, .05, .08), (0, s * (d / 2 - .025), z), "oak", along="x", bevel=0, skip="xX")
                    m.box((.05, d - .14, .08), (s * (w / 2 - .025), 0, z), "oak", along="y", bevel=0, skip="yY")


def sack(m, pos, size=.5, turn=0, tint=(.86, .70, .46)):
    """Full sack, tied at the top. pos = middle of the foot."""
    q = m.rand()
    lean = (q[0] - .5) * size * .16
    rings = ((0, .40), (.14, .50), (.48, .47), (.74, .30), (.86, .10))
    with m.at(pos, deg=turn):
        if not m.near(2):
            m.box((size, size * .8, size * .85), (0, 0, size * .42), "plaster", tint=tint, taper=.6, skip="z")
            return
        for (z0, r0), (z1, r1) in zip(rings, rings[1:]):
            m.tube((lean * z0, 0, z0 * size), (lean * z1, 0, z1 * size), r0 * size, r1 * size, 9, "plaster", caps=False,
                   tint=tint, vary=0)
        if m.near(1):
            m.tube((lean * .86, 0, size * .86), (lean, 0, size * 1.02), size * .10, size * .19, 8, "plaster", tint=tint, vary=0)
            m.tube((lean * .84, 0, size * .84), (lean * .9, 0, size * .9), size * .125, sides=8, strip="rope", around=True, caps=False)


def make(m):
    # these come from modules that use the small goods above
    from .chest import heap, lifter, way
    if m.lod == 3:
        m.box((5.2, 8.0, 2.4), (0, 0, 1.2), "oak_dark", ends="oak_dark", skip="zZ", tint=(.6, .55, .5))
        with m.at(deg=90):
            m.roof(9.5, 5.9, EAVES, RIDGE, "store")
        p = [vec(-2.7, -4.2, 2.3), vec(2.7, -4.2, 2.3), vec(2.7, -4.2, EAVES), vec(0, -4.2, RIDGE - .1), vec(-2.7, -4.2, EAVES)]
        m.face(p, "planks", (0, 0, 1), (.4, .36, .32))
        m.face([v * (1, -1, 1) for v in p[::-1]], "planks", (0, 0, 1), (.5, .45, .4))
        return
    floor(m)
    frame(m)
    gables(m)
    clock(m)
    for k, s in enumerate((-1, 1)):
        x = s * LANE
        m.belt_stub(x, -5, -1.75, legs=(-4.75, -2.6) if m.near(2) else ())
        m.belt_stub(x, 2.05, 5, legs=(4.75, 2.9) if m.near(2) else ())
        if m.near(2):
            lifter(m, x, -.55, 2.0, .42)
        way(m, x, -5, -1.95, -.55, 2.0, 5, .42, k + 1)
        bins(m, s, heap)
    racks(m, heap)
    from .shaping_bench import lantern
    for x in (-PX, PX) if m.near(1) else ():
        lantern(m, x, -4.12, 2.75)
    m.point("light_1", (0, -1.2, 2.9), (0, 0, -1))
    m.signal((-2.86, -4.88, .1), 2.55)


def floor(m):
    m.paving(-2.98, 2.98, -4.98, 4.98, size=1.7)
    for s in (-1, 1):                       # low stone wall between the posts of the arcade
        for a, b in zip(FRAMES, FRAMES[1:]) if m.near(2) else ((FRAMES[0], FRAMES[-1]),):
            m.box((.30, b - a - .30, .56), (s * PX, (a + b) / 2, .36), "masonry", along="y", bevel=0, skip="zyYZ")
            m.box((.42, b - a - .26, .13), (s * PX, (a + b) / 2, .69), "stone", tint=(.84, .80, .73), along="y", bevel=.03, skip="yY")


def arch(m, a, b, z0, z1, w=.13, h=.17, tint=(1.1, .97, .87)):
    """Two bent timbers from post to post that meet in a point. a, b = (x, y) of the posts."""
    from .shaping_bench import curved
    a, b = vec(*a, 0), vec(*b, 0)
    d = (b - a) / 2
    side = (0, 1, 0) if abs(d[0]) > abs(d[1]) else (1, 0, 0)
    for p, e in ((a, d), (b, -d)):
        pts = [p + e * (1 - math.cos(math.radians(t))) / .5 + (0, 0, z0 + (z1 - z0) * math.sin(math.radians(t)) / .866) for t in (0, 15, 30, 45, 60)]
        curved(m, pts, w, [h * 1.35, h * 1.1, h, h, h * 1.1], side=side, strip="oak_dark", tint=tint, vary=.12)


def post(m, x, y, top, w=.24):
    m.box((w, w, top - .3), (x, y, .3 + (top - .3) / 2), "oak", along="z", skip="zZ", tint=(1, .93, .85))
    if m.near(2):
        m.box((w + .24, w + .24, .34), (x, y, .24), "stone", tint=(.8, .76, .7), bevel=.045, skip="z", taper=.84)
    m.band((w, w), (x, y, .74), .09, "z")


def frame(m):
    for i, y in enumerate(FRAMES):
        for s in (-1, 1):
            post(m, s * PX, y, EAVES - .02, .27)
        if m.near(2):
            out, z = (.20, EAVES + .04) if i in (0, 3) else (.12, EAVES - .16)          # the roof hangs lower in the middle
            m.beam((-PX - out, y, z), (PX + out, y, z), .21, .25, "oak_dark")
        for s in (-1, 1) if m.near(2) else ():
            m.beam((s * (PX + .02), y, EAVES - .07), (0, y, RIDGE - .43), .13, .17, "oak_dark", bevel=0)
            m.bolt((s * (PX + out + .01), y, z), (s, 0, 0), .05)
        if i in (0, 3):
            for s in (-1, 1):
                if m.near(2):
                    post(m, s * IX, y, EAVES - .05, .20)
                    arch(m, (s * (IX + .12), y), (s * (PX - .14), y), 1.70, EAVES - .20)
        elif m.near(2):
            for s in (-1, 1):
                m.beam((s * PX, y, 2.25), (s * (PX - .95), y, EAVES - .06), .13, .16, "oak_dark", bevel=0)
    for s in (-1, 1):
        if m.near(2):
            m.beam((s * PX, -4.55, EAVES - .16), (s * PX, 4.55, EAVES - .16), .20, .22, "oak")
        for a, b in zip(FRAMES, FRAMES[1:]) if m.near(2) else ():
            arch(m, (s * PX, a + .15), (s * PX, b - .15), 1.72, EAVES - .32)
            if m.near(1):                   # keystone of wood where they meet
                m.box((.22, .26, .30), (s * PX, (a + b) / 2, EAVES - .38), "oak", along="z", bevel=0, taper=1.2)
    with m.at(deg=90):
        m.roof(9.62, 5.84, EAVES + .02, RIDGE, "store", course=.5, thick=.06)


def gables(m):
    """Boards behind the clock in the south, and a pointed louvre in the north."""
    slope = (RIDGE - EAVES) / 2.95
    n = 8 if m.near(1) else 2
    for y, out in ((-4.06, -1), (4.06, 1)):
        for s in (-1, 1):
            for i in range(n):
                x0, x1 = 2.6 * i / n, 2.6 * (i + 1) / n
                r = m.rand()
                for d, sg in ((.03 + .02 * (i % 2), 1), (-.03, -1)):
                    p = [vec(s * x0, y + out * d, EAVES + .1), vec(s * x1, y + out * d, EAVES + .1),
                         vec(s * x1, y + out * d, max(EAVES + .1, RIDGE - .13 - x1 * slope)), vec(s * x0, y + out * d, RIDGE - .13 - x0 * slope)]
                    if s * out * sg > 0:
                        p.reverse()
                    c = (.60 if out < 0 else .85) - .15 * r[1]
                    m.face(p, "oak", (0, 0, 1), (c, c * .92, c * .85), shift=(r[0], r[2]))
        if m.near(2):                       # heavy crooked barge boards
            for s in (-1, 1):
                m.beam((s * 2.86, out * 4.80, EAVES + .06), (0, out * 4.80, RIDGE + .04), .10, .24, "oak_dark", bevel=.02)
    if m.near(2):
        for s in (-1, 1):
            m.beam((s * .62, 4.18, EAVES + .2), (s * .62, 4.18, 4.2), .12, .10, "oak_dark", up=(0, 1, 0), bevel=0)
        if m.near(1):
            arch(m, (-.62, 4.18), (.62, 4.18), 4.15, 5.0, .10, .13)
        for i in range(4 if m.near(1) else 0):
            m.box((1.1 - .28 * max(0, i - 2), .16, .05), (0, 4.14, 3.62 + .3 * i), "planks", along="x", bevel=0)


def wheel(m, r, teeth, width, turn, strip="bronze", spokes=3, peg=.07, rim=.11):
    """Clock wheel on an axle along y, turned so that its teeth meet those of the next one."""
    with m.at((0, 0, 0), (0, 1, 0), turn):
        m.ring(r - rim - peg / 2, r - peg / 2, width, 28 if r > .5 else 20, strip, "y", vary=0)
        if not m.near(1):
            m.beam((0, 0, -r + .1), (0, 0, r - .1), .09, width * .8, strip, up=(0, 1, 0), bevel=0)
            return
        for i in range(teeth):
            with m.at((0, 0, 0), (0, 1, 0), 360 * i / teeth):
                m.box((math.tau * r / teeth * .50, width * .92, peg * 1.2), (0, 0, r + .002), strip, along="x", bevel=0, taper=.62, skip="z", vary=0)
        for i in range(spokes):
            with m.at((0, 0, 0), (0, 1, 0), 180 * i / spokes + 15):
                m.box((.075, width * .7, 2 * (r - rim)), (0, 0, 0), strip, along="z", bevel=0, vary=0, skip="zZ")
        m.tube((0, -width * .8, 0), (0, width * .8, 0), max(.06, r * .17), sides=12, strip=strip, vary=0)


def clock(m):
    from .mine_head_1 import mesh_angles
    dial, y = YC, YC
    # the dial: a dark disc, a heavy ring with twelve teeth, the great wheel turning inside it
    with m.at((0, y, ZC)):
        m.tube((0, .24, 0), (0, .17, 0), 1.0, sides=24, strip="iron", caps="far", tint=(.35, .33, .32), vary=0)
        m.ring(.80, 1.02, .16, 24, "stone", "y", tint=(.98, .93, .84), joints=True, z=.02)
        if m.near(2):
            m.tube((0, -.03, 0), (0, .07, 0), 1.035, sides=24, strip="iron", caps=False, vary=0)
        for i in range(12 if m.near(1) else 0):
            with m.at((0, 0, 0), (0, 1, 0), i * 30):
                big = i % 3 == 0
                m.box((.17, .15, .15), (0, .02, 1.07), "stone", along="x", bevel=0, skip="z", tint=(.86, .8, .7))
                m.box((.075 if big else .045, .05, .16 if big else .12), (0, -.075, .91), "ember" if big else "iron", along="z", bevel=0, skip="Y", taper=.6, vary=0)
    a, b = (vec(math.sin(math.radians(t)), 0, math.cos(math.radians(t))) for t in (A1, A2))
    p2 = vec(0, 0, ZC) + a * (R1 + R2)
    p3 = p2 + b * (R3 + R4)
    t1, t2 = mesh_angles(A1, T1, T2)
    t3, t4 = mesh_angles(A2, T3, T4)
    y0, y1 = y - .02, y - .20               # planes of the two pairs
    with m.part("great_wheel", (0, y0, ZC), motion="spin", axis="y", turns=SLOW):
        wheel(m, R1, T1, .09, t1)
        m.tube((0, -.30, 0), (0, .16, 0), .05, sides=8, strip="iron")
        with m.at((0, -.27, 0), (0, 1, 0), 0):      # the hand
            m.box((.12, .04, .62), (0, 0, .24), "iron", along="z", bevel=0, taper=.55)
            m.tube((0, -.03, 0), (0, .03, 0), .12, sides=12, strip="bronze")
            m.box((.2, .045, .2), (0, 0, -.16), "iron", bevel=0, taper=1.3)
            if m.near(2):
                with m.at((0, 0, .62), (0, 1, 0), 45):
                    m.box((.19, .05, .19), (0, 0, 0), "bronze", bevel=0)
    if not m.near(2):
        return
    with m.part("second_wheel", (p2[0], 0, p2[2]), motion="spin", axis="y", turns=-SLOW * T1 / T2):
        with m.at((0, y0, 0)):
            wheel(m, R2, T2, .11, t2, "iron", spokes=1, rim=.05)
        with m.at((0, y1, 0)):
            wheel(m, R3, T3, .08, t3, "bronze", spokes=3, peg=.06, rim=.08)
        m.tube((0, y1 - .09, 0), (0, y + .2, 0), .035, sides=8, strip="iron")
    with m.part("third_wheel", (p3[0], 0, p3[2]), motion="spin", axis="y", turns=SLOW * T1 / T2 * T3 / T4):
        with m.at((0, y1, 0)):
            wheel(m, R4, T4, .10, t4, "iron", spokes=1, rim=.05, peg=.055)
        m.tube((0, y1 - .17, 0), (0, y + .2, 0), .03, sides=8, strip="iron")
        with m.at((0, y1 - .13, 0)):                # escape wheel with slanting teeth
            if m.near(1):
                m.ring(.13, .19, .035, 16, "bronze", "y", vary=0)
            for i in range(12 if m.near(1) else 0):
                with m.at((0, 0, 0), (0, 1, 0), i * 30):
                    m.beam((0, 0, .18), (.035, 0, .25), .032, .032, "bronze", up=(0, 1, 0), bevel=0)
            m.box((.03, .03, .30), (0, 0, 0), "bronze", along="z", bevel=0)
            m.box((.30, .03, .03), (0, 0, 0), "bronze", along="x", bevel=0)
    # the pendulum swings between the two doorways; its anchor holds the escape wheel, one tooth at a time
    hang = p3 + vec(0, 0, .36)
    yp = y1 - .13
    with m.part("pendulum", (hang[0], yp, hang[2]), motion="swing", axis="y", turns=.5, amplitude=13.0, phase=0., even=True):
        with m.at((0, 0, 0), (0, 1, 0), -6.5):
            for s in (-1, 1):
                m.beam((0, 0, 0), (s * .22, 0, -.20), .05, .05, "iron", up=(0, 1, 0), bevel=0)
                if m.near(1):
                    m.beam((s * .225, 0, -.17), (s * .20, 0, -.30), .045, .04, "iron", up=(0, 1, 0), bevel=0)
            m.beam((0, -.07, 0), (0, -.07, -1.62), .045, .05, "oak_dark", up=(0, 1, 0), bevel=0)
            m.tube((0, -.12, -1.55), (0, -.07, -1.55), .13, .23, 12, "bronze", vary=0)
            m.tube((0, -.07, -1.55), (0, -.02, -1.55), .23, .13, 12, "bronze", vary=0)
        m.tube((0, -.10, 0), (0, .5, 0), .035, sides=8, strip="iron")
    for q in (p2, hang):
        m.box((.16, .10, .16), (q[0], y + .16, q[2]), "bronze", bevel=.02)


def bins(m, s, heap):
    """Long bin beside the belt: the arcade wall on the outside, planks on the inside."""
    y0, y1 = -1.55, 2.30
    for x, z1 in ((s * (LANE - .60), .98),):
        m.box((.10, y1 - y0, z1 - .1), (x, (y0 + y1) / 2, .1 + (z1 - .1) / 2), "planks", along="y", bevel=0, skip="z")
        m.box((.16, y1 - y0 + .1, .10), (x, (y0 + y1) / 2, z1), "oak_dark", along="y", bevel=0)
    for y in (y0, y1) if m.near(2) else ():
        for a, b in ((LANE - .55, LANE - .40), (LANE + .40, PX - .15)):
            m.box((b - a, .09, .80), (s * (a + b) / 2, y, .5), "planks", along="x", bevel=0, skip="zxX")
    name = "w" if s < 0 else "e"
    heap(m, "heap_" + name, ((s * (LANE + .66), (y0 + y1) / 2, .34), (.52, y1 - y0 - .1)), 6, .50, plain=True)


def racks(m, heap):
    """A long deep crib in the middle, open to both sides; the goods rise in it and stand high above the boards."""
    w, d, z, top = 1.20, 5.7, .50, 1.36
    for s in (-1, 1):
        for i in range(3 if m.near(1) else 1):
            h = (top - z) / (3 if m.near(1) else 1)
            m.box((.08, d, h - .008), (s * (w / 2 + .012 * i), 0, z + h * (i + .5)), "oak" if i % 2 else "oak_dark", along="y", bevel=.02, tint=(1, .9, .8), skip="yY")
        if s < 0 or m.near(2):
            m.box((w, .08, top - z), (0, s * d / 2, (z + top) / 2), "planks", along="x", bevel=0, skip="xX")
        if m.near(2):
            m.box((.13, d + .16, .10), (s * (w / 2 + .02), 0, top + .02), "iron", along="y", bevel=.022, tint=(1.05, .97, .9))
        for y in (-d / 2, -d / 6, d / 6, d / 2) if m.near(2) else ():
            m.box((.17, .17, top + .10), (s * (w / 2 + .03), y, .1 + top / 2 + .05), "oak_dark", along="z", skip="z", bevel=.025)
    n = 2 if m.near(2) else 1
    for i in range(n):
        heap(m, f"shelf_{i + 1}", ((0, d / n * (i + .5 - n / 2), z + .28), (w - .14, d / n - .08)), 10, .74, plain=True, deep=.72 if m.near(2) else .24)


MODELS = {"storehouse": (make, "storehouse")}
