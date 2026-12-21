"""Trip Mill, 7 x 7 m, 8 m high. Three trip hammers on the south side crush the goods, a slatted ramp carries
them over the shaft into the hopper, and millstones on a stone drum grind them. The shaft drives all of it:
cams push the hammers, and a crown wheel turns an upright shaft with a spur wheel over the millstone."""
import math

from kit.shapes import vec

Z = 1.5
UX = -1.5                       # upright shaft
SX, SY = 0., 1.75               # middle of the stone drum
PEGS, BARS, PEG_R, BAR_R = 24, 12, .66, .33             # crown wheel and lantern on the shaft
SPUR, NUT, ZS = 36, 14, 4.0                             # spur wheel and the lantern above the stone
DIST = math.hypot(SX - UX, SY)
SPUR_R, NUT_R = DIST * SPUR / (SPUR + NUT), DIST * NUT / (SPUR + NUT)
STONE = -PEGS / BARS * SPUR / NUT                       # turns of the millstone per turn of the shaft
EAVES, RIDGE = 4.95, 7.5


def make(m):
    if m.lod == 3:
        m.box((6.3, 6.3, 1.6), (0, 0, .8), "masonry", tint=(.75, .72, .68), skip="z")
        m.box((3.4, 3.4, 3.4), (0, .9, 3.3), "oak_dark", skip="zZ")
        m.roof(6.9, 6.8, EAVES, RIDGE, "store")
        return
    floor(m)
    shaft(m)
    hammers(m)
    ramp(m)
    stones(m)
    upright(m)
    house(m)
    for s in (-1, 1) if m.near(2) else ():
        m.belt_stub(s * 2.0, 2.3, 3.5, legs=(2.9,))
    m.belt_stub(0, -3.5, -2.42, legs=(-3.2,))
    cage(m, 2.55, -2.45)
    m.signal((3.1, -3.28, EAVES + .1), 1.9, side=-1)
    m.point("slot_tool", (0, -2.36, .6), (0, -1, 0))
    m.point("slot_drive", (-2.45, -.75, Z), (-1, 0, 0))
    m.point("slot_mount", (1.18, 1.75, .8), (1, 0, 0))
    m.point("slot_key_part", (2.55, -2.45, 1.42), (0, -1, 0))


def floor(m):
    m.box((6.9, 6.9, .14), (0, 0, .07), "rock", tint=(.62, .55, .46), skip="z")
    if m.near(1):
        for s in (-1, 1):
            m.box((6.96, .28, .2), (0, s * 3.34, .1), "masonry", bevel=.03, skip="z")
            m.box((.28, 6.4, .2), (s * 3.34, 0, .1), "masonry", bevel=.03, skip="z")


def shaft(m):
    with m.part("drive_shaft", (0, 0, Z), motion="spin", axis="x", turns=1.0):
        m.tube((-3.5, 0, 0), (3.5, 0, 0), .1, sides=12, strip="oak_dark")
        for x in (-3.4, 3.4) if m.near(1) else ():
            m.ring(.095, .115, .07, 12, "iron", "x", z=x)
        with m.at((UX - BAR_R - .095, 0, 0)):
            if m.near(2):
                m.gear(PEG_R, PEGS, .1, "x", face=1, spokes=3)
        for i, x in enumerate((-.42, 0, .42)):          # two cams per hammer, a sixth of a turn apart
            for k in (0, 180):
                with m.at((x, 0, 0), (1, 0, 0), i * 60 + k):
                    m.box((.15, .42, .13), (0, .27, 0), "oak_dark", along="y", taper=1)
                    m.band((.15, .13), (0, .16, 0), .05, "y")
                    if m.near(1):
                        m.box((.156, .1, .136), (0, .44, 0), "iron", bevel=0, along="x")
    for x in (-2.95, 2.95) if m.near(2) else ():
        m.bearing((x, 0, Z), "x", .1, foot=.14)


