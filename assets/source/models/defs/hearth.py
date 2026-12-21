"""Smelting Hearth, 6 x 5 m, 7 m high.

A small forge chapel. The fire burns behind a pointed arch; above it an iron gear window turns in the hot
air. In the open yard on the west side the drive shaft moves a sliding yoke, the yoke rocks a beam, and the
beam pulls up two standing bellows in turn, so the whole machine breathes and nods.
"""
import math

from kit.shapes import vec

W, D, WALL = 1.15, 1.7, 2.9                 # half width, half depth and wall height of the furnace house
XB, PIVOT, ARM, THROW = -2.2, 3.25, .55, .15    # beam: place, height of the axle, arm of the yoke, half a stroke
REACH, LOW = 1.45, 1.0                      # bellows: distance from the axle, lowest top
TILT = math.degrees(math.asin(THROW / ARM))
STROKE = 2 * REACH * THROW / ARM


def make(m):
    if m.lod == 3:
        m.box((2.3, 3.4, 2.9), (0, 0, 1.45), "masonry", tint=(.8, .8, .8), skip="zZ")
        with m.at((0, 0, 0), (0, 0, 1), 90):
            m.roof(3.6, 2.8, 2.8, 4.9, "fire")
        m.box((.95, .95, 2.7), (0, .75, 5.2), "brick", skip="z", taper=.75)
        m.box((.3, 3.2, 3.2), (XB, 0, 1.6), "oak_dark", skip="z")
        return
    m.paving(-2.96, 2.96, -2.46, 2.46, size=.9)
    house(m)
    chimney(m)
    beam_and_bellows(m)
    lean_to(m)
    shrine(m)
    m.signal((-2.8, 2.28, .1), 3.7)
    m.soot((0, -1.75, 2.45), 1.05, .95)
    m.soot((0, 1.75, 2.35), 1.0, .85)
    m.soot((0, -1.75, 3.6), .95, .85)
    m.soot((0, .75, 6.8), 1.5, .95)
    # ore rides into the fire on two iron rails, is lost under the coals, and leaves glowing through the slot
    m.way([(0, -1.5, 1.0, {"wait": True}), (0, -.7, 1.0, {"hot": .5}), (0, -.15, 1.0, {"hot": 1.0})],
          [(0, .1, 1.0, {"hot": 1.0}), (0, 1.35, 1.0, {"hot": .75})])
    for s in (-1, 1):
        m.box((.05, 2.8, .06), (s * .14, 0, .965), "iron", along="y", bevel=0, skip="yYz")
    m.point("fire_1", (0, -.95, 1.12), (0, -1, 0))
    m.point("light_1", (0, -1.4, 1.62), (0, -1, 0))
    m.point("light_2", (2.1, -2.15, 1.5), (0, -1, 0))
    m.point("smoke_1", (0, .75, 6.75), (0, 0, 1))
    m.point("slot_tool", (0, -D - .1, 3.42), (0, -1, 0))
    m.point("slot_drive", (-2.55, 0, 1.5), (-1, 0, 0))
    m.point("slot_mount", (2.9, 1.0, 1.1), (1, 0, 0))
    m.point("slot_key_part", (2.1, -1.72, 1.45), (0, -1, 0))


