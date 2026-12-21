"""Timber Mine Head, 7 x 7 m, 9 m high. A crank wheel pulls a rope over the head wheel and lifts the ore
bucket out of the pit; the ore slides down a chute, over the drive shaft, to the belt."""
import math

from kit.shapes import vec

TRAVEL = 2.0            # how far the crank moves the rope
PIT_Y = -1.2


def mesh_angles(alpha, teeth1, teeth2):
    """How far to turn two wheels so that a tooth of the first falls in a gap of the second.
    alpha = direction from the first axle to the second, in degrees."""
    p1, p2 = 360 / teeth1, 360 / teeth2
    return alpha % p1, (alpha + 180 - p2 / 2) % p2


def cog(m, r, teeth, width, turn, spokes=3, hub=.13):
    """A gear on an axle along x, turned so that its teeth meet; a plain wheel from further away."""
    with m.at((0, 0, 0), (1, 0, 0), turn):
        if m.near(1):
            m.gear(r, teeth, width, "x", spokes=spokes, hub=hub)
            return
        m.ring(max(0, r - .16), r + .02, width, 22 if r > .5 else 12, "oak", "x")
        for i in range(2 if r > .5 else 0):
            a = math.pi * i / 2
            e = vec(0, math.cos(a), math.sin(a)) * (r - .1)
            m.beam(-e, e, .1, width * .7, up=(1, 0, 0))


def ground(m, w, d, strip="rock", tint=(.60, .52, .42)):
    """Trodden earth with a kerb of stone blocks."""
    m.box((w - .1, d - .1, .1), (0, 0, .05), strip, tint=tint, skip="z", bevel=.03)
    if m.near(2):
        for s in (-1, 1):
            m.box((w - .04, .26, .16), (0, s * (d / 2 - .15), .08), "masonry", along="x", bevel=.03, skip="z")
            m.box((.26, d - .56, .16), (s * (w / 2 - .15), 0, .08), "masonry", along="y", bevel=.03, skip="z")


def key_cage(m, x, y, foot=1.0):
    """The key part turns in an iron cage on a stone foot; raiders can see it."""
    z = foot + .38
    m.box((.5, .5, foot), (x, y, foot / 2), "masonry", along="x", skip="z", bevel=.02)
    m.box((.56, .56, .08), (x, y, foot + .02), "iron")
    if m.near(2):
        with m.part("key_part", (x, y, z), motion="spin", axis="z", turns=.5):
            m.tube((0, 0, -.28), (0, 0, .3), .03, sides=6, strip="iron")
            m.tube((0, 0, -.13), (0, 0, 0), .08, .17, 10, "bronze")
            m.tube((0, 0, 0), (0, 0, .13), .17, .08, 10, "bronze")
            if m.near(1):
                m.ring(.16, .2, .05, 14, "bronze", "z")
                for i in range(8):
                    with m.at((0, 0, 0), (0, 0, 1), i * 45):
                        m.box((.06, .04, .05), (.215, 0, 0), "bronze", bevel=0)
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box((.035, .035, .62), (x + sx * .24, y + sy * .24, z), "iron", along="z", bevel=0)
        m.box((.56, .56, .06), (x, y, z + .34), "iron")
        m.tube((x, y, z + .37), (x, y, z + .48), .16, .03, 8, "iron")
    m.point("slot_key_part", (x, y, z), (0, -1, 0))


def axle(m, x0, x1, bearings, foot=.1):
    """The drive shaft from port to port, and its bearings on the ground. """
    with m.part("drive_shaft", (0, 0, 1.5), motion="spin", axis="x", turns=1.0):
        m.tube((x0, 0, 0), (x1, 0, 0), .1, sides=12, strip="oak_dark")
        for x in (x0 + .07, x1 - .07) if m.near(1) else ():
            m.ring(.095, .116, .07, 12, "iron", "x", z=x)
    for x in bearings:
        m.bearing((x, 0, 1.5), "x", .1, foot=foot)