def hammers(m):
    pivot, zp = -1.05, 1.53
    # anvil trough: a masonry block with an iron bed and oak sides
    m.box((2.15, .78, .86), (.32, -2.0, .55), "masonry", along="x", skip="zZ", bevel=0)
    m.box((2.2, .84, .1), (.32, -2.0, 1.02), "iron", along="x", bevel=.015)
    if m.near(2):
        m.box((2.2, .08, .24), (.32, -1.6, 1.1), "oak", along="x")
    for x0, x1 in ((-.78, -.5), (.5, .84)):
        m.box((x1 - x0, .08, .24), ((x0 + x1) / 2, -2.4, 1.1), "oak", along="x")
    m.box((.08, .74, .24), (-.76, -2.0, 1.1), "oak", along="y")
    if m.near(2):               # goods on their way under the hammers
        for i in range(12 if m.near(1) else 0):
            r = m.rand()
            m.box((.17 + r[0] * .07, .15 + r[1] * .07, .11), (-.62 + r[2] * 1.7, -2.28 + r[3] * .55, 1.12), "rock",
                  tint=(.80, .66, .48), taper=.7, bevel=0, skip="z")
    # trestle with the iron axle
    for x in (-.68, .68):
        m.box((.14, .2, 1.75), (x, pivot, .14 + .875), "oak", along="z", skip="z")
        m.beam((x, pivot + .06, 1.05), (x, pivot + .62, .16), .1, strip="oak_dark")
        m.band((.14, .2), (x, pivot, 1.72), .05, "z")
    m.box((1.7, .2, .14), (0, pivot, 1.93), "oak", along="x")
    m.tube((-.78, pivot, zp), (.78, pivot, zp), .035, sides=8, strip="iron")
    for i, x in enumerate((-.42, 0, .42)):
        with m.part(f"hammer_{i + 1}", (x, pivot, zp), motion="swing", axis="x", turns=2.0, amplitude=-17.0,
                    phase=float((i * 120 + 74) % 360)):
            m.box((.14, 1.86, .16), (0, -.24, 0), "oak", along="y")
            for y in (.14, -.74):
                m.band((.14, .16), (0, y, 0), .05, "y")
            if m.near(1):
                m.tube((-.1, 0, 0), (.1, 0, 0), .075, sides=10, strip="bronze")
            m.box((.15, .16, .02), (0, .60, .085), "iron", bevel=.004)
            m.box((.24, .27, .44), (0, -.95, -.10), "iron", along="z", bevel=.03, tint=(1, 1, 1))
            if m.near(1):
                m.box((.27, .30, .10), (0, -.95, -.17), "iron", along="x", bevel=.02, tint=(.7, .7, .72))
            if m.near(1):
                m.box((.05, .1, .1), (0, -.95, .15), "oak_dark", bevel=.01)


def ramp(m):
    """Slatted ramp from the anvil trough, over the shaft, to the hopper."""
    a, b, x = vec(1.13, -1.78, 1.02), vec(1.13, 1.12, 3.04), 1.13
    d = b - a
    length = math.sqrt(d @ d)
    deg = math.degrees(math.atan2(d[2], d[1]))
    if not m.near(2):
        return
    with m.at((a + b) / 2, (1, 0, 0), deg):
        for s in (-1, 1):
            m.box((.06, length, .22), (s * .25, 0, .02), "oak", along="y")
            for y in (-1.1, 1.1):
                m.band((.06, .22), (s * .25, y, .02), .05, "y")
        m.box((.44, length, .03), (0, 0, -.12), "planks", along="y")
        for y in (-length / 2 + .08, length / 2 - .08):
            m.tube((-.3, y, -.03), (.3, y, -.03), .06, sides=8, strip="oak_dark")
    with m.part("ramp_surface", (a + b) / 2, last_lod=1, motion="scroll", axis="y", sign=1):
        with m.at((0, 0, 0), (1, 0, 0), deg):
            m.surface(.44, length)
    for s in (-1, 1):
        px = x + s * .32
        m.box((.1, .1, 2.42), (px, .62, .14 + 1.21), "oak_dark", along="z", skip="z")
        m.beam((px, .62, 1.5), (px, -.1, 1.98), .07, strip="oak_dark")
    m.box((.82, .1, .12), (x, .62, 2.46), "oak_dark", along="x")