def house(m):
    hole, spring = 1.1, 1.3
    for s in (-1, 1):
        with m.at((0, s * D, 0), (0, 0, 1), 0 if s < 0 else 180):
            m.arch(2 * W, WALL, hole, spring, .4, pointed=True, sides=8, back=False)
            # gable above it
            m.face([vec(-W, 0, WALL), vec(W, 0, WALL), vec(0, 0, 4.7)], "masonry", (1, 0, 0))
            m.box((2 * W + .14, .12, .1), (0, -.03, WALL + .02), "stone", bevel=.02, tint=(.85, .82, .77))

            def free(x, z):
                return abs(x) > .85 or z > 2.62
            m.stones(9, 2 * W, .2, 2.8, keep=free)
            m.stones(3, 1.2, 3.75, 4.2, keep=lambda x, z: abs(x) < .35)
            for t in (-1, 1):               # stepped buttresses
                x = t * (W - .06)
                for z0, z1, out in ((0, 1.25, .42), (1.25, 2.2, .24)):
                    if m.near(1):                   # core behind the joints
                        m.box((.345, out + .025, z1 - z0), (x, .0175 - out / 2, (z0 + z1) / 2), "stone", bevel=0, skip="zZY", tint=(.58, .55, .5))
                    n = round((z1 - z0) / .3) if m.near(1) else 1
                    for i in range(n):              # separate stones, wide and narrow in turn
                        g, c = (.03 if i % 2 else 0) if n > 1 else 0, .74 + .2 * m.rand()[0]
                        m.box((.38 - g, out + .06 - g, (z1 - z0) / n - .012), (x, .03 - (out + .06 - g) / 2, z0 + (z1 - z0) / n * (i + .5)),
                              "stone", bevel=.02, along="x", skip="zZY", tint=(c, c * .97, c * .92))
                    cap(m, x, .24, out + .09, z1 - .01, .07, .27)
        m.box((hole, .5, .74), (0, s * (D - .3), .47), "masonry", along="x", bevel=0, skip="xXzZ")      # below the belt
    for s in (-1, 1):
        m.box((.35, 2 * D, WALL), (s * (W - .175), 0, WALL / 2), "masonry", along="y", bevel=0, skip="yYzZ")
        m.stones(7 if s < 0 else 3, 2.7, .2, 2.7, (s * W, 0, 0), 90 * s, keep=lambda x, z: abs(x) > .35 or abs(z - 1.5) > .4)
    # ember bed
    m.box((1.9, 2.5, .3), (0, 0, .80), "ember", bevel=0, vary=0, skip="z", along="x")
    # glowing coals banked up on both sides of the ore and behind it
    for i in range(12 if m.near(1) else 0):
        q = m.rand()
        x, y = ((-1) ** i * (.33 + .12 * q[1]), -1.25 + i * .1) if i < 8 else ((i - 10) * .19, -.25 + .1 * q[1])
        m.lump(.26 + q[0] * .12, (x, y, 1.0 + (.12 if i >= 8 else 0)), "ember", vary=0)
    # back wall of the fire; the bars leave through the slot under it
    for z0, z1 in ((1.36, 2.1), (2.1, 2.9)):
        m.face([vec(-.8, -.25, z0), vec(.8, -.25, z0), vec(.8, -.25, z1), vec(-.8, -.25, z1)], "brick", (1, 0, 0), (.9, .8, .72))
    if m.near(2):                                                   # iron where the belt meets the fire
        for t in (-1, 1):
            m.box((.11, 1.1, .27), (t * .43, -1.9, .98), "iron", along="y", bevel=0)
    with m.at((0, 0, 0), (0, 0, 1), 90):
        m.roof(3.62, 2.86, 2.72, 4.92, "fire", course=.3)
    if m.near(2):                           # barge boards on both gables
        for s in (-1, 1):
            for t in (-1, 1):
                m.beam((t * 1.44, s * 1.86, 2.72), (0, s * 1.86, 4.94), .07, .2, "oak_dark")
            m.box((.12, .12, .5), (0, s * 1.86, 5.0), "oak_dark", along="z")
    gear_window(m)
    m.belt_stub(0, -2.5, -1.35, legs=(-2.2,))
    m.belt_stub(0, 1.35, 2.5, legs=(2.2,))
    if m.near(2):                           # iron ties across the front
        for z in (.55, 2.62):
            for t in (-1, 1) if z < 1 else (0,):
                m.box((.5 if t else 2.0, .03, .09), (t * .83, -D - .02, z), "iron", bevel=.006)
            for x in (-.9, .9):
                m.bolt((x, -D - .04, z), (0, -1, 0), .045)


def cap(m, x, half, out, z, low, high):
    """Sloping top stone of a buttress, bedded into the wall. low, high = its height in front and at the wall."""
    q, tint = m.rand(), (.9, .87, .81)
    a, b = [vec(x - half, -out, z), vec(x - half, -out, z + low), vec(x - half, .03, z + high), vec(x - half, .03, z)], vec(2 * half, 0, 0)
    for p in (a[::-1], [v + b for v in a], [a[0], a[0] + b, a[1] + b, a[1]], [a[1], a[1] + b, a[2] + b, a[2]],
              [a[3], a[3] + b, a[0] + b, a[0]]):
        m.face(p, "stone", (1, 0, 0), tint, shift=(q[0], q[1]))


