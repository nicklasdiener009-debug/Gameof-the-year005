"""The three stations over the belt: the crown of driving irons that presses the hoops home, the measure that dips and
fills, the mallet that drives the bung. Each hangs on a flat tappet under its cam; crown and measure are balanced by
weights on levers, the mallet's lever carries its own."""
from cooperage.const import *
from workshops.shared import *
from parts.shared import timber


def tappet():
    """Flat plate under a cam, at rest; y in the node's directions. Gives its underside."""
    top = CAM - reach("crown", 0) - .004
    box("steel", (.46, .14, .05), (0, 0, top - .025), edge=.008)
    for x in (-.17, .17):
        nut((x, 0, top - .05), towards((0, 0, -1)), .022)
    return top - .05


def guide(y, z, bore):
    """A bronze eye on an iron bar that spans from beam to beam."""
    lathe("bronze", [(bore, -.035), (bore + .045, -.035), (bore + .055, -.02), (bore + .055, .02), (bore + .045, .035), (bore, .035), (bore, -.035)], (0, y, z), sides=24)
    under = BEAM_Z - BEAM_HIGH / 2
    for s in (-1, 1):
        forged([(s * (bore + .05), y, z), (s * .45, y, z), (s * .70, y, z + .01), (s * (BEAM_X - .03), y, under - .004), (s * (BEAM_X + .05), y, under - .004)], (0, 1, 0), .045, .03)
        nut((s * BEAM_X, y, under - .019), towards((0, 0, -1)), .024)


def stem(radius, low):
    top = CAM - reach("crown", 0) - .05
    rod("steel", (0, 0, low), (0, 0, top), radius, 16)


def lever(name, y):
    """Forged lever from the stem over a pin under the west beam to a weight outside."""
    with moving(f"lever_{name}", (-BEAM_X, y, PIVOT_Z), motion="table"):
        for s in (-1, 1):            # a fork round the stem
            forged([(BEAM_X + .09, s * .065, 0), (BEAM_X - .14, s * .065, 0), (BEAM_X - .24, s * .030, 0)], (0, 0, 1), .045, .020)
        forged([(BEAM_X - .22, 0, 0), (.30, 0, .0), (0, 0, 0), (-.34, 0, 0)], (0, 1, 0), .075, .040)
        lathe("iron_forged", [(.034, -.06), (.062, -.06), (.062, .06), (.034, .06), (.034, -.06)], turn=X90, sides=20)
        ball = (-.37, 0, 0)
        lathe("iron_cast", [(0, -.125), (.07, -.11), (.115, -.06), (.128, 0), (.115, .06), (.07, .11), (0, .125)], ball, sides=24)
        lathe("brass", [(.128, -.022), (.14, -.018), (.14, .018), (.128, .022)], ball, sides=24)
        rod("iron_forged", (-.37, 0, .12), (-.37, 0, .17), .022, 8)
    under = BEAM_Z - BEAM_HIGH / 2
    for s in (-1, 1):                # the hanger of the pin
        forged([(-BEAM_X, y + s * .082, under + .02), (-BEAM_X, y + s * .082, PIVOT_Z - .05)], (1, 0, 0), .07, .022)
        nut((-BEAM_X, y + s * .095, PIVOT_Z), towards((0, s, 0)), .026)
    rod("steel", (-BEAM_X, y - .095, PIVOT_Z), (-BEAM_X, y + .095, PIVOT_Z), .032, 12)
    box("iron_forged", (.16, .22, .022), (-BEAM_X, y, under - .006), edge=.003)


def crown():
    y = STROKES["crown"][0]
    with moving("crown", (0, y, 0), cam="crown"):
        stem(.048, 3.22)
        tappet()
        rod("steel", (0, -.085, PIVOT_Z), (0, .085, PIVOT_Z), .022, 10)          # the pin the lever takes
        for r, z, s in ((.20, 3.22, "brass"), (.46, 2.86, "brass"), (.52, 2.50, "brass")):
            lathe(s, [(r - .050, z - .045), (r, z - .045), (r + .012, z - .025), (r + .012, z + .025), (r, z + .045), (r - .050, z + .045), (r - .050, z - .045)], sides=48)
        for k in range(4):                  # spokes of the upper ring to the stem
            a = pi / 2 * k
            forged([(.04 * math.cos(a), .04 * math.sin(a), 3.30), (.11 * math.cos(a), .11 * math.sin(a), 3.245), (.17 * math.cos(a), .17 * math.sin(a), 3.22)], (-math.sin(a), math.cos(a), 0), .03, .016)
        lathe("bronze", [(0, 3.19), (.085, 3.19), (.085, 3.27), (.055, 3.35), (0, 3.36)], sides=24)
        path = [(.20, 3.22), (.33, 3.10), (.45, 2.88), (.49, 2.48), (.42, 2.08), (.40, 1.82)]
        for i in range(12):
            a = 2 * pi * i / 12
            p = lambda r, z: (r * math.cos(a), r * math.sin(a), z)
            sweep("brass", [p(*q) for q in path], .030, round_=0)
            rod("steel", p(.40, 1.81), p(.40, 1.94), .038, 10)
            for r, z in ((.46, 2.86), (.52, 2.50)):
                rivet(p(r + .012, z), towards(p(1, 0)), .016, "bronze")
        lathe("copper", [(.50, 2.20), (.61, 1.94), (.645, 1.94), (.66, 1.955), (.645, 1.975), (.615, 1.965), (.535, 2.22), (.50, 2.20)], sides=48)
        for i in range(24):
            a = 2 * pi * (i + .5) / 24
            rivet((.573 * math.cos(a), .573 * math.sin(a), 2.075), towards((2.3 * math.cos(a), 2.3 * math.sin(a), 1)), .012, "copper")
    guide(y, 3.60, .056)
    lever("crown", y)


