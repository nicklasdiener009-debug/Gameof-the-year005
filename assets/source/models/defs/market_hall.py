"""Market Hall, 16 x 13 m, 12 m high: an open timber hall with a bell roof. Goods arrive on the belt in the south
and are weighed on a great pair of scales. The drive shaft runs through the whole hall; a lantern wheel on it
turns a slow gear, and an eccentric on that axle lifts a rod that rocks the scales."""
import math

from defs.storehouse import barrel, crate, sack
from kit.shapes import ROOF, unit, vec

EAVES, RIDGE = 4.7, 8.45
XS, Y = (-7.3, -4.4, -1.5, 1.5, 4.4, 7.3), 4.85
Z = 1.5                        # drive shaft
LANTERN, GEAR = .3, .9         # 12 bars drive 36 teeth: a third of the speed


def make(m):
    if m.lod == 3:
        m.box((14.8, 9.8, 4.6), (0, 0, 2.3), "oak_dark", ends="oak_dark", skip="zZ")
        m.box((15.2, 12.6, .3), (0, 0, .15), "masonry", skip="z")
        m.roof(15.7, 10.7, EAVES, RIDGE, "store")
        for x in (-7.35, 7.35):
            p = [vec(x, 4.9, EAVES - .2), vec(x, -4.9, EAVES - .2), vec(x, 0, RIDGE - .1)]
            m.face(p if x < 0 else p[::-1], "plaster", (0, 1, 0))
        m.box((2.5, 2.5, 2.4), (0, 0, 9.0), "oak", ends="oak", skip="zZ")
        m.box((3.0, 3.0, 1.7), (0, 0, 10.95), "shingle", tint=ROOF["store"], taper=.05, skip="z")
        return
    floor(m)
    frame(m)
    roofs(m)
    turret(m)
    drive(m)
    scales(m)
    stalls(m)
    m.belt_stub(0, -6.5, -1.0, legs=(-6.1, -4.1, -1.4))
    if m.near(2):           # rail at the end, where goods are lifted onto the pan
        m.box((.95, .1, .3), (0, -.96, 1.08), "oak_dark", along="x")
    m.signal((7.55, -5.05, 4.75), 1.7, side=-1)


def floor(m):
    m.box((15.6, 12.7, .14), (0, 0, .07), "rock", tint=(.70, .64, .55), skip="z", bevel=.03)
    for s in (-1, 1):
        m.box((15.9, .34, .2), (0, s * 6.32, .1), "masonry", bevel=.03, skip="z")
        m.box((.34, 12.3, .2), (s * 7.78, 0, .1), "masonry", bevel=.03, skip="z")