def gear_window(m):
    """The mark of the guild: a stone ring with twelve teeth, embers behind it, an iron gear that turns."""
    y, z, r = -D, 3.42, .40
    with m.at((0, y, z)):
        m.tube((0, .02, 0), (0, -.02, 0), r, sides=12, strip="ember", caps="far", vary=0)
        if m.near(2):
            m.ring(r - .02, r + .10, .14, 24, "stone", "y", joints=True, tint=(.9, .87, .8))
        for i in range(12 if m.near(2) else 0):
            with m.at((0, 0, 0), (0, 1, 0), i * 30):
                m.box((.11, .13, .09), (0, -.01, r + .13), "stone", bevel=0, along="x", tint=(.95, .91, .84), skip="zY")
    with m.part("gear_window", (0, y - .055, z), motion="spin", axis="y", turns=.25):
        if m.near(1):
            m.ring(.13, .19, .035, 12, "iron", "y")
        m.ring(.25, .32, .035, 16, "iron", "y")
        for i in range(12):
            with m.at((0, 0, 0), (0, 1, 0), i * 30 + 15):
                m.box((.05, .035, .06), (0, 0, .345), "iron", bevel=0, skip="zY")
                if i % 2 == 0:
                    m.box((.035, .03, .12), (0, 0, .23), "iron", bevel=0, skip="zZ")
        m.tube((0, -.03, 0), (0, .03, 0), .06, sides=10, strip="bronze")


def chimney(m):
    x, y = 0, .75
    m.box((1.5, 1.5, 1.3), (x, y, 4.3), "masonry", along="x", bevel=0, skip="zZ")          # foot of the chimney in the roof
    m.box((1.66, 1.66, .14), (x, y, 5.0), "stone", tint=(.85, .82, .76), bevel=.03)
    z = [5.05, 5.4, 6.3]
    r = [.60, .53, .46]
    for i in range(2):
        m.tube((x, y, z[i]), (x, y, z[i + 1]), r[i], r[i + 1], 16, "brick", caps=False, around=True)
    with m.at((x, y, 0)):
        for h, rr in ((5.45, .53), (5.95, .49)):
            if m.near(1):
                m.tube((0, 0, h - .035), (0, 0, h + .035), rr + .025, sides=16, strip="iron")
        for a in range(4 if m.near(1) else 0):
            m.bolt((.55 * math.cos(a * 1.571 + .5), .55 * math.sin(a * 1.571 + .5), 5.35), (math.cos(a * 1.571 + .5), math.sin(a * 1.571 + .5), 0), .035)
        m.ring(.30, .60, .16, 16, "stone", "z", z=6.36, joints=True, tint=(.85, .8, .73))
        for i in range(12 if m.near(1) else 0):      # the crown is a gear too
            with m.at((0, 0, 0), (0, 0, 1), i * 30):
                m.box((.2, .15, .24), (.50, 0, 6.55), "stone", along="z", bevel=0, tint=(.82, .78, .71), taper=.85, skip="z")
        if m.near(2):
            m.tube((0, 0, 6.3), (0, 0, 6.5), .34, sides=12, strip="brick", around=True, caps=False, inside=True, tint=(.3, .27, .25))


