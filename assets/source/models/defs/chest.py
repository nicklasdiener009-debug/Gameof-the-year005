"""Goods Chest, 3 x 3 m, 3 m high.

A huge iron-bound chest on a stone plinth. Its lid stands open on a toothed quadrant, so everybody sees what lies in
it. Goods ride in from the south over the iron lip and drop on the heap; a cleated belt lifts them out of the heap
and through the small pointed hatch in the north. The heap rises as the chest fills.

The storehouse uses `lifter` and `heap` too.
"""
import math

import numpy as np

from kit.shapes import unit, vec

from .shaping_bench import curved, pinion
from .mine_head_1 import mesh_angles

XW, XE, YS, YN = -1.08, .72, -.98, .74      # the four sides of the box
FOOT, RIM = .30, 1.24                       # underside and upper edge
HX, HZ = XE + .02, RIM + .05                # hinge
LID, RISE, L0, L1 = 1.74, .36, -.86, .60    # lid: width, height of the curve, from south to north
REST, MORE = 48.0, 20.0                     # the lid never closes: degrees open at rest, and further when somebody looks
BIG, SMALL, RQ = 36, 9, .56                 # teeth of the quadrant (as a full wheel) and of the pinion; radius
RP = RQ * SMALL / BIG
AP = -30.0                                  # direction from the hinge to the pinion


def make(m):
    if m.lod == 3:
        m.box((2.0, 2.0, 1.2), ((XW + XE) / 2, -.1, .62), "oak_dark", ends="oak_dark", skip="z")
        with m.at((HX, (L0 + L1) / 2, HZ), (0, 1, 0), REST + 10):
            m.box((LID, L1 - L0, .3), (-LID / 2, 0, .12), "oak", ends="oak")
        m.box((1.0, .3, 1.7), (0, YN + .1, .85), "stone", skip="z")
        return
    plinth(m)
    box(m)
    hatch(m)
    lid(m)
    quadrant(m)
    lifter(m, 0, -.42, YN + .02, FOOT + .22)
    heap(m, "heap", (((XW - .37) / 2 + .02, -.12, FOOT + .30), (.60, 1.5)), 7, .62)
    heap(m, "heap_east", (((XE + .37) / 2, -.12, FOOT + .30), (.32, 1.5)), 4, .62)
    m.belt_stub(0, -1.5, YS + .06, legs=(-1.36,))
    m.belt_stub(0, YN + .04, 1.5, legs=(1.36,))
    way(m, 0, -1.5, YS, -.42, YN, 1.5, FOOT + .22)


def way(m, x, y0, lip, foot, top, y1, z, number=1):
    """Over the lip, down on the heap, up the cleats and out."""
    m.way([(x, y0 + .02, 1.0, {"wait": True}), (x, lip + .10, 1.0), (x, lip + .24, .88), (x, foot + .06, z + .10)],
          [(x, foot + .12, z + .10), (x, top, 1.01), (x, y1, 1.0)], number, number)


def lifter(m, x, y0, y1, z0, w=.56, z1=1.0):
    """Belt with cleats that climbs from (y0, z0) to (y1, z1)."""
    a, b = vec(0, y0, z0), vec(0, y1, z1)
    length, mid = float(np.linalg.norm(b - a)), (a + b) / 2 + (x, 0, 0)
    deg = math.degrees(math.atan2(z1 - z0, y1 - y0))
    for s in (-1, 1):
        o = vec(x + s * (w / 2 + .04), 0, -.03)
        m.beam(a + o, b + o, .07, .17, "oak", bevel=.012)
    if m.near(1):
        for e in (a, b):
            m.tube(e + (x - w / 2, 0, -.07), e + (x + w / 2, 0, -.07), .065, sides=8, strip="iron", caps=False)
    with m.part(f"surface_{len(m.nodes)}", mid, last_lod=1, motion="scroll", axis="y", sign=1):
        with m.at((0, 0, 0), (1, 0, 0), deg):
            m.surface(w, length)


