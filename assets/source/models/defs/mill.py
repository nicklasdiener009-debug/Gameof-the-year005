"""Trip Mill, 7 x 7 m, 8 m high.

One huge hammer beam nods out of the pointed arch of a narrow mill tower. A cam wheel with four long teeth on the
drive shaft lifts it by a roller, four strokes for each turn; behind each tooth it falls freely on the iron anvil.
A box of stones on the tail inside the tower balances it. Two cross belts take the work to the belts beside the tower.
"""
import math

import numpy as np

from kit.shapes import unit, vec

from .shaping_bench import barrel, bow, curved, lantern, niche, stroke

Z = 1.5
YP, ZP = 1.1, 2.68                          # pivot of the beam
LOBES, LOW, ROLL = 4, .74, .11              # cam wheel: strokes a turn; roller of the beam: height over the shaft at rest, radius
UNDER, LIFT, TILT = .28, 16., .5           # beam: axle to underside, swing in degrees, how far it looks up at rest
YH, HEAD = -2.12, 1.08                      # hammer head: place, lowest point
W, Y0, Y1, WALL, APEX = 1.4, 1.42, 3.30, 3.9, 6.75      # tower: half width, front, back, height of the walls, ridge
XO, YB = 2.0, -1.72                         # the two belts out: how far from the middle, where they begin


def roller(u):
    """Middle of the roller under the beam, seen from the shaft, as (y, z), at `u` of a stroke."""
    a = -math.radians(LIFT * stroke(u))
    y, z = -YP, Z + LOW - ZP
    return vec(YP + y * math.cos(a) - z * math.sin(a), ZP - Z + y * math.sin(a) + z * math.cos(a))


def make(m):
    if m.lod == 3:
        m.box((2 * W, Y1 - Y0, WALL), (0, (Y0 + Y1) / 2, WALL / 2), "masonry", skip="zZ")
        with m.at((0, (Y0 + Y1) / 2, 0), (0, 0, 1), 90):
            m.roof(2.2, 3.4, 3.6, APEX, "store")
        m.box((.46, 3.9, .56), (0, -.5, ZP), "oak", skip="zY")
        m.box((.8, .8, 2.2), (0, YH, 1.1), "iron", skip="zZ")
        return
    m.paving(-3.46, 3.46, -3.46, 3.46, size=1.0)
    hammer(m)
    shaft(m)
    trunnion(m)
    anvil(m)
    tower(m)
    aisle(m)
    yard(m)
    for i, s in ((1, -1), (2, 1)):
        work = (0, YH, 1.0, {"at": .5})
        m.way([(0, -2.85, 1.0, {"wait": True}), work] if i == 1 else [],
              [work, (s * .8, YH, 1.0), (s * XO, YH, 1.0), (s * XO, YB + .3, 1.0), (s * XO, 3.0, 1.0)], 1, i)
    m.point("slot_tool", (0, YH - .5, 1.5), (0, -1, 0))
    m.point("slot_drive", (-2.8, 0, Z), (-1, 0, 0))
    m.point("slot_mount", (3.3, 1.3, 1.2), (1, 0, 0))