def beam_and_bellows(m):
    z = 1.5
    with m.part("drive_shaft", (XB, 0, z), motion="spin", axis="x", turns=1.0):
        m.tube((-.8, 0, 0), (1.15, 0, 0), .1, sides=12, strip="oak_dark")
        for x in (-.72, -.38, .38, .8):
            if m.near(1):
                m.tube((x - .03, 0, 0), (x + .03, 0, 0), .118, sides=12, strip="iron")
        with m.at((0, THROW, 0)):           # the eccentric
            m.ring(0, .3, .12, 16, "oak", "x", joints=True)
            if m.near(1):
                m.ring(.285, .312, .06, 16, "iron", "x")
            for i in range(6 if m.near(1) else 0):
                a = i * math.pi / 3
                m.bolt((-.065, .2 * math.cos(a), .2 * math.sin(a)), (-1, 0, 0), .022)
    for x in (-2.82, -1.45):
        m.bearing((x, 0, z), "x", .1, foot=.1)
    # yoke around the eccentric; its side bar goes up to the beam
    with m.part("yoke", (XB, 0, z - THROW), motion="slide", axis="z", turns=1.0, amplitude=2 * THROW, phase=0., even=True):
        for s in (-1, 1):
            m.box((.1, 1.12, .1), (0, 0, s * .37), "oak", along="y")
            m.box((.1, .09, .84), (0, s * .515, 0), "oak", along="z")
            for t in (-1, 1):
                if m.near(1):
                    m.box((.115, .16, .13), (0, s * .5, t * .37), "iron", bevel=.004)
        m.box((.09, .09, PIVOT - z - .1), (0, -ARM, (PIVOT - z) / 2 + .1), "oak", along="z")
        m.box((.115, .115, .2), (0, -ARM, PIVOT - z - .06), "iron", bevel=.005)
    # two A frames
    for x in (XB - .36, XB + .36):
        for s in (-1, 1):
            m.beam((x, s * .78, .1), (x, s * .05, PIVOT + .16), .15, .17, "oak")
            m.box((.3, .34, .14), (x, s * .78, .15), "stone", tint=(.85, .82, .76), bevel=.03, skip="z")
        m.box((.12, 1.0, .13), (x, 0, 2.35), "oak_dark", along="y")
        m.box((.19, .36, .2), (x, 0, PIVOT), "oak_dark", along="y")
        m.box((.2, .38, .05), (x, 0, PIVOT + .12), "iron")
        for s in (-1, 1):
            m.bolt((x, s * .13, PIVOT + .15), (0, 0, 1), .03)
            m.bolt((x - .08, s * .3, 2.35), (-1, 0, 0), .03)
        m.tube((x - .11, 0, PIVOT), (x + .11, 0, PIVOT), .085, sides=10, strip="bronze")
    with m.part("beam", (XB, 0, PIVOT), motion="swing", axis="x", turns=1.0, amplitude=-2 * TILT, phase=0., even=True):
        with m.at((0, 0, 0), (1, 0, 0), TILT):
            m.tube((-.44, 0, 0), (.44, 0, 0), .05, sides=8, strip="iron")
            m.box((.2, 1.5, .32), (0, 0, 0), "oak", along="y")
            for s in (-1, 1):
                m.beam((0, s * .7, .0), (0, s * (REACH + .14), 0), .17, .22, "oak")
                for y in (.3, .72, 1.18):
                    m.band((.2, .32) if y < .8 else (.17, .22), (0, s * y, 0), .07, "y")
                # a gear quadrant as the head, the guild mark again
                with m.at((0, s * (REACH + .06), 0)):
                    m.ring(0, .17, .14, 12, "oak_dark", "x")
                    if m.near(1):
                        m.ring(.15, .185, .07, 12, "iron", "x")
                        for i in range(12):
                            with m.at((0, 0, 0), (1, 0, 0), i * 30):
                                m.box((.08, .05, .05), (0, 0, .2), "iron", bevel=0, skip="zx" if i % 2 else "zX")
    leather, top = (.27, .165, .115), LOW
    base = .38
    for s in (-1, 1):
        y, name, phase = s * REACH, ("1", "2")[s > 0], (0., 180.)[s > 0]
        with m.at((XB, y, 0)):
            m.box((1.05, 1.05, .2), (0, 0, .19), "stone", tint=(.7, .67, .62), bevel=.03, skip="z")
            m.tube((0, 0, .28), (0, 0, base), .60, sides=16, strip="planks", turn=15, caps="far", around=True, cap="planks")
            if m.near(1):
                m.tube((0, 0, .305), (0, 0, .355), .612, sides=16, strip="iron", caps=False, turn=15)
            m.tube((.45, -s * .1, .42), (1.0, -s * .25, .66), .13, .10, 10, "bronze")
            m.tube((1.0, -s * .25, .66), (1.18, -s * .25, .74), .15, .15, 10, "iron")
        n = 4
        rest = (top - base) / n
        for i in range(n if m.near(2) else 1):
            k = (i + 1) / n if m.near(2) else 1
            h = STROKE / n + rest + .03
            zt = base + rest * (i + 1) if m.near(2) else top
            with m.part(f"fold_{name}_{i + 1}", (XB, y, zt), motion="slide", axis="z", turns=1.0, amplitude=STROKE * k,
                        phase=phase, even=True):
                m.tube((0, 0, -h), (0, 0, -h * .45), .44, .57 - .025 * (i % 2), 14, "plaster", caps=False, tint=[c * .62 for c in leather], around=True)
                m.tube((0, 0, -h * .45), (0, 0, 0), .57 - .025 * (i % 2), .47, 14, "plaster", caps=False, tint=leather, around=True)
                if m.near(1):
                    m.tube((0, 0, -.05), (0, 0, 0), .525, sides=14, strip="oak_dark", caps=False, around=True)
        with m.part(f"bellows_{name}", (XB, y, top), motion="slide", axis="z", turns=1.0, amplitude=STROKE, phase=phase, even=True):
            m.tube((0, 0, 0), (0, 0, .09), .60, sides=16, strip="planks", turn=15, caps="far", around=True, cap="planks")
            if m.near(1):
                m.tube((0, 0, .02), (0, 0, .07), .615, sides=16, strip="iron", caps=False, turn=15)
                for i in range(6):
                    with m.at((0, 0, 0), (0, 0, 1), i * 60 + 15):
                        m.box((.42, .06, .02), (.36, 0, .1), "iron", bevel=0, skip="zx")
                        m.bolt((.5, 0, .11), (0, 0, 1), .024)
            m.tube((0, 0, .09), (0, 0, .2), .13, .08, 10, "bronze")
            m.tube((0, 0, .15), (0, 0, PIVOT - top - STROKE / 2 - .04), .032, sides=8, strip="iron")
            for q in (.06, -.16):
                m.box((.12, .12, .05), (0, 0, PIVOT - top - STROKE / 2 + q), "iron", bevel=.005)


