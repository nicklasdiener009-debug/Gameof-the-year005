"""Shaping Bench, 5 x 7 m, 5 m high.

An open smithy of crooked timber. Three cog wheels carry the drive up to a tall one that crowns the whole frame.
On its axle sit twelve cams in a spiral; they lift three standing hammers one after the other and let them
fall on the anvil, where the belt brings the goods.
"""
import math

from kit.shapes import ROOF, unit, vec

YS, YC, ZC = -.88, -1.41, 3.5               # hammers: how far north; upper shaft: how far north, how high
XG, HX = -1.52, (-.37, 0, .37)              # cog wheels, hammers
T1, T2, T3 = 18, 12, 36                     # teeth: on the drive shaft, between, on the upper shaft
R1, R2, R3 = (t * .0348 for t in (T1, T2, T3))


def between():
    """Middle of the small wheel that touches both others, on the south side: y, z."""
    a, b = R1 + R2, R2 + R3
    dy, dz = YC, ZC - 1.5
    d = math.hypot(dy, dz)
    u = (a * a - b * b + d * d) / 2 / d
    h = math.sqrt(a * a - u * u)
    return u * dy / d - h * dz / d, 1.5 + u * dz / d + h * dy / d


YI, ZI = between()
CAMS, LIFT, RELEASE = 4, .25, 50.           # cams per hammer; the lift ends when the cam stands this much above level
CAM = ((.10, .075), (.25, .08), (.35, .06), (.415, .0), (.40, -.045), (.25, -.07), (.10, -.075))
LUG = (.23, .43)                           # the lug of a hammer: from .. to, measured from the upper shaft
TOP = 1.0                                   # top of the anvil


# --- helpers that the mill and the water wheel use too ---------------------------------------------------------
def curved(m, pts, w, h, side=(0, 1, 0), strip="oak", tint=(1, 1, 1), vary=.3, ends=True):
    """Bent timber through `pts`, w wide along `side` and h thick across it. h may be a list, one for each point."""
    if not m.near(1):               # further away: fewer bends
        keep = [0, len(pts) - 1] if len(pts) < 5 or not m.near(2) else range(0, len(pts), 2) if len(pts) % 2 else [0, 2, 3, 5]
        h = [h[i] for i in keep] if isinstance(h, (list, tuple)) else h
        pts = [pts[i] for i in keep]
    p, s, q = [vec(*a) for a in pts], unit(side), m.rand()
    hs = list(h) if isinstance(h, (list, tuple)) else [h] * len(p)
    c = m._tint(tint, vary, q)
    rings, outs = [], []
    for i, a in enumerate(p):
        d = unit(p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)])
        o = unit(vec(*[d[1] * s[2] - d[2] * s[1], d[2] * s[0] - d[0] * s[2], d[0] * s[1] - d[1] * s[0]]))
        outs.append(o)
        rings.append([a + o * hs[i] / 2 * x + s * w / 2 * y for x, y in ((1, -1), (1, 1), (-1, 1), (-1, -1))])

    def put(f, want, nn=None, **kw):
        n = sum(vec(*_cross(f[k] - f[0], f[k + 1] - f[0])) for k in range(1, len(f) - 1))
        if n @ want < 0:
            f, nn = f[::-1], nn and nn[::-1]
        m.face(f, normals=nn, **kw)
    for i in range(len(p) - 1):
        a, b, d = rings[i], rings[i + 1], p[i + 1] - p[i]
        for k, (o0, o1) in enumerate(((outs[i], outs[i + 1]), (s, s), (-outs[i], -outs[i + 1]), (-s, -s))):
            j = (k + 1) % 4
            put([a[k], a[j], b[j], b[k]], o0 + o1, [o0, o0, o1, o1], strip=strip, along=d, tint=c, shift=(q[4 + k], q[8 + k]))
    if ends:
        for r, d in ((rings[0], p[0] - p[1]), (rings[-1], p[-1] - p[-2])):
            put(list(r), d, strip="endgrain" if strip.startswith("oak") else strip, along=s, tint=c, shift=(q[3], q[4]), centre=strip.startswith("oak"))


