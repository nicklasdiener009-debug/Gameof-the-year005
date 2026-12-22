"""Cooper's Filling House, ROUGH CONCEPT: outline, heart and way of the barrels. No moves, no clash checks.

The house is half a barrel; on the lifted shaft a pin wheel turns the cam shaft along the middle, which works the
crown of driving irons, the brass measure and the mallet. The great tun lies north-west, out of the portals' way.
"""
from workshops.shared import *
from workshops.portal import lifted_shaft
from parts import belt_straight
from parts.shared import peg, timber

C, R = 2.55, 2.98            # height of the vault's axis, its radius at the ends
HIGH, CAM = 3.55, 4.17


def radius(y):
    return R + .24 * (1 - (y / 5.4) ** 2)


def on(y, a, off=0.0):
    r = radius(y) + off
    return (r * math.cos(a), y, C + r * math.sin(a))


def shell(surface, a0, a1, y0, y1, in0, in1, thick=.05, steps=12):
    """A curved strip of the vault between angles a0 and a1; in0, in1: how far out the two edges stand."""
    pts = []
    for i in range(steps + 1):
        y = y0 + (y1 - y0) * i / steps
        pts += [on(y, a0, in0), on(y, a1, in1), on(y, a1, in1 + thick), on(y, a0, in0 + thick)]
    faces = [(3, 2, 1, 0), tuple(range(4 * steps, 4 * steps + 4))]
    faces += [(4 * i + q, 4 * i + (q + 1) % 4, 4 * i + 4 + (q + 1) % 4, 4 * i + 4 + q) for i in range(steps) for q in range(4)]
    finish(raw(pts, faces), surface, None, .006, rounds=1, grain=1)


def vault():
    n = 22
    for i in range(n):                                   # shingle courses over oak staves
        a0, a1 = pi * i / n, pi * (i + 1) / n
        low, high = (.11, .065) if a0 < pi / 2 - .01 else (.065, .11)
        for y0, y1 in ((-5.3, -2.65), (-2.65, 0), (0, 2.65), (2.65, 5.3)):
            if not (y1 <= 0 and i >= n - 6):              # the two south-west bays stay open up to a rail
                shell("shingle_laid", a0, a1, y0, y1, low, high, .035)
    for i in range(36):
        shell("oak", pi * i / 36 + .006, pi * (i + 1) / 36 - .006, 0 if i >= 36 - 10 else -5.34, 5.34, 0, 0, .06)
    for y in (-5.3, -2.65, 0, 2.65, 5.3):                # five iron hoops, a foot on a stone under each end
        sweep("iron_forged", [on(y, pi * i / 40, .17) for i in range(41)], rect(.09, .20), edge=.008)
        for s in (-1, 1):
            x = s * (radius(y) + .13)
            timber("oak", (x, y, .35), (x, y, C + .05), .22, .26, .03)
            box("stone_cut", (.40, .48, .38), (x, y, .19), edge=.02)
            forged_brace = [(x - s * .02, y, 1.75), (x - s * .25, y, 2.2), (x - s * .18, y, C + .5)]
            sweep("oak_dark", forged_brace, rect(.10, .12), edge=.008)
        for i in range(1, 12):
            rivet(on(y, pi * i / 12, .27), towards((math.cos(pi * i / 12), 0, math.sin(pi * i / 12))), .035)
    a = pi * (1 - 6 / 22)
    sweep("oak", [on(-5.3 + .265 * i, a, .06) for i in range(21)], rect(.16, .16), edge=.01)
    for s in (-1, 1):
        x = s * (radius(0) - .02)
        timber("oak", (x, -5.3, C), (x, 5.3, C), .20, .22, .025)
    for y, shut in ((-5.36, False), (5.36, True)):        # head of the cask: a ring of fellies, boards in the north
        for k in (-.06, -.30):
            sweep("oak_dark" if k < -.1 else "oak", [on(y, pi * i / 32, k) for i in range(33)], rect(.14, .16), edge=.01)
        for i in range(13):
            a = pi * i / 12
            peg(on(y - .08 * (1 if y < 0 else -1), a, -.18), (0, -1 if y < 0 else 1, 0), .03, .03)
        if shut:
            for i in range(-6, 7):
                x = i * .40
                top = C + math.sqrt((R - .3) ** 2 - x * x)
                timber("oak", (x, y, 3.1), (x, y, top), .39, .06, .008)
            timber("oak_dark", (-2.6, y, 3.05), (2.6, y, 3.05), .18, .22, .02)