def lean_to(m):
    y0, y1, xo = -.95, 2.25, 2.86
    with m.at((0, (y0 + y1) / 2, 0), (0, 0, 1), 90):
        m.slope(y1 - y0 + .2, (-1.12, 2.86), (-2.94, 2.12), "fire")
    for y in (y0 + .05, y1 - .05):
        m.box((.2, .2, 1.95), (xo - .14, y, 1.08), "oak", along="z", skip="z")
        m.box((.32, .32, .16), (xo - .14, y, .16), "stone", tint=(.85, .82, .76), bevel=.03, skip="z")
        m.band((.2, .2), (xo - .14, y, .5), .06, "z")
        m.beam((W, y, 2.72), (xo, y, 2.04), .13, .15, "oak_dark")
        if m.near(2):
            m.beam((xo - .14, y, 1.5), (xo - .75, y, 2.22), .1, .11)
    m.box((.16, y1 - y0, .18), (xo - .14, (y0 + y1) / 2, 1.98), "oak", along="y")
    m.box((.1, 1.5, .1), (xo - .14, 1.4, 1.16), "oak_dark", along="y")
    n = 3 if m.near(1) else 1
    for i in range(n):
        m.box((.05, 1.75, .92 / n - .01), (xo - .14, 1.33, .13 + .92 / n * (i + .5)), "oak", along="y")
    # shaft on to the next machine, inside an iron sleeve through the house
    with m.part("drive_shaft_east", (2.4, 0, 1.5), motion="spin", axis="x", turns=1.0):
        m.tube((-1.2, 0, 0), (.6, 0, 0), .1, sides=12, strip="oak_dark")
        for x in (-.55, .52):
            if m.near(1):
                m.tube((x - .03, 0, 0), (x + .03, 0, 0), .118, sides=12, strip="iron")
    m.bearing((2.2, 0, 1.5), "x", .1, foot=None)
    m.box((.2, .2, 1.3), (2.2, 0, .74), "oak_dark", along="z", bevel=0, skip="zZ")
    for s in (-1, 1):
        m.tube((s * (W - .1), 0, 1.5), (s * (W + .06), 0, 1.5), .16, sides=12, strip="iron", caps="far")
    # coal
    m.box((1.2, 1.5, .4), (1.95, 1.35, .3), "rock", tint=(.16, .16, .18), taper=.6, skip="z", along="y", bevel=0)
    for i in range(6 if m.near(1) else 0):
        r = m.rand()
        with m.at((1.45 + r[3] * 1.0, .75 + r[4] * 1.2, .32 + .2 * (1 - abs(r[3] - .5) * 2)), (r[5], r[6], 1), r[7] * 180):
            m.lump(.2 + r[0] * .14, tint=(.22, .22, .25))
    if m.near(1):                       # poker, tongs and shovel against the wall
        for i, (y, l) in enumerate(((-.8, 1.5), (-.62, 1.35), (-.45, 1.4))):
            m.tube((W + .3, y, .1), (W + .06, y + .03, .1 + l), .018, sides=5, strip="iron")
            m.box((.03, .13, .2) if i == 2 else (.03, .05, .1), (W + .29, y, .2), "iron", bevel=0)
        # lantern on the front post
        m.beam((xo - .14, y0 - .02, 1.82), (xo - .14, y0 - .42, 1.82), .04, .05, "iron")
        with m.at((xo - .14, y0 - .36, 1.5)):
            m.box((.12, .12, .18), (0, 0, 0), "ember", bevel=0, vary=0)
            for a in (-1, 1):
                for b in (-1, 1):
                    m.box((.02, .02, .24), (a * .075, b * .075, 0), "iron", bevel=0)
            m.box((.19, .19, .03), (0, 0, -.12), "iron")
            m.tube((0, 0, .11), (0, 0, .22), .13, .02, 6, "iron")
            m.tube((0, 0, .2), (0, 0, .3), .012, sides=4, strip="iron")