def heap(m, name, place, count, way_up, plain=False, deep=.24):
    """Goods that rise as the store fills: sacks, small kegs, bars and gears on a floor of boards.
    plain: fewer triangles, for many goods seen from further off. deep: height of the crates below them."""
    (x, y, z), (w, d) = place
    if not m.near(2):
        m.box((w, d, .5), (x, y, z + way_up * .5), "oak_dark", bevel=0, skip="z")
        return
    with m.part(name, (x, y, z), motion="level", axis="z", amplitude=way_up):
        m.box((w, d, deep), (0, 0, -deep / 2), "planks", along="y", bevel=0, skip="z", tint=(.7, .6, .5))
        rows = max(1, count // 2) if w > .45 else count
        for i in range(count):
            q = m.rand()
            r = i % rows
            px = 0 if w <= .45 or count == 1 else (-1 if i < rows else 1) * w * .24
            py = -d / 2 + d * (r + .5) / (rows if i < rows else max(1, count - rows))
            kind = (i * 2 + (i >= rows)) % 4
            size = min(d / rows, w if w <= .45 else w * .52) * 1.02
            if not m.near(1):
                if plain and i % 2:
                    continue
                m.box((size * .85, size * .85, size * .7), (px, py, size * .35), "plaster" if kind % 2 else "oak", bevel=0, skip="z",
                      tint=(.62, .47, .30) if kind % 2 else (1, .9, .8), taper=.8, along="x")
            elif kind == 0:                 # sack
                sack(m, (px, py, -.02), size * 1.05, 360 * q[1], plain=plain)
            elif kind == 1:                 # keg on its side
                k, n = size * .42, 8 if plain else 10
                for a, b, r0, r1 in ((-.5, 0, .84, 1), (0, .5, 1, .84)):
                    m.tube((px + a * size, py, k), (px + b * size, py, k), k * r0, k * r1, n, "planks", caps=False, tint=(1.1, .95, .8), vary=0)
                for s in (-1, 1):
                    m.tube((px, py, k), (px + s * size * .47, py, k), k * .84, sides=n, strip="oak", caps="far", vary=0)
                    m.tube((px + s * size * .3 - .02, py, k), (px + s * size * .3 + .02, py, k), k * .94 + .012, sides=n, strip="iron", caps=False)
            elif kind == 2:                 # bars, laid crosswise
                for j in range(5):
                    if j < 3:
                        m.box((size * .24, size * .9, .10), (px + (j - 1) * size * .3, py, .05), "iron", along="y", bevel=0 if plain else .012, taper=.85, skip="z", tint=(1.1, 1, .92))
                    else:
                        m.box((size * .9, size * .24, .10), (px, py + (j - 3.5) * size * .4, .15), "iron", along="x", bevel=0 if plain else .012, taper=.85, skip="z", tint=(1.1, 1, .92))
            else:                           # crate with a bronze gear on it
                m.box((size * .86, size * .86, size * .62), (px, py, size * .31), "planks", along="x", bevel=0 if plain else .02, skip="z", tint=(1.15, .95, .75))
                for s in (-1, 1):
                    m.box((size * .14, size * .9, size * .66), (px + s * size * .30, py, size * .33), "oak_dark", along="y", bevel=0, skip="z")
                with m.at((px, py, size * .66), (0, 0, 1), 40 * q[2]):
                    m.box((size * .7, size * .13, .05), (0, 0, .02), "iron", bevel=0, skip="z") if plain else gear_plate(m, size * .30, .045, "bronze")


def sack(m, pos, size, turn=0, tint=(.66, .50, .31), plain=False):
    """Full sack, tied at the top."""
    rings = ((0, .36), (.10, .46), (.36, .50), (.62, .40), (.78, .14))
    with m.at(pos, deg=turn):
        for (z0, r0), (z1, r1) in zip(rings, rings[1:]):
            m.tube((0, .06 * z0 * size, z0 * size), (0, .06 * z1 * size, z1 * size), r0 * size, r1 * size, 8 if plain else 10, "plaster", caps=False, tint=tint, vary=0)
        m.tube((0, .05 * size, size * .76), (0, .08 * size, size * .98), size * .12, size * .22, 6 if plain else 8, "plaster", tint=tint, vary=0)
        if not plain:
            m.tube((0, .05 * size, size * .74), (0, .05 * size, size * .82), size * .15, sides=8, strip="rope", around=True, caps=False)


def gear_plate(m, r, thick, strip, hole=.42):
    """Flat gear with twelve teeth, lying in the xy plane; the mark of the guild."""
    m.ring(r * hole, r, thick, 24, strip, "z", vary=0)
    for i in range(12):
        with m.at((0, 0, 0), (0, 0, 1), i * 30):
            m.box((r * .26, r * .27, thick * .9), (r * 1.08, 0, 0), strip, bevel=0, skip="x", vary=0)


def plinth(m):
    x = (XW + XE) / 2
    m.box((2.94, 2.9, .13), (0, 0, .065), "stone", tint=(.58, .55, .5), skip="z", bevel=.03, along="x")
    m.box((XE - XW + .46, YN - YS + .40, .2), (x, (YS + YN) / 2, .2), "stone", tint=(.8, .76, .69), skip="z", bevel=.05, along="x")


def box(m):
    """Three rows of heavy planks, each a little further out than the one below, held by iron."""
    rows = 3 if m.near(1) else 1
    h = (RIM - FOOT) / rows
    ym, xm = (YS + YN) / 2, (XW + XE) / 2
    for i in range(rows):
        z, o = FOOT + h * (i + .5), .035 * (i if rows > 1 else 1)
        for s, x in ((-1, XW), (1, XE)):
            m.box((.13, YN - YS + .13 + 2 * o, h - .006), (x + s * o, ym, z), "oak" if i % 2 else "oak_dark", along="y", bevel=.022, tint=(1, .92, .84), ends="oak")
        for s, y in ((-1, YS), (1, YN)):
            top = z + h / 2
            if s < 0 and top > .99:             # lower in the middle, where the goods ride over the lip
                for a, b in ((XW, -.50), (.50, XE)):
                    m.box((b - a - .13 - o * 0, .13, h - .006), ((a + b) / 2 + (.06 if a < 0 else -.06), y + s * o, z), "oak" if i % 2 else "oak_dark", along="x", bevel=.022, tint=(1, .92, .84))
                low = z - h / 2
                m.box((1.02, .13, .86 - low), (0, y, (low + .86) / 2), "oak_dark", along="x", bevel=0)
            else:
                m.box((XE - XW - .13, .13, h - .006), (xm, y + s * o, z), "oak" if i % 2 else "oak_dark", along="x", bevel=.022, tint=(1, .92, .84))
    m.box((XE - XW, YN - YS, .06), (xm, ym, FOOT + .03), "planks", along="x", bevel=0, skip="z", tint=(.4, .35, .3))
    # rounded iron rim, corners and claws
    o = .10
    for s, x in ((-1, XW), (1, XE)):
        m.box((.19, YN - YS + .30, .09), (x + s * .05, ym, RIM + .015), "iron", along="y", bevel=.022, tint=(1.1, 1, .92))
        for t, y in ((-1, YS), (1, YN)):
            c = (x + s * .06, y + t * .06)
            m.tube((*c, FOOT), (*c, RIM + .07), .175, .145, 10, "iron", turn=18, tint=(1.05, .97, .9), vary=0)
            if m.near(2):                       # heavy knob on the corner
                m.tube((*c, RIM + .06), (*c, RIM + .13), .165, .165, 10, "bronze")
                m.tube((*c, RIM + .13), (*c, RIM + .21), .165, .05, 10, "bronze")
                m.box((.36, .36, .16), (*c, FOOT + .04), "iron", bevel=.04, tint=(.9, .84, .78))
            for z in (FOOT + .32, FOOT + .72):
                m.bolt((c[0] + s * .15, c[1], z), (s, 0, 0), .05)
                m.bolt((c[0], c[1] + t * .15, z), (0, t, 0), .05)
    for y, a, b in ((YS, XW, -.50), (YS, .50, XE), (YN, XW, -.5), (YN, .5, XE)):
        m.box((b - a, .17, .09), ((a + b) / 2, y + (.05 if y > 0 else -.05), RIM + .015), "iron", along="x", bevel=.022, tint=(1.1, 1, .92))
    if m.near(2):                               # broad straps on the west side
        for y in (-.42, .18):
            m.box((.045, .17, RIM - FOOT), (XW - .15, y, (RIM + FOOT) / 2), "iron", along="z", bevel=.01)
            for z in (FOOT + .14, FOOT + .47, FOOT + .80):
                m.bolt((XW - .17, y, z), (-1, 0, 0), .042)
        with m.at((XW - .17, -.12, .80), (0, 1, 0), -90):        # the mark of the guild on the side
            if m.near(1):
                gear_plate(m, .17, .05, "bronze")
        # iron lip and cheeks of the mouth
        m.box((.86, .22, .05), (0, YS - .02, .965), "iron", along="x", bevel=.01)
        for s in (-1, 1):
            m.box((.09, .22, .42), (s * .52, YS - .03, 1.10), "iron", along="z", bevel=.02)


def hatch(m):
    """Small gatehouse in the north side, with the pointed arch of the guild and leather flaps."""
    y, w, hole, spring, h = YN + .15, 1.04, .62, 1.16, 1.96
    with m.at((0, y, 0), (0, 0, 1), 180):
        # the wall around the arch, from the belt upwards
        m.box((w, .14, .72), (0, .08, .50), "oak_dark", along="x", bevel=0, skip="zZ")
        arc = m.arc(hole, spring, True, 8 if m.near(1) else 4)
        top = [(-w / 2, 1.60), (0, h), (w / 2, 1.60)]

        def roof(x):
            return h - (h - 1.60) * abs(x) / (w / 2)
        for yy, flip in ((0, False), (.17, True)):
            for poly in ([(-w / 2, .86), (-hole / 2, .86), (-hole / 2, spring), (-w / 2, spring)], [(hole / 2, .86), (w / 2, .86), (w / 2, spring), (hole / 2, spring)],
                         [(-w / 2, spring), (-hole / 2, spring), (-hole / 2, roof(hole / 2)), (-w / 2, 1.60)], [(hole / 2, spring), (w / 2, spring), (w / 2, 1.60), (hole / 2, roof(hole / 2))]) \
                    + tuple([(x0, z0), (x1, z1), (x1, roof(x1)), (x0, roof(x0))] for (x0, z0), (x1, z1) in zip(arc, arc[1:])):
                p = [vec(a, yy, b) for a, b in poly]
                m.face(p[::-1] if flip else p, "planks", (0, 0, 1), (.95, .85, .74), shift=(.2, .3))
        path = [(-hole / 2, .9)] + arc + [(hole / 2, .9)]
        for (x0, z0), (x1, z1) in zip(path, path[1:]):
            m.face([vec(x0, 0, z0), vec(x0, .17, z0), vec(x1, .17, z1), vec(x1, 0, z1)], "iron", (0, 1, 0), (.7, .7, .7))
        for s in (-1, 1):
            m.box((.03, .17, .8), (s * w / 2, .085, 1.22), "oak_dark", along="z", bevel=0)
        if m.near(2):
            for s in (-1, 1):                   # thick iron follows the arch
                pts = [(-hole / 2 - .05, spring - .26)] + [(a - .045, b + .03) for a, b in arc[:len(arc) // 2 + 1]]
                pts[-1] = (-.0, arc[len(arc) // 2][1] + .07)
                curved(m, [(-s * a, -.03, b) for a, b in pts], .09, .10, strip="iron", vary=0)
            for s in (-1, 1):                   # crooked little roof
                m.beam((0, .085, h + .05), (s * (w / 2 + .11), .085, 1.60 - .06), .30, .08, "oak_dark", bevel=.02)
        m.box((.13, .34, .15), (0, .085, h + .05), "iron", bevel=.02, along="y")
        for i in range(3 if m.near(1) else 0):  # leather
            m.box((.17, .02, .22), ((i - 1) * .185, .07, 1.50 + .04 * (i == 1)), "plaster", along="z", tint=(.30, .17, .10), bevel=0, vary=.2)


def lid(m):
    """Curved lid of thick staves; the hinge is on the east side, so that the chest is open to the west."""
    n = 7 if m.near(1) else 4
    r = LID / 2
    arc = [(-r - r * math.cos(math.pi * i / n), RISE * math.sin(math.pi * i / n) ** .8 if 0 < i < n else 0.) for i in range(n + 1)]
    ym, d = (L0 + L1) / 2, L1 - L0
    with m.part("lid", (HX, ym, HZ), last_lod=1, motion="open", axis="y", amplitude=MORE):
        with m.at((0, 0, 0), (0, 1, 0), REST):
            for i, ((x0, z0), (x1, z1)) in enumerate(zip(arc, arc[1:])):
                a, b = vec(x0, 0, z0), vec(x1, 0, z1)
                e = unit(b - a)
                up = vec(-e[2], 0, e[0])
                c = (a + b) / 2 - up * .045
                m.beam(c - (0, d / 2, 0), c + (0, d / 2, 0), np.linalg.norm(b - a) / 1.18 + .012, .075, "oak" if i % 2 else "oak_dark", up=up,
                       bevel=.015, ends="oak", tint=(1, .93, .85))
                if m.near(2):
                    for y in (-d * .34, d * .34) if m.near(1) else (0,):
                        m.beam((a + b) / 2 + up * .018 - e * np.linalg.norm(b - a) / 2 + (0, y, 0), (a + b) / 2 + up * .018 + e * np.linalg.norm(b - a) / 2 + (0, y, 0),
                               .17, .04, "iron", up=up, bevel=0)
                        m.bolt((a + b) / 2 + up * .045 + (0, y, 0), up, .042)
            for s in (-1, 1):                   # the two ends
                y = s * (d / 2 - .06)
                pts = [vec(x, y, z - .02 if z else 0) for x, z in arc]
                m.face(pts if s < 0 else pts[::-1], "planks", (1, 0, 0), (.95, .85, .76))
                q = [p - (0, s * .06, 0) for p in pts]
                m.face(q[::-1] if s < 0 else q, "planks", (1, 0, 0), (.62, .54, .46))
                m.box((LID - .02, .10, .11), (-r, y + s * .02, .03), "iron", along="x", bevel=.022, tint=(1.05, .97, .9))
            for x in (-.05, -LID + .05):
                m.box((.11, d, .11), (x, 0, .03), "iron", along="y", bevel=.022, tint=(1.05, .97, .9))
            if m.near(1):                       # inside: the works of the lock, seen from the west
                with m.at((-r, 0, RISE - .12)):
                    gear_plate(m, .30, .05, "bronze")
                    m.tube((0, 0, -.06), (0, 0, .03), .08, sides=10, strip="iron")
                    for s in (-1, 1):
                        m.box((.52, .07, .05), (s * .50, 0, -.02), "iron", along="x", bevel=0)
            if m.near(2):                       # the hasp
                m.box((.05, .34, .30), (-LID - .01, 0, -.05), "bronze", along="y", bevel=.02)
                m.box((.05, .12, .16), (-LID - .045, 0, -.06), "iron", along="z", bevel=0)


def quadrant(m):
    """The toothed arc on the lid and the pinion with its ratchet that hold it open."""
    y = YS - .22
    _, turn = mesh_angles(AP, BIG, SMALL)
    pitch = 360 / BIG
    first, last = -4, 17                        # teeth, counted from the lid
    with m.part("quadrant", (HX, y, HZ), last_lod=1, motion="open", axis="y", amplitude=MORE):
        def at(r, deg, dy=0.):                  # deg from east upwards, with the lid at rest
            a = math.radians(deg)
            return vec(r * math.cos(a), dy, r * math.sin(a))
        lift = 180 - REST
        a0 = round((lift - 12) / pitch) * pitch
        n = last - first if m.near(1) else 6
        span = 21 * pitch
        pts = [at(RQ - .10, a0 + 3 * pitch - span * i / n) for i in range(n + 1)]
        for p, q in zip(pts, pts[1:]):
            m.beam(p, q, .10, .10, "iron", up=(0, 1, 0), bevel=0, skip="xX", tint=(1.1, 1.02, .94), vary=0)
        if m.near(1):
            for i in range(22):
                with m.at((0, 0, 0), (0, 1, 0), 90 - (a0 + (3 - i) * pitch)):
                    m.box((.052, .09, .10), (0, 0, RQ - .005), "iron", along="z", bevel=0, taper=.7, skip="z", vary=0, tint=(1.1, 1.02, .94))
        for deg in (lift - 4, a0 - 85, a0 - 165):
            m.beam((0, 0, 0), at(RQ - .08, deg), .09, .08, "iron", up=(0, 1, 0), bevel=0, vary=0)
        m.tube((0, -.09, 0), (0, .30, 0), .085, sides=10, strip="bronze")
    a = math.radians(AP)
    px, pz = HX + (RQ + RP) * math.cos(a), HZ + (RQ + RP) * math.sin(a)
    if m.near(2):
        with m.part("pinion", (px, y, pz), last_lod=1, motion="open", axis="y", amplitude=-MORE * BIG / SMALL):
            m.tube((0, -.06, 0), (0, .06, 0), RP - .04, sides=9, strip="iron")
            m.tube((0, -.16, 0), (0, .16, 0), .035, sides=6, strip="iron")
            for i in range(SMALL if m.near(1) else 0):
                with m.at((0, 0, 0), (0, 1, 0), -(turn + i * 360 / SMALL) + 90):
                    m.box((.055, .10, .085), (0, 0, RP - .01), "iron", along="z", bevel=0, taper=.7, skip="z")
            m.tube((0, -.17, 0), (0, -.13, 0), .10, sides=10, strip="bronze")
            m.beam((0, -.15, 0), (-.2, -.15, -.2), .045, .05, "iron", up=(0, 1, 0), bevel=0)
            m.tube((-.2, -.25, -.2), (-.2, -.13, -.2), .035, sides=6, strip="oak")
        m.box((.16, .14, pz - .06), (px, y + .15, (pz + .06) / 2 + .06), "oak_dark", along="z", bevel=.02, skip="z")
        m.box((.2, .16, .16), (px, y + .15, pz), "iron", bevel=.02)


MODELS = {"chest": (make, "chest")}