def _cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def bow(a, b, bend, n=4):
    """Points of a gentle curve from a to b, pushed out by the vector `bend` in the middle."""
    a, b, c = vec(*a), vec(*b), vec(*bend)
    return [a + (b - a) * i / n + c * math.sin(math.pi * i / n) for i in range(n + 1)]


def plate(m, outline, x0, x1, strip="oak", tint=(1, 1, 1), vary=.2, skip=""):
    """A board of thickness x0..x1 with a convex outline of (y, z) points, counted from +y to +z."""
    q = m.rand()
    c = m._tint(tint, vary, q)
    a, b = [vec(x0, y, z) for y, z in outline], [vec(x1, y, z) for y, z in outline]
    if "X" not in skip:
        m.face(b, strip, (0, 1, 0), c, shift=(q[4], q[5]))
    if "x" not in skip:
        m.face(a[::-1], strip, (0, 1, 0), c, shift=(q[5], q[4]))
    for i in range(len(a)):
        j = (i + 1) % len(a)
        m.face([a[i], a[j], b[j], b[i]], strip, a[j] - a[i], c, shift=(q[6], q[7]))


def cam_rest(shape, lug, cams, lift, release, reach=None):
    """How high the lug must rest above the shaft so that the cam just touches it on the way up. The hammer moves like
    a sine wave with its top at `release`; the lug covers the distances lug[0]..lug[1] from the shaft.
    reach(d, rise) gives the height of the lug above its rest at distance d, for lugs that turn instead of slide."""
    best = -9.
    edge = [(a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8) for a, b in zip(shape, shape[1:]) for k in range(9)]
    for step in range(-240, 720):
        b = release - step / 4
        wave = .5 + .5 * math.cos(math.radians(cams * (b - release)))
        co, si = math.cos(math.radians(b)), math.sin(math.radians(b))
        for u, v in edge:
            d, z = u * co - v * si, u * si + v * co
            if lug[0] <= d <= lug[1]:
                best = max(best, z - (reach(d, lift * wave) if reach else lift * wave))
    return best


def barrel(m, x, y, z, r=.27, h=.72, water=False):
    if not m.near(2):
        m.tube((x, y, z), (x, y, z + h), r * 1.05, sides=12, strip="oak")
        return
    for a, b, r0, r1 in ((0, .3, .86, 1), (.3, .7, 1, 1), (.7, 1, 1, .86)):
        m.tube((x, y, z + h * a), (x, y, z + h * b), r * r0, r * r1, 12, "planks", caps=False, tint=(.85, .8, .75))
    for a, k in ((.06, .9), (.27, 1.), (.73, 1.), (.94, .9)) if m.near(1) else ():
        m.tube((x, y, z + h * a - .025), (x, y, z + h * a + .025), r * k + .012, sides=12, strip="iron", caps=False)
    m.tube((x, y, z + h * .5), (x, y, z + h * (.9 if water else .96)), r * .87, sides=12, caps="far", cap="iron" if water else "planks",
           strip="planks", tint=(.35, .5, .55) if water else (.8, .72, .62))


