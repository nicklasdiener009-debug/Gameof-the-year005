"""Goods as they lie on a belt. Origin = middle of the underside, at most .4 m wide and long and .3 m high, because
they queue .4 m apart. Each has its own outline and colour, so that the eye can follow it through a factory.
At most 120 triangles near by, 24 in the middle distance."""
import math

import numpy as np

from kit.shapes import unit, vec

TURN = 2 * math.pi


def turned(m, profile, strip, sides=10, axis="z", tint=(1, 1, 1), pos=(0, 0, 0), around=True, caps=(True, True), cap=None,
           uneven=0., squash=1.):
    """Round body from a list of (distance along the axis, radius), smooth to look at. uneven = lumpy by hand."""
    k = "xyz".index(axis)
    ax, ex, ey = (np.eye(3)[(k + j) % 3] for j in range(3))
    o, q = vec(*pos), m.rand() + m.rand()
    n = sides if m.near(1) else max(5, sides // 2)
    bump = [1 + uneven * (2 * q[4 + i] - 1) for i in range(n)]

    def out(i):
        return ex * math.cos(TURN * (i + .5) / n) + ey * math.sin(TURN * (i + .5) / n) * squash

    def at(j, i):
        return o + ax * profile[j][0] + out(i % n) * profile[j][1] * bump[i % n]
    for j in range(len(profile) - 1):
        (a, r0), (b, r1) = profile[j], profile[j + 1]
        for i in range(n):
            pts = [at(j, i), at(j, i + 1), at(j + 1, i + 1), at(j + 1, i)]
            nn = []
            for jj, ii in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)):
                lo, hi = profile[max(jj - 1, 0)], profile[min(jj + 1, len(profile) - 1)]
                nn.append(unit(unit(out(ii % n)) * (hi[0] - lo[0]) - ax * (hi[1] - lo[1])))
            mid = (out(i) + out(i + 1)) / 2
            c = np.asarray(tint) * (.82 + .3 * q[(i * 5 + j * 3) % 30])
            m.face(pts, strip, np.cross(ax, mid) if around else ax, c, normals=nn, shift=(q[1] + i * .021, (q[2] + j * .31) % 1))
    for j, sg in ((0, -1), (-1, 1)):
        if caps[0 if sg < 0 else 1]:
            pts = [at(j % len(profile), i) for i in range(n)]
            m.face(pts if sg > 0 else pts[::-1], cap or strip, ex, tint, centre=cap == "endgrain", shift=(q[3], 0))


def lumps(m, tint, spots, rough=.36, flat=.8, strip="rock", whole=(.36, .34, .22)):
    """Broken pieces (x, y, size). Beyond the near level one piece stands for all."""
    if not m.near(2):
        return m.box(whole, (0, 0, whole[2] / 2), strip, tint=tint, taper=.6, bevel=0, skip="z")
    if not m.near(1):
        return m.lump(max(whole) * 1.0, (0, 0, whole[2] * .5), strip, tint, rough * .5, whole[2] / max(whole))
    for i, (x, y, size, z) in enumerate(spots):
        m.lump(size, (x, y, z + size * flat * .36 + .012), strip, tint, rough, flat)


def iron_ore(m):
    """A heap of sharp, rust-red pieces."""
    lumps(m, (.92, .47, .30), ((-.10, -.08, .19, 0), (.09, -.10, .17, 0), (.10, .08, .19, 0), (-.08, .10, .18, 0), (.0, .0, .22, .10), (-.0, -.13, .11, 0)))


def limestone(m):
    """Three big pale blocks straight from the quarry."""
    lumps(m, (1, .96, .84), ((-.07, -.05, .27, 0), (.09, .07, .23, 0), (-.08, .13, .14, 0), (.11, -.12, .13, 0), (.02, .02, .19, .11)), .2, .85, "stone",
          (.36, .34, .25))


