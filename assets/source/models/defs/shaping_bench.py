"""Shaping Bench, 5 x 7 m, 5 m high.

Three iron hammers, each as heavy as an ox, stand in a row over an iron table, and the glowing bar passes under one
after the other. A small wheel on the drive shaft turns the giant cog wheel behind them; a crown wheel on the axle of
that one turns the cam shaft, and three double snails, as in a striking clock, lift the hammers and let them drop.
Two bent gallows carry everything from the east, so that nothing stands between the work and who looks from the west.
"""
import math

from kit.shapes import ROOF, unit, vec

T1, T2 = 12, 48                             # teeth: drive shaft, giant wheel
R1, R2 = .38, 1.52
XG, YL = 1.95, .55                         # giant wheel; its axle: how far north
ZC = 1.5 + math.sqrt((R1 + R2) ** 2 - YL ** 2)         # height of the axle and of the cam shaft
T3, T4 = 24, 12                             # crown wheel and the lantern pinion of the cam shaft
R3, R4 = .62, .31
XC = .28                                    # cam shaft: how far east; the hammers stand at 0
XR = XC + R4 + .12                          # crown wheel
YS, YN = -2.5, 1.38                         # the two gallows
YP = YL - R3                                # pinion
HY, SIDE = (-1.80, -1.12, -.44), -.215      # hammers from south to north; a snail stands beside its hammer
LOBES, LIFT, LOW, ROLL = 2, .40, .21, .07   # snail: strokes a turn; stroke; roller above the shaft at rest; roller
TOP, REST = 1.0, 1.12                       # iron table; a resting hammer leaves room for the flat strap


def stroke(u):
    """The heavy stroke of the game: slowly up, a fast fall, a moment of rest."""
    u %= 1
    if u < .68:
        return (u / .68) ** 2 * (3 - 2 * u / .68)
    return 1 - min(1, (u - .68) / .16) ** 2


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


def pinion(m, r, teeth, width, peg):
    """Small solid iron gear around the x axis."""
    core = r - peg * .6
    m.tube((-width / 2, 0, 0), (width / 2, 0, 0), core, sides=12, strip="iron", vary=0, turn=15)
    for i in range(teeth):
        with m.at((0, 0, 0), (1, 0, 0), 360 * i / teeth):
            m.box((width * .9, math.pi * r / teeth * .9, peg * 1.3), (0, 0, r), "iron", along="x", bevel=0, taper=.8, skip="z", tint=(1.1, 1.05, 1))
    if m.near(1):
        m.ring(.1, .17, .05, 12, "bronze", "x", z=-width / 2)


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
        m.box((.58, .54, foot - .2), (0, 0, z0 + foot / 2), "masonry", along="x", bevel=0, skip="zZ", tint=(.75, .72, .66))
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
                m.slope(.72, (0, base + 1.02), (t * .43, base + .42), kind, course=.24, thick=.03)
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
        m.box((.2, 2.7, 2.7), (XG, YL, ZC), "oak", skip="x")
        m.box((1.0, 2.1, 2.3), (0, -1.1, 1.15), "iron", skip="z")
        m.box((1.0, 3.8, 1.2), (.4, -.56, 3.7), "oak_dark", skip="Z")
        cap_roof(m)
        return
    m.paving(-2.47, 2.47, -3.47, 3.47, size=1.45)
    gears(m)
    hammers(m)
    table(m)
    frame(m)
    cap_roof(m)
    smithy(m)
    niche(m, 2.0, -3.0)
    m.signal((-2.3, 3.3, .1), 3.4)
    m.way([(0, -2.5, TOP, {"wait": True, "hot": .6}), (0, HY[0], TOP, {"at": .15, "hot": .7}), (0, HY[1], TOP, {"at": .5, "hot": .8})],
          [(0, HY[1], TOP, {"at": .5, "hot": .8}), (0, HY[2], TOP, {"at": .85, "hot": .7}), (0, .35, TOP, {"hot": .5}), (0, 1.6, TOP, {"hot": .4})])
    m.point("slot_tool", (0, HY[0] - .3, 1.45), (0, -1, 0))
    m.point("slot_drive", (-1.6, 0, 1.5), (-1, 0, 0))
    m.point("slot_mount", (-1.0, .9, 1.0), (-1, 0, 0))