def stones(m):
    n = 24 if m.near(1) else 18
    m.tube((SX, SY, .1), (SX, SY, 1.42), 1.18, sides=n, strip="masonry", around=True, caps=False)
    m.tube((SX, SY, 1.38), (SX, SY, 1.52), 1.27, sides=n, strip="stone", tint=(.68, .66, .62), vary=0, around=True)
    m.tube((SX, SY, 1.52), (SX, SY, 1.74), 1.02, sides=n, strip="stone", tint=(.62, .61, .60), vary=0, around=True)
    if m.near(2):               # oak tub around the stones, low enough to see them turn
        with m.at((SX, SY, 1.62)):
            m.ring(1.13, 1.19, .3, n, "oak", "z", joints=True)
            if m.near(1):
                m.ring(1.185, 1.20, .05, n, "iron", "z", z=.09)
    with m.part("millstone", (SX, SY, 1.95), motion="spin", axis="z", turns=round(STONE, 5)):
        with m.at():
            m.ring(.17, 1.0, .34, n, "plaster", "z", tint=(.80, .78, .73), vary=0)
            if m.near(1):
                m.ring(.99, 1.015, .09, n, "iron", "z", z=.06)
            for i in range(8 if m.near(1) else 0):      # furrows, so that you see it turn
                with m.at((0, 0, 0), (0, 0, 1), i * 45):
                    m.beam((.24, 0, .172), (.92, .16, .172), .045, .012, "rock", tint=(.4, .39, .37), bevel=0)
            m.box((.44, .1, .07), (0, 0, .19), "iron", bevel=.01)           # rynd: the iron that carries the stone
            m.tube((0, 0, .2), (0, 0, 2.62), .06, sides=10, strip="oak_dark")
            if m.near(1):
                m.box((.17, .17, .22), (0, 0, .62), "oak_dark", along="z")  # square damsel that shakes the shoe
            with m.at((0, 0, ZS - 1.95), (0, 0, 1), nut_turn()):
                big_lantern(m, NUT_R, NUT)
    # hopper on its frame, with the shoe that is shaken by the spindle
    hx = .72
    for sx in (.30, 1.52) if m.near(1) else ():
        for sy in (-1, 1):
            m.beam((SX + sx * .72, SY + sy * .62, 1.5), (hx + (sx - .91) * .8, SY + sy * .50, 2.6), .08, strip="oak_dark")
    for s in (-1, 1):
        m.beam((hx - .62, SY + s * .48, 2.62), (hx + .62, SY + s * .48, 2.62), .09, .1, "oak_dark")
    funnel(m, (hx, SY), 2.36, 2.98, .15, .5)
    with m.part("hopper_shoe", (hx + .22, SY, 2.32), motion="swing", axis="z", turns=round(-STONE * 4, 5), amplitude=5.0,
                phase=0.0):
        m.beam((.06, 0, .0), (-.76, 0, -.12), .26, .03, "planks")
        for s in (-1, 1):
            m.beam((.06, s * .13, .04), (-.76, s * .13, -.08), .025, .12, "oak")
    # spouts from the tub to the two belts
    for s in (-1, 1):
        p, q = vec(SX + s * .98, SY + .42, 1.46), vec(SX + s * 1.86, SY + .84, 1.16)
        m.beam(p, q, .34, .03, "planks")
        if m.near(1):
            side = vec(-(q - p)[1], (q - p)[0], 0)
            side = side / math.sqrt(side @ side) * .17
            for k in (-1, 1):
                m.beam(p + side * k + (0, 0, .07), q + side * k + (0, 0, .07), .03, .17, "oak")