def frame(m):
    for x in XS:
        for s in (-1, 1):
            y = s * Y
            m.box((.32, .32, EAVES - .3), (x, y, (EAVES + .5) / 2 - .1), "oak", along="z", skip="zZ")
            m.box((.56, .56, .36), (x, y, .3), "stone", tint=(.64, .62, .58), bevel=.04, skip="z")
            m.band((.32, .32), (x, y, .75), .08, "z")
            m.band((.32, .32), (x, y, 3.55), .06, "z")
            if m.near(2):
                for t in (-1, 1):
                    if abs(x + t) < 7.4:
                        m.beam((x, y, 3.6), (x + t * .95, y, EAVES - .08), .15, .17)
                m.beam((x, y, 3.6), (x, y - s * .95, EAVES - .08), .15, .17)
        # tie beam, posts to the purlins, rafters: a truss over every pair of posts
        m.beam((x, -Y - .2, EAVES), (x, Y + .2, EAVES), .26, .32)
        if not m.near(2) and abs(x) < 7:
            continue            # far away you only see the two gables
        m.beam((x, 0, EAVES + .1), (x, 0, RIDGE - .2), .2, .2)
        for s in (-1, 1):
            m.beam((x, s * (Y + .15), EAVES + .02), (x, 0, RIDGE - .26), .18, .2)
            if m.near(2):
                m.beam((x, s * 2.5, EAVES + .1), (x, s * 2.5, 6.45), .16, .16)
                m.beam((x, s * .1, EAVES + .75), (x, s * 2.4, 6.4), .14, .14)
    for s in (-1, 1):
        m.beam((-7.55, s * Y, EAVES + .05), (7.55, s * Y, EAVES + .05), .26, .26)
        if m.near(2):
            m.beam((-7.6, s * 2.5, 6.38), (7.6, s * 2.5, 6.38), .16, .18, "oak_dark")
    if m.near(1):           # rafters in between
        for i in range(10):
            x = -6.8 + i * 1.51
            for s in (-1, 1):
                m.beam((x, s * (Y + .15), EAVES + .1), (x, 0, RIDGE - .2), .1, .12, "oak_dark", bevel=0)
    for s in (-1, 1):       # gables: plaster between the timber
        x = s * 7.3
        for t in (-1, 1):
            for d in (-.05, .05):
                a, b = (0, 2.42), (2.58, Y - .1)
                for y0, y1 in (a, b):
                    z = lambda q: max(EAVES + .15, RIDGE - .36 - q * (RIDGE - EAVES) / 5.05)
                    p = [vec(x + d, t * y0, EAVES + .14), vec(x + d, t * y1, EAVES + .14), vec(x + d, t * y1, z(y1)), vec(x + d, t * y0, z(y0))]
                    if (t > 0) != (d > 0):
                        p.reverse()
                    m.face(p, "plaster", (0, 1, 0), shift=(m.rand()[0], .5))
    # north side: low wall of stone, boards above it
    for a, b in zip(XS, XS[1:]):
        mid, w = (a + b) / 2, b - a - .32
        m.box((w, .34, 1.1), (mid, Y, .14 + .55), "masonry", along="x", bevel=0, skip="zxX")
        if m.near(2):
            m.box((w, .42, .1), (mid, Y, 1.29), "stone", tint=(.66, .64, .6), along="x", bevel=.02, skip="xX")
        rows = 5 if m.near(1) else 1
        for i in range(rows):
            h = 1.5 / rows
            m.box((w, .05, h + (.02 if rows > 1 else 0)), (mid, Y + (.014 if i % 2 else 0), 1.34 + h * (i + .5)),
                  "oak" if rows > 1 else "planks", along="x", tint=(.86, .8, .74), skip="xX")
        m.box((w, .16, .14), (mid, Y, 2.9), "oak_dark", along="x", skip="xX")


def roofs(m):
    m.roof(15.74, 10.74, EAVES + .02, RIDGE, "store", course=.36)


def spire(m, z, profile, tint):
    """Square tiled roof in rows; profile = (height above z, half width) from the bottom up."""
    for i, ((h0, w0), (h1, w1)) in enumerate(zip(profile, profile[1:])):
        lap = .035 if m.near(1) else 0
        for s in range(4):
            with m.at((0, 0, z), deg=90 * s):
                a = [vec(-w0 - lap, -w0 - lap, h0 - lap), vec(w0 + lap, -w0 - lap, h0 - lap), vec(w1, -w1, h1), vec(-w1, -w1, h1)]
                m.face(a, "shingle", (1, 0, 0), tuple(c * (1 - .12 * m.rand()[1]) for c in tint), shift=(m.rand()[0], (i % 3) / 2))
                if lap and i:
                    u = [vec(-w0, -w0, h0), vec(w0, -w0, h0), a[1], a[0]]
                    m.face(u, "shingle", (1, 0, 0), tuple(c * .5 for c in tint))