def clay(m):
    """A soft wet mound with two cuts of the spade, grey-brown."""
    c = (.56, .50, .45)
    if not m.near(2):
        return m.box((.36, .34, .2), (0, 0, .10), "plaster", tint=c, taper=.5, bevel=0, skip="z")
    if not m.near(1):
        return turned(m, [(0, .18), (.12, .15), (.20, .05)], "plaster", 10, tint=c, caps=(False, True))
    turned(m, [(0, .175), (.05, .182), (.13, .145), (.18, .08), (.205, .03)], "plaster", 9, tint=c, caps=(False, True), uneven=.1)
    for x, y, z, d in ((.05, -.10, .17, 20), (-.07, .06, .20, -35)):          # clods, cut flat
        with m.at((x, y, z), (.3, .2, 1), d):
            m.box((.15, .11, .06), strip="plaster", tint=(.64, .57, .51), bevel=.007 if x > 0 else 0, taper=.85, skip="z")


def ingot(m, w, l, h, tint):
    """Cast bar: the sides lean, both ends are chamfered, the upper edges shine from handling."""
    rows = [(0, w / 2, l / 2), (h * .25, w / 2, l / 2), (h * .88, w * .33, l / 2 - .055), (h, w * .27, l / 2 - .072)]
    q = m.rand()
    rows = rows if m.near(1) else [rows[0], rows[3]]
    ring = [[vec(x, -y, z), vec(x, y, z), vec(-x, y, z), vec(-x, -y, z)] for z, x, y in rows]
    for k, (a, b) in enumerate(zip(ring, ring[1:])):
        light = np.asarray(tint) * (.75, 1, 1.5)[k if m.near(1) else 1]
        for i in range(4):
            j = (i + 1) % 4
            m.face([a[i], a[j], b[j], b[i]], "iron", (0, 1, 0) if i % 2 == 0 else (1, 0, 0), light, shift=(q[4], q[5]))
    m.face(ring[-1], "iron", (0, 1, 0), np.asarray(tint) * 1.2, shift=(q[6], q[7]))


def iron_bar(m):
    """Three heavy cast bars, two below and one across the joint."""
    c = (.80, .82, .88)
    if not m.near(2):
        return m.box((.38, .38, .2), (0, 0, .1), "iron", along="y", tint=c, taper=.62, bevel=0, skip="z")
    if not m.near(1):
        m.box((.39, .39, .10), (0, 0, .05), "iron", along="y", tint=c, taper=.85, bevel=0, skip="z", vary=0)
        with m.at((0, 0, .10)):
            return ingot(m, .2, .37, .10, c)
    for x, z, deg in ((-.099, 0, 1), (.099, 0, -1), (.0, .110, 86)):
        with m.at((x, 0, z), (0, 0, 1), deg):
            ingot(m, .19, .385, .112, np.asarray(c) * (.88 + .12 * m.rand()[0]))
    for x, y in ((-.06, 0), (.06, 0)):          # the caster's marks
        with m.at((x, y, .2225)):
            m.tube((0, 0, 0), (0, 0, .004), .017, .015, 6, "rock", caps="far", tint=(.35, .33, .32))


def iron_strap(m):
    """Three bent straps with rivets, standing up at both ends like cramps."""
    c = (.86, .88, .95)
    if not m.near(2):
        return m.box((.38, .3, .07), (0, 0, .035), "iron", along="x", tint=c, bevel=0, skip="z")
    way = [(-.185, .16), (-.165, .0), (.165, .0), (.185, .16)]
    n = 3 if m.near(1) else 1
    for k in range(n):
        y, w = ((k - 1) * .125, .046) if n > 1 else (0, .15)
        with m.at((0, y, 0), (0, 0, 1), (k - 1) * 3 if n > 1 else 0):
            t, q = .016, m.rand()
            inner = [(x + t * (1 if x < 0 else -1), z + (t if i in (1, 2) else 0)) for i, (x, z) in enumerate(way)]
            for i in range(3):
                (a, b), (p, r) = (way[i], way[i + 1]), (inner[i], inner[i + 1])
                d = vec(b[0] - a[0], 0, b[1] - a[1])
                s = np.asarray(c) * (.8 + .25 * q[i])
                if i != 1:
                    m.face([vec(a[0], w, a[1]), vec(b[0], w, b[1]), vec(b[0], -w, b[1]), vec(a[0], -w, a[1])], "iron", d, s * .7)
                m.face([vec(p[0], -w, p[1]), vec(r[0], -w, r[1]), vec(r[0], w, r[1]), vec(p[0], w, p[1])], "iron", d, s)
                if n > 1:
                    m.face([vec(a[0], -w, a[1]), vec(b[0], -w, b[1]), vec(r[0], -w, r[1]), vec(p[0], -w, p[1])], "iron", d, s * 1.4)
                    m.face([vec(p[0], w, p[1]), vec(r[0], w, r[1]), vec(b[0], w, b[1]), vec(a[0], w, a[1])], "iron", d, s * 1.4)
            if n > 1:
                for s in (-1, 1):
                    e = [vec(s * .185, -w, .16), vec(s * .169, -w, .16), vec(s * .169, w, .16), vec(s * .185, w, .16)]
                    m.face(e if s < 0 else e[::-1], "iron", (0, 1, 0), (1, 1, 1))
                    if k != 1:
                        m.tube((s * .09, 0, .014), (s * .09, 0, .038), .026, .0035, 4, "bronze", caps=False, turn=45)