def funnel(m, at, z0, z1, r0, r1):
    """Square wooden hopper, open at the top."""
    x, y = at
    for k in range(4):
        with m.at((x, y, 0), (0, 0, 1), 90 * k):
            out = [vec(-r0, -r0, z0), vec(r0, -r0, z0), vec(r1, -r1, z1), vec(-r1, -r1, z1)]
            m.face(out, "planks", (1, 0, 0), shift=(.2 * k, 0))
            m.face([p + vec(0, .035, 0) for p in out[::-1]], "planks", (1, 0, 0), (.7, .66, .6), shift=(.2 * k, 0))
            m.box((2 * r1 + .06, .07, .08), (0, -r1, z1), "oak", along="x")
            if m.near(1):
                m.beam((-r1, -r1, z1), (-r0, -r0, z0), .05, .05, "oak_dark")
    if m.near(2):
        m.box((r1 * 1.5, r1 * 1.5, .1), (x, y, z1 - .16), "rock", tint=(.80, .66, .48), taper=.6, skip="z", along="x")


def nut_turn():
    """Angle of the lantern at which a gap stands where the spur wheel has a tooth."""
    return (math.degrees(math.atan2(SY, SX - UX)) + 180) % (360 / NUT)


def big_lantern(m, r, bars):
    """Lantern wheel with thick bars, for the coarse teeth of the spur wheel."""
    for z in (-.14, .14) if m.near(2) else (0,):
        m.tube((0, 0, z - .035), (0, 0, z + .035), r + .08, sides=16, strip="oak")
        if m.near(1):
            m.ring(r + .075, r + .09, .03, 16, "iron", "z", z=z)
    for b in range(bars if m.near(2) else 0):
        a = 2 * math.pi * (b + .5) / bars
        m.tube((r * math.cos(a), r * math.sin(a), -.14), (r * math.cos(a), r * math.sin(a), .14), .05, sides=6,
               strip="oak_dark", caps=False)


def upright(m):
    zl = Z + PEG_R
    with m.part("upright_shaft", (UX, 0, zl), motion="spin", axis="z", turns=PEGS / BARS):
        m.tube((0, 0, -.22), (0, 0, 2.62), .11, sides=10, strip="oak_dark")
        for z in (1.5,) if m.near(1) else ():
            m.ring(.105, .125, .06, 10, "iron", "z", z=z)
        if m.near(2):
            m.lantern(BAR_R, BARS, .2, "z")
        with m.at((0, 0, ZS - zl), (0, 0, 1), math.degrees(math.atan2(SY, SX - UX)) % (360 / SPUR)):
            spur(m)
    # bridge that carries the foot of the upright shaft, just above the main shaft
    m.box((.2, 1.9, .16), (UX, 0, 1.80), "oak", along="y")
    if m.near(2):
        m.tube((UX, 0, 1.88), (UX, 0, 1.96), .15, sides=10, strip="bronze")
    for s in (-1, 1):
        m.box((.18, .18, 1.6), (UX, s * .86, .14 + .79), "oak", along="z", skip="z")
        m.band((.18, .18), (UX, s * .86, 1.5), .06, "z")
    # beams that hold both spindles at the top
    for x, y in ((UX, 0), (SX, SY)):
        m.beam((x, -3.2, EAVES - .16), (x, 3.2, EAVES - .16), .2, .24, "oak")
        if m.near(2):
            m.tube((x, y, EAVES - .4), (x, y, EAVES - .27), .16, sides=10, strip="bronze")


def spur(m):
    r = SPUR_R
    m.ring(r - .27, r - .06, .16, SPUR if m.near(1) else 26, "oak", "z", joints=m.near(1))
    if m.near(1):
        m.ring(r - .20, r - .13, .014, SPUR, "iron", "z", z=-.084)       # you see it from below
    for i in range(4 if m.near(2) else 2):
        with m.at((0, 0, 0), (0, 0, 1), 45 * i):
            m.box((2 * r - .3, .15, .11), (0, 0, 0), "oak", along="x")
            for s in (-1, 1):
                m.bolt((s * (r - .17), 0, -.09), (0, 0, -1), .035)
    m.tube((0, 0, -.14), (0, 0, .14), .24, sides=10, strip="oak_dark")
    for i in range(SPUR if m.near(1) else 0):
        with m.at((0, 0, 0), (0, 0, 1), 360 * i / SPUR):
            m.box((.17, .12, .12), (r - .005, 0, 0), "oak_dark", along="x", bevel=0, skip="x", vary=.2)