def niche(m, x, y, z0=.1, kind="wood", foot=.92):
    """The key part turns in a little wayside shrine: stone foot, two bent timbers that make a pointed arch, a roof."""
    zc = z0 + foot + .46
    if not m.near(2):
        for size, z in (((.68, .66, foot), z0 + foot / 2), ((.86, .86, .9), z0 + foot + .45)):
            m.box(size, (x, y, z), "masonry" if z < 1 else "shingle", along="x", skip="zZ" if z < 1 else "z", taper=1 if z < 1 else .1,
                  tint=(1, 1, 1) if z < 1 else ROOF[kind])
        return
    with m.at((x, y, 0)):
        m.box((.74, .7, .16), (0, 0, z0 + .07), "stone", tint=(.72, .69, .63), bevel=.03, skip="z")
        m.box((.58, .54, foot - .2), (0, 0, z0 + foot / 2), "masonry", along="x", bevel=.02, skip="zZ")
        m.box((.74, .68, .11), (0, 0, z0 + foot - .05), "stone", tint=(.9, .87, .8), bevel=.025)
        base = z0 + foot
        if m.near(2):
            arc = m.arc(.54, .32, True, 6)
            for s in (-1, 1):
                pts = [(-.27, 0)] + arc[:4]
                for yy in (-.25, .25):
                    curved(m, [(-s * a, yy, base + b) for a, b in pts], .07, .08, strip="oak_dark")
                m.box((.05, .44, .34), (s * .27, 0, base + .17), "planks", along="y", bevel=0, skip="z")
            m.box((.6, .03, .66), (0, .24, base + .33), "planks", along="z", bevel=0, skip="z", tint=(.55, .48, .42))
        with m.at((0, 0, 0), (0, 0, 1), 90):
            for t in (-1, 1):
                m.slope(.72, (0, base + 1.02), (t * .43, base + .42), kind, course=.17, thick=.03)
        if m.near(1):
            m.box((.09, .78, .07), (0, 0, base + 1.03), "oak_dark", along="y", bevel=.01)
            for i in (-1, 0, 1):
                m.box((.022, .022, .58), (i * .13, -.24, base + .3), "iron", along="z", bevel=0, skip="zZ")
    with m.part("key_part", (x, y, zc - .1), motion="spin", axis="z", turns=.5):
        m.tube((0, 0, -.36), (0, 0, .36), .022, sides=6, strip="iron")
        m.tube((0, 0, -.12), (0, 0, .0), .05, .125, 10, "ember", vary=0)
        m.tube((0, 0, .0), (0, 0, .12), .125, .05, 10, "ember", vary=0)
        m.ring(.125, .165, .04, 12, "bronze", "z")
        for i in range(12 if m.near(1) else 0):
            with m.at((0, 0, 0), (0, 0, 1), i * 30):
                m.box((.045, .035, .035), (.18, 0, 0), "bronze", bevel=0, skip="x")
    m.point("slot_key_part", (x, y, zc - .1), (0, -1, 0))


def lantern(m, x, y, z, name="light_2"):
    """Hanging iron lantern; z = the hook."""
    if m.near(1):
        with m.at((x, y, z - .3)):
            m.box((.12, .12, .18), (0, 0, 0), "ember", bevel=0, vary=0)
            for a in (-1, 1):
                for b in (-1, 1):
                    m.box((.02, .02, .24), (a * .075, b * .075, 0), "iron", bevel=0)
            m.box((.19, .19, .03), (0, 0, -.12), "iron", bevel=0)
            m.tube((0, 0, .11), (0, 0, .22), .13, .02, 6, "iron")
            m.tube((0, 0, .2), (0, 0, .31), .012, sides=4, strip="iron")
    m.point(name, (x, y, z - .42), (0, -1, 0))


# --- the bench ---------------------------------------------------------------------------------------------------
def make(m):
    if m.lod == 3:
        roofs(m)
        m.box((.2, 1.9, 1.9), (XG, YC, ZC), "oak", skip="x")
        m.box((2.4, 3.2, 3.4), (.3, -.4, 1.7), "oak_dark", skip="zZ")
        return
    m.paving(-2.47, 2.47, -3.47, 3.47, size=1.05)
    gears(m)
    hammers(m)
    anvil(m)
    frame(m)
    roofs(m)
    smithy(m)
    niche(m, 1.75, -2.75)
    m.signal((-2.35, 3.3, .1), 3.6)
    m.point("slot_tool", (0, YS - .25, 1.4), (0, -1, 0))
    m.point("slot_drive", (XG - .15, 0, 1.5), (-1, 0, 0))
    m.point("slot_mount", (2.4, -1.2, 1.2), (1, 0, 0))


