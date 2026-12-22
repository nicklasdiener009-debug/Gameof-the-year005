"""Forester's Lodge, 9 x 9 m, 6 m high. Logs roll down a ramp onto the saw horse. A crank on the drive shaft
pushes a long saw to and fro; the cut piece drops on the belt. A gear drives the grindstone for the axes."""
import math

from kit.shapes import vec

from .mine_head_1 import axle, cog, ground, key_cage, mesh_angles

CRANK_X, REACH = -1.35, .38     # the crank and how far its pin lies from the shaft
SAW_X, LOG_Y, LOG_Z = -.62, 1.75, 1.33
EAVES, RIDGE, MID, SPAN = 3.0, 5.55, .35, 5.0


def make(m):
    if m.lod == 3:
        m.box((2.9, 3.6, 2.9), (2.65, .55, 1.5), "planks", skip="z")
        m.box((5.4, .3, 2.9), (-1.4, 2.4, 1.5), "oak_dark", skip="z")
        m.roof(8.7, SPAN, EAVES, RIDGE, "dig", pos=(0, MID, 0))
        m.box((3.0, 1.3, 1.6), (-2.6, 3.5, .8), "oak", skip="z")
        return
    ground(m, 9, 9)
    axle(m, -4.5, 4.5, (-4.1, -.95, 1.0, 4.1))
    saw(m)
    logs(m)
    grindstone(m)
    shed(m)
    hut(m)
    yard(m)
    key_cage(m, 3.9, -3.7)
    m.signal((-3.95, -2.35, .1), 4.3)
    m.point("slot_tool", (SAW_X, 1.0, 1.6), (-1, 0, 0))
    m.point("slot_drive", (2.45, -.45, 1.5), (0, -1, 0))
    m.point("slot_mount", (-4.2, 1.2, 1.2), (-1, 0, 0))


def saw(m):
    # crank: a disc with a pin that starts pointing north
    with m.part("crank", (CRANK_X, 0, 1.5), motion="spin", axis="x", turns=1.0):
        m.tube((-.05, 0, 0), (.05, 0, 0), .52, sides=20, strip="oak", cap="endgrain")
        if m.near(1):
            m.ring(.50, .535, .07, 20, "iron", "x")
            m.ring(.095, .17, .16, 12, "iron", "x")
            m.box((.03, .9, .1), (.06, 0, 0), "iron", bevel=.006)
        m.tube((0, REACH, 0), (.26, REACH, 0), .05, sides=8, strip="iron")
    # sliding frame with an upright slot for the pin, drawn at its southern end
    x = CRANK_X + .2
    with m.part("saw", (x, -REACH, 1.5), motion="slide", axis="y", turns=1.0, amplitude=2 * REACH, phase=90.0):
        for s in (-1, 1):
            m.box((.1, .1, 1.16), (0, s * .11, 0), "oak_dark", along="z")
            m.box((.12, .4, .1), (0, 0, s * .54), "iron", along="y", bevel=.01)
        # the arm goes over to the saw, in front of and behind the log
        z = .42
        m.beam((0, .11, z), (0, 3.2, z), .1, .12, "oak")
        if m.near(2):
            m.beam((0, .16, -.3), (0, .7, z - .04), .07, .08, "oak")
        dx = SAW_X - x
        for y in (1.12, 3.1):       # bow that stretches the blade
            m.box((dx + .1, .09, .1), (dx / 2, y, z), "oak", along="x")
            m.box((.08, .09, .62), (dx, y, z - .28), "oak", along="z")
            m.box((.03, .16, .1), (dx, y, z - .46), "iron", bevel=0)
        b0, b1 = 1.12, 3.1
        m.box((.014, b1 - b0, .15), (dx, (b0 + b1) / 2, z - .5), "iron", along="y", bevel=0, tint=(1, 1, 1), vary=0)
        for i in range(26 if m.near(1) else 0):      # teeth
            y = b0 + .08 + (b1 - b0 - .16) * (i + .5) / 26
            for sgn in (1, -1):
                q = [vec(dx, y - .036, z - .574), vec(dx, y + .036, z - .574), vec(dx, y, z - .635)]
                m.face(q[::sgn], "iron", (0, 1, 0), shift=(.3, .3))
    # rails for the arm
    for y in (.62, 3.42):
        if m.near(2):
            for s in (-1, 1):
                m.box((.08, .1, 1.98), (x + s * .1, y, 1.09), "oak_dark", along="z", skip="z")
            for zz in (1.8, 2.05):
                m.box((.3, .1, .07), (x, y, zz), "oak_dark", along="x")


def log(m, x0, x1, y, z, r, sides=10):
    m.tube((x0, y, z), (x1, y, z), r, r * .94, sides, "oak_dark", tint=(.82, .76, .7), vary=.3)