def hammer(m):
    d = YH - YP
    with m.part("hammer", (0, YP, ZP), motion="swing", axis="x", turns=float(LOBES), amplitude=-LIFT, phase=0.):
        with m.at((0, 0, 0), (1, 0, 0), -TILT):
            m.box((.46, 3.9, .54), (0, -1.75, 0), "oak", along="y", bevel=.03, tint=(1, .94, .86))
            m.box((.40, 1.75, .42), (0, 1.0, -.02), "oak", along="y", tint=(.9, .82, .75), skip="y")
            if m.near(2):
                m.beam((0, -3.0, .38), (0, .75, .36), .32, .24, "oak_dark", bevel=.025)
            for y in (-2.55, -2.05, -.42, .42) if m.near(1) else ():
                m.box((.50, .09, .58), (0, y, 0), "iron", along="x", bevel=0)
                m.box((.37, .09, .24), (0, y, .40), "iron", along="x", bevel=0, skip="z")
                for s in (-1, 1):
                    m.bolt((s * .25, y, .12), (s, 0, 0), .04)
            for y in (-1.5, -1.0) if m.near(1) else ():        # rope that ties the two timbers
                for i in range(3):
                    m.box((.50, .055, .60), (0, y + i * .062, 0), "rope", along="x", bevel=0, skip="yY")
                    m.box((.36, .055, .28), (0, y + i * .062, .38), "rope", along="x", bevel=0, skip="yYz")
            m.tube((-.52, 0, 0), (.52, 0, 0), .11, sides=12, strip="iron")
            for s in (-1, 1) if m.near(2) else ():
                m.tube((s * .225, 0, 0), (s * .26, 0, 0), .25, sides=12, strip="iron")
            # box with stones on the tail
            m.box((.78, .74, .66), (0, 1.62, -.12), "planks", along="x", bevel=0, tint=(.8, .74, .66))
        if m.near(2):                                       # fork and roller that ride on the cam wheel
            y, z = -YP, Z + LOW - ZP
            for x in (-.225, .225):
                m.box((.07, .26, .34), (x, y, z + .11), "iron", bevel=0, along="z", vary=0)
            m.tube((-.29, y, z), (.29, y, z), .045, sides=8, strip="iron")
            m.tube((-.185, y, z), (.185, y, z), ROLL, sides=12, strip="bronze", vary=0)
        # the iron head: a tall block with a wide worn foot, and a yoke that goes around the beam
        low = HEAD - ZP
        if not m.near(2):
            m.box((.98, .84, 2.0), (0, d, low + 1.0), "iron", along="z", taper=.8, vary=0)
            return
        m.box((1.06, .88, .46), (0, d, low + .23), "iron", bevel=.05, along="x", vary=0)
        m.box((1.0, .82, .24), (0, d, low + .57), "iron", bevel=0, along="x", vary=0, taper=.74, skip="zZ")
        m.box((.70, .62, .80), (0, d, low + 1.09), "iron", bevel=.035, along="z", vary=0)
        if m.near(2):
            m.box((.80, .60, .18), (0, d, .55), "iron", bevel=.03, along="x", vary=0)
            for s in (-1, 1):
                m.box((.09, .42, 1.2), (s * .29, d, .02), "iron", bevel=0, along="z", vary=0)
        for s in (-1, 1) if m.near(1) else ():
            for z in (-.42, .38):
                m.bolt((s * .335, d - .12, z), (s, 0, 0), .05)
                m.bolt((s * .335, d + .12, z), (s, 0, 0), .05)
            m.box((.75, .67, .09), (0, d, low + (.80 if s < 0 else 1.40)), "bronze", bevel=0, along="x", tint=(.72, .66, .58))
        if m.near(1):           # the mark of the guild on the face of the hammer
            with m.at((0, d - .315, low + 1.1)):
                m.ring(.08, .165, .05, 12, "bronze", "y", tint=(.8, .74, .66))
                for i in range(12):
                    with m.at((0, 0, 0), (0, 1, 0), i * 30):
                        m.box((.05, .05, .05), (0, 0, .183), "bronze", bevel=0, skip="zY", tint=(.8, .74, .66))


