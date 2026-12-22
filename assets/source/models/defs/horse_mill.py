"""Horse Mill, 10 x 10 m, 5 m high. Two horses walk clockwise around a post under a round straw roof. The crown
wheel on the post turns a shaft overhead, so the horses can pass below it; at the west side a pair of gears brings
the force down to the output shaft."""
import math

from kit.shapes import unit, vec

LAY, OUT = 2.7, 1.5             # heights of the overhead shaft and of the output shaft
CROWN, BARS = 68, 14            # pegs of the crown wheel, bars of the lantern on the overhead shaft
CROWN_R, BAR_R = 1.70, .35
G1, G2 = 24, 16                 # gears at the west side
R1, R2 = (LAY - OUT) * G1 / (G1 + G2), (LAY - OUT) * G2 / (G1 + G2)
LAY_TURNS = -G2 / G1
POST_TURNS = LAY_TURNS * BARS / CROWN
XG = -4.58
TRACK = 3.0                     # the horses walk on this circle
EAVE_R, EAVE, APEX, POST_R = 4.0, 2.92, 4.78, 3.72


def ring_point(r, deg, z=0.):
    return vec(r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)), z)


def make(m):
    if m.lod == 3:
        cone(m, 8, 1)
        m.box((.6, .6, 3), (0, 0, 1.5), "oak_dark", skip="zZ")
        m.box((1.0, 1.9, 3.6), (-4.45, 0, 1.8), "oak_dark", skip="z")
        return
    ground(m)
    turning(m)
    overhead(m)
    stand(m)
    house(m)
    feed(m)
    m.signal((-3.95, 1.12, 3.0), 1.45)
    m.point("slot_works", (-4.58, -.95, 1.6), (0, -1, 0))
    # A horse stands in front of the end of each pole, on the circle, and turns with the post.
    for i, a in enumerate((60, 240)):
        p = ring_point(TRACK, a - 30)
        m.point(f"horse_{i + 1}", p, unit((p[1], -p[0], 0)))


def ground(m):
    n = 32 if m.near(1) else 24
    with m.at((0, 0, .03)):
        m.ring(.5, 3.70, .06, n, "plaster", "z", tint=(.52, .42, .31), vary=0)          # trodden track
    if m.near(1):
        for i in range(36):             # kerb stones, open at the south for the feed
            a = 10 * i
            if abs(a - 270) < 12:
                continue
            with m.at(ring_point(3.86, a, .1), (0, 0, 1), a):
                m.box((.26, .64, .2), (0, 0, 0), "plaster", along="y", tint=(.70, .68, .64), vary=.35, bevel=.03, skip="z")
    else:
        with m.at((0, 0, .1)):
            m.ring(3.73, 3.99, .2, n, "plaster", "z", tint=(.62, .60, .56))
    m.tube((0, 0, 0), (0, 0, .5), .62, .5, 14, "stone", tint=(.66, .64, .6), vary=0)
    m.box((1.12, 2.3, .12), (-4.43, 0, .06), "masonry", skip="z")


def turning(m):
    zc = LAY + BAR_R + .095
    with m.part("crown_wheel", (0, 0, zc), last_lod=2, motion="spin", axis="z", turns=round(POST_TURNS, 6)):
        m.tube((0, 0, .5 - zc), (0, 0, 4.35 - zc), .21, .19, 10, "oak_dark")
        for z in (.62, 1.75, 2.5, 3.9) if m.near(1) else ():
            m.ring(.2, .235, .07, 10, "iron", "z", z=z - zc)
        if m.near(2):
            m.gear(CROWN_R, CROWN, .12, "z", face=-1, spokes=4, hub=.32)
            for i in range(4):          # struts from the post to the wheel, above it
                a = 45 + 90 * i
                m.beam(ring_point(.16, a, .62), ring_point(1.45, a, .07), .11, strip="oak_dark")
        else:
            m.ring(CROWN_R - .13, CROWN_R + .07, .16, 30, "oak", "z")
            m.box((3.3, .12, .1), (0, 0, 0), "oak", skip="xX")
        for a in (60, 240):             # the poles the horses pull
            z = 1.28 - zc
            tip = ring_point(TRACK + .28, a, z)
            m.beam(ring_point(.1, a, z), tip, .14, .15, "oak")
            m.beam(ring_point(.18, a, 2.2 - zc), ring_point(1.75, a, z + .06), .1, strip="oak_dark")
            if not m.near(2):
                continue
            ahead = vec(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)
            hitch = ring_point(TRACK, a, z - .13)
            m.beam(hitch + ring_point(-.38, a) + ahead * .24, hitch + ring_point(.38, a) + ahead * .24, .07, strip="oak_dark")
            if m.near(1):
                m.beam(hitch, hitch + ahead * .24, .05, .03, "iron", bevel=0)
                m.tube(hitch + (0, 0, -.03), hitch + (0, 0, .24), .03, sides=6, strip="iron")
                for s in (-1, 1):       # traces to the harness
                    p = hitch + ring_point(.34 * s, a) + ahead * .24
                    m.beam(p, p + ahead * .62 + ring_point(-.05 * s, a) + (0, 0, -.12), .03, strip="rope", bevel=0)