def gears(m):
    up, on = (math.degrees(math.atan2(b, a)) for a, b in ((YI, ZI - 1.5), (YC - YI, ZC - ZI)))
    # a tooth of one wheel stands in a gap of the next one
    a1 = up % (360 / T1)
    a2 = up + 180 + 180 / T2
    a3 = on + 180 + 180 / T3 - (on - a2) * T2 / T3
    with m.part("drive_shaft", (0, 0, 1.5), motion="spin", axis="x", turns=1.0):
        m.tube((-2.5, 0, 0), (2.5, 0, 0), .1, sides=12, strip="oak_dark")
        for x in (-2.42, -.62, .62, 2.42) if m.near(1) else ():
            m.tube((x - .03, 0, 0), (x + .03, 0, 0), .118, sides=12, strip="iron", caps=False)
        with m.at((XG, 0, 0), (1, 0, 0), a1):
            wheel(m, R1, T1, 2)
    for x in (-2.3, 2.14):
        m.bearing((x, 0, 1.5), "x", .1, foot=.1)
    with m.part("middle_wheel", (XG, YI, ZI), motion="spin", axis="x", turns=-T1 / T2):
        if m.near(2):
            m.tube((-.56, 0, 0), (.62, 0, 0), .07, sides=8, strip="iron")
        with m.at((0, 0, 0), (1, 0, 0), a2):
            if m.near(1):
                m.gear(R2, T2, .15, "x", peg=.08, spokes=1, strip="iron", tooth="iron", hub=.12)
                m.tube((-.05, 0, 0), (.05, 0, 0), R2 - .15, sides=12, strip="oak_dark")
            elif m.near(2):
                m.tube((-.07, 0, 0), (.07, 0, 0), R2, sides=12, strip="iron")
    with m.part("cam_shaft", (0, YC, ZC), motion="spin", axis="x", turns=T1 / T3):
        m.tube((-2.12, 0, 0), (1.12, 0, 0), .1, sides=12, strip="oak_dark")
        with m.at((XG, 0, 0), (1, 0, 0), a3):
            wheel(m, R3, T3, 3)
        if m.near(2):
            m.tube((-.58, 0, 0), (.58, 0, 0), .15, sides=12, strip="oak")           # drum that holds the cams
        for x in (-.56, -.185, .185, .56) if m.near(1) else ():
            m.tube((x - .025, 0, 0), (x + .025, 0, 0), .163, sides=12, strip="iron", caps=False)
        for i, x in enumerate(HX if m.near(2) else ()):
            for k in range(CAMS):
                # at turn 0 the wave of hammer i stands at i * 120 degrees, so cam 0 stands that far below its release
                b = RELEASE - (90 - i * 120) / CAMS + 360 * k / CAMS
                with m.at((x, 0, 0), (1, 0, 0), b):
                    if not m.near(1):
                        m.box((.1, .42, .11), (0, .21, 0), "oak_dark", along="y", skip="y")
                        continue
                    plate(m, CAM[::-1], -.055, .055, "oak", tint=(1, .94, .86))
                    for (u0, v0), (u1, v1) in zip(CAM[2:], CAM[3:4]):           # iron on the side that lifts
                        m.beam((0, u0, v0 + .004), (0, u1, v1 + .004), .12, .018, "iron", bevel=0)


def wheel(m, r, teeth, arms):
    """Cog wheel of the tall gear: like the gear of the kit, with a second ring inside and bolted arms."""
    if not m.near(2):
        m.ring(r - .2, r + .03, .13, 26, "oak", "x")
        for i in range(2):
            with m.at((0, 0, 0), (1, 0, 0), i * 90 + 45):
                m.box((.1, 2 * r - .3, .16), (0, 0, 0), "oak_dark", along="y", bevel=0)
        return
    m.gear(r, teeth, .14, "x", peg=.08, spokes=arms, hub=.17)
    if m.near(1) and r > 1:
        m.ring(r * .42, r * .42 + .09, .10, 18, "oak_dark", "x")
        for i in range(6):
            a = math.radians(i * 60 + 15)
            m.bolt((-.07, (r - .12) * math.cos(a), (r - .12) * math.sin(a)), (-1, 0, 0), .03)