def cask(x, y, z):
    prof = [(0, 0), (.21, 0), (.26, .12), (.28, .30), (.26, .48), (.21, .60), (0, .60)]
    lathe("oak", prof, (x, y, z), sides=24, edge=.006)
    for h, r in ((.05, .236), (.17, .274), (.43, .274), (.55, .236)):
        lathe("iron_forged", [(r - .02, h - .02), (r, h - .02), (r, h + .02), (r - .02, h + .02)], (x, y, z), sides=24)


def way():
    for i in range(11):
        with placed((0, -5.5 + i, 0)):
            belt_straight.make(f"belt_{i}", "oak")
        for s in (-1, 1):
            timber("oak_dark", (s * .36, -5.0 + i, 0), (s * .36, -5.0 + i, .86), .09, .09, .012)
    for y in (-4.5, -2.6, -.9, 1.7, 3.6, 4.7):
        cask(0, y, 1.0)


def cam(y, r=.20, turn=0.0):
    line = [((r + .10 * max(0, math.cos(a - turn)) ** 2) * math.cos(a), (r + .10 * max(0, math.cos(a - turn)) ** 2) * math.sin(a)) for a in (2 * pi * i / 32 for i in range(32))]
    plate("steel", line, .09, (0, y, CAM), X90, edge=.008)


def camshaft():
    if True:
        rod("iron_forged", (0, -3.3, CAM), (0, 4.2, CAM), .055, 8)
        lathe("bronze", [(.06, -.09), (.19, -.09), (.19, -.06), (.07, -.06)], (0, 0, CAM), X90, 24)
        lathe("bronze", [(.06, .06), (.19, .09), (.19, .06), (.07, .09)], (0, 0, CAM), X90, 24)
        for i in range(8):
            a = pi / 4 * i
            rod("bronze", (.15 * math.cos(a), -.09, CAM + .15 * math.sin(a)), (.15 * math.cos(a), .09, CAM + .15 * math.sin(a)), .022, 10)
        for y, t in ((-2.6, -pi / 2), (1.7, 0), (3.2, 2.2)):
            cam(y, .2, t)
    for y in (-3.2, -1.7, 1.0, 4.1):                      # bearings hung from the vault on forged hangers
        lathe("bronze", [(.057, -.07), (.10, -.07), (.10, .07), (.057, .07)], (0, y, CAM), X90, 20)
        for s in (-1, 1):
            sweep("iron_forged", [(s * .09, y, CAM), (s * .30, y, CAM + .45), (s * .55, y, C + math.sqrt(radius(y) ** 2 - .3))], rect(.04, .05), edge=.004)


def pin_wheel():
    """On the upper shaft: twelve... pins on its east face mesh with the lantern of the cam shaft."""
    with placed((-.17, 0, 0)):
        with placed(turn=Y90):
            gear("oak", 36, 2 * .66 / 36, .09, spokes=6, bore=.06)
        lathe("iron_forged", [(.64, -.07), (.70, -.07), (.70, .07), (.64, .07), (.64, -.07)], turn=Y90, sides=48)
        for i in range(24):
            a = 2 * pi * i / 24
            rod("bronze", (.02, .60 * math.cos(a), .60 * math.sin(a)), (.19, .60 * math.cos(a), .60 * math.sin(a)), .022, 10)


def crown():
    y = -2.6
    if True:
        rod("steel", (0, y, 2.6), (0, y, CAM - .30), .045, 16)
        box("iron_forged", (.16, .12, .07), (0, y, CAM - .30))
        for r, z, s in ((.20, 2.95, "brass"), (.46, 2.58, "iron_forged"), (.52, 2.22, "brass")):
            lathe(s, [(r - .04, z - .035), (r, z - .035), (r, z + .035), (r - .04, z + .035), (r - .04, z - .035)], (0, y, 0), sides=40)
        for i in range(12):
            a = 2 * pi * i / 12
            p = lambda r, z: (r * math.cos(a), y + r * math.sin(a), z)
            forged([p(.06, 3.08), p(.26, 2.98), p(.45, 2.60), p(.48, 2.20), p(.37, 1.78), p(.31, 1.52)], (-math.sin(a), math.cos(a), 0), .045, .032)
    lathe("copper", [(.50, 1.95), (.62, 1.66), (.65, 1.66), (.53, 1.97), (.50, 1.95)], (0, y, 0), sides=40)     # skirt
    for s in (-1, 1):
        timber("iron_forged", (s * .62, y, 0), (s * .62, y, 2.0), .06, .06, .01)
        forged([(s * .62, y, 2.0), (s * .60, y, 3.2), (s * .06, y, 3.55)], (0, 1, 0), .05, .03)


