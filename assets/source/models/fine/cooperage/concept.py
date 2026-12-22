"""Cooper's Filling House, concept: outline, heart, way of the barrels and movement. Nothing finished for Unreal.

The house is half a barrel. On the lifted shaft a pair of bevels turns a short stub, a pair of spurs the cam shaft
above it (once for a turn of the drive). Three cams press on flat tappets: the crown of driving irons, the brass
measure and, through a lever, the bung mallet come down one after the other; counterweights (not drawn yet) lift them.
The south-west of the vault is open and two lanterns hang by the heart. The copper pipes run low along the west so
that nothing crosses the view. All three stations stand in the south half, clear of the portals and the tun.
Great tun north-west.
"""
from workshops.shared import *
from workshops.portal import lifted_shaft
from parts import belt_straight
from parts.shared import peg, timber

C, R = 2.55, 2.98            # height of the vault's axis, its radius at the ends
HIGH, CAM = 3.55, 4.17
BASE = .18                                   # base circle of the cams
STROKES = {"crown": (-3.9, .18, .25), "measure": (-2.65, .18, .50), "mallet": (-1.65, .22, .75)}    # y, lift, when down
ARM = .75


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
            if not (y1 <= 0 and i >= n - 9):              # the two south-west bays stay open up to a rail
                shell("shingle_laid", a0, a1, y0, y1, low, high, .035)
    for i in range(36):
        shell("oak", pi * i / 36 + .006, pi * (i + 1) / 36 - .006, 0 if i >= 36 - 15 else -5.34, 5.34, 0, 0, .06)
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
    a = pi * (1 - 9 / 22)
    sweep("oak", [on(-5.3 + .265 * i, a, .06) for i in range(21)], rect(.16, .16), edge=.01)
    for s in (-1, 1):
        x = s * (radius(0) - .02)
        timber("oak", (x, 0 if s < 0 else -5.3, C), (x, 5.3, C), .20, .22, .025)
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
    for y in (-3.9, -2.65, -1.65, 1.7, 3.6, 4.7):
        cask(0, y, 1.0)


def lobe(name, a):
    y, lift, when = STROKES[name]
    return BASE + lift * max(0.0, math.cos(a + pi / 2 + 2 * pi * when)) ** 6


def reach(name, u):
    """How far under the cam shaft the flat tappet stands after u of a turn."""
    return max(lobe(name, a) * math.cos(a + 2 * pi * u + pi / 2) for a in (2 * pi * i / 360 for i in range(360)))


def drop(name, u):
    return reach(name, u) - reach(name, 0)


def spur(phase):
    with placed(turn=X90):
        gear("iron_forged", 12, (CAM - HIGH) / 12 * .97, .08, spokes=4, bore=.056, phase=phase)


def camshaft():
    with moving("cam_shaft", (0, 0, CAM), spin="y", ratio=-1.0):
        rod("iron_forged", (0, -4.65, 0), (0, 1.2, 0), .055, 8)
        with placed((0, .55, 0)):
            spur(pi / 12)
        for name, (y, lift, when) in STROKES.items():
            line = [(lobe(name, a) * math.cos(a), lobe(name, a) * math.sin(a)) for a in (2 * pi * i / 64 for i in range(64))]
            plate("steel", line, .09, (0, y, 0), X90, edge=.006)
    with moving("stub", (0, 0, HIGH), spin="y", ratio=1.0):
        rod("iron_forged", (0, .19, 0), (0, .62, 0), .045, 8)
        drive.bevel("bronze", 24, 24, .02, (0, 0, 0), (0, 1, 0), (-1, 0, 0), gap=True, bore=.046)
        with placed((0, .55, 0)):
            spur(0)
    lathe("bronze", [(.048, -.04), (.085, -.04), (.085, .04), (.048, .04), (.048, -.04)], (0, .40, HIGH), X90, 20)
    for s in (-1, 1):
        sweep("iron_forged", [(s * .08, .40, HIGH), (s * .46, .40, HIGH + .22), (s * .52, .40, C + radius(0) - .12)], rect(.04, .05), edge=.004)
    for y in (-4.5, -3.25, -2.1, -1.0, 1.0):                      # bearings hung from the vault on forged hangers
        lathe("bronze", [(.058, -.07), (.10, -.07), (.10, .07), (.058, .07), (.058, -.07)], (0, y, CAM), X90, 20)
        for s in (-1, 1):
            sweep("iron_forged", [(s * .09, y, CAM), (s * .30, y, CAM + .45), (s * .55, y, C + math.sqrt(radius(y) ** 2 - .3))], rect(.04, .05), edge=.004)