def turret(m):
    """Bell turret on the ridge, with a roof that is shaped like a bell itself."""
    w, z0, z1 = 1.05, 7.35, 10.1
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((.2, .2, z1 - z0), (sx * w, sy * w, (z0 + z1) / 2), "oak", along="z", skip="zZ")
            if m.near(2):
                m.beam((sx * w, sy * w, 9.45), (sx * (w - .5), sy * w, z1 - .06), .11, .13)
                m.beam((sx * w, sy * w, 9.45), (sx * w, sy * (w - .5), z1 - .06), .11, .13)
    for s in (-1, 1):
        m.box((2 * w - .2, .08, 1.35), (0, s * w, 7.98), "planks", along="x")
        m.box((.08, 2 * w - .2, 1.35), (s * w, 0, 7.98), "planks", along="y")
        for z, t in ((8.72, .16), (z1, .2)):
            m.box((2 * w + .3, t, t), (0, s * w, z), "oak_dark", along="x")
            m.box((t, 2 * w + .3, t), (s * w, 0, z), "oak_dark", along="y")
    full = ((0, 1.42), (.16, 1.2), (.36, 1.0), (.6, .84), (.86, .70), (1.12, .54), (1.36, .34), (1.56, .1))
    spire(m, z1 + .05, full if m.near(1) else full[::3] + full[-1:] if m.near(2) else (full[0], full[2], full[-1]), ROOF["store"])
    if m.near(3):           # soffit under the spire
        m.box((2.8, 2.8, .06), (0, 0, z1 + .08), "planks", along="x", skip="Z")
    if m.near(2):
        m.tube((0, 0, z1 + 1.5), (0, 0, 11.92), .06, .02, 8, "bronze")
        m.tube((0, 0, z1 + 1.58), (0, 0, z1 + 1.68), .12, .05, 8, "bronze")
    # bell with its yoke; it hangs still until something calls the market
    c = 9.72
    m.box((2 * w - .1, .16, .18), (0, 0, c), "oak_dark", along="x")
    prof = ((-.06, .10), (-.14, .25), (-.44, .33), (-.62, .46), (-.68, .48))
    prof = prof if m.near(1) else (prof[0], prof[1], prof[-1])
    for (h0, r0), (h1, r1) in zip(prof, prof[1:]):
        m.tube((0, 0, c + h1), (0, 0, c + h0), r1, r0, 14, "bronze", caps=False, around=True, vary=0)
    if m.near(1):
        for (h0, r0), (h1, r1) in zip(prof[1:], prof[2:]):
            m.tube((0, 0, c + h1), (0, 0, c + h0), r1 - .03, r0 - .03, 14, "bronze", caps=False, around=True, inside=True, tint=(.5, .5, .5))
        m.tube((0, 0, c - .7), (0, 0, c - .2), .035, sides=6, strip="iron")
        m.tube((0, 0, c - .76), (0, 0, c - .64), .07, sides=8, strip="iron")
        for x in (-.12, .12):
            m.box((.05, .2, .24), (x, 0, c - .02), "iron", along="z")
        # rope down to the floor, beside the belt
        m.tube((.62, .9, 1.3), (.62, .9, c), .016, sides=5, strip="rope", caps=False)
        m.beam((0, 0, c + .06), (.62, .9, c + .06), .06, .07, "oak_dark")


# Places of the scales along x: pivot, the rod that pushes the beam, the slow gear
PIVOT, ROD, WHEEL = 1.75, 1.30, 2.45
BEAM_Z, ARM, E = 4.05, 1.72, .055
SWING = math.degrees(2 * E / (PIVOT - ROD))