def gears(m):
    up = math.degrees(math.atan2(ZC - 1.5, YL))
    with m.part("drive_shaft", (0, 0, 1.5), motion="spin", axis="x", turns=1.0):
        m.tube((-2.5, 0, 0), (2.5, 0, 0), .1, sides=12, strip="oak_dark")
        for x in (-2.44, 2.44) if m.near(1) else ():
            m.tube((x - .03, 0, 0), (x + .03, 0, 0), .118, sides=12, strip="iron", caps=False)
        with m.at((XG, 0, 0), (1, 0, 0), up):               # a tooth points at the giant wheel
            if m.near(1):
                pinion(m, R1, T1, .24, .1)
            elif m.near(2):
                m.tube((-.09, 0, 0), (.09, 0, 0), R1 + .04, sides=12, strip="iron")
    for x in (-2.3, -.93, 2.3) if m.near(2) else (-2.3,):
        m.bearing((x, 0, 1.5), "x", .1, foot=.1)
    with m.part("giant_wheel", (0, YL, ZC), motion="spin", axis="x", turns=-T1 / T2):
        m.tube((2.42, 0, 0), (XR - .1, 0, 0), .11, sides=12, strip="oak_dark")
        with m.at((XG, 0, 0), (1, 0, 0), up + 180 + 180 / T2):          # and there the wheel has a gap
            wheel(m)
        with m.at((XR, 0, 0)):                              # crown wheel: one of its pegs stands exactly in the south
            if m.near(1):
                m.gear(R3, T3, .12, "x", peg=.1, face=-1, spokes=2, hub=.17)
            elif m.near(2):
                m.tube((-.06, 0, 0), (.06, 0, 0), R3 + .07, sides=24, strip="oak")
    with m.part("cam_shaft", (XC, 0, ZC), motion="spin", axis="y", turns=-T1 / T2 * T3 / T4):
        m.tube((0, -2.68, 0), (0, YN + .18, 0), .1, sides=12, strip="oak_dark")
        with m.at((0, YP, 0)):
            if m.near(1):
                m.lantern(R4, T4, .24)
            elif m.near(2):
                m.tube((0, -.15, 0), (0, .15, 0), R4 + .05, sides=12, strip="oak")
        for i, y in enumerate(HY if m.near(2) else ()):
            snail(m, y + SIDE, i * 120)
        for y in (-2.62, .6, YN + .13) if m.near(1) else ():
            m.tube((0, y - .03, 0), (0, y + .03, 0), .118, sides=12, strip="iron", caps=False)


def wheel(m):
    """The giant: 48 teeth, a second ring inside, crossed double arms, iron at every joint."""
    m.gear(R2, T2, .19, "x", peg=.1, spokes=3, hub=.26)
    if m.near(1):
        m.ring(R2 - .36, R2 - .2, .13, 18, "oak_dark", "x", joints=True)
        for i in range(12):
            a, s = math.radians(i * 30 + 15), 1 - i % 2 * 2
            m.bolt((.1 * s, (R2 - .15) * math.cos(a), (R2 - .15) * math.sin(a)), (s, 0, 0), .04)


def snail(m, y, phase):
    """Double snail whose edge is worked out from the stroke, so that the roller of the hammer never leaves it
    on the way up. After the highest point the edge drops at once: the hammer falls freely."""
    e, n, thick = XC, 6 if m.near(1) else 3, .15
    edge = []
    for lobe in range(LOBES):
        for k in range(n + 2):
            u = .68 * k / n if k <= n else .79              # up in n steps, then the foot of the drop, a little too deep
            pitch = []
            for v in (u - .004, u + .004) if 0 < k < n else (u, u + .008) if k != n else (u - .008, u):
                h, a = LOW + LIFT * stroke(v) if k <= n else LOW - .05, 360 / LOBES * (v + lobe - phase / 360)
                a = math.atan2(h, e) + math.radians(a)
                pitch.append(math.hypot(h, e) * vec(-math.cos(a), 0, math.sin(a)))
            t, mid = unit(pitch[1] - pitch[0]), sum(pitch) / 2
            side = vec(t[2], 0, -t[0])
            edge.append(mid - (side if side @ mid > 0 else -side) * (ROLL + .004) + vec(0, y, 0))
    c, w = vec(0, y, 0), vec(0, thick / 2, 0)
    for i in range(len(edge)):
        a, b = edge[i], edge[(i + 1) % len(edge)]
        m.face([c - w, a - w, b - w][::-1] if _front(c, a, b) else [c - w, a - w, b - w], "oak", (1, 0, 0), (.95, .8, .66), shift=(.2, .1))
        m.face([c + w, a + w, b + w] if _front(c, a, b) else [c + w, a + w, b + w][::-1], "oak", (1, 0, 0), (.95, .8, .66), shift=(.6, .1))
        q = [a - w, b - w, b + w, a + w]                    # the edge that lifts is shod with iron
        m.face(q if vec(*_cross(q[1] - q[0], q[2] - q[0])) @ ((a + b) / 2 - c) > 0 else q[::-1], "iron", b - a, (1.1, 1.05, 1))
    if m.near(1):
        for s in (-1, 1):
            m.ring(.1, .19, .04, 12, "iron", "y", z=y + s * (thick / 2 + .01))