def ore(m, x, y, z, spread, count, size=.2, tint=(.80, .55, .42)):
    for _ in range(count if m.near(1) else count // 3 if m.near(2) else 0):
        r = m.rand()
        s = size * (.7 + r[0] * .7)
        with m.at((x + (r[1] - .5) * spread[0], y + (r[2] - .5) * spread[1], z + s * .42), (r[3] - .5, r[4] - .5, 1), r[5] * 360):
            m.box((s, s * .85, s * .8), strip="rock", tint=tint, taper=.7, bevel=0)


def make(m):
    cx, cy, head = -.825, PIT_Y, 7.35        # middle of the tower, height of the head wheel
    if m.lod == 3:
        m.box((4.6, 4.0, 7.0), (cx, cy, 3.5), "oak_dark", taper=.4, skip="z")
        m.box((1.9, .3, 1.7), (cx, cy, 7.5), "oak", skip="z")
        m.roof(2.7, 1.9, 8.0, 8.85, "dig", pos=(cx, cy, 0))
        m.box((3.2, 2.4, 2.8), (0, 2.2, 1.4), "oak_dark", skip="z")
        return
    ground(m, 7, 7)
    tower(m, cx, cy, head)
    winding(m, cx, cy, head)
    pit(m, cy)
    porch(m)
    key_cage(m, 2.75, -2.6)
    m.signal((3.1, 3.1, .1), 3.3, side=-1)
    # tools and spare timber against the east side
    if m.near(2):
        for i in range(4 if m.near(1) else 0):
            m.tube((2.0 + .27 * (i % 3) + (.13 if i == 3 else 0), .75, .24 + (.23 if i == 3 else 0)),
                   (2.0 + .27 * (i % 3) + (.13 if i == 3 else 0), 2.9, .24 + (.23 if i == 3 else 0)), .13, sides=8, strip="oak")
    ore(m, 2.5, -1.2, .1, (.9, 1.1), 14, .3)
    m.point("slot_tool", (-1.35, PIT_Y - 1.2, 1.2), (0, -1, 0))
    m.point("slot_drive", (-2.2, .55, 1.5), (0, 1, 0))
    m.point("slot_mount", (3.0, 1.8, 1.0), (1, 0, 0))


def tower(m, cx, cy, head):
    fx, fy, tx, ty, top = 2.3, 1.98, .98, .62, 7.0

    def leg(sx, sy, z):
        f = (z - .3) / (top - .3)
        return vec(cx + sx * (fx + (tx - fx) * f), cy + sy * (fy + (ty - fy) * f), z)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.beam(leg(sx, sy, .25), leg(sx, sy, top), .25, up=(0, 1, 0))
            p = leg(sx, sy, .2)
            m.box((.46, .46, .3), (p[0], p[1], .22), "stone", tint=(.62, .6, .56), bevel=.03, skip="z")
            if m.near(1):
                for z in (.75, 4.3):
                    m.band((.25, .25), leg(sx, sy, z), .08, "z")
    # rings of beams, and crossed braces between them
    rows = (2.95, 5.0)
    for z in rows:
        for s in (-1, 1):
            if z > 3 or s > 0:      # the south side stays open below
                m.beam(leg(-1, s, z), leg(1, s, z), .16, .2)
            m.beam(leg(s, -1, z), leg(s, 1, z), .16, .2)
    for a, b in ((rows[0], rows[1]), (rows[1], top - .1)):
        if not m.near(2):
            break
        for s in (-1, 1):
            for k in (-1, 1) if m.near(1) else (1,):
                off = vec(0, k * .05, 0)
                if a > 3 or s > 0:
                    m.beam(leg(-k, s, a + .1) + off, leg(k, s, b - .1) + off, .1, .13)
                off = vec(k * .05, 0, 0)
                m.beam(leg(s, -k, a + .1) + off, leg(s, k, b - .1) + off, .1, .13)
    for s in (-1, 1):       # head frame with the bearings of the wheel
        m.beam((cx - 1.2, cy + s * .62, top), (cx + 1.2, cy + s * .62, top), .22, .24)
        m.beam((cx, cy + s * .42, top + .1), (cx, cy + s * .42, head - .22), .2)
        m.beam((cx + s * 1.05, cy - .8, top - .16), (cx + s * 1.05, cy + .8, top - .16), .2, .2)
        m.bearing((cx, cy + s * .42, head), "y", .07)
        for t in (-1, 1):
            m.box((.14, .14, 1.0), (cx + s * 1.05, cy + t * .62, top + .6), "oak", along="z")
        m.beam((cx - 1.3, cy + s * .62, 8.08), (cx + 1.3, cy + s * .62, 8.08), .14, .14)
        for t in (-1, 1) if m.near(1) else ():
            m.beam((cx + s * 1.12, cy + t * .7, 8.1), (cx + s * 1.12, cy, 8.74), .1, .12)
    m.roof(2.8, 1.8, 8.05, 8.84, "dig", course=.4, pos=(cx, cy, 0))
    # ladder on the west leg pair
    if m.near(2):
        for s in (-1, 1) if m.near(1) else ():
            m.beam((cx - 2.2, cy - .75 + s * .2, .1), (cx - .98, cy - .35 + s * .17, 6.9), .06, .08)
        for i in range(17 if m.near(1) else 0):
            f = (i + .6) / 18
            p = vec(cx - 2.2 + 1.22 * f, cy - .75 + .4 * f, .1 + 6.8 * f)
            m.tube(p - (0, .2, 0), p + (0, .2, 0), .02, sides=5, strip="oak_dark", caps=False)


def winding(m, cx, cy, head):
    """Drive shaft, pinion 12 teeth, crank wheel 48 teeth. Its pin moves a sliding frame up and down; the
    frame pulls the rope, the rope turns the head wheel and lifts the bucket on the other side."""
    xw, centre = -2.1, vec(-2.1, cy, 2.4)
    alpha = math.degrees(math.atan2(2.4 - 1.5, cy))
    small, large = mesh_angles(alpha, 12, 48)
    axle(m, -3.5, 3.5, (-3.0, 1.5, 3.1))
    if m.near(2):
        with m.part("pinion", (xw, 0, 1.5), motion="spin", axis="x", turns=1.0):
            cog(m, .3, 12, .18, small, hub=.14)
    with m.part("crank_wheel", centre, motion="spin", axis="x", turns=-.25):
        cog(m, 1.2, 48, .14, large, hub=.17)
        m.tube((-.45, 0, 0), (.12, 0, 0), .08, sides=10, strip="iron")
        if m.near(2):       # the pin starts at the bottom
            m.tube((0, 0, -TRAVEL / 2), (.38, 0, -TRAVEL / 2), .06, sides=8, strip="iron")
            m.box((.03, .3, .3), (.08, 0, -TRAVEL / 2), "iron")
    m.bearing((xw - .42, cy, 2.4), "x", .08, foot=.1)
    # sliding frame, drawn at its lowest place
    x, z0 = -1.65, 2.4 - TRAVEL / 2
    with m.part("slider", (x, cy, z0), motion="slide", axis="z", turns=-.25, amplitude=TRAVEL, phase=270.0):
        for s in (-1, 1):
            m.box((.12, 2.44, .12), (0, 0, s * .125), "oak_dark", along="y")
            m.box((.14, .14, .5), (0, s * 1.24, 0), "iron", along="z")
        m.beam((0, -.75, .2), (0, 0, 1.0), .1, .1)
        m.beam((0, .75, .2), (0, 0, 1.0), .1, .1)
        m.box((.16, .16, .3), (0, 0, 1.02), "iron", along="z")
        if m.near(2):
            m.tube((0, 0, 1.1), (0, 0, head - z0 - TRAVEL), .035, sides=6, strip="rope", caps=False)
    for s in (-1, 1):       # posts that guide it
        m.box((.15, .13, 4.3), (x, cy + s * 1.385, 2.2), "oak", along="z", skip="z")
    m.beam((x, cy - 1.5, 4.4), (x, cy + 1.5, 4.4), .15, .16)
    # head wheel: the rope runs down at x = -1.65 and at x = 0
    r = .825
    with m.part("head_wheel", (cx, cy, head), motion="swing", axis="y", turns=-.25,
                amplitude=math.degrees(TRAVEL / r), phase=270.0):
        m.ring(r - .16, r - .03, .16, 28, "oak", "y", joints=True)
        if m.near(2):
            for s in (-1, 1) if m.near(1) else ():
                m.ring(r - .05, r + .06, .03, 28, "iron", "y", z=s * .07)
            for i in range(4):
                a = math.pi * i / 4
                e = vec(math.cos(a), 0, math.sin(a)) * (r - .1)
                m.beam(-e, e, .09, .08, up=(0, 1, 0), bevel=.01)
        m.tube((0, -.5, 0), (0, .5, 0), .07, sides=8, strip="iron")
        m.tube((0, -.13, 0), (0, .13, 0), .15, sides=10, strip="oak_dark")
    if m.near(2):           # the part of the rope that is always there
        n = 10 if m.near(1) else 5
        pts = [(cx + r * math.cos(math.pi * i / n), cy, head + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
        for a, b in zip(pts, pts[1:]):
            m.tube(a, b, .035, sides=6, strip="rope", caps=False, vary=0)
        for xx in (cx - r, cx + r):
            m.tube((xx, cy, head - TRAVEL), (xx, cy, head), .035, sides=6, strip="rope", caps=False, vary=0)


def pit(m, cy):
    # stone collar around the pit
    for s in (-1, 1):
        m.box((1.8, .22, .75), (0, cy + s * .72, .45), "masonry", along="x", bevel=.03, skip="z")
        m.box((.22, 1.22, .75), (s * .79, cy, .45), "masonry", along="y", bevel=.03, skip="zyY")
        if m.near(1):
            m.box((1.86, .3, .1), (0, cy + s * .72, .87), "stone", tint=(.62, .6, .56), bevel=.02, along="x")
            m.box((.3, 1.14, .1), (s * .79, cy, .87), "stone", tint=(.62, .6, .56), bevel=.02, along="y")
    m.box((1.36, 1.22, .04), (0, cy, .13), "rock", tint=(.03, .03, .03), skip="z", bevel=0)
    # rails that steer the bucket
    for s in (-1, 1):
        m.box((.1, .1, 3.7), (s * .62, cy, 1.95), "oak_dark", along="z", skip="z")
        if m.near(2):
            m.beam((s * .62, cy, 3.75), (s * .62, cy + .85, 3.75), .1)
    m.beam((-.75, cy + .06, 3.75), (.75, cy + .06, 3.75), .1, .12)
    # bucket, drawn at its lowest place; the rope holds an iron bow
    low = .35
    with m.part("bucket", (0, cy, low), motion="slide", axis="z", turns=-.25, amplitude=TRAVEL, phase=90.0):
        m.tube((0, 0, 0), (0, 0, .72), .33, .42, 12, "planks", cap="oak_dark")
        if m.near(1):
            for z, r in ((.12, .35), (.55, .405)):
                m.ring(r - .02, r + .02, .06, 12, "iron", "z", z=z)
            for s in (-1, 1):
                m.beam((s * .42, 0, .55), (s * .36, 0, 1.0), .04, .06, "iron")
                m.box((.14, .2, .1), (s * .5, 0, .62), "iron")
            ore(m, 0, 0, .70, (.45, .45), 8, .24)
        m.beam((-.38, 0, 1.02), (.38, 0, 1.02), .06, .06, "iron")
        if m.near(2):
            m.tube((0, 0, 1.02), (0, 0, 7.35 - low - TRAVEL), .035, sides=6, strip="rope", caps=False)
    # chute: starts at the rim of the raised bucket, crosses above the drive shaft, ends over the belt
    a, b = vec(0, cy + .50, 2.45), vec(0, 1.45, 1.22)
    m.beam(a, b, .74, .06, "planks")
    for s in (-1, 1):
        m.beam(a + (s * .39, 0, .13), b + (s * .39, 0, .13), .06, .34, "oak")
        for f in (.12, .8):
            p = a + (b - a) * f
            m.box((.11, .11, p[2] - .1), (s * .48, p[1], (p[2] + .1) / 2), "oak_dark", along="z", skip="z")
        if m.near(1):
            for f in (.3, .62):
                p = a + (b - a) * f
                m.bolt(p + (s * .42, 0, .13), (s, 0, 0), .03)
    if m.near(1):
        for f in (.25, .4, .58, .78):
            p = a + (b - a) * f
            ore(m, 0, p[1], p[2] + .03, (.4, .1), 2, .2)
    m.belt_stub(0, 1.2, 3.5, legs=(1.5, 3.1))


def porch(m):
    """Low thatched roof over the belt."""
    for x in (-1.35, 1.35):
        for y in (1.35, 3.1):
            m.box((.18, .18, 2.45), (x, y, 1.3), "oak", along="z", skip="z")
            if m.near(1):
                m.beam((x, y, 2.0), (x - (.5 if x > 0 else -.5), y, 2.5), .1, .12)
            m.band((.18, .18), (x, y, .5), .06, "z")
        m.beam((x, 1.08, 2.5), (x, 3.38, 2.5), .16, .18)
        if m.near(2):
            m.beam((x, 2.22, 2.5), (x, 2.22, 3.3), .12)
            for t in (-1, 1) if m.near(1) else ():
                m.beam((x, 2.22 + t * 1.12, 2.55), (x, 2.22, 3.3), .1, .12)
    for y in (1.35, 3.1):
        m.beam((-1.5, y, 2.55), (1.5, y, 2.55), .14, .16)
    m.roof(3.3, 2.4, 2.58, 3.48, "dig", course=.45, pos=(0, 2.22, 0))


MODELS = {"mine_head_1": (make, "mine_head_1")}