def overhead(m):
    xl = -CROWN_R
    with m.part("overhead_shaft", (-3.0, 0, LAY), motion="spin", axis="x", turns=round(LAY_TURNS, 6)):
        m.tube((-1.96, 0, 0), (1.82, 0, 0), .1, sides=10, strip="oak_dark")
        for x in (-1.9, -.4, 1.74) if m.near(1) else ():
            m.ring(.095, .115, .06, 10, "iron", "x", z=x)
        if m.near(2):
            with m.at((xl + 3.0, 0, 0), (1, 0, 0), 180 / BARS):         # a gap at the top, where a peg stands
                m.lantern(BAR_R, BARS, .22, "x")
            with m.at((XG + 3.0, 0, 0)):
                m.gear(R1, G1, .14, "x", peg=.09, spokes=3, hub=.16)
    for x in (-1.33, -3.42):
        m.bearing((x, 0, LAY), "x", .1)
        if m.near(2):
            m.box((.2, 1.02, .08), (x, 0, 2.45), "oak_dark", along="y")
    # two long beams from side to side carry the shaft; the horses walk below, 2.2 m clear
    x = POST_R * math.cos(math.radians(22.5))
    for s in (-1, 1):
        m.beam((-x - .12, s * .42, 2.32), (x + .12, s * .42, 2.32), .15, .18, "oak")
        y = POST_R * math.sin(math.radians(22.5))
        m.beam((s * x, -y - .12, 2.14), (s * x, y + .12, 2.14), .15, .18, "oak")


def stand(m):
    """Gears at the west side, in a frame of their own."""
    with m.part("drive_shaft", (-4.6, 0, OUT), motion="spin", axis="x", turns=1.0):
        m.tube((-.4, 0, 0), (.48, 0, 0), .1, sides=12, strip="oak_dark")
        if m.near(1):
            m.ring(.095, .115, .05, 12, "iron", "x", z=-.36)
        if m.near(2):
            with m.at((XG + 4.6, 0, 0), (1, 0, 0), 180 / G2):           # a gap at the top, where a tooth stands
                m.gear(R2, G2, .14, "x", peg=.09, spokes=2, hub=.16)
    for x in (-4.84, -4.24):
        m.bearing((x, 0, OUT), "x", .1, foot=.12)
        m.bearing((x, 0, LAY), "x", .1)
        for s in (-1, 1):
            m.box((.15, .15, 2.92), (x, s * .92, .12 + 1.46), "oak", along="z", skip="z")
            m.band((.15, .15), (x, s * .92, .5), .06, "z")
        m.box((.14, 1.84, .16), (x, 0, 2.41), "oak", along="y")
        if m.near(2):
            for s in (-1, 1):
                m.beam((x, s * .9, 1.85), (x, s * .45, 2.36), .09, .1, "oak_dark")
    for s in (-1, 1):
        m.beam((-4.93, s * .92, 3.02), (-3.95, s * .92, 3.02), .15, .15, "oak")
    if m.near(3):
        m.roof(1.12, 2.2, 3.04, 4.02, "dig", pos=(-4.41, 0, 0), course=.4)
    if m.near(2):
        for s in (-1, 1):
            m.beam((-4.9, s * .9, 3.06), (-4.9, 0, 3.94), .09, .11, "oak_dark")
        m.face([(-4.86, 0, 3.92), (-4.86, -.95, 3.08), (-4.86, .95, 3.08)], "planks", (0, 1, 0))