def oak_log(m):
    """One thick log: dark bark, pale ends, the stub of a branch."""
    r, bark = .138, (.62, .55, .50)
    if not m.near(2):
        return m.box((.24, .4, .24), (0, 0, .12), "oak_dark", along="y", tint=bark, bevel=0, skip="z")
    turned(m, [(-.2, r), (.2, r * .93)], "oak_dark", 12 if m.near(1) else 10, "y", bark, (0, 0, r), False, caps=(m.lod == 1,) * 2,
           cap="endgrain", uneven=.07 if m.near(1) else 0)
    if m.near(1):
        for s in (-1, 1):                                               # the pale cut
            end = [vec(r * 1.0 * math.cos(TURN * i / 12), s * .199, r + r * 1.0 * math.sin(TURN * i / 12)) for i in range(12)]
            m.face(end if s < 0 else end[::-1], "endgrain", (1, 0, 0), (1, .92, .74), centre=True)
        m.tube((.05, -.04, r * 1.4), (.095, -.09, .272), .044, .034, 6, "oak_dark", caps="far", tint=bark)
        m.tube((-.08, .07, r * 1.2), (-.155, .11, .245), .034, .025, 5, "oak_dark", caps="far", tint=bark)


def plank(m):
    """Five sawn boards, pale and fresh, crosswise in two layers."""
    c = (1, .93, .74)
    if not m.near(2):
        return m.box((.38, .4, .1), (0, 0, .05), "planks", along="y", tint=c, bevel=0, skip="z")
    if not m.near(1):
        m.box((.38, .36, .045), (0, 0, .0225), "oak", along="y", tint=c, bevel=0, skip="z")
        return m.box((.34, .2, .045), (0, 0, .068), "oak", along="x", tint=c, bevel=0, skip="z")
    for x, y, z, w, l, deg in ((-.13, 0, .0, .118, .38, 1), (0, .002, .0, .118, .38, -1), (.13, -.003, .0, .118, .38, 0),
                               (.0, -.085, .042, .13, .38, 88), (.0, .085, .042, .13, .385, 93), (.02, .0, .084, .15, .385, 12)):
        with m.at((x, y, z + .019), (0, 0, 1), deg):
            k = .84 + .16 * m.rand()[0]
            m.box((w, l, .037), strip="oak", along="y", tint=[v * k for v in c], bevel=0, vary=0, ends="plaster")


def peg(m):
    """Five turned pegs with pointed noses, side by side and on top of each other."""
    c = (.96, .80, .55)
    if not m.near(2):
        return m.box((.3, .36, .13), (0, 0, .065), "plaster", along="y", tint=c, taper=.6, bevel=0, skip="z")
    if not m.near(1):
        for x, z in ((-.1, .056), (.1, .056)):
            m.tube((x, -.18, z), (x, .19, z), .055, .03, 8, "plaster", caps=False, tint=c)
        return
    for i, (x, z) in enumerate(((-.108, .046), (0, .046), (.108, .046), (-.054, .134), (.054, .134))):
        s, r = (1, -1)[i % 2], .049
        k = [v * (.86 + .14 * m.rand()[0]) for v in c]
        m.tube((x, -s * .19, z), (x, s * .10, z), r, r * .92, 5, "plaster", caps=False, tint=k, vary=0, turn=18)
        m.tube((x, s * .10, z), (x, s * .195, z), r * .92, .012, 5, "plaster", caps=False, tint=[v * .8 for v in k], vary=0, turn=18)
        end = [vec(x + r * math.cos(t), -s * .19, z + r * math.sin(t)) for t in (math.radians(18 + 72 * j) for j in range(5))]
        m.face(end if s > 0 else end[::-1], "endgrain", (1, 0, 0), (1, .92, .76), centre=True)