def drive(m):
    up = Z + LANTERN + GEAR
    with m.part("drive_shaft", (0, 0, Z), motion="spin", axis="x", turns=1.0):
        m.tube((-8, 0, 0), (8, 0, 0), .1, sides=10, strip="oak_dark", vary=0)
        with m.at((WHEEL, 0, 0)):
            m.lantern(LANTERN, 12, .22, "x")
        for x in (-7.9, -4.0, 0, 4.0, 7.9):
            if m.near(1):
                with m.at((x, 0, 0)):
                    m.ring(.095, .118, .08, 10, "iron", "x")
    for x in (-7.3, -4.4, -1.5, 4.4, 7.3):
        m.bearing((x, 0, Z), "x", .1, foot=.14)
    # slow axle above it: gear and eccentric
    with m.part("slow_axle", (0, 0, up), motion="spin", axis="x", turns=-1 / 3):
        m.tube((.88, 0, 0), (2.88, 0, 0), .075, sides=10, strip="oak_dark", vary=0)
        with m.at((WHEEL, 0, 0)):      # a tooth points down, between two bars of the lantern wheel
            m.gear(GEAR, 36, .12, "x", spokes=3)
        # A round disc set off its axle by E lifts a flat foot in a pure wave: 2 E from lowest to highest.
        with m.at((ROD, 0, -E)):
            m.tube((-.05, 0, 0), (.05, 0, 0), .24, sides=20, strip="iron")
            m.tube((-.056, 0, 0), (.056, 0, 0), .15, sides=12, strip="bronze")
    for x in (.95, 2.74):       # the axle rests on cross beams of two little frames
        for s in (-1, 1):
            m.box((.15, .15, up + .15 - .14), (x, s * .42, (up + .29) / 2), "oak", along="z", skip="z")
        m.box((.16, 1.0, .16), (x, 0, up - .25), "oak_dark", along="y")
        m.bearing((x, 0, up), "x", .075)
    # rod between two guides; its flat foot rides on the disc
    foot = up + .24 - E
    with m.part("scale_rod", (ROD, 0, foot), motion="slide", axis="z", turns=-1 / 3, amplitude=2 * E, phase=270.):
        m.box((.18, .2, .04), (0, 0, .02), "iron")
        top = BEAM_Z - .155 - foot      # just touches the beam in its lowest position
        m.box((.07, .07, top - .06), (0, 0, (top - .06) / 2 + .03), "oak", along="z")
        m.box((.1, .12, .05), (0, 0, top - .025), "bronze")


def scales(m):
    for s in (-1, 1):           # the stand
        m.box((.2, .2, BEAM_Z + .25 - .14), (PIVOT, s * .55, (BEAM_Z + .39) / 2), "oak", along="z", skip="z")
        if m.near(2):
            m.beam((PIVOT, s * 1.35, .18), (PIVOT, s * .6, 1.4), .13, .15)
            m.box((.22, .06, .3), (PIVOT, s * .44, BEAM_Z), "bronze", along="z")
        m.band((.2, .2), (PIVOT, s * .55, BEAM_Z - .3), .06, "z")
    m.box((.24, 1.4, .18), (PIVOT, 0, BEAM_Z + .33), "oak_dark", along="y")
    if m.near(2):           # guide for the rod, held by the stand
        for z in (3.3, 3.72):
            for s in (-1, 1):
                m.beam((PIVOT - .08, s * .5, z), (ROD - .1, s * .1, z), .06, .08, "oak_dark")
            m.box((.05, .3, .08), (ROD - .07, 0, z), "iron", along="y")
    half = SWING / 2
    drop = ARM * math.sin(math.radians(half))
    # The rod pushes up on the west arm, so a positive turn around the northern axis lifts the west pan.
    with m.part("scale_beam", (PIVOT, 0, BEAM_Z), motion="swing", axis="y", turns=-1 / 3, amplitude=SWING, phase=270.):
        with m.at((0, 0, 0), (0, 1, 0), -half):
            for s in (-1, 1):
                m.beam((0, 0, 0), (s * ARM, 0, 0), .12, .2, "oak", up=(0, 0, 1))
                if m.near(1):
                    m.band((.12, .2), (s * .5, 0, 0), .07, "x")
                    m.band((.12, .2), (s * (ARM - .08), 0, 0), .1, "x")
            m.box((.34, .16, .3), (0, 0, 0), "bronze", bevel=.02)
            m.beam((0, 0, .1), (0, 0, .34), .05, .05, "iron")
        m.tube((0, -.6, 0), (0, .6, 0), .05, sides=8, strip="iron")
    for s, name, phase in ((-1, "pan_west", 270.), (1, "pan_east", 90.)):
        # hangs from the end of the beam; drawn at its lowest
        with m.part(name, (PIVOT + s * ARM, 0, BEAM_Z - drop), motion="slide", axis="z", turns=-1 / 3, amplitude=2 * drop,
                    phase=phase):
            deep = 1.62
            if m.near(1):
                m.ring(.03, .07, .03, 8, "iron", "y")
            for i in range(4 if m.near(2) else 0):
                a = math.radians(45 + 90 * i)
                m.beam((0, 0, -.05), (math.cos(a) * .47, math.sin(a) * .47, -deep), .022, strip="iron", bevel=0)
            m.tube((0, 0, -deep - .1), (0, 0, -deep), .34, .52, 14, "bronze")
            if m.near(1):
                with m.at((0, 0, -deep + .01)):
                    m.ring(.49, .54, .05, 14, "iron", "z")
            if s < 0:
                sack(m, (-.08, .05, -deep), .46, 20)
            elif m.near(2):     # weights
                for x, y, r, h in ((-.16, .1, .13, .22), (.14, .15, .11, .18), (.05, -.16, .15, .25)):
                    m.tube((x, y, -deep), (x, y, -deep + h), r, r * .8, 10, "iron")
                    if m.near(1):
                        m.tube((x, y, -deep + h), (x, y, -deep + h + .06), .03, sides=6, strip="iron")


