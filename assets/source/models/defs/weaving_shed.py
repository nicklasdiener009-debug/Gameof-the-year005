"""Weaving Shed, 9 x 12 m, 7 m high: two looms on one shaft and a wheel that winds yarn."""
import math

from kit.shapes import vec
from .shop_parts import eccentric, far, floor, key_cage, mount, shed

LINEN = (.95, .88, .72)
WARP = 2.35                 # height of the threads


def make(m):
    if m.lod == 3:
        far(m, 9, 12, 3.9, 6.6, "wood", "plaster")
        return
    floor(m, 9, 12)
    shed(m, 9, 12, (-5.6, -1.9, 1.9, 5.6) if m.near(2) else (-5.6, 0, 5.6), 3.9, 6.6, "wood", brace=.8)
    windows(m)
    drive(m)
    for i, x in enumerate((-2.2, 2.2)):
        loom(m, x, i + 1)
    goods(m)
    key_cage(m, 0, -5.0)
    mount(m, 4.4, -3.6, 1.55)
    m.signal((4.4, -5.75, 3.85), 2.2, side=-1)
    m.point("slot_tool", (-2.2, .43, WARP + .3), (0, -1, 0))
    m.point("slot_drive", (0, 0, 1.5), (0, -1, 0))


def windows(m):
    """Long sides: plastered below, a row of open windows above. Open where the shaft passes."""
    x = 4.18
    for s in (-1, 1):
        for a, b in ((-5.45, -2.05), (2.05, 5.45)):
            mid, long = (a + b) / 2, b - a
            m.box((.12, long, 1.35), (s * x, mid, .85), "plaster", along="y", bevel=0, vary=0, skip="yY")
            m.box((.2, long, .12), (s * x, mid, 1.58), "oak_dark", along="y", skip="yY")
            if not m.near(2):
                continue
            m.box((.16, long, .12), (s * x, mid, 3.0), "oak", along="y", skip="yY")
            m.box((.1, long, .72), (s * x, mid, 3.42), "plaster", along="y", bevel=0, vary=0, skip="yY")
            for i in range(1, 4):
                y = a + long * i / 4
                m.box((.15, .13, 3.6), (s * x, y, 2.0), "oak", along="z", skip="zZ", bevel=.01)
            if m.near(1):       # a shutter beside each window, hinged on a stud
                for i in range(4):
                    y = a + long * (i + .5) / 4
                    m.box((.04, .62, .62), (s * (x + .02), y, 2.64), "planks", along="z")
                    m.box((.06, .06, .6), (s * (x + .02), y - .2, 2.64), "iron", along="z", bevel=.004)


def cam(m, x, width=.1):
    """Oval cam: pushes the reed twice in every turn."""
    n = 24 if m.near(1) else 8
    ring = [(.30 + .07 * math.cos(4 * math.pi * i / n), 2 * math.pi * i / n) for i in range(n)]
    p = [vec(0, r * math.cos(t), r * math.sin(t)) for r, t in ring]
    for s in (-1, 1):
        q = [v + (x + s * width / 2, 0, 0) for v in p]
        m.face(q if s > 0 else q[::-1], "planks", (0, 1, 0), shift=(.3, .4))
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        h = vec(width / 2, 0, 0)
        c = vec(x, 0, 0)
        m.face([c + a - h, c + b - h, c + b + h, c + a + h][::-1], "iron", (0, 1, 0), shift=(.2, .3))


def drive(m):
    with m.part("drive_shaft", (0, 0, 1.5), motion="spin", axis="x", turns=1.0):
        m.tube((-4.5, 0, 0), (4.5, 0, 0), .1, sides=12, strip="oak_dark")
        for x in (-4.42, 4.42):
            if m.near(1):
                m.ring(.095, .115, .06, 12, "iron", "x", z=x)
        with m.at((0, 0, 0)):
            m.gear(.492, 24, .12, "x", peg=.06, spokes=3)
        for c in (-2.2, 2.2):
            for s in (-1, 1):
                eccentric(m, c + s * 1.12, .2, .1, 0 if s < 0 else 180, .1)
                cam(m, c + s * 1.33)
    for x in (-4.0, -.55, .55, 4.0):
        m.bearing((x, 0, 1.5), "x", .1, foot=.14)
    # yarn winder: a pinion of half the size, so twice as fast
    y = -.75
    with m.part("winder", (0, y, 1.5), motion="spin", axis="x", turns=-2.0):
        with m.at((0, 0, 0), (1, 0, 0), 15):
            m.gear(.242, 12, .14, "x", peg=.06, spokes=2, hub=.09)
        m.tube((-.5, 0, 0), (.5, 0, 0), .05, sides=8, strip="oak_dark")
        for s in (-1, 1):
            m.tube((s * .13, 0, 0), (s * .36, 0, 0), .15, sides=12, strip="plaster", around=True, tint=LINEN, cap="plaster")
            for a in (.115, .375):
                m.tube((s * a - .012, 0, 0), (s * a + .012, 0, 0), .19, sides=12, strip="oak")
    for s in (-1, 1):
        m.bearing((s * .46, y, 1.5), "x", .05, foot=.14)