def on_the_upper_shaft():
    drive.bevel("iron_forged", 24, 24, .02, (0, 0, 0), (-1, 0, 0), (0, 1, 0), bore=.048)


def tappet(y):
    """Flat plate under a cam, at rest; y in the node's directions."""
    top = CAM - reach("crown", 0) - .004
    box("steel", (.46, .14, .05), (0, y, top - .025), edge=.008)
    return top - .05


def guide(y, z, bore):
    lathe("bronze", [(bore, -.03), (bore + .04, -.03), (bore + .04, .03), (bore, .03), (bore, -.03)], (0, y, z), sides=24)


def crown():
    y = STROKES["crown"][0]
    with moving("crown", (0, y, 0), cam="crown"):
        rod("steel", (0, 0, 3.22), (0, 0, tappet(0) + .01), .045, 16)
        for r, z, s in ((.20, 3.22, "brass"), (.46, 2.86, "brass"), (.52, 2.50, "brass")):
            lathe(s, [(r - .045, z - .04), (r, z - .04), (r, z + .04), (r - .045, z + .04), (r - .045, z - .04)], sides=40)
        path = [(.05, 3.36), (.25, 3.24), (.45, 2.88), (.49, 2.48), (.42, 2.08), (.40, 1.82)]
        for i in range(12):
            a = 2 * pi * i / 12
            p = lambda r, z: (r * math.cos(a), r * math.sin(a), z)
            for q, r in zip(path, path[1:]):
                rod("brass", p(*q), p(*r), .033, 10)
            rod("steel", p(.40, 1.81), p(.40, 1.92), .034, 10)
        lathe("copper", [(.50, 2.20), (.61, 1.94), (.645, 1.94), (.535, 2.22), (.50, 2.20)], sides=40)     # skirt
    guide(y, 3.66, .056)
    for s in (-1, 1):
        timber("iron_forged", (s * .76, y, 0), (s * .76, y, 2.0), .06, .06, .01)
        forged([(s * .76, y, 2.0), (s * .72, y, 3.30), (s * .09, y, 3.66)], (0, 1, 0), .05, .03)


def measure():
    y = STROKES["measure"][0]
    with moving("measure", (0, y, 0), cam="measure"):
        rod("steel", (0, 0, 3.05), (0, 0, tappet(0) + .01), .032, 12)
        lathe("brass", [(0, 2.08), (.04, 2.08), (.07, 2.24), (.28, 2.46), (.30, 2.56), (.28, 2.59), (0, 2.59)], sides=32)
        lathe("heart", [(0, 2.59), (.20, 2.59), (.20, 3.04), (0, 3.04)], sides=32)                        # the measure's glass
        for i in range(8):
            a = 2 * pi * i / 8 + .2
            rod("brass", (.265 * math.cos(a), .265 * math.sin(a), 2.57), (.265 * math.cos(a), .265 * math.sin(a), 3.07), .018, 8)
        lathe("brass", [(.22, 2.80), (.285, 2.80), (.285, 2.84), (.22, 2.84), (.22, 2.80)], sides=32)
        lathe("copper", [(0, 3.04), (.30, 3.04), (.30, 3.10), (.16, 3.15), (0, 3.15)], sides=32)
        rod("brass", (0, 0, 2.12), (0, 0, 1.81), .035, 12)
    guide(y, 3.55, .045)
    sweep("iron_forged", [(.08, y, 3.55), (3.0, y, 3.55)], rect(.05, .05), edge=.004)
    sweep("copper", [(-1.70, 2.2, 2.55), (-1.25, 1.9, 3.3), (-1.0, 1.4, 3.3), (-1.0, -2.3, 3.3), (-.6, y, 3.45), (-.19, y, 3.45), (-.19, y, 3.32)], .042)