def shrine(m):
    """The key part beats like a small heart in a stone niche with a pointed arch, in sight of everybody."""
    x, y = 2.1, -1.72
    with m.at((x, y, 0)):
        m.box((.98, .74, .16), (0, 0, .16), "stone", tint=(.72, .69, .63), bevel=.03, skip="z")
        m.box((.84, .60, .78), (0, 0, .6), "masonry", along="x", bevel=.02, skip="zZ")
        m.box((.94, .70, .1), (0, 0, 1.02), "stone", tint=(.9, .87, .8), bevel=.025)
        with m.at((0, -.24, 1.07)):
            m.arch(.8, .98, .5, .42, .48, strip="stone", pointed=True, sides=8, trim_out=.03, back=False)
        for s in (-1, 1):
            m.box((.02, .48, .98), (s * .39, 0, 1.56), "stone", along="y", bevel=0, skip="zZ")
        m.box((.8, .02, .98), (0, .24, 1.56), "stone", along="x", bevel=0, skip="zZ")
        with m.at((0, 0, 0), (0, 0, 1), 90):
            for t in (-1, 1):
                m.slope(.78, (0, 2.62), (t * .5, 1.98), "fire", course=.2, thick=.03)
        for t in (-.24, .24):
            g = [vec(-.4, t, 2.05), vec(.4, t, 2.05), vec(0, t, 2.55)]
            m.face(g if t < 0 else g[::-1], "stone", (1, 0, 0))
        if m.near(1):
            for i in range(3):
                m.box((.025, .025, .8), (-.14 + i * .14, -.22, 1.45), "iron", along="z", bevel=0)
    with m.part("key_part", (x, y, 1.46), motion="spin", axis="z", turns=.5):
        m.tube((0, 0, -.38), (0, 0, .34), .022, sides=6, strip="iron")
        m.tube((0, 0, -.13), (0, 0, .0), .05, .135, 10, "ember", vary=0)
        m.tube((0, 0, .0), (0, 0, .13), .135, .05, 10, "ember", vary=0)
        for h in (-.09, .09):
            if m.near(1):
                m.ring(.115, .15, .03, 12, "bronze", "z", z=h)
        m.ring(.14, .18, .04, 12, "bronze", "z")
        for i in range(12 if m.near(1) else 0):
            with m.at((0, 0, 0), (0, 0, 1), i * 30):
                m.box((.045, .035, .035), (.195, 0, 0), "bronze", bevel=0, skip="x")


MODELS = {"hearth": (make, "hearth")}