def _front(c, a, b):
    """Does the triangle c, a, b look to the north?"""
    return _cross(a - c, b - c)[1] > 0


def hammers(m):
    up = 4.12                                               # top of a resting hammer
    for i, y in enumerate(HY):
        with m.part(f"hammer_{i + 1}", (0, y, REST), motion="slide", axis="z", turns=LOBES * T1 / T2 * T3 / T4, amplitude=LIFT,
                    phase=float(i * 120)):
            foot, neck = ((1.22, .64, .44), (1.04, .60, 1.00), (1.28, .64, .34))[i], ((.92, .54), (1.04, .60), (.86, .52))[i]
            full = (1.02, 1.00, .98)[i]                         # it rises between the lower rails, never into them
            if not m.near(2):
                m.box((1.10, .58, full), (0, 0, full / 2), "iron", along="z", vary=0, skip="Z")
                m.box((.24, .24, up - REST - full), (0, 0, (up - REST + full) / 2), "oak", along="z", skip="z")
                continue
            m.box(foot, (0, 0, foot[2] / 2), "iron", bevel=.045, along="z" if i == 1 else "x", vary=0, tint=(.95, .92, .9), taper=.9 if i == 1 else 1)
            if i != 1:                                      # shoulders and neck above the wide foot
                m.box((foot[0] * .96, foot[1] * .94, .2), (0, 0, foot[2] + .09), "iron", bevel=0, along="x", vary=0, taper=.74, skip="zZ")
                m.box((*neck, full - foot[2] - .1), (0, 0, (full + foot[2] + .1) / 2), "iron", bevel=.035, along="z", vary=0, tint=(.8, .78, .76), skip="z")
            for z in ((.95,), (.12, .86), (.91,))[i] if m.near(1) else ():
                k = 1 - .1 * z / full if i == 1 else 1
                m.box((neck[0] * k + .05, neck[1] * k + .05, .1), (0, 0, z), "iron" if z < .7 else "bronze", bevel=0, along="x", tint=(.72, .66, .58))
            if m.near(1):                                   # the mark of the guild, seen from the west
                with m.at((-(neck[0] / 2 - .01) * (1 if i != 1 else .95), 0, (.76, .49, .72)[i])):
                    m.ring(.05, .115, .05, 12, "bronze", "x", tint=(.8, .74, .66))
                    for k in range(12):
                        with m.at((0, 0, 0), (1, 0, 0), k * 30):
                            m.box((.045, .04, .04), (0, 0, .13), "bronze", bevel=0, skip="zX", tint=(.8, .74, .66))
            m.box((.52, .42, .1), (0, 0, full + .04), "iron", bevel=.02, along="x", vary=0, skip="z")
            m.box((.24, .24, up - REST - full), (0, 0, (up - REST + full) / 2), "oak", along="z", tint=(1, .92, .82), skip="z")
            m.band((.25, .25), (0, 0, full + .2), .09, "z")
            m.band((.215, .215), (0, 0, up - REST - .1), .1, "z")
            z = ZC + LOW - REST                             # the roller that rides on the snail
            m.tube((0, SIDE - .1, z), (0, .13, z), .035, sides=8, strip="iron")
            m.tube((0, SIDE - .085, z), (0, SIDE + .085, z), ROLL, sides=12, strip="bronze", vary=0)
            if m.near(1):
                m.box((.27, .26, .17), (0, 0, z), "iron", bevel=.008, along="x")