def awning(m, x0, x1, y0, z0, y1, z1):
    """Cloth in stripes of the team colour, sagging a little, with a scalloped edge."""
    n = max(2, round((x1 - x0) / .42)) if m.near(2) else 1
    w = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + i * w, x0 + (i + 1) * w
        strip, tint = ("cloth", (1, 1, 1)) if i % 2 == 0 else ("plaster", (.95, .9, .8))
        rows = ((0, 0), (.5, .07), (1, 0)) if m.near(1) else ((0, 0), (1, 0))
        pts = [(y0 + (y1 - y0) * f, z0 + (z1 - z0) * f - sag) for f, sag in rows]
        for (ya, za), (yb, zb) in zip(pts, pts[1:]):
            p = [vec(a, ya, za), vec(b, ya, za), vec(b, yb, zb), vec(a, yb, zb)]
            nn = unit(vec(0, za - zb, ya - yb))
            if nn[2] < 0:
                nn = -nn
            if (p[1][0] - p[0][0]) * (p[2][1] - p[1][1]) < 0:
                p.reverse()
            m.face(p, strip, (0, 1, 0), tint, shift=(m.rand()[0], .5))
            if m.near(2):
                m.face([q - nn * .012 for q in p[::-1]], strip, (0, 1, 0), tuple(c * .75 for c in tint), shift=(m.rand()[0], .5))
        if m.near(1):
            p = [vec(a, y1, z1), vec(a + w * .12, y1, z1 - .17), vec(a + w * .5, y1, z1 - .24), vec(b - w * .12, y1, z1 - .17), vec(b, y1, z1)]
            m.face(p, strip, (1, 0, 0), tint)
            m.face([q + vec(0, .01, 0) for q in p[::-1]], strip, (1, 0, 0), tuple(c * .75 for c in tint))