def logs(m):
    # saw horse: the log lies across it, its end hangs over the belt
    log(m, -3.6, .32, LOG_Y, LOG_Z, .21, 12)
    for x in (-3.2, -1.75, -.9):
        for s in (-1, 1):
            m.beam((x, LOG_Y + s * .48, .1), (x, LOG_Y - s * .2, LOG_Z + .16), .1, .12)
        if m.near(1):
            m.beam((x, LOG_Y - .36, .5), (x, LOG_Y + .36, .5), .07, .1, "oak_dark")
    if m.near(2):
        m.beam((-3.3, LOG_Y, .62), (-.8, LOG_Y, .62), .08, .12, "oak_dark")
    # ramp on which the next logs wait
    a, b = vec(0, 4.25, 1.95), vec(0, 2.14, 1.28)
    for x in (-3.3, -1.7):
        m.beam(a + (x, 0, 0), b + (x, 0, 0), .14, .16)
        for f in (.06, .55):
            p = a + (b - a) * f
            m.box((.14, .14, p[2] - .1), (x, p[1], (p[2] + .02) / 2), "oak_dark", along="z", skip="zZ")
        if m.near(1):
            m.box((.1, .08, .3), (x, 2.26, 1.44), "iron", bevel=.01)
    if m.near(2):
        m.beam((-3.3, 4.12, .9), (-1.7, 4.12, .9), .1, .12, "oak_dark")
    down = (b - a) / np_len(b - a)
    up = vec(0, -down[2], down[1]) * -1
    up = up if up[2] > 0 else -up
    d = .30
    for i in range(5):
        r = .2 - .012 * (i % 3)
        p = a + down * (1.86 - i * .425) + up * (.08 + r)
        log(m, -4.2 + .12 * (i % 2), -1.5 - .13 * (i % 3), p[1], p[2], r)
    m.belt_stub(0, 1.25, 4.5, legs=(1.6, 4.1))
    if m.near(1):           # cut pieces on the belt, sawdust below the saw
        for y in (2.75, 3.75):
            m.tube((-.28, y, 1.17), (.28, y, 1.17), .16, sides=9, strip="oak_dark", tint=(.85, .78, .7))
    m.box((.9, .9, .12), (SAW_X, LOG_Y, .14), "thatch", tint=(1, .92, .75), taper=.35, skip="z", bevel=0)


def np_len(v):
    return math.sqrt(float(v @ v))


def grindstone(m):
    """Drive wheel 24 teeth, pinion 12 teeth, so the stone turns twice as fast."""
    x, y = 2.45, -.9
    large, small = mesh_angles(180, 24, 12)
    with m.part("drive_wheel", (x, 0, 1.5), motion="spin", axis="x", turns=1.0):
        cog(m, .6, 24, .14, large)
    with m.part("grindstone", (x, y, 1.5), motion="spin", axis="x", turns=-2.0):
        cog(m, .3, 12, .18, small)
        m.tube((-1.15, 0, 0), (.4, 0, 0), .06, sides=8, strip="iron")
        m.tube((-.82, 0, 0), (-.62, 0, 0), .46, sides=20, strip="stone", tint=(.68, .66, .62), around=True)
        if m.near(1):
            for s in (-1, 1):
                m.box((.03, .24, .24), (-.72 + s * .115, 0, 0), "iron")
    m.bearing((x + .3, y, 1.5), "x", .06, foot=.1)
    m.bearing((x - 1.08, y, 1.5), "x", .06, foot=.1)
    if m.near(2):           # water trough and an axe being ground
        m.box((.42, 1.1, .3), (x - .72, y, .92), "planks", along="y")
        for s in (-1, 1):
            m.box((.36, .1, .72), (x - .72, y + s * .4, .44), "oak_dark", along="x", skip="z")
    axe(m, vec(x - .72, y - .56, 1.62), (0, -1, -.28), (0, .3, -1))


def axe(m, head, handle, edge, length=.85):
    """Axe: head at a point, handle and cutting edge as directions."""
    if not m.near(1):
        return
    h = vec(*handle) / np_len(vec(*handle))
    e = vec(*edge) - h * (vec(*edge) @ h)
    e = e / np_len(e)
    m.beam(head - h * .07, head + h * length, .035, .05, "oak", bevel=.008)
    side = vec(h[1] * e[2] - h[2] * e[1], h[2] * e[0] - h[0] * e[2], h[0] * e[1] - h[1] * e[0])
    m.beam(head - e * .06, head + e * .12, .05, .1, "iron", up=side, bevel=.006)
    m.beam(head + e * .10, head + e * .19, .2, .02, "iron", up=side, bevel=.004)