def table(m):
    """Stone foot with an iron table: the belt hands the bar over, and it slides under the hammers."""
    y0, y1 = -2.2, -.13
    mid, l = (y0 + y1) / 2, y1 - y0
    m.box((1.5, l + .2, .2), (0, mid - .06, .18), "stone", bevel=.045, tint=(.72, .69, .63), skip="z")
    m.box((1.29, l - .06, .52), (0, mid, .52), "masonry", along="y", bevel=.03, skip="zZ", tint=(.62, .58, .53))
    if m.near(1):
        for i, y in enumerate(HY):                          # three blocks, bedded on lead, a bolt through each
            m.box((1.42, .62, .27), (0, y, TOP - .135), "iron", bevel=.045, along="x", vary=.12, tint=(.92, .9, .88))
            for s in (-1, 1):
                m.box((.05, .16, .5), (s * .66, y, .52), "iron", bevel=0, along="z", skip="zZ")
                m.bolt((s * .69, y, .38), (s, 0, 0), .045)
        m.box((1.16, l, .2), (0, mid, TOP - .115), "iron", bevel=0, along="y", skip="zZ", tint=(.5, .48, .46))
        m.box((.62, l + .04, .012), (0, mid, TOP - .004), "iron", bevel=0, along="y", skip="z", tint=(1.2, 1.15, 1.1))
        for i in range(2):                                  # scale that has flown off
            q = m.rand()
            m.lump(.07 + .07 * q[0], ((-1) ** i * (.7 + .35 * q[1]), y0 + l * q[2], .12), "iron", flat=.3, tint=(.6, .5, .45))
    else:
        m.box((1.3, l, .26), (0, mid, TOP - .13), "iron", along="y", vary=0)
    m.soot((0, mid, .9), 1.3, .5)
    m.belt_stub(0, -3.5, y0 + .02, legs=(-3.2,))
    m.belt_stub(0, y1 - .02, 3.5, legs=(.62, 3.2))


def cap_roof(m):
    """Narrow steep roof over the heads of the hammers."""
    with m.at((0, (YS + YN) / 2, 0), (0, 0, 1), 90):
        for s in (-1, 1):
            m.slope(YN - YS + .8, (0, 4.95), (s * .92, 4.40), "wood", course=.38)
        if m.near(2):
            m.box((YN - YS + .84, .17, .07), (0, 0, 4.86), "oak_dark", bevel=0)


def frame(m):
    """Two gallows, each of one mighty bent timber; rails between them guide the shafts of the hammers."""
    for y in (YS, YN):
        k = 1 if y > 0 else -1
        if not m.near(2):
            m.box((.36, .34, 4.1), (1.08, y, 2.1), "oak_dark", along="z", skip="zZ", taper=.99)
            m.box((2.1, .34, .32), (0, y, 4.25), "oak_dark", along="x")
            m.beam((.95, y, 3.3), (.2, y, 4.15), .3, .3, "oak_dark", skip="xX")
        else:
            curved(m, [(1.22, y, .25), (1.16, y, 1.5), (1.04, y, 2.6), (.84, y, 3.45), (.36, y, 4.08), (-.38, y, 4.30), (-1.12, y, 4.28)], .34,
               [.46, .43, .40, .38, .35, .31, .26], strip="oak_dark", tint=(.9, .8, .72), vary=.1)
        m.box((.66, .58, .3), (1.22, y, .23), "stone", bevel=.05, tint=(.85, .82, .76), skip="z", taper=.86)
        if m.near(1):                                       # iron around the bends
            for (x, z), a, h in (((1.20, .62), 3, .47), ((1.11, 2.05), 6, .43), ((.61, 3.76), 52, .39), ((-.80, 4.29), 91, .30)):
                with m.at((x, y, z), (0, 1, 0), -a):
                    m.box((h, .37, .09), (0, 0, 0), "iron", bevel=0, along="x")
                m.bolt((x, y + k * .18, z), (0, k, 0), .05)
        # beams that carry the cam shaft and the lower rails
        m.beam((1.0, y, ZC - .29), (-.12, y, ZC - .29), .22, .2, "oak")
        m.bearing((XC, y, ZC), "y", .1)
        m.beam((1.1, y, 2.47), (-.50, y, 2.47), .22, .17, "oak")
        if m.near(2):
            curved(m, bow((.98, y, 1.75), (.12, y, 2.38), (.10, 0, -.10), 3), .16, .17)       # knee under them
            m.box((.14, .14, .5), (0, y, 4.60), "oak", along="z", bevel=0, skip="zZ")
        for s in (-1, 1):                                   # plates under the roof
            m.beam((s * .34, y, 4.42), (s * .84, y, 4.37), .14, .1, "oak", bevel=0)
    for z in (2.63, 4.03):                                  # rails with iron cheeks between the hammers
        for s in (-1, 1):
            m.box((.12, YN - YS + .5, .15), (s * (.35 if z < 3 else .185), (YS + YN) / 2, z), "oak", along="y", tint=(.8, .7, .6))
        for y in (-2.12, -1.46, -.78, -.11) if m.near(1) else ():
            m.box((.85 if z < 3 else .52, .1, .1), (0, y, z), "iron", bevel=0, along="x")
            m.bolt((-.42 if z < 3 else -.25, y, z), (-1, 0, 0), .045)
    # the axle of the giant wheel: shears outside, a post inside
    for s, bend in ((-1, -.10), (1, .12)):
        curved(m, bow((2.28, YL + s * 1.18, .2), (2.26, YL - s * .13, ZC + .5), (0, bend, 0)), .2, [.32, .3, .27, .25, .23], side=(1, 0, 0),
               tint=(.9, .82, .74))
        m.box((.38, .54, .26), (2.27, YL + s * 1.18, .21), "stone", bevel=.04, tint=(.8, .77, .7), skip="z", taper=.85)
        m.band((.2, .3), (2.28, YL + s * 1.0, .75), .09, "z")
    m.bearing((2.27, YL, ZC), "x", .11)
    if m.near(2):
        m.box((.16, 1.9, .18), (2.3, YL, 1.98), "oak_dark", along="y")
        m.box((.26, .30, ZC - .3), (1.38, YL, (ZC - .3) / 2 + .1), "oak_dark", along="z", skip="zZ", bevel=.015)
        m.box((.24, .4, .36), (1.38, YL, ZC), "oak_dark", along="y", bevel=.02)
    if m.near(1):
        m.tube((1.2, YL, ZC), (1.56, YL, ZC), .14, sides=12, strip="bronze")
        for i in range(3):                                  # rope around the crossing of the shears
            m.box((.27, .34, .05), (2.26, YL, ZC + .27 + i * .052), "rope", along="y", bevel=0)
        for z in (-.12, .12):
            m.box((.28, .44, .06), (1.38, YL, ZC + z), "iron", bevel=0, along="y")