def cam(m):
    """Wheel with four long teeth. Its edge is worked out from the stroke, so that the roller of the beam never leaves
    it on the way up; behind the top of each tooth there is nothing, and the hammer falls."""
    n, w, edge = 9 if m.near(1) else 3, .15, []
    for lobe in range(LOBES):
        for k in range(n + 2):
            u = .68 * k / n if k <= n else .80              # up in n steps, then the foot of the drop
            pitch = []
            for v in (u - .004, u + .004) if 0 < k < n else (u, u + .008) if k != n else (u - .008, u):
                y, z = roller(v) if k <= n else roller(0) * (LOW - .05) / LOW
                a = math.atan2(z, y) - 2 * math.pi * (v + lobe) / LOBES
                pitch.append(math.hypot(y, z) * vec(0, math.cos(a), math.sin(a)))
            t, mid = unit(pitch[1] - pitch[0]), sum(pitch) / 2
            side = vec(0, t[2], -t[1])
            edge.append(mid - (side if side @ mid > 0 else -side) * (ROLL + .004))
    x, o = vec(w, 0, 0), vec(0, 0, 0)
    for i in range(len(edge)):
        a, b = edge[i], edge[(i + 1) % len(edge)]           # the teeth follow each other clockwise, seen from the east
        for s in (-1, 1):
            f = [o + x * s, a + x * s, b + x * s]
            if np.cross(f[1] - f[0], f[2] - f[0])[0] * s < 0:
                f.reverse()
            m.face(f, "oak", (0, .4, 1), (.95, .84, .72), shift=(.2 + .3 * (i // (n + 2)), .1))
        q = [a - x, b - x, b + x, a + x]
        m.face(q if np.cross(q[1] - q[0], q[2] - q[0]) @ (a + b) > 0 else q[::-1], "iron", b - a, (1.1, 1.05, 1))
    for s in (-1, 1) if m.near(1) else ():                  # iron plates on both sides, a bolt in every tooth
        m.ring(.2, .46, .05, 16, "iron", "x", z=s * (w + .015))
        for k in range(LOBES):
            a = edge[k * (n + 2) + n] * .82
            m.bolt(a + (s * (w + .01), 0, 0), (s, 0, 0), .055)
            m.bolt(edge[k * (n + 2) + n] * .42 + (s * (w + .045), 0, 0), (s, 0, 0), .04)


def shaft(m):
    with m.part("drive_shaft", (0, 0, Z), motion="spin", axis="x", turns=1.0):
        m.tube((-3.5, 0, 0), (3.5, 0, 0), .1, sides=12, strip="oak_dark")
        for x in (-3.42, -2.75, 2.75, 3.42) if m.near(1) else ():
            m.tube((x - .035, 0, 0), (x + .035, 0, 0), .118, sides=12, strip="iron", caps=False)
        if m.near(2):
            m.tube((-.62, 0, 0), (.62, 0, 0), .19, sides=12, strip="oak")
        if m.near(2):
            cam(m)
        else:
            m.tube((-.16, 0, 0), (.16, 0, 0), .75, sides=16, strip="oak")
        # heavy flywheel that carries the shaft over the lift
        x = 1.18
        m.ring(.92, 1.16, .2, 24, "oak", "x", z=x, joints=True, tint=(.9, .82, .74))
        if m.near(1):
            m.tube((x - .06, 0, 0), (x + .06, 0, 0), 1.175, sides=24, strip="iron", caps=False, around=True)
            m.tube((x - .14, 0, 0), (x + .14, 0, 0), .24, sides=12, strip="oak_dark")
        for i in range(6 if m.near(1) else 3 if m.near(2) else 0):
            a = math.pi * i / (3 if m.near(1) else 1.5)
            d = vec(0, math.cos(a), math.sin(a))
            m.beam(d * .1 + (x, 0, 0), d * .95 + (x, 0, 0), .1, .13, "oak_dark", up=(1, 0, 0), bevel=0, skip="xX")
        for i in range(12 if m.near(1) else 0):
            a = math.pi * (i + .5) / 6
            m.bolt((x - .11, 1.04 * math.cos(a), 1.04 * math.sin(a)), (-1, 0, 0), .035)
    for x in (-3.1, 3.1):
        m.bearing((x, 0, Z), "x", .1, foot=.1)
    if m.near(2):
        for x in (-.86, .86):
            m.box((.22, .34, Z - .22), (x, 0, (Z - .22) / 2 + .06), "oak_dark", along="z", skip="zZ")
            m.box((.24, .44, .1), (x, 0, Z - .15), "oak", along="y")
            m.box((.2, .42, .09), (x, 0, Z + .15), "iron", bevel=.012)
            for s in (-1, 1):
                m.box((.2, .09, .2), (x, s * .155, Z), "oak", bevel=0, skip="zZ")
            m.box((.4, .56, .16), (x, 0, .16), "stone", bevel=.03, skip="z", tint=(.82, .79, .73))


def trunnion(m):
    """Two mighty bent posts in front of the arch carry the axle of the beam."""
    for s in (-1, 1):
        x = s * .5
        curved(m, bow((x + s * .16, YP, .3), (x, YP, ZP + .62), (s * .06, 0, 0)), .4, [.32, .3, .28, .27, .26], tint=(.92, .84, .76))
        m.box((.56, .66, .28), (x + s * .18, YP, .22), "stone", bevel=.045, tint=(.85, .82, .76), skip="z", taper=.88)
        m.band((.32, .4), (x + s * .19, YP, .75), .09, "z")
        if m.near(2):
            m.beam((x + s * .15, .2, .2), (x + s * .1, YP - .1, 1.75), .15, .19, "oak_dark")
        if m.near(1):
            m.tube((x - .17, YP, ZP), (x + .17, YP, ZP), .17, sides=12, strip="bronze")
            m.box((.31, .45, .08), (x, YP, ZP + .36), "iron", bevel=.012)
            for t in (-1, 1):
                m.box((.31, .03, .5), (x, YP + t * .21, ZP + .1), "iron", along="z", bevel=0)
                m.bolt((x, YP + t * .23, ZP + .2), (0, t, 0), .04)
    m.beam((-.72, YP, ZP + .72), (.72, YP, ZP + .72), .34, .24, "oak")
    for s in (-1, 1):
        m.band((.34, .24), (s * .5, YP, ZP + .72), .08, "x")


def anvil(m):
    """A block of iron on a stone foot: smooth and level with the belts, so that sheaves and bars both slide over it."""
    m.box((1.62, 1.26, .2), (0, YH, .19), "stone", bevel=.04, tint=(.72, .69, .63), skip="z")
    m.box((1.40, 1.02, .48), (0, YH, .50), "masonry", along="x", bevel=0, tint=(.66, .62, .56), skip="zZ")
    m.box((1.30, 1.06, .30), (0, YH, .85), "iron", bevel=.045, along="x", vary=0, tint=(.92, .9, .88))
    if m.near(1):
        for x in (-.46, .46):                               # straps that hold it down
            m.box((.17, 1.10, .62), (x, YH, .52), "iron", along="z", bevel=0, skip="zZxX")
            for sg in (-1, 1):
                m.box((.17, .03, .62), (x, YH + sg * .545, .52), "iron", along="z", bevel=0, skip="z")
                m.bolt((x, YH + sg * .56, .4), (0, sg, 0), .045)
        m.box((1.14, .90, .012), (0, YH, .998), "iron", along="x", bevel=0, skip="z", tint=(1.2, 1.15, 1.1))
        for i in range(6):
            q = m.rand()
            a = q[0] * 6.28
            m.lump(.1 + .08 * q[1], (.86 * math.cos(a) * (1 + .15 * q[2]), YH + .74 * math.sin(a), .12), "thatch", tint=(.95, .85, .65))
    m.belt_stub(0, -3.5, YH - .54, legs=(-3.2,))
    # cross belts from the anvil to the two belts beside the tower
    x0, x1 = .64, XO + .42
    for s in (-1, 1):
        with m.part(f"cross_belt_{(s + 3) // 2}", (s * (x0 + x1) / 2, YH, 1.0), motion="scroll", axis="x", sign=s):
            with m.at((0, 0, 0), (0, 0, 1), -90):
                m.surface(.76, x1 - x0)
        m.box((x1 - x0 + .1, .09, .28), (s * (x0 + x1 + .1) / 2, YH - .43, 1.0), "oak", along="x")
        m.box((XO - .43 - x0, .09, .28), (s * (x0 + XO - .43) / 2, YH + .43, 1.0), "oak", along="x")
        m.box((.09, YB - YH + .52, .28), (s * (x1 + .05), (YH + YB) / 2 - .03, 1.0), "oak", along="y")
        m.box((.05, .76, .1), (s * x0, YH, .94), "iron", bevel=0, along="y")
        if m.near(1):
            for k in range(5):
                x = s * (x0 + .1 + k * .38)
                m.tube((x, YH - .39, .915), (x, YH + .39, .915), .055, sides=8, strip="oak_dark", caps=False)
            for x, y in ((x0 + .2, -.43), (x1 - .04, -.43), (x0 + .2, .43)):
                m.box((.12, .12, .86), (s * x, YH + y, .5), "oak_dark", along="z", bevel=0, skip="zZ")
            m.band((.09, .28), (s * 1.1, YH - .43, 1.0), axis="x")
        m.belt_stub(s * XO, YB, 3.5, legs=(-1.5, .8, 3.1) if m.near(2) else ())


def tower(m):
    hole, spring = 1.5, 2.22
    with m.at((0, Y0, 0)):
        m.arch(2 * W, WALL, hole, spring, .38, pointed=True, sides=10, back=False, trim_out=.07)
        m.face([vec(-W, 0, WALL), vec(W, 0, WALL), vec(W, 0, WALL + .15), vec(0, 0, APEX - .1), vec(-W, 0, WALL + .15)], "masonry", (1, 0, 0))
        m.box((2 * W + .16, .14, .11), (0, -.03, WALL + .05), "stone", bevel=.02, tint=(.88, .85, .79))
        m.stones(7, 2.6, .2, 3.7, keep=lambda x, z: abs(x) > .98 or z > 3.62)
        m.stones(4, 1.7, 4.15, 5.6, keep=lambda x, z: abs(x) > .55 and abs(x) < (APEX - z) * .42)
    back = [vec(-W, Y1, 0), vec(W, Y1, 0), vec(W, Y1, WALL + .15), vec(0, Y1, APEX - .1), vec(-W, Y1, WALL + .15)]
    m.face(back[::-1], "masonry", (1, 0, 0))
    for s in (-1, 1):
        m.box((.34, Y1 - Y0, WALL + .1), (s * (W - .17), (Y0 + Y1) / 2, WALL / 2 + .05), "masonry", along="y", bevel=0, skip="yYzZ")
        m.quoins(s * W, Y0, .1, WALL - .02, s, -1, .42)
        m.stones(5, 1.7, 1.4, 3.6, (s * W, (Y0 + Y1) / 2, 0), 90 * s)
    with m.at((0, Y1, 0), (0, 0, 1), 180):          # door at the back
        if m.near(1):
            m.voussoirs(.9, 1.15, .06, True, 7)
            for i in range(4):
                x = -.33 + .22 * i
                m.box((.21, .05, 1.72 if i in (1, 2) else 1.5), (x, -.02, .86 if i in (1, 2) else .75), "planks", along="z", bevel=0, skip="zY", tint=(.85, .78, .7))
            for z in (.45, 1.2):
                m.box((.8, .03, .07), (0, -.055, z), "iron", bevel=0, skip="Y")
        elif m.near(2):
            m.box((.9, .06, 1.8), (0, -.02, .9), "oak_dark", along="z", skip="zY")
    mid = (Y0 + Y1) / 2
    with m.at((0, mid, 0), (0, 0, 1), 90):
        m.roof(2.22, 3.44, 3.52, APEX, "store", course=.3)
    if m.near(2):
        for s in (-1, 1):
            y = mid + s * 1.05
            for t in (-1, 1):
                m.beam((t * 1.72, y, 3.50), (0, y, APEX + .02), .08, .22, "oak_dark")
            m.box((.13, .13, .5), (0, y, APEX + .06), "oak_dark", along="z")
    window(m)
    turret(m, mid + .25)


def window(m):
    """A pointed window with leaded glass; the light of the mill is behind it."""
    hole, spring, z0 = .62, .42, 4.42
    arc = m.arc(hole, spring, True, 6 if m.near(1) else 2)
    with m.at((0, Y0 - .012, z0)):
        m.face([vec(x, 0, z) for x, z in [(-hole / 2, 0)] + arc + [(hole / 2, 0)]][::-1], "ember", (1, 0, 0))
        if m.near(1):
            m.voussoirs(hole, spring, .07, True, 7, .15)
            for s in (-1, 1):
                m.box((.15, .10, .42), (s * (hole / 2 + .06), -.02, .2), "stone", along="z", bevel=0, tint=(.9, .87, .8), skip="Y")
            m.box((.035, .05, .9), (0, -.03, .45), "iron", along="z", bevel=0, skip="zZY")
            for z in (.24, .52):
                m.box((.58, .05, .035), (0, -.03, z), "iron", along="x", bevel=0, skip="xXY")
        if m.near(2):
            m.box((.98, .22, .12), (0, -.05, -.05), "stone", bevel=.025, tint=(.85, .82, .76))


def turret(m, y):
    """Bell turret on the ridge."""
    z = APEX - .28
    if not m.near(2):
        m.box((.78, .78, 1.1), (0, y, z + .45), "planks", along="z", skip="zZ")
    m.box((.62, .62, .42), (0, y, z + .12), "planks", along="x", bevel=0, skip="zZ")
    if m.near(2):
        for a in (-1, 1):
            for b in (-1, 1):
                m.box((.08, .08, .52), (a * .25, y + b * .25, z + .58), "oak", along="z", bevel=0, skip="zZ")
        m.box((.68, .68, .06), (0, y, z + .34), "oak_dark", bevel=0)
    if m.near(1):
        m.tube((0, y, z + .46), (0, y, z + .66), .15, .08, 10, "bronze")
    top, low = vec(0, y, 7.97), z + .80
    for k in range(4):
        with m.at((0, y, 0), (0, 0, 1), 90 * k):
            m.face([vec(-.44, -.44, low), vec(.44, -.44, low), vec(0, 0, 7.96)], "shingle", (1, 0, 0), (.86, .42, .28), shift=(.2 * k, .1))
            m.face([vec(.44, -.44, low), vec(-.44, -.44, low), vec(0, 0, low + .1)], "planks", (1, 0, 0), (.6, .55, .5))


def aisle(m):
    """Low roof over the belt on the east side of the tower."""
    y0, y1 = 1.3, 3.38
    with m.at((0, (y0 + y1) / 2, 0), (0, 0, 1), 90):
        m.slope(y1 - y0, (-W + .02, 3.42), (-3.40, 2.32), "store", course=.3)
    for y in (y0 + .16, y1 - .2):
        curved(m, bow((3.16, y, .2), (3.02, y, 2.36), (.05, 0, 0), 2), .18, .19)
        m.box((.36, .36, .22), (3.14, y, .19), "stone", bevel=.03, tint=(.85, .82, .76), skip="z")
        m.beam((W, y, 3.24), (3.28, y, 2.26), .13, .16, "oak_dark")
        if m.near(2):
            m.beam((3.06, y, 1.7), (2.5, y, 2.60), .1, .12, "oak")
    if m.near(2):
        m.beam((3.03, y0 + .05, 2.32), (3.03, y1 - .05, 2.32), .16, .17, "oak")


def sheaf(m, x, y, z, lean, h=1.05):
    """Bound flax."""
    a, b = vec(x, y, z), vec(x + lean[0], y + lean[1], z + h)
    c = a + (b - a) * .55
    m.tube(a, c, .17, .09, 8, "thatch", caps=False, tint=(.95, .9, .7))
    m.tube(c, b, .09, .22, 8, "thatch", tint=(1, .95, .75))
    m.tube(c - (b - a) * .04, c + (b - a) * .04, .108, sides=8, strip="rope", around=True, caps=False)


def yard(m):
    if m.near(1):
        for i, (x, y, l) in enumerate(((-3.0, 1.15, (.12, .1)), (-3.05, 1.5, (.18, .02)), (-2.95, 1.86, (.1, -.03)), (-3.1, 2.2, (.2, -.1)), (-2.98, 2.55, (.12, .05)))):
            sheaf(m, x, y, .1, l, 1.0 + .12 * (i % 3))
        for x, y, z, r in ((2.95, -.9, .1, .26), (3.0, -1.42, .1, .27), (2.92, -1.15, .5, .24)):          # sacks
            m.tube((x, y, z), (x, y, z + .3), r * .9, r, 9, "plaster", tint=(.72, .58, .40), around=True)
            m.tube((x, y, z + .3), (x + .02, y, z + .5), r, r * .28, 9, "plaster", tint=(.72, .58, .40), around=True)
            m.tube((x + .02, y, z + .5), (x + .03, y, z + .58), r * .28, r * .42, 9, "plaster", tint=(.8, .66, .47))
    else:
        m.box((.4, 1.7, 1.0), (-3.0, 1.85, .6), "thatch", along="z", taper=.8, skip="z")
    barrel(m, -2.95, -1.05, .1)
    niche(m, 2.98, -3.0, kind="store")
    lantern(m, -1.02, 1.05, 2.9)
    if m.near(1):
        m.beam((-1.02, Y0, 2.92), (-1.02, .98, 2.92), .04, .05, "iron", bevel=0)
    m.signal((-3.3, 3.3, .1), 4.2)


MODELS = {"mill": (make, "mill")}