def loom(m, x, n):
    side = 1.62
    # frame: four posts, rails, cross beams
    for s in (-1, 1):
        for y in (-1.45, 1.35):
            m.box((.16, .16, 2.86), (x + s * side, y, .14 + 1.43), "oak", along="z", skip="z")
            m.band((.16, .16), (x + s * side, y, .4), .06, "z")
        m.box((.16, 3.2, .18), (x + s * side, -.05, 3.02), "oak", along="y")
        m.box((.12, 2.7, .14), (x + s * side, -.05, .42), "oak_dark", along="y")
        if m.near(2):
            m.beam((x + s * side, 1.35, 2.3), (x + s * side, .7, 2.96), .1, .11)
            m.beam((x + s * side, -1.45, 2.3), (x + s * side, -.8, 2.96), .1, .11)
    m.box((3.4, .16, .16), (x, -1.45, 3.05), "oak", along="x")
    m.tube((x - side, -1.45, WARP - .06), (x + side, -1.45, WARP - .06), .06, sides=8, strip="oak_dark")    # back rest
    m.box((3.1, .14, .12), (x, 1.35, WARP - .06), "oak_dark", along="x")                                     # breast beam
    # warp beam and cloth roll turn slowly as the cloth grows
    for name, y, z, r, strip in ((f"warp_beam_{n}", -1.3, 1.55, .27, "plaster"), (f"cloth_roll_{n}", 1.42, 1.3, .2, "plaster")):
        with m.part(name, (x, y, z), motion="spin", axis="x", turns=.03125 if y < 0 else -.03125):
            m.tube((-1.72, 0, 0), (1.72, 0, 0), .07, sides=8, strip="oak_dark")
            m.tube((-1.0, 0, 0), (1.0, 0, 0), r, sides=14, strip=strip, around=True, tint=LINEN, vary=0)
            for s in (-1, 1):
                m.tube((s * 1.02 - .025, 0, 0), (s * 1.02 + .025, 0, 0), .36, sides=14, strip="oak")
            if m.near(1):       # ratchet
                with m.at((1.4, 0, 0)):
                    m.tube((-.02, 0, 0), (.02, 0, 0), .185, sides=12, strip="iron")
                    for i in range(12):
                        with m.at((0, 0, 0), (1, 0, 0), i * 30):
                            m.box((.04, .035, .05), (0, .02, .2), "iron", bevel=0, along="z", skip="z")
        for s in (-1, 1) if m.near(2) else ():
            m.box((.12, .3, .16), (x + s * side, (y - 1.45) / 2 if y < 0 else (y + 1.35) / 2, z - .14), "oak_dark", along="y")
    if m.near(1):               # pawl
        m.beam((x + 1.4, -1.0, 1.72), (x + 1.4, -1.45, 1.80), .03, .05, "iron")
        m.beam((x + 1.4, 1.35, 1.75), (x + 1.4, 1.42, 1.52), .03, .05, "iron")
    threads(m, x)
    # heald frames: shoes on two opposite eccentrics, so one rises while the other sinks. Drawn at their lowest.
    low = 1.5 + .2 - .1
    for k, (y, s) in enumerate(((-.14, -1), (-.32, 1))):
        with m.part(f"heald_{n}_{k + 1}", (x, y, low), motion="slide", axis="z", turns=1.0, amplitude=.2,
                    phase=0. if s < 0 else 180.):
            m.box((.12, .16 - y, .06), (s * 1.12, -y / 2 + .02, .03), "iron", along="y")
            for t in (-1, 1):
                m.box((.07, .06, 1.24), (t * 1.12, 0, .66), "oak", along="z")
            for z in (.32, 1.25):
                m.box((2.32, .06, .08), (0, 0, z), "oak", along="x")
            if m.near(1):
                for i in range(12):
                    m.box((.01, .01, .86), (-.86 + i * .156, 0, .785), "iron", tint=(1, 1, 1), bevel=0, along="z", skip="zZ")
    # reed: two swords hinged low down; the oval cams push them north, their weight brings them back
    foot, push = .40, .37
    back = math.degrees(math.atan(.14 / (1.5 - foot)))
    with m.part(f"reed_{n}", (x, push + .06, foot), motion="swing", axis="x", turns=2.0, amplitude=back, phase=270.):
        for s in (-1, 1):
            m.box((.09, .12, 2.42), (s * 1.33, 0, 1.17), "oak", along="z")
            m.box((.1, .012, .4), (s * 1.33, -.057, 1.1), "iron", bevel=0)
            m.tube((s * 1.22, 0, 0), (s * 1.44, 0, 0), .045, sides=8, strip="iron")
        m.box((2.75, .12, .12), (0, 0, WARP - foot - .23), "oak", along="x")
        m.box((2.75, .1, .12), (0, 0, WARP - foot + .33), "oak", along="x")
        if m.near(1):
            for i in range(17):
                m.box((.012, .03, .44), (-.96 + i * .12, 0, WARP - foot + .05), "iron", tint=(1, 1, 1), bevel=0, along="z", skip="zZ")
    for s in (-1, 1):
        if m.near(2):
            m.box((.3, .22, .3), (x + s * 1.45, push + .06, .27), "oak_dark", along="y", skip="z")
    # shuttle: crosses while the reed is away
    if m.near(2):
        with m.part(f"shuttle_{n}", (x - 1.0, .03, WARP), motion="slide", axis="x", turns=1.0, amplitude=2.0, phase=90.):
            m.tube((-.09, 0, 0), (.09, 0, 0), .04, sides=6, strip="oak_dark", caps=False)
            for s in (-1, 1):
                m.tube((s * .09, 0, 0), (s * .2, 0, 0), .04, .006, 6, "iron", caps=False)