def measure():
    y = STROKES["measure"][0]
    with moving("measure", (0, y, 0), cam="measure"):
        stem(.036, 3.05)
        tappet()
        rod("steel", (0, -.085, PIVOT_Z), (0, .085, PIVOT_Z), .022, 10)
        lathe("brass", [(0, 2.08), (.04, 2.08), (.07, 2.24), (.28, 2.46), (.31, 2.54), (.30, 2.59), (0, 2.59)], sides=40)
        lathe("copper", [(0, 2.59), (.19, 2.59), (.19, 3.02), (0, 3.02)], sides=32)                 # the measure's barrel
        for i in range(8):
            a = 2 * pi * i / 8 + .2
            rod("brass", (.255 * math.cos(a), .255 * math.sin(a), 2.57), (.255 * math.cos(a), .255 * math.sin(a), 3.05), .020, 8)
        for z in (2.66, 2.80, 2.94):
            lathe("brass", [(.245, z - .010), (.285, z - .010), (.285, z + .010), (.245, z + .010), (.245, z - .010)], sides=40)
        lathe("copper", [(0, 3.02), (.30, 3.02), (.31, 3.08), (.16, 3.14), (.055, 3.17), (0, 3.17)], sides=40)
        rod("brass", (0, 0, 2.12), (0, 0, 1.81), .035, 12)
        lathe("brass", [(.035, 1.81), (.062, 1.81), (.045, 1.87), (.035, 1.87), (.035, 1.81)], sides=20)
    guide(y, 3.60, .048)
    lever("measure", y)


def mallet():
    y = STROKES["mallet"][0]
    pz = 2.55
    with moving("mallet", (ARM, y, pz), cam="mallet"):
        forged([(.36, 0, 0), (0, 0, 0), (-.40, 0, .02), (-ARM, 0, 0)], (0, 1, 0), .09, .06)
        lathe("iron_forged", [(.042, -.08), (.075, -.08), (.075, .08), (.042, .08), (.042, -.08)], turn=X90, sides=20)
        head = (-ARM, 0, -.40)
        lathe("oak", [(0, -.24), (.15, -.24), (.18, -.10), (.18, .10), (.15, .24), (0, .24)], head, sides=20)
        for z in (-.20, .20):
            lathe("iron_forged", [(.158, z - .035), (.176, z - .035), (.188, z + .035), (.17, z + .035), (.158, z - .035)] if z < 0 else
                  [(.17, z - .035), (.188, z - .035), (.176, z + .035), (.158, z + .035), (.17, z - .035)], head, sides=24)
        rod("oak", (-ARM, 0, -.17), (-ARM, 0, 0), .05, 10)
        lathe("iron_cast", [(0, -.105), (.07, -.09), (.108, 0), (.07, .09), (0, .105)], (.40, 0, 0), sides=20)
    with moving("mallet_stem", (0, y, 0), cam="mallet"):
        stem(.034, pz + .042)
        tappet()
    guide(y, 3.60, .048)
    for s in (-1, 1):
        timber("oak", (ARM, y + s * .17, .10), (ARM, y + s * .17, 2.68), .13, .13, .02)
        box("stone_cut", (.24, .20, .10), (ARM, y + s * .17, .05), edge=.012)
        nut((ARM, y + s * .24, pz), towards((0, s, 0)), .03)
        for z in (.55, 2.30):
            peg((ARM - .065, y + s * .17, z), (-1, 0, 0), .014)
    timber("oak_dark", (ARM, y - .17, .62), (ARM, y + .17, .62), .09, .11, .012)
    rod("iron_forged", (ARM, y - .24, pz), (ARM, y + .24, pz), .036, 12)


def make():
    crown()
    measure()
    mallet()
    mark("slot_tool", (0, STROKES["crown"][0], 2.5))
    fold()