def shed(m):
    s0, s1 = MID - SPAN / 2 + .35, MID + SPAN / 2 - .35
    xs = (-4.05, -1.2, 1.2, 4.05)
    for x in xs:
        for y in (s0, s1):
            if y == s1 and x == -1.2:
                continue
            m.box((.22, .22, EAVES - .15), (x, y, (EAVES + .15) / 2 - .02), "oak", along="z", skip="zZ")
            m.box((.36, .36, .2), (x, y, .2), "stone", tint=(.62, .6, .56), bevel=.03, skip="z")
            m.band((.22, .22), (x, y, .62), .07, "z")
            for t in (-1, 1) if m.near(1) else ():
                if abs(x + t * .7) < 4.2:
                    m.beam((x, y, 2.3), (x + t * .65, y, EAVES - .06), .12, .13)
    for y in (s0, s1):
        m.beam((-4.25, y, EAVES), (4.25, y, EAVES), .2, .22)
    for x in xs:
        m.beam((x, s0 - .15, EAVES + .04), (x, s1 + .15, EAVES + .04), .18, .2)
        end = abs(x) > 4
        if m.near(2) or end:
            m.beam((x, MID, EAVES), (x, MID, RIDGE - .2), .16)
            for t in (-1, 1):
                m.beam((x, MID + t * (SPAN / 2 - .15), EAVES - .02), (x, MID, RIDGE - .24), .13, .17)
                if end and m.near(1):
                    m.beam((x, MID + t * .08, EAVES + .4), (x, MID + t * 1.05, EAVES + 1.3), .11, .12)
    for t in (-1, 1) if m.near(1) else ():
        m.beam((-4.2, MID + t * 1.2, EAVES + 1.07), (4.2, MID + t * 1.2, EAVES + 1.07), .1, .12, "oak_dark")
    m.roof(8.8, SPAN, EAVES, RIDGE, "dig", course=.42, pos=(0, MID, 0))


def hut(m):
    """The forester's own room, in the east under the same roof: planks below, plaster above."""
    x0, x1, y0, y1 = 1.2, 4.05, .75, 2.5
    n = 5 if m.near(1) else 1
    h = 2.6
    for i in range(n):
        z = .2 + h * (i + .5) / n
        for y in (y0, y1):
            m.box((x1 - x0 - .2, .06, h / n - .012), ((x0 + x1) / 2, y, z), "oak" if n > 1 else "planks", along="x", vary=.3)
        for x in (x0, x1):
            m.box((.06, y1 - y0 - .1, h / n - .012), (x, (y0 + y1) / 2, z), "oak" if n > 1 else "planks", along="y", vary=.3)
    if m.near(2):           # door and window in the south wall
        m.box((.82, .06, 1.85), (1.85, y0 - .05, 1.1), "planks", along="z")
        m.box((.62, .05, .62), (3.2, y0 - .045, 1.62), "rock", tint=(.12, .12, .16))
        if m.near(1):
            for s in (-1, 1):
                m.box((.1, .1, 2.0), (1.85 + s * .46, y0 - .05, 1.12), "oak_dark", along="z")
                m.box((.08, .08, .78), (3.2 + s * .35, y0 - .06, 1.62), "oak_dark", along="z")
                m.box((.78, .08, .08), (3.2, y0 - .06, 1.62 + s * .35), "oak_dark", along="x")
                m.box((.28, .05, .68), (3.2 + s * .55, y0 - .06, 1.62), "planks", along="z")
            m.box((1.02, .1, .1), (1.85, y0 - .05, 2.1), "oak_dark", along="x")
            for z in (.55, 1.6):
                m.box((.66, .02, .07), (1.8, y0 - .09, z), "iron", bevel=.004)
            m.box((.03, .03, .5), (3.2, y0 - .075, 1.62), "oak_dark", along="z")


def yard(m):
    """South side: chopping block, firewood, stumps and young oaks in rows."""
    m.tube((-2.4, -3.0, .08), (-2.4, -3.0, .62), .34, .30, 12, "oak_dark")
    axe(m, vec(-2.4, -3.0, .74), (-.5, -.3, .55), (.3, .2, -1))
    if m.near(2):
        for i in range(9 if m.near(1) else 0):
            r = m.rand()
            with m.at((-1.5 + r[0] * .9, -3.5 + r[1] * .9, .17), (0, 0, 1), r[2] * 360):
                m.tube((-.22, 0, 0), (.22, 0, 0), .08, sides=6, strip="oak")
        # wood rack
        for x in (.3, 1.95):
            m.box((.1, .5, 1.1), (x, -3.95, .62), "oak_dark", along="z", skip="z")
        for i in range(5):
            for k in range(4 if m.near(1) else 0):
                m.tube((.52 + i * .3 + (k % 2) * .06, -4.2, .24 + k * .23), (.52 + i * .3 + (k % 2) * .06, -3.7, .24 + k * .23), .125,
                       sides=6, strip="oak", tint=(.9, .85, .8), vary=.3)
        if not m.near(1):
            m.box((1.5, .5, .9), (1.12, -3.95, .55), "oak", along="y", skip="z")
    for x, y in ((-3.9, -3.9), (-3.2, -4.0), (-3.95, -3.1)):        # young oaks, planted again
        if m.near(2):
            m.tube((x, y, .08), (x, y, .75), .03, .02, 5, "oak_dark", caps=False)
            for k, (z, s) in enumerate(((.55, .5), (.78, .42), (.98, .28))):
                with m.at((x, y, z), (0, 0, 1), k * 40):
                    m.box((s, s, .26), strip="thatch", tint=(.42, .62, .26), taper=.45, bevel=0, along="x")


MODELS = {"foresters_lodge": (make, "foresters_lodge")}