def timber_beam(m):
    """One squared, dark beam with a tenon at one end, a mortise in its side and an iron band."""
    c = (.92, .74, .56)
    if not m.near(2):
        return m.box((.22, .4, .2), (0, 0, .1), "oak_dark", along="y", tint=c, bevel=0, skip="z")
    m.box((.23, .31, .215), (0, -.04, .108), "oak_dark", along="y", tint=c, bevel=.019 if m.near(1) else 0, vary=.1, skip="z")
    m.box((.10, .085, .13), (0, .155, .108), "oak", along="y", tint=(1, .9, .7), bevel=0, vary=0, skip="y")
    if m.near(1):
        m.box((.244, .05, .222), (0, -.13, .111), "iron", along="x", bevel=.0055, skip="z")
        for s in (-1, 1):
            f = [vec(s * .1155, y, z) for y, z in ((-.02, .07), (.07, .07), (.07, .145), (-.02, .145))]
            m.face(f if s > 0 else f[::-1], "rock", (0, 1, 0), (.24, .19, .15))
        m.tube((0, .02, .21), (0, .02, .232), .024, .02, 6, "endgrain", caps="far", tint=(1, .9, .7))


def cut_stone(m):
    """One dressed block with a drafted edge and the iron ring it hangs from."""
    c = (.96, .94, .87)
    if not m.near(2):
        return m.box((.36, .28, .2), (0, 0, .1), "stone", along="x", tint=c, bevel=0, skip="z")
    m.box((.38, .29, .195), (0, 0, .098), "stone", along="x", tint=c, bevel=.021 if m.near(1) else 0, vary=.08, skip="z")
    if m.near(1):
        m.box((.27, .19, .012), (0, 0, .20), "stone", along="x", tint=(.74, .72, .67), bevel=0, vary=0, skip="z")
        for s in (-1, 1):
            m.box((.27, .012, .105), (0, s * .149, .098), "stone", along="x", tint=(.74, .72, .67), bevel=0, vary=0, skip="Y" if s < 0 else "y")
        for a, b in (((-.045, .2), (-.04, .27)), ((-.04, .27), (.04, .27)), ((.04, .27), (.045, .2))):
            m.beam((a[0], 0, a[1]), (b[0], 0, b[1]), .026, .024, "iron", up=(0, 1, 0), bevel=0, skip="xX")


def wet_brick(m):
    """Three moulded blocks of wet clay with a hollow on top, dark and smooth."""
    c = (.44, .39, .36)
    if not m.near(2):
        return m.box((.36, .36, .18), (0, 0, .09), "plaster", tint=c, bevel=0, skip="z")
    if not m.near(1):
        m.box((.36, .36, .10), (0, 0, .05), "plaster", tint=c, bevel=0, skip="z", vary=0)
        return m.box((.36, .17, .10), (0, 0, .15), "plaster", tint=c, bevel=0, skip="z", vary=0)
    for x, y, z, deg in ((0, -.1, 0, 1), (0, .1, 0, -2), (0, .0, .102, 82)):
        with m.at((x, y, z + .05), (0, 0, 1), deg):
            k = [v * (.9 + .15 * m.rand()[0]) for v in c]
            m.box((.37, .176, .1), strip="plaster", along="x", tint=k, bevel=.012, vary=0, skip="z")
            if z:
                m.face([vec(-.12, -.045, .0505), vec(.12, -.045, .0505), vec(.12, .045, .0505), vec(-.12, .045, .0505)], "plaster", (1, 0, 0),
                       [v * .5 for v in c])