def measure():
    y = 1.7
    if True:
        rod("steel", (0, y, 3.0), (0, y, CAM - .32), .03, 12)
        lathe("brass", [(0, 1.95), (.04, 1.95), (.07, 2.1), (.28, 2.32), (.30, 2.42), (.28, 2.45), (0, 2.45)], (0, y, 0), sides=32)
        lathe("brass", [(.25, 2.45), (.28, 2.45), (.28, 2.92), (.25, 2.92)], (0, y, 0), sides=32)
        for i in range(8):
            a = 2 * pi * i / 8
            rod("brass", (.285 * math.cos(a), y + .285 * math.sin(a), 2.42), (.285 * math.cos(a), y + .285 * math.sin(a), 2.95), .016, 8)
        lathe("copper", [(.30, 2.92), (.30, 2.98), (.10, 3.10), (0, 3.12)], (0, y, 0), sides=32)
        rod("brass", (0, y, 1.98), (0, y, 1.66), .035, 12)
    sweep("copper", [(-1.55, 2.2, 2.45), (-1.0, 1.75, 2.9), (-.28, y, 2.8)], .045)


def mallet():
    y = 3.2
    pivot = (.75, y, 2.35)
    if True:
        head = (0, y, 1.92)
        forged([pivot, (.4, y, 2.38), (0, y, 2.30)], (0, 1, 0), .09, .07)
        lathe("oak_dark", [(0, -.24), (.15, -.24), (.18, -.10), (.18, .10), (.15, .24), (0, .24)], head, sides=20)
        for z in (-.18, .18):
            lathe("iron_forged", [(.155, z - .03), (.19, z - .03), (.19, z + .03), (.155, z + .03)], head, sides=24)
        rod("oak", (0, y, 2.1), (0, y, 2.34), .05, 10)
        sweep("iron_forged", [(.75, y, 2.35), (.45, y, 2.9), (.05, y, CAM - .34)], rect(.05, .06))
        rod("steel", (-.08, y, CAM - .34), (.14, y, CAM - .34), .06, 16)
    for s in (-1, 1):
        timber("oak", (.75, y + s * .16, 0), (.75, y + s * .16, 2.5), .13, .13, .02)
    rod("iron_forged", (.75, y - .26, 2.35), (.75, y + .26, 2.35), .035, 12)


def tun():
    x, z, y0, y1 = -2.05, 1.62, 1.55, 4.35
    L = y1 - y0
    prof = [(0, .06), (.96, .06), (.99, 0), (1.03, 0), (1.14, L * .25), (1.20, L * .5), (1.14, L * .75), (1.03, L), (.99, L), (.96, L - .06), (0, L - .06)]
    lathe("oak", prof, (x, y1, z), X90, 40, edge=.008)
    for t, r in ((.04, 1.05), (.22, 1.135), (.40, 1.195), (.60, 1.195), (.78, 1.135), (.96, 1.05)):
        lathe("iron_forged", [(r - .02, -.045), (r + .02, -.045), (r + .02, .045), (r - .02, .045), (r - .02, -.045)], (x, y0 + t * L, z), X90, 48)
    for i in range(-4, 5):
        h = math.sqrt(.95 ** 2 - (i * .21) ** 2)
        timber("oak_dark", (x + i * .21, y0 + .045, z - h), (x + i * .21, y0 + .045, z + h), .19, .03, .004)
    for dy in (.5, L - .5):
        box("oak_dark", (2.0, .30, .55), (x, y0 + dy, .275), edge=.03)
    lathe("brass", [(0, 0), (.26, 0), (.28, .05), (.23, .08), (0, .06)], (x, y0 + .02, z + .25), X90, 32)     # gauge
    box("iron_forged", (.02, .02, .19), (x + .05, y0 - .08, z + .31), turned(0, .6))
    sweep("copper", [(x, y0, .75), (x, y0 - .2, .72), (x + .1, y0 - .25, .65)], .05)
    for a, b in ((-5.5, -.0), (0, 0)):
        pass
    sweep("copper", [(-2, -5.5, 2.5), (-2.6, -4.4, 2.75), (-2.6, -.0, 2.75), (-2.05, 1.3, 2.75), (-2.05, 1.9, 2.75)], .09)
    sweep("copper", [(-2.05, 4.0, 2.7), (-2, 4.8, 2.5), (-2, 5.5, 2.5)], .09)
    for y in (-5.45, 5.45):
        lathe("bronze", [(.085, -.05), (.15, -.05), (.15, .05), (.085, .05)], (-2, y, 2.5), X90, 24)


def make():
    vault()
    way()
    lifted_shaft(3.5, HIGH, 1.7, carried=pin_wheel)
    camshaft()
    crown()
    measure()
    mallet()
    tun()
    for s in (-1, 1):
        box("stone_cut", (1.9, 10.6, .10), (s * 2.35, 0, .05), edge=.02)