def hammers(m):
    rest = cam_rest(CAM, LUG, CAMS, LIFT, RELEASE)          # height of the lug above the upper shaft
    d = YS - YC
    for i, x in enumerate(HX):
        foot = TOP + .04
        with m.part(f"hammer_{i + 1}", (x, YS, foot), motion="slide", axis="z", turns=CAMS * T1 / T3, amplitude=LIFT,
                    phase=float(i * 120)):
            head = ((.31, .36, .40), (.24, .24, .46), (.31, .34, .34))[i]
            if i == 1:
                m.tube((0, 0, 0), (0, 0, head[2]), .145, .125, 12, "iron", vary=0)
            else:
                m.box(head, (0, 0, head[2] / 2), "iron", along="z", bevel=.03, taper=.86, vary=.1)
            m.box((.19, .2, 2.62 - head[2] - .09 * i), (0, 0, head[2] + (2.62 - head[2] - .09 * i) / 2), "oak", along="z", tint=(1, .95, .88), skip="z")
            for z in (head[2] + .05, 1.0, 2.5 - .09 * i):
                m.band((.19, .2), (0, 0, z), .06, "z")
            z = ZC + rest - foot                            # the lug, with an iron shoe under it
            m.box((.13, d - LUG[0] + .16, .15), (0, -(d - LUG[0] - .16) / 2, z + .09), "oak_dark", along="y", bevel=0)
            if m.near(2):
                m.box((.135, LUG[1] - LUG[0], .016), (0, (LUG[0] + LUG[1]) / 2 - d, z + .008), "iron", bevel=0)
                m.beam((0, -.1, z + .42), (0, LUG[0] - d + .06, z + .16), .07, .07, "oak_dark", bevel=0)
            if m.near(1):
                m.box((.05, .05, .1), (0, .13, z + .09), "oak", bevel=0)
    # two pairs of rails guide the hammers
    for z in (1.98, 3.02):
        for s in (-1, 1):
            m.box((2.02, .1, .17), (0, YS + s * .158, z), "oak", along="x", tint=(.9, .8, .7))
        for x in (-.185, .185, -.52, .52) if m.near(1) else ():
            m.box((.14, .22, .13), (x, YS, z), "oak_dark", bevel=0, skip="yY")
        for x in (-.52, -.185, .185, .52):
            m.bolt((x, YS - .21, z), (0, -1, 0), .034)
        for s in (-1, 1):
            m.band((.1, .17), (s * .7, YS - .158, z), .06, "x")


def anvil(m):
    w = .98
    m.box((1.2, .92, .22), (0, YS, .2), "stone", bevel=.04, tint=(.74, .71, .65), skip="z")
    m.box((w, .74, .56), (0, YS, .58), "masonry", along="x", bevel=.02, skip="zZ")
    m.box((1.08, .8, .2), (0, YS, TOP - .1), "iron", bevel=.035, along="x", vary=0)
    for s in (-1, 1) if m.near(1) else ():
        m.box((.035, .84, .05), (s * .42, YS, .72), "iron", along="y", bevel=0)
        m.box((.05, .05, .66), (s * .47, YS - .38, .55), "iron", bevel=0, skip="zZY")
        m.bolt((s * .47, YS - .41, .8), (0, -1, 0), .035)
    m.belt_stub(0, -3.5, YS - .4, legs=(-3.15, -1.8))
    m.belt_stub(0, YS + .4, 3.5, legs=(.55, 3.1))