def threads(m, x):
    """Warp from the roll over the back rest, open like a mouth for the shuttle, then the woven cloth."""
    heald, fell = -.23, .62
    roll = (-1.3 - .26, 1.6)

    def sheet(path, x0, x1, strip, tint):
        for (y0, z0), (y1, z1) in zip(path, path[1:]):
            p = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]
            m.face(p, strip, (0, 1, 0) if strip == "rope" else (1, 0, 0), tint)
            m.face(p[::-1], strip, (0, 1, 0) if strip == "rope" else (1, 0, 0), tint)
    if m.near(1):
        for i in range(24):
            up = 1 if i % 2 else -1
            a = x - .95 + i * 1.9 / 24
            sheet([roll, (-1.5, WARP), (heald, WARP + up * .1), (fell, WARP + .005)], a, a + .045, "plaster", LINEN)
    elif m.near(2):
        sheet([roll, (-1.5, WARP), (fell, WARP)], x - .95, x + .95, "plaster", (.72, .66, .54))
    if m.near(3):
        sheet([(fell, WARP + .005), (1.35, WARP + .005), (1.43, WARP - .03), (1.42 + .2, 1.33)], x - .95, x + .95, "plaster", (1, .96, .86))


def goods(m):
    for s in (-1, 1):
        m.belt_stub(s * 2.5, -6.0, -3.2, legs=(-5.5, -4.4, -3.5))
        m.box((1.2, .9, .1), (s * 2.5, -2.72, .95), "planks", along="x")
        for dx in (-.5, .5):
            for dy in (-.35, .35):
                m.box((.12, .12, .78), (s * 2.5 + dx, -2.72 + dy, .52), "oak_dark", along="z", skip="zZ")
        for i in range(6 if m.near(1) else 0):      # spools of yarn
            a, b = s * 2.5 - .36 + (i % 3) * .36, -2.92 + i // 3 * .38
            m.tube((a, b, 1.03), (a, b, 1.27), .12, sides=10, strip="plaster", around=True, tint=LINEN, cap="plaster")
            for z in (1.012, 1.29):
                m.tube((a, b, z - .012), (a, b, z + .012), .15, sides=10, strip="oak")
    m.belt_stub(0, 3.2, 6.0, legs=(3.6, 4.6, 5.6))
    # folding table in front of the belt, with bolts of cloth
    m.box((2.6, 1.0, .12), (0, 2.65, .94), "planks", along="x")
    for dx in (-1.15, 1.15):
        for dy in (-.4, .4):
            m.box((.14, .14, .76), (dx, 2.65 + dy, .52), "oak_dark", along="z", skip="zZ")
    colours = (LINEN, (.62, .24, .18), (.30, .40, .52), LINEN, (.72, .55, .25))
    for i in range(5 if m.near(1) else 2 if m.near(2) else 0):
        a, z = ((-.9, 1.13), (-.62, 1.13), (-.76, 1.36), (.65, 1.13), (.93, 1.13))[i]
        m.tube((a, 2.25, z), (a, 3.05, z), .13, sides=10, strip="plaster", around=True, tint=colours[i], cap="plaster")
    if m.near(2):               # shelves with cloth on both sides in the north
        for s in (-1, 1):
            for z in (.55, 1.15, 1.75):
                m.box((.55, 2.4, .06), (s * 3.65, 4.0, z), "planks", along="y")
            for y in (2.85, 5.15):
                m.box((.5, .1, 1.9), (s * 3.65, y, 1.1), "oak_dark", along="z")
            for z in (.58, 1.18, 1.78):
                for i in range(5 if m.near(1) else 0):
                    r = m.rand()
                    m.box((.44, .36, .16 + r[0] * .2), (s * 3.62, 3.15 + i * .43, z + .08 + r[0] * .1), "plaster", along="y",
                          tint=colours[int(r[1] * 4.99)], bevel=.03)


MODELS = {"weaving_shed": (make, "weaving_shed")}
