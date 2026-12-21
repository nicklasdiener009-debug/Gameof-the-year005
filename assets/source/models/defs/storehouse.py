"""Storehouse, 6 x 10 m, 6 m high: a steep barn with goods on racks, a loft, and a hoist beam over the front.

Also home of the goods that stand about in the other buildings: barrel, crate, sack."""
import math

from kit.shapes import vec

EAVES, RIDGE, LOFT = 3.35, 5.62, 3.05
FRAMES = (-3.9, -1.3, 1.3, 3.9)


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
    if m.lod == 3:
        m.box((5.5, 8.4, 3.3), (0, 0, 1.65), "oak_dark", ends="oak_dark", skip="z")
        with m.at(deg=90):
            m.roof(9.9, 5.8, EAVES, RIDGE, "store")
        for y in (-4.15, 4.15):
            p = [vec(-2.7, y, EAVES - .1), vec(2.7, y, EAVES - .1), vec(0, y, RIDGE - .1)]
            m.face(p if y < 0 else p[::-1], "planks", (0, 0, 1))
        return
    m.box((5.9, 9.9, .16), (0, 0, .08), "rock", tint=(.62, .55, .46), skip="z", bevel=.03)
    if m.near(1):
        for s in (-1, 1):
            m.box((5.96, .28, .22), (0, s * 4.83, .11), "masonry", bevel=.03, skip="z")
            m.box((.28, 9.4, .22), (s * 2.84, 0, .11), "masonry", bevel=.03, skip="z")
    frame(m)
    walls(m)
    racks(m)
    hoist(m)
    for x in (-1.5, 1.5):
        m.belt_stub(x, -5, -3.35, legs=(-4.5,))
        m.belt_stub(x, 3.35, 5, legs=(4.5,))
    m.signal((2.8, -4.72, 3.35), 1.7, side=-1)


def frame(m):
    x = 2.68
    for y in FRAMES:
        for s in (-1, 1):
            m.box((.24, .24, EAVES - .2), (s * x, y, (EAVES + .2) / 2), "oak", along="z", skip="zZ")
            m.box((.36, .36, .2), (s * x, y, .26), "stone", tint=(.62, .6, .56), bevel=.03, skip="z")
            m.band((.24, .24), (s * x, y, .6), .07, "z")
            if m.near(2):
                m.beam((s * x, y, 2.35), (s * (x - .72), y, LOFT - .05), .13, .15)
            m.bolt((s * (x + .12), y, EAVES - .14), (s, 0, 0))
        m.beam((-x - .1, y, LOFT + .02), (x + .1, y, LOFT + .02), .2, .22)
        if m.near(2):       # rafters of the frame
            for s in (-1, 1):
                m.beam((s * (x + .02), y, EAVES - .02), (0, y, RIDGE - .24), .13, .16)
            m.beam((-1.2, y, 4.5), (1.2, y, 4.5), .12, .14)
    for s in (-1, 1):
        m.beam((s * x, -4.7, EAVES - .06), (s * x, 4.7, EAVES - .06), .2, .2)
    if m.near(1):
        for y in (-2.6, 0, 2.6):
            for s in (-1, 1):
                m.beam((s * (x + .02), y, EAVES), (0, y, RIDGE - .2), .09, .11, "oak_dark")
    with m.at(deg=90):
        m.roof(9.8, 5.74, EAVES, RIDGE, "store")