def mallet():
    y = STROKES["mallet"][0]
    pz = 2.55
    with moving("mallet", (ARM, y, pz), cam="mallet"):
        forged([(-.07, 0, 0), (-.40, 0, .02), (-ARM, 0, 0)], (0, 1, 0), .09, .06)
        lathe("iron_forged", [(.042, -.08), (.075, -.08), (.075, .08), (.042, .08), (.042, -.08)], turn=X90, sides=20)
        head = (-ARM, 0, -.40)
        lathe("copper", [(0, -.24), (.15, -.24), (.18, -.10), (.18, .10), (.15, .24), (0, .24)], head, sides=20)
        for z in (-.18, .18):
            lathe("brass", [(.155, z - .035), (.19, z - .035), (.19, z + .035), (.155, z + .035), (.155, z - .035)], head, sides=24)
        rod("oak", (-ARM, 0, -.17), (-ARM, 0, 0), .05, 10)
    with moving("mallet_stem", (0, y, 0), cam="mallet"):
        rod("steel", (0, 0, pz + .03), (0, 0, tappet(0) + .01), .032, 12)
    guide(y, 3.55, .045)
    sweep("iron_forged", [(.08, y, 3.55), (3.0, y, 3.55)], rect(.05, .05), edge=.004)
    for s in (-1, 1):
        timber("oak", (ARM, y + s * .17, 0), (ARM, y + s * .17, 2.68), .13, .13, .02)
    rod("iron_forged", (ARM, y - .27, pz), (ARM, y + .27, pz), .036, 12)


def lantern(name, x, y, z):
    lathe("heart", [(0, -.10), (.07, -.09), (.09, 0), (.07, .09), (0, .10)], (x, y, z), sides=12)
    lathe("brass", [(0, .12), (.15, .12), (.05, .22), (0, .23)], (x, y, z), sides=16)
    lathe("brass", [(0, -.15), (.11, -.15), (.12, -.12), (0, -.12)], (x, y, z), sides=16)
    for i in range(4):
        a = pi / 2 * i + .4
        rod("brass", (x + .11 * math.cos(a), y + .11 * math.sin(a), z - .13), (x + .11 * math.cos(a), y + .11 * math.sin(a), z + .13), .009, 6)
    rod("iron_forged", (x, y, z + .22), (x, y, C + math.sqrt(radius(y) ** 2 - x * x) - .05), .012, 6)
    mark(name, (x - .2, y - .1, z))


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
    sweep("copper", [(-2, -5.5, 2.5), (-2.3, -5.15, 2.45), (-2.45, -4.9, .4), (-2.45, .9, .4), (-2.05, 1.62, .66)], .09)
    sweep("copper", [(-2.05, 4.0, 2.7), (-2, 4.8, 2.5), (-2, 5.5, 2.5)], .09)
    for y in (-5.45, 5.45):
        lathe("bronze", [(.085, -.05), (.15, -.05), (.15, .05), (.085, .05)], (-2, y, 2.5), X90, 24)


def make():
    vault()
    way()
    lifted_shaft(3.5, HIGH, 1.7, carried=on_the_upper_shaft)
    camshaft()
    crown()
    measure()
    mallet()
    tun()
    lantern("light_1", -1.1, -3.25, 2.8)
    lantern("light_2", -1.1, -1.25, 2.8)
    for s in (-1, 1):
        box("stone_cut", (1.9, 10.6, .10), (s * 2.35, 0, .05), edge=.02)