def frame(m):
    # the two king posts of the hammers, bent a little, on stone feet
    for s in (-1, 1):
        x = s * .98
        curved(m, bow((x + s * .07, YS, .3), (x - s * .02, YS, 4.02 if s < 0 else 3.75), (s * .05, 0, 0)), .28, [.32, .29, .27, .26, .25], strip="oak_dark")
        m.box((.5, .5, .26), (x + s * .07, YS, .22), "stone", bevel=.04, tint=(.85, .82, .76), skip="z", taper=.88)
        for z in (.55, 2.5):
            m.band((.3, .28), (x + s * (.085 if z > 1 else .09), YS, z), .08, "z")
        if m.near(2):               # struts to the north and the arm that carries the upper shaft
            m.box((.2, .92, .2), (x, YS - .36, ZC - .29), "oak", along="y")
            m.beam((x, YS - .1, 2.45), (x, YC - .06, ZC - .36), .13, .15, "oak_dark")
    for x in (-.98, .98):
        m.bearing((x, YC, ZC), "x", .1)
    # crooked shears that hold the crowning wheel on the outside
    for s, foot, bend in ((-1, -2.62, -.12), (1, 1.3, .2)):
        curved(m, bow((-2.0 - .12, foot, .2), (-1.99, YC - s * .13, ZC + .42), (0, bend, 0)), .19, [.26, .24, .22, .2, .18], side=(1, 0, 0),
               tint=(.92, .85, .78))
        m.box((.42, .46, .24), (-2.13, foot, .2), "stone", bevel=.035, tint=(.8, .77, .7), skip="z", taper=.85)
    m.bearing((-1.99, YC, ZC), "x", .1)
    m.box((.14, 2.7, .16), (-2.03, -.97, ZI - .2), "oak_dark", along="y")
    if m.near(1):                   # the small wheel runs between the shears and the king post
        for x in (-2.03, -.98):
            m.box((.15, .22, .2), (x, YI, ZI), "bronze", bevel=.02)
        m.box((.15, YS - YI + .3, .15), (-.98, (YS + YI - .1) / 2, ZI - .16), "oak_dark", along="y")
    if m.near(1):                   # rope around the crossing
        for i in range(4):
            m.box((.25, .34, .05), (-1.99, YC, ZC + .2 + i * .05), "rope", along="y", bevel=.012)
    # two gates with a pointed arch carry the roof
    for y, k in ((-2.12, 1), (1.45, -1)):
        for s in (-1, 1):
            x, top = s * 1.2, 3.86 if s < 0 else 3.5
            curved(m, bow((x, y, .25), (x - s * .02, y, top), (s * .05, 0, 0)), .22, .23)
            m.box((.4, .4, .24), (x, y, .2), "stone", bevel=.035, tint=(.85, .82, .76), skip="z", taper=.88)
            m.band((.23, .22), (x + s * .025, y, .62), .07, "z")
            if m.near(2):           # bent braces: the pointed arch
                arc = m.arc(2.16, 2.2, True, 10)[:6] if s < 0 else m.arc(2.16, 2.2, True, 10)[5:]
                curved(m, [(a, y, b) for a, b in arc], .15, .17, strip="oak_dark")
        # rafters
        m.beam((-1.5, y, 3.50), (.06, y, 4.78), .16, .2, "oak")
        m.beam((-.06, y, 4.80), (2.42, y, 2.20), .16, .2, "oak")
        # leaning post of the lean-to
        curved(m, bow((2.26, y, .22), (2.12, y, 2.42), (.04, 0, 0), 2), .18, .19)
        m.box((.34, .34, .22), (2.27, y, .19), "stone", bevel=.03, tint=(.85, .82, .76), skip="z")
        if m.near(2):
            m.beam((1.2, y, 2.32), (2.16, y, 2.22), .13, .15, "oak_dark")
        if m.near(1):               # small gear as the mark of the guild under the ridge
            with m.at((0, y - k * .12, 4.28)):
                m.ring(.07, .15, .05, 12, "iron", "y")
                for i in range(12):
                    with m.at((0, 0, 0), (0, 1, 0), i * 30):
                        m.box((.05, .05, .045), (0, 0, .17), "iron", bevel=0, skip="zY")
            for t in (-1.2, 1.2):
                m.bolt((t, y - k * .12, 3.1), (0, -k, 0), .035)
    for x, z in ((-1.24, 3.72), (1.2, 3.38), (2.12, 2.36)):         # plates along the building
        m.beam((x, -2.4, z), (x, 1.68, z + .03), .16, .18, "oak_dark")