def walls(m):
    x = 2.68
    for s in (-1, 1):
        for a, b in zip(FRAMES, FRAMES[1:]):
            mid, w = (a + b) / 2, b - a - .24
            m.box((.26, w, .95), (s * x, mid, .16 + .475), "masonry", along="y", bevel=0, skip="zyY")
            m.box((.32, w, .08), (s * x, mid, 1.14), "stone", tint=(.64, .62, .58), along="y", bevel=.02, skip="yY")
            rows = 6 if m.near(1) else 1
            z0, z1 = 1.18, EAVES - .3
            for i in range(rows):
                h = (z1 - z0) / rows
                m.box((.05, w, h + (.02 if rows > 1 else 0)), (s * (x + (.012 if i % 2 else 0)), mid, z0 + h * (i + .5)),
                      "oak" if rows > 1 else "planks", along="y", tint=(.86, .8, .74))
            if m.near(2):
                m.beam((s * (x + .06), a + .1, 1.22), (s * (x + .06), b - .1, z1 - .02), .13, .07, "oak_dark", up=(s, 0, 0))
    # gables: boards; the south one has the loft door, the north one a window hole
    for y, out in ((-3.9, -1), (3.9, 1)):
        yy = y + out * .03
        gap, head = (.55, 4.62) if out < 0 else (.3, 4.3)
        slope = (RIDGE - EAVES) / 2.72
        n = 6 if m.near(1) else 2
        for s in (-1, 1):
            for i in range(n):
                x0, x1 = gap + (2.5 - gap) * i / n, gap + (2.5 - gap) * (i + 1) / n
                z = lambda q: max(LOFT + .12, RIDGE - .16 - q * slope)
                for d, sg in ((.03, 1), (-.03, -1)):
                    p = [vec(s * x0, yy + out * d, LOFT + .1), vec(s * (x1 - .01), yy + out * d, LOFT + .1),
                         vec(s * (x1 - .01), yy + out * d, z(x1)), vec(s * x0, yy + out * d, z(x0))]
                    if (s * out * sg) > 0:
                        p.reverse()
                    r = m.rand()
                    m.face(p, "oak", (0, 0, 1), (.9 - r[1] * .25,) * 3, shift=(r[0], r[2]))
            if m.near(2):
                m.box((.13, .14, head - LOFT), (s * gap, y + out * .06, (head + LOFT) / 2), "oak_dark", along="z")
        if m.near(2):
            m.box((2 * gap + .5, .14, .15), (0, y + out * .06, head), "oak_dark", along="x")
            m.face([vec(-gap - .1, yy, head), vec(gap + .1, yy, head), vec(0, yy, RIDGE - .16)][::1 if out < 0 else -1],
                   "planks", (0, 0, 1))
    if m.near(1):           # the two loft doors stand open against the boards
        for s in (-1, 1):
            m.box((.56, .05, 1.2), (s * .93, -4.0, LOFT + .82), "planks", along="z")
            for z in (LOFT + .45, LOFT + 1.2):
                m.box((.5, .02, .07), (s * .88, -4.035, z), "iron", bevel=.004)
                m.bolt((s * .72, -4.05, z), (0, -1, 0), .022)
                m.bolt((s * 1.02, -4.05, z), (0, -1, 0), .022)