def smithy(m):
    """In the open west: brazier, block with a small anvil, tools; behind it water and finished straps."""
    x, y = -1.78, -1.05
    if m.near(2):                   # brazier
        m.tube((x, y, .62), (x, y, .92), .2, .37, 12, "iron", caps=False)
        m.tube((x, y, .60), (x, y, .87), .1, .33, 12, "ember", caps="far", vary=0)
        for i in range(3):
            a = i * 2.1 + .4
            m.beam((x + .36 * math.cos(a), y + .36 * math.sin(a), .1), (x + .2 * math.cos(a), y + .2 * math.sin(a), .8), .05, .05, "iron", bevel=0)
        for i in range(5 if m.near(1) else 0):
            q = m.rand()
            m.lump(.18 + .05 * q[0], (x + (q[1] - .5) * .36, y + (q[2] - .5) * .36, .9), "ember", vary=0)
    m.point("light_1", (x - .1, y, 1.2), (0, 0, 1))
    m.tube((-1.75, -2.1, .1), (-1.75, -2.1, .62), .29, .26, 12, "oak", vary=.1)
    if m.near(1):
        m.tube((-1.75, -2.1, .5), (-1.75, -2.1, .56), .28, sides=12, strip="iron", caps=False)
        m.box((.26, .16, .13), (-1.75, -2.1, .68), "iron", bevel=0)
        m.box((.48, .2, .11), (-1.75, -2.1, .79), "iron", bevel=.02)
        m.tube((-1.98, -2.1, .79), (-2.24, -2.1, .82), .055, .01, 8, "iron")
        for i in range(2):          # tongs and hammers lean against the table
            yy = -1.9 + i * .3
            m.beam((-1.0, yy, .12), (-.74, yy + .04, 1.0), .035, .035, "oak" if i % 2 else "iron", bevel=0, skip="xX")
            m.box((.1, .2, .1), (-.73, yy + .04, 1.0), "iron", bevel=0)
    barrel(m, -1.95, 1.05, .1, water=True)
    # straps stacked on bearers in the north-west
    for y in (1.9, 2.8) if m.near(2) else ():
        m.box((1.0, .14, .12), (-1.35, y, .16), "oak_dark", along="x", bevel=0)
    for k in range(3 if m.near(1) else 1):
        for i in range(3 - k if m.near(1) else 1):
            q = m.rand()
            w, h = (.2, .1) if m.near(1) else (.8, .3)
            m.box((w, 1.4 + .2 * q[0] * m.near(1), h), (-1.72 + (i + k * .5) * .24 if m.near(1) else -1.35, 2.35 + (q[1] - .5) * .16, .22 + h / 2 + k * .105),
                  "iron", along="y", bevel=0, tint=(1, .9, .84))
    lantern(m, -1.02, YS, 4.12)


MODELS = {"shaping_bench": (make, "shaping_bench")}