def nail(m):
    """Six big forged nails in a fan, points together, square shanks and broad heads."""
    c = (1, 1, 1)
    if not m.near(2):
        return m.box((.34, .36, .07), (0, 0, .035), "iron", along="y", tint=c, bevel=0, skip="z")
    n = 5 if m.near(1) else 2
    for i in range(n):
        a = math.radians((i - (n - 1) / 2) * (13 if n > 2 else 40))
        d, z = vec(math.sin(a), math.cos(a), 0), .045 + .035 * (i % 2)
        tip = vec(0, -.2, z * .6) + d * .03
        head = vec(0, -.2, z) + d * (.35 if i % 2 == 0 else .31)
        m.tube(tip, head, .009, .029, 4, "iron", caps=False, tint=[v * 1.1 for v in c], turn=45)
        if m.near(1):
            m.tube(head - d * .004, head + d * .012, .054, .05, 4, "iron", caps=False, tint=c, turn=45)
            m.tube(head + d * .012, head + d * .034, .05, .008, 4, "iron", caps=False, tint=[v * 1.25 for v in c], turn=45)


def rope(m):
    """A coil of laid rope, one end thrown over it."""
    c = (1, .88, .66)
    if not m.near(2):
        return turned(m, [(0, .19), (.15, .18)], "rope", 10, tint=c, caps=(False, True))
    if not m.near(1):
        return turned(m, [(0, .185), (.15, .185), (.15, .08)], "rope", 10, tint=c, caps=(False, True), cap="rock")
    turned(m, [(.0, .165), (.035, .192), (.072, .168), (.107, .190), (.15, .150), (.15, .11), (.07, .085)], "rope", 8, tint=c, caps=(False, False))
    m.face([vec(.1 * math.cos(TURN * i / 6), .1 * math.sin(TURN * i / 6), .05) for i in range(6)], "rock", (1, 0, 0), (.25, .2, .16))
    way = [vec(-.13, .02, .165), vec(.0, -.03, .182), vec(.15, -.09, .15)]
    for a, b in zip(way, way[1:]):
        m.tube(a, b, .026, sides=4, strip="rope", caps=False, tint=c, vary=0)


def flax(m):
    """A sheaf of flax: straw-gold, tied in the waist, dull blue flowers at the head."""
    straw, blue = (1, .90, .55), (.46, .55, .92)
    if not m.near(2):
        return m.box((.26, .4, .16), (0, 0, .08), "thatch", along="y", tint=straw, bevel=0, skip="z")
    if not m.near(1):
        turned(m, [(-.2, .11), (.0, .05), (.12, .12)], "thatch", 10, "y", straw, (0, 0, .11), False, caps=(False, False))
        return m.box((.2, .07, .17), (0, .15, .11), "plaster", tint=blue, bevel=0, vary=0, skip="yzxX")
    turned(m, [(-.2, .125), (-.02, .06), (.13, .125)], "thatch", 7, "y", straw, (0, 0, .125), False, uneven=.12)
    m.tube((0, -.045, .125), (0, .005, .125), .072, .072, 6, "rope", caps=False, around=True)
    for i in range(6):                                                  # flower heads
        a = TURN * (i + .25) / 6
        x, z = .085 * math.cos(a), .125 + .08 * math.sin(a)
        k = [v * (.8 + .35 * m.rand()[0]) for v in blue]
        m.tube((x * .8, .09, .125 + (z - .125) * .8), (x * 1.15, .195, .125 + (z - .125) * 1.15), .058, .018, 4, "plaster", caps="far", tint=k, vary=0, turn=60 * i)


def cobble(m):
    """One paving stone for the ground of the pictures and the first yard; laid out by the engine."""
    m.box((.54, .47, .16), (0, 0, 0), "stone", bevel=.03 if m.near(1) else 0, skip="z", vary=0)


GOODS = (iron_ore, iron_bar, iron_strap, oak_log, plank, peg, timber_beam, limestone, cut_stone, clay, wet_brick, nail, rope, flax)
MODELS = {"cobble": (cobble, None), **{"item_" + f.__name__: (f, None) for f in GOODS}}