def cone(m, sides, rows):
    """Round straw roof, laid in rows that overlap."""
    for r in range(rows):
        f0, f1 = r / rows, (r + 1) / rows
        r0, r1 = max(EAVE_R * f0, .16 if m.near(3) else 0), EAVE_R * f1
        z0, z1 = APEX - (APEX - EAVE) * r0 / EAVE_R, APEX - (APEX - EAVE) * f1
        lift = .10 if m.near(1) else .07 if m.near(2) else 0
        for i in range(sides):
            q = m.rand()
            a0, a1 = 360 * i / sides, 360 * (i + 1) / sides
            up = (0, 0, lift + (q[0] - .5) * .02 * (lift > 0))
            top0, top1 = ring_point(r0, a0, z0 + .03), ring_point(r0, a1, z0 + .03)
            bot0, bot1 = ring_point(r1, a0, z1) + up, ring_point(r1, a1, z1) + up
            tang = unit(bot1 - bot0)
            shade = 1 - .16 * q[1]
            pts = [bot0, bot1, top1, top0] if r0 > 0 else [bot0, bot1, top0]
            m.face(pts, "thatch", tang, (shade,) * 3, shift=(q[4], .5 * (r % 2)))
            if m.near(2) and (r == rows - 1 or m.near(1)):
                low0, low1 = bot0 - (0, 0, lift + .04), bot1 - (0, 0, lift + .04)
                m.face([low0, low1, bot1, bot0], "thatch", tang, (.6 * shade,) * 3, shift=(q[4], 0))
    if m.near(3):                       # what you see from below
        for i in range(sides):
            a0, a1 = 360 * i / sides, 360 * (i + 1) / sides
            m.face([ring_point(EAVE_R, a1, EAVE - .04), ring_point(EAVE_R, a0, EAVE - .04), vec(0, 0, APEX - .04)], "thatch",
                   ring_point(1, a0 + 90), (.50, .46, .42), shift=(m.rand()[0], .2))


def house(m):
    cone(m, 24 if m.near(1) else 16 if m.near(2) else 10, 7 if m.near(1) else 3 if m.near(2) else 1)
    m.tube((0, 0, APEX - .12), (0, 0, APEX + .17), .3, .12, 10, "thatch", tint=(.8, .75, .7), around=True)
    top = APEX - (APEX - EAVE) * POST_R / EAVE_R - .22
    for i in range(8):
        a = 22.5 + 45 * i
        p, q = ring_point(POST_R, a), ring_point(POST_R, a + 45)
        with m.at(p, (0, 0, 1), a):
            m.box((.2, .2, top - .3), (0, 0, .3 + (top - .3) / 2), "oak", along="z", skip="zZ")
            m.box((.36, .36, .3), (0, 0, .15), "stone", tint=(.62, .6, .56), bevel=.03, skip="z")
            m.band((.2, .2), (0, 0, .62), .06, "z")
        m.beam(p + (0, 0, top), q + (0, 0, top), .17, .18, "oak")
        if m.near(2):                   # rafters and braces
            m.beam(ring_point(EAVE_R - .1, a, EAVE - .06), ring_point(.2, a, APEX - .2), .11, .13, "oak_dark")
            along = unit(q - p)
            m.beam(p + (0, 0, top - .6), p + along * .55 + (0, 0, top - .05), .09, .1, "oak")
            m.beam(q + (0, 0, top - .6), q - along * .55 + (0, 0, top - .05), .09, .1, "oak")
    if m.near(2):                       # cross that holds the head of the turning post
        for a in (22.5, 112.5):
            m.beam(ring_point(1.1, a, 4.10), ring_point(1.1, a + 180, 4.10), .13, .13, "oak_dark")
        m.tube((0, 0, 4.0), (0, 0, 4.2), .27, sides=12, strip="bronze")


def feed(m):
    """The belt brings barley to a manger that both horses reach as they come past."""
    m.belt_stub(0, -5.0, -4.2, legs=(-4.6,))
    y = -3.98
    m.box((1.9, .46, .06), (0, y, .72), "planks", along="x")
    for s in (-1, 1):
        m.box((1.9, .05, .36), (0, y + s * .23, .86 if s < 0 else .88), "oak", along="x")
        m.box((.05, .42, .34), (s * .93, y, .87), "oak", along="y")
        if m.near(2):
            m.box((.12, .4, .7), (s * .7, y, .35), "oak_dark", along="z", skip="z")
    if m.near(1):
        m.box((1.8, .4, .14), (0, y, .86), "thatch", taper=.9, skip="z", along="x", bevel=0)
        for i in range(5):
            r = m.rand()
            m.tube((-.75 + i * .36, y - .02, .92), (-.6 + i * .36, y + .05 * r[0], 1.0), .1, .04, 6, "thatch")


MODELS = {"horse_mill": (make, "horse_mill")}