def house(m):
    c = 3.16
    for x in (-c, c):
        for y in (-c, c):
            sx, sy = (1 if x < 0 else -1), (1 if y < 0 else -1)
            m.box((.26, .26, EAVES - .2), (x, y, .2 + (EAVES - .2) / 2), "oak", along="z", skip="zZ")
            if m.near(2):
                m.box((.42, .42, .24), (x, y, .26), "stone", tint=(.62, .6, .56), bevel=.03, skip="z")
            m.band((.26, .26), (x, y, .75), .07, "z")
            if m.near(2):
                m.beam((x, y, 3.9), (x + sx * .95, y, EAVES - .05), .14, .16)
                m.beam((x, y, 3.9), (x, y + sy * .95, EAVES - .05), .14, .16)
    for s in (-1, 1):
        m.beam((-3.3, s * c, EAVES), (3.3, s * c, EAVES), .22, .26)
        m.beam((s * c, -3.25, EAVES + .02), (s * c, 3.25, EAVES + .02), .22, .24)
        x = s * c
        if m.near(2):
            m.beam((x, 0, EAVES), (x, 0, RIDGE - .2), .2, .2)
        for t in (-1, 1):
            m.beam((x, t * 3.2, EAVES - .06), (x, 0, RIDGE - .22), .16, .2)
            m.beam((x, t * .1, EAVES + .35), (x, t * 1.5, EAVES + 1.15), .14, .15)
            for d in (-.05, .05):
                tri = [vec(x + d, 0, EAVES + .1), vec(x + d, t * 3.0, EAVES + .1), vec(x + d, 0, RIDGE - .3)]
                if (t > 0) != (d > 0):
                    tri.reverse()
                m.face(tri, "plaster", (0, 1, 0), shift=(m.rand()[0], .5))
        # low stone walls beside the shaft, the south side stays open
        for y0, y1 in ((.6, 2.95), (-2.95, -.6)):
            m.box((.24, y1 - y0, .85), (s * 3.2, (y0 + y1) / 2, .6), "masonry", along="y", bevel=0, skip="zZ")
            if m.near(2):
                m.box((.32, y1 - y0 + .04, .1), (s * 3.2, (y0 + y1) / 2, 1.07), "stone", tint=(.66, .64, .6), along="y", bevel=.02)
    if m.near(1):
        for t in (-1, 1):
            m.beam((-3.1, t * 1.6, 6.05), (3.1, t * 1.6, 6.05), .13, .15, "oak_dark", bevel=0)
            for i in range(5):
                x = -2.2 + i * 1.1
                m.beam((x, t * 3.1, EAVES - .02), (x, 0, RIDGE - .22), .09, .11, "oak_dark", bevel=0)
    m.roof(6.94, 6.78, EAVES, RIDGE, "store")


def cage(m, cx, cy):
    """Iron cage with the key part turning inside."""
    cz = 1.42
    m.box((.5, .5, .9), (cx, cy, .6), "masonry", along="x", skip="z", bevel=.02)
    m.box((.56, .56, .08), (cx, cy, 1.08), "iron")
    with m.part("key_part", (cx, cy, cz), motion="spin", axis="z", turns=.5):
        m.tube((0, 0, -.28), (0, 0, .3), .03, sides=6, strip="iron")
        m.tube((0, 0, -.13), (0, 0, 0), .08, .17, 10, "bronze")
        m.tube((0, 0, 0), (0, 0, .13), .17, .08, 10, "bronze")
        if m.near(1):
            m.ring(.16, .2, .05, 14, "bronze", "z")
        for i in range(8 if m.near(1) else 0):
            with m.at((0, 0, 0), (0, 0, 1), i * 45):
                m.box((.06, .04, .05), (.215, 0, 0), "bronze", bevel=0)
    if m.near(2):
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.box((.035, .035, .62), (cx + sx * .24, cy + sy * .24, cz), "iron", along="z", bevel=.006)
        m.box((.56, .56, .06), (cx, cy, 1.76), "iron")
        m.tube((cx, cy, 1.79), (cx, cy, 1.9), .16, .03, 8, "iron")


MODELS = {"mill": (make, "mill")}