def roofs(m):
    """Steep and short on the side of the wheel, long and low over the smithy."""
    with m.at((0, -.36, 0), (0, 0, 1), 90):
        m.slope(4.3, (0, 4.87), (1.38, 3.72), "wood", course=.3)
        m.slope(4.3, (0, 4.87), (-2.44, 2.27), "wood", course=.31)
        if m.near(2):
            m.box((4.36, .2, .07), (0, -.0, 4.9), "oak_dark", bevel=.015)


def smithy(m):
    """Under the low roof: brazier, block with a small anvil, water, tools; outside finished work."""
    x, y = 1.72, .95
    if m.near(2):                   # brazier
        m.tube((x, y, .62), (x, y, .92), .2, .33, 12, "iron", caps=False)
        m.tube((x, y, .60), (x, y, .86), .1, .29, 12, "ember", caps="far", vary=0)
        for i in range(3):
            a = i * 2.1 + .4
            m.beam((x + .36 * math.cos(a), y + .36 * math.sin(a), .1), (x + .2 * math.cos(a), y + .2 * math.sin(a), .8), .045, .045, "iron", bevel=0)
        for i in range(5 if m.near(1) else 0):
            q = m.rand()
            m.lump(.15 + .05 * q[0], (x + (q[1] - .5) * .34, y + (q[2] - .5) * .34, .89), "ember", vary=0)
    m.point("light_3", (x, y, 1.25), (0, 0, 1))
    m.tube((1.72, -.95, .1), (1.72, -.95, .62), .25, .23, 12, "oak", vary=.1)
    if m.near(1):
        m.tube((1.72, -.95, .5), (1.72, -.95, .55), .25, sides=12, strip="iron", caps=False)
        m.box((.16, .26, .13), (1.72, -.95, .68), "iron", bevel=.015)
        m.box((.18, .46, .1), (1.72, -.95, .79), "iron", bevel=.02)
        m.tube((1.72, -1.17, .79), (1.72, -1.42, .82), .05, .01, 8, "iron")
    barrel(m, 1.98, -1.6, .1, water=True)
    if m.near(1):                   # hammers and tongs hang on a rail between the posts
        m.box((.07, 1.5, .1), (2.13, 1.0 - .02, 1.95), "oak_dark", along="y")
        for i in range(4):
            yy = .4 + i * .33
            m.box((.03, .03, .55 + .1 * (i % 2)), (2.06, yy, 1.62 - .05 * (i % 2)), "oak" if i % 2 else "iron", bevel=0, skip="zZ")
            m.box((.07, .17, .08), (2.06, yy, 1.32 - .1 * (i % 2)), "iron", bevel=0)
    # planks and bars stacked on bearers
    n = 4 if m.near(1) else 1
    for y in (2.0, 2.9):
        m.box((1.1, .12, .1), (-1.6, y, .15), "oak_dark", along="x", bevel=0)
    for k in range(n):
        for i in range(4 if m.near(1) else 1):
            q = m.rand()
            if k == n - 1 and i > 1:
                continue
            w, h = (.23, .085) if m.near(1) else (.95, .32)
            m.box((w, 1.5 + .2 * q[0] * m.near(1), h), (-1.96 + i * .25 if m.near(1) else -1.6, 2.45 + (q[1] - .5) * .16, .2 + h / 2 + k * .09), "oak" if q[2] > .4 else "planks", along="y",
                  bevel=0, tint=(1, .96, .88))
    for i in range(3 if m.near(1) else 0):          # logs that wait
        lx, lz = ((-1.95, .27), (-1.62, .27), (-1.78, .55))[i]
        m.tube((lx, -3.3 + .1 * i, lz), (lx + .04, -2.3 + .06 * i, lz), .165, sides=9, strip="oak_dark")
    lantern(m, 1.2, -2.42, 2.4)
    if m.near(1):
        m.beam((1.2, -2.2, 2.42), (1.2, -2.48, 2.42), .04, .05, "iron", bevel=0)


MODELS = {"shaping_bench": (make, "shaping_bench")}