def racks(m):
    """Loft floor, and shelves full of goods along both walls. The aisle in the middle stays free."""
    m.box((5.1, 7.7, .07), (0, 0, LOFT + .16), "planks", along="y", tint=(.85, .8, .75))
    for s in (-1, 1):
        for z in (.95, 2.05) if m.near(2) else ():
            m.box((.95, 5.9, .07), (s * 2.02, 0, z), "planks", along="y")
            m.box((.07, 5.9, .12), (s * 1.56, 0, z - .03), "oak_dark", along="y")
        if m.near(2):
            for y in (-2.9, -.97, .97, 2.9):
                m.box((.11, .11, 2.5), (s * 1.56, y, .16 + 1.25), "oak_dark", along="z", skip="z")
        if m.near(1):       # goods; the same shelves look different on both sides
            for i in range(6):
                y = -2.45 + i * .97
                k = (i + (s > 0)) % 3
                for z, j in ((.16, k), (.985, (k + 1) % 3), (2.085, (k + 2) % 3)):
                    if j == 0 and z < 2:
                        crate(m, (s * 2.05, y, z), (.66, .7, .58), 4 * s)
                    elif j == 1 and z < .5:
                        barrel(m, (s * 2.05, y, z), .29, .72)
                    elif j != 2 or z > 2:
                        m.box((.58, .62, .12), (s * 2.05, y, z + .06), "oak", along="y", skip="z")
                        m.box((.5, .6, .12), (s * 2.05, y, z + .18), "oak", along="y", skip="z")
                    else:
                        sack(m, (s * 2.05, y, z), .55, 15 * i)
        else:
            m.box((.8, 5.6, .55), (s * 2.02, 0, 1.27), "oak", along="y", skip="z")
            m.box((.8, 5.6, .7), (s * 2.02, 0, .51), "oak_dark", along="y", skip="z")
    # goods waiting between the belts and in the loft door
    if m.near(2):
        barrel(m, (.3, 1.5, .16))
        barrel(m, (-.35, 1.9, .16))
        crate(m, (.1, 2.75, .16), (.8, .7, .6), 12)
        for x, y, t in ((-1.2, -3.0, 0), (1.25, -2.8, 30), (-1.3, 3.0, 10)):
            sack(m, (x, y, LOFT + .19), .6, t)
        crate(m, (.95, -1.9, LOFT + .19), (.8, .7, .65), 5)


def hoist(m):
    """An endless rope over two wheels: the load is tied to one side of it, so the wheels and the load
    move together whatever the rope does."""
    r, y, zt, zb = .17, -4.62, 5.06, .62
    lift = 2.0
    m.beam((0, -4.86, zt + .3), (0, -2.4, zt + .3), .2, .22, "oak_dark")
    if m.near(2):
        m.beam((0, -3.95, zt - .3), (0, -4.45, zt + .2), .12, .14, "oak_dark")
        m.box((.05, .1, .5), (.1, y, zt + .08), "iron", along="z")
        m.box((.05, .1, .5), (-.1, y, zt + .08), "iron", along="z")
        m.box((.34, .3, .34), (0, y, .33), "oak_dark")
        for s in (-1, 1):
            m.box((.05, .1, .4), (s * .1, y, zb - .06), "iron", along="z")
    for name, z in (("hoist_wheel_top", zt), ("hoist_wheel_foot", zb)):
        turn = lift / r * 180 / math.pi
        with m.part(name, (0, y, z), motion="swing", axis="x", turns=.1, amplitude=-turn, phase=270.):
            m.tube((-.05, 0, 0), (.05, 0, 0), r - .02, sides=14, strip="oak")
            if m.near(1):
                for s in (-1, 1):
                    m.ring(r - .06, r + .025, .02, 14, "iron", "x", z=s * .055)
                m.tube((-.13, 0, 0), (.13, 0, 0), .03, sides=6, strip="iron")
                m.beam((.066, 0, -r + .05), (.066, 0, r - .05), .02, .05, "iron", up=(1, 0, 0), bevel=0)
    if m.near(2):
        for s in (-1, 1):
            m.tube((0, y + s * r, zb), (0, y + s * r, zt), .02, sides=5, strip="rope", caps=False)
    # load on the southern side of the rope: the rope there goes up when the wheels turn forwards
    with m.part("hoist_load", (0, y - r, 1.12), motion="slide", axis="z", turns=.1, amplitude=lift, phase=270.):
        s = -1
        m.box((.1, .08, .16), (0, 0, .82), "iron", along="z")
        if m.near(2):
            for x in (-.25, .25):
                m.beam((0, -.01, .8), (x, .0, .37), .025, .025, "rope", bevel=0, vary=0)
        m.box((.62, .3, .36), (0, -.03, .18), "planks", along="x", bevel=.01)
        if m.near(1):
            for x in (-.22, .22):
                m.box((.05, .325, .375), (x, -.03, .18), "iron", along="z", bevel=.004)


MODELS = {"storehouse": (make, "storehouse")}