def stalls(m):
    """Counters under awnings on the south side, left and right of the belt, and goods along the north wall."""
    for a, b in ((-7.2, -4.5), (-4.3, -1.6), (1.6, 4.3), (4.5, 7.2)):
        mid, w = (a + b) / 2, b - a
        awning(m, a, b, -4.98, 3.42, -6.3, 2.62)
        m.beam((a, -6.28, 2.6), (b, -6.28, 2.6), .08, .1, "oak_dark")
        for x in (a + .08, b - .08):
            if m.near(2):
                m.box((.1, .1, 2.5), (x, -6.22, .2 + 1.2), "oak_dark", along="z", skip="z")
                m.beam((x, -4.95, 3.36), (x, -6.25, 2.6), .07, .09, "oak_dark")
        # counter
        m.box((w - .3, .85, .08), (mid, -5.35, 1.0), "planks", along="x")
        if not m.near(2):
            continue
        m.box((w - .5, .05, .72), (mid, -5.62, .55), "planks", along="x", tint=(.8, .74, .68))
        for x in (a + .35, b - .35):
            for y in (-5.62, -5.05):
                m.box((.12, .12, .84), (x, y, .56), "oak_dark", along="z", skip="zZ")
    top = 1.04
    if m.near(1):
        for i in range(4):      # rolls of cloth, first stall
            m.tube((-6.8 + i * .24, -5.65, top + .1), (-6.8 + i * .24, -5.05, top + .1), .1, sides=8, strip="plaster",
                   tint=((.62, .2, .16), (.24, .34, .52), (.80, .66, .3), (.34, .44, .26))[i])
        for i in range(3):      # cheeses
            m.tube((-5.45 + i * .34, -5.35, top), (-5.45 + i * .34, -5.35, top + .13), .15, sides=12, strip="plaster", tint=(.9, .72, .3))
        for i in range(8):      # tools and iron, second stall
            m.box((.07, .55, .06), (-4.0 + i * .13, -5.35, top + .03), "iron", along="y", bevel=0, skip="z")
        for i in range(5):      # bronze pots
            x = -2.75 + i * .2
            m.tube((x, -5.4 + .22 * (i % 2), top), (x, -5.4 + .22 * (i % 2), top + .18), .07, .1, 10, "bronze")
        for i in range(6):      # bricks, third stall
            m.box((.26, .13, .08), (2.0 + (i % 3) * .3, -5.4 + .02 * i, top + .04 + .08 * (i // 3)), "brick", bevel=.006, skip="z")
        for i in range(4):      # rope
            with m.at((3.15 + (i % 2) * .42, -5.35, top + .035 + .07 * (i // 2))):
                m.ring(.1, .18, .07, 12, "rope", "z")
        for i in range(3):
            sack(m, (4.95 + i * .42, -5.35, top), .36, 30 * i, ((.86, .70, .46), (.72, .40, .28), (.70, .72, .46))[i])
        for i in range(2):
            barrel(m, (6.45 + i * .34, -5.35, top), .14, .36)
    for x, kind in ((-6.4, 0), (-5.6, 1), (-3.4, 2), (-2.6, 0), (2.5, 2), (3.3, 1), (5.4, 0), (6.4, 2)):
        for j in range(2 if m.near(2) else 1):
            xx, y = x + .28 * j, 4.15 - .72 * j
            if kind == 0:
                barrel(m, (xx, y, .14), .32, .86)
            elif kind == 1:
                crate(m, (xx, y, .14), (.72, .66, .6), 8 * j)
            else:
                sack(m, (xx, y, .14), .62, 40 * j)
    if m.near(1):
        crate(m, (-5.6, 4.15, .74), (.6, .56, .5), 14)
        crate(m, (3.3, 4.15, .74), (.6, .56, .5), -10)
    for x in (-2.95, 5.85) if m.near(2) else ():     # tables of the merchants
        m.box((1.7, .9, .07), (x, 2.2, .92), "planks", along="x")
        for t in (-1, 1):
            m.box((.1, .75, .76), (x + t * .65, 2.2, .51), "oak_dark", along="z", skip="z")
        if m.near(1):
            m.box((.34, .26, .05), (x - .3, 2.2, .98), "plaster", tint=(.9, .82, .62), bevel=.01)
            for i in range(3):
                m.tube((x + .3 + i * .1, 2.1 + .1 * (i % 2), .955), (x + .3 + i * .1, 2.1 + .1 * (i % 2), .99 + .02 * i), .035, sides=8, strip="bronze")
            m.beam((x - .7, 1.45, .55), (x + .7, 1.45, .55), .26, .06, "oak")
            for t in (-1, 1):
                m.box((.07, .22, .4), (x + t * .5, 1.45, .33), "oak_dark", along="z", skip="z")


MODELS = {"market_hall": (make, "market_hall")}
