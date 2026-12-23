"""The way of the force. From the west shaft (z 1.5, y 0, -1) a pair of 36-tooth wheels hands it down to the low shaft (z .55, right
under the middle of the kiln, +1), an equal pair in the east hands it up again (-1). On the low shaft sit the pinion of the
turning floor (12 on 144) and in the middle a mitre pair (24 on 24) to the south shaft (+1 about y). A second mitre pair turns
the cross axle (+1 about x); its pinion of 14 drives the crank wheel of 42 (-1/3). The pin on the east face rocks the slotted
lever that carries the ram; the small crank on the end of the axle pulls the beam of the fire door. See const.oven.
The wheels lean by 14.7 degrees, because the low shaft lies .25 further north than the high ones.
"""
from kiln.const import *
from workshops import portal

SOOT = []
LEAN = turned(SLANT)
CLEAR, SPRING_P, SHARP = 1.0, 1.60, 1.1             # the forged portal: clear width, spring, steepness
M = .006


def half_at(z):
    """Half the clear width of the portal at height z."""
    if z <= SPRING_P:
        return CLEAR / 2
    r = CLEAR * SHARP
    return math.sqrt(r * r - (z - SPRING_P) ** 2) - (r - CLEAR / 2)


def wheel(half_tooth):
    """The guild's wheel of 36 teeth as in workshops/portal.py, lighter: teeth without extra round edges."""
    m, r = GAP / 36, GAP / 2
    rim = r - 1.25 * m
    with placed(turn=LEAN @ Y90):
        flank = ((-.62, rim), (-.50, r - .3 * m), (-.36, r + .45 * m), (-.22, r + m), (.22, r + m), (.36, r + .45 * m), (.50, r - .3 * m), (.62, rim))
        line = [(q * math.cos(a), q * math.sin(a)) for i in range(36) for f, q in flank for a in (pi / 36 * (2 * i + f + (1 if half_tooth else 0)),)]
        plate("iron_forged", line, .060, holes=[circle(rim - .062, 48)], edge=0)
        for z in (-.030, .030):
            tube("iron_forged", (0, 0, z - .004), (0, 0, z + .004), rim - .006, rim - .054, 48, edge=0)
        curved_spokes(6, .070, rim - .040, .016, bend=.40, slim=.038, wide=(.060, .095))
        lathe("iron_forged", [(.040, -.050), (.080, -.050), (.088, -.042), (.088, .042), (.080, .050), (.040, .050), (.040, -.050)], sides=28)
        wedge((0, .058, 0), (0, 0, 1), (0, 1, 0), .125, .022, .013)


def octagon(x0, x1):
    lathe("iron_forged", [(0, x0), (.0435, x0), (.0465, x0 + .004), (.0465, x1 - .004), (.0435, x1), (0, x1)], turn=Y90 @ turned(0, 0, pi / 8), sides=8, edge=.0025, rounds=1)


def journal(x, half=.060):
    lathe("steel", [(.0463, x - half), (.0463, x + half)], turn=Y90, sides=28)


def shafts():
    for s, name in ((-1, "shaft_west"), (1, "shaft_east")):
        with moving(name, (0, 0, SHAFT), spin="x", ratio=-1.0):
            octagon(*sorted((s * 2.96, s * (FRAME - .075))))
            for x in (2.765, FRAME):
                journal(s * x)
            drive.coupling(s)
            with placed((s * WHEEL, 0, 0)):
                wheel(False)
        with placed((s * (2.765 - drive.END), 0, 0)):
            drive.stand(s * drive.END, 0)
    with moving("low_shaft", (0, YC, LOW), spin="x", ratio=1.0):
        octagon(-WHEEL - .062, WHEEL + .062)
        for s in (-1, 1):
            for x in (FRAME, 1.50):
                journal(s * x)
            for x in (1.415, 1.585):
                collar(s * x, 0, 0, (1, 0, 0), .046, .024, .012)
            with placed((s * WHEEL, 0, 0)):
                wheel(True)
        bevel("bronze", 12, 144, .0175, (0, 0, 0), (-1, 0, 0), (0, 0, 1), gap=True, bore=.044, hub=.062, share=.075)
        bevel("bronze", 24, 24, M, (0, 0, 0), (1, 0, 0), (0, -1, 0), bore=.044, hub=.058)
    for s in (-1, 1):
        stack("stone_cut", [(0, .010), (0, .36), (.014, .378), (.014, .400), (.028, .430), (.028, LOW - .100)], .30, .40, (s * 1.50, YC, 0), edge=.006)
        with placed((0, YC, 0)):
            lathe("bronze", [(.047, -.060), (.064, -.060), (.064, .060), (.047, .060), (.047, -.060)], (s * 1.50, 0, LOW), Y90, sides=20)
            box("iron_cast", (.100, .200, .075), (s * 1.50, 0, LOW - .0635), edge=.004, rounds=1)


def frame_(s):
    """One pointed arch of forged bar close before the wall, framing the door behind it. It carries the inner ends of both
    shafts, in the west the upright shaft too."""
    x = s * FRAME
    with placed((x, YC, 0)):
        line = [(-CLEAR / 2, .14 + (SPRING_P - .14) * i / 8) for i in range(8)] + pointed(CLEAR, SPRING_P, 14, SHARP) + [(CLEAR / 2, SPRING_P - (SPRING_P - .14) * i / 8) for i in range(1, 9)]
        forged([(0, y, z) for y, z in line], (1, 0, 0), .050, .026)
        for t in (-1, 1):
            foot_stone(0, t * CLEAR / 2, .140, .150, .130)
            forged([(0, t * (CLEAR / 2 - .012), .156), (0, t * (CLEAR / 2 + .055), .148)], (1, 0, 0), .070, .012)
        bars = [LOW - .115, SHAFT - .115, 2.14]
        for z in bars:
            half = half_at(z)
            box("iron_forged", (.040, 2 * half + .13, .030), (0, 0, z), edge=.003, rounds=1)
            for t in (-1, 1):
                wedge((0, t * (half + .036), z), (0, 0, -1), (1, 0, 0), .080, .018, .009)
                if z < SPRING_P and z > .6:
                    forged([(0, t * (half - .012), z - .26), (0, t * (half - .028), z - .14), (0, t * (half - .09), z - .055), (0, t * (half - .20), z - .017)], (1, 0, 0), .026, .012)
        portal.upper_bearing(0, LOW)
        with placed((0, -YC, 0)):
            portal.upper_bearing(0, SHAFT)
        # in the tip a ring with the guild's wheel
        peak = tip(CLEAR, SPRING_P, SHARP)
        tube("iron_forged", (-.012, 0, 2.285), (.012, 0, 2.285), .092, .078, 32)
        plate("bronze", [(q * math.cos(a), q * math.sin(a)) for i in range(12) for f, q in ((-.32, .058), (-.16, .076), (.16, .076), (.32, .058)) for a in (2 * pi * (i + f) / 12,)], .010, (0, 0, 2.285), drive.YZ, holes=[circle(.030, 12)], edge=.001, rounds=1)
        rod("iron_forged", (0, 0, 2.155), (0, 0, 2.195), .009, 8, 0)
        rod("iron_forged", (0, 0, 2.375), (0, 0, peak), .009, 8, 0)
        lathe("iron_forged", [(0, -.03), (.022, -.03), (.026, -.022), (.016, .0), (.014, .02), (.022, .035), (.024, .048), (.016, .075), (.006, .13), (0, .18)], (0, 0, peak + .02), sides=12)
        # two short stays to the buttresses, each with a leaf nailed on the stone
        for t in (-1, 1):
            foot = polar(2.3775, (0 if s > 0 else pi) + t * s * pi / 12, 1.42) - V((x, YC, 0))
            out = V((s * C15, t * math.sin(pi / 12), 0))
            forged([(0, t * (CLEAR / 2 + .010), 1.42), V((0, t * (CLEAR / 2 + .010), 1.42)).lerp(foot, .5) + out * .015, foot + out * .008], (0, 0, 1), .030, .010)
            with placed(foot, towards(out)):
                plate("iron_forged", [(-.055, -.018), (0, -.026), (.055, -.018), (.075, 0), (.055, .018), (0, .026), (-.055, .018), (-.075, 0)], .007, (0, 0, .0035), turned(0, 0, 0), edge=.001, rounds=1)
                for q in (-.045, .045):
                    ps.nail((q, 0, .007), (0, 0, 1), .014)


def cog(n, m, phase, thick):
    """A spur gear across the x axis, round the local origin; phase: angle of a tooth, from north towards up."""
    r = n * m / 2
    line = [(q * math.cos(a), q * math.sin(a)) for i in range(n) for f, q in ((-.30, r - 1.2 * m), (-.15, r + m), (.15, r + m), (.30, r - 1.2 * m)) for a in (phase + 2 * pi * (i + f) / n,)]
    holes = [circle(r - 3 * m, 36)] if n > 20 else []
    plate("bronze", line, thick, (0, 0, 0), drive.YZ, holes=holes, edge=.001, rounds=1)
    if n > 20:
        with placed(turn=Y90):
            curved_spokes(6, .030, r - 2.6 * m, .012, bend=.35, slim=.024, wide=(.034, .055))
    lathe("iron_forged", [(0, -thick * .8), (.036, -thick * .8), (.036, thick * .8), (0, thick * .8)], turn=Y90, sides=20)


def oven_drive():
    r = .022
    with whole("south_shaft", (0, YC, LOW), spin="y", ratio=1.0):
        rod("iron_forged", (0, YC - .03, LOW), (0, CRANK_Y + .03, LOW), r, 12, 0)
        with placed((0, YC, LOW)):
            bevel("bronze", 24, 24, M, (0, 0, 0), (0, -1, 0), (1, 0, 0), gap=True, bore=r, hub=.040)
        with placed((0, CRANK_Y, LOW)):
            bevel("bronze", 20, 20, M, (0, 0, 0), (0, 1, 0), (-1, 0, 0), gap=True, bore=r, hub=.036)
    with whole("cross_axle", (0, CRANK_Y, LOW), spin="x", ratio=1.0):
        rod("iron_forged", (-.215, CRANK_Y, LOW), (-.030, CRANK_Y, LOW), r, 12, 0)
        with placed((0, CRANK_Y, LOW)):
            bevel("bronze", 20, 20, M, (0, 0, 0), (-1, 0, 0), (0, 1, 0), bore=r, hub=.036)
        with placed((-.130, CRANK_Y, LOW)):
            cog(14, .016, pi / 2, .044)
    a, _, low, high, tilt = oven(0)
    with whole("oven_wheel", (-.13, CRANK_Y, CRANK_Z), spin="x", ratio=-1 / 3):
        rod("iron_forged", (-.245, CRANK_Y, CRANK_Z), (-.100, CRANK_Y, CRANK_Z), r, 12, 0)
        with placed((-.130, CRANK_Y, CRANK_Z)):
            cog(42, .016, 0, .032)
        pin = (CRANK_Y + CRANK * math.cos(a), CRANK_Z + CRANK * math.sin(a))
        rod("steel", (-.130, *pin), (.140, *pin), .016, 12, 0)
        forged([(-.243, CRANK_Y, CRANK_Z), (-.243, *low)], (1, 0, 0), .040, .018)
        rod("steel", (-.290, *low), (-.240, *low), .011, 10, 0)
    with whole("pull_rod", (-.275, *low), oven="pull"):
        forged([(-.275, *low), (-.275, *high)], (1, 0, 0), .026, .016)
        for p in (low, high):
            tube("bronze", (-.290, *p), (-.262, *p), .024, .011, 14)
    # the stand: a forged post on a stone, with three bearings, and one stay to the undercroft
    foot_stone(-.19, CRANK_Y, .10, .16, .22)
    forged([(-.19, CRANK_Y, .09), (-.19, CRANK_Y, CRANK_Z)], (1, 0, 0), .050, .036)
    for t in (-1, 1):
        forged([(-.19, CRANK_Y + t * .20, .095), (-.19, CRANK_Y + t * .10, .32), (-.19, CRANK_Y + t * .015, .46)], (1, 0, 0), .030, .016)
    for z in (LOW, CRANK_Z):
        lathe("bronze", [(r + .001, -.026), (.046, -.026), (.046, .026), (r + .001, .026)], (-.19, CRANK_Y, z), Y90, sides=20)
    forged([(-.19, CRANK_Y + .02, .80), (-.19, -2.06, .84)], (1, 0, 0), .030, .016)
    # the lever: two bars with a slot between them, in which both pins run
    py = (CRANK_Y, PIVOT_Z)
    lean = oven(0)[1]
    u = V((0, math.sin(lean), math.cos(lean)))
    w = V((0, math.cos(lean), -math.sin(lean)))
    p0 = V((.115, *py))
    foot_stone(.115, CRANK_Y, .14, .14, .16)
    for t in (-1, 1):
        forged([(.085 + .030 * (t + 1), CRANK_Y - .0, .135), (.085 + .030 * (t + 1), *py)], (0, 1, 0), .045, .012)
    rod("steel", (.075, *py), (.155, *py), .014, 10, 0)
    top = (RAM_Z - PIVOT_Z) / math.cos(lean) + .07
    with whole("oven_lever", p0, oven="lever"):
        for t in (-1, 1):
            forged([p0 - u * .045 + w * t * .027, p0 + u * top + w * t * .027], (1, 0, 0), .022, .020)
        for d in (-.035, top):
            box("iron_forged", (.024, .076, .026), p0 + u * d, turned(-lean), edge=.003, rounds=1)
    # the ram: from the slot of the lever over the goods into the hearth
    end = CRANK_Y + (RAM_Z - PIVOT_Z) * math.tan(lean)
    head = end + 1.845
    with whole("ram", (0, end, RAM_Z), oven="ram"):
        rod("steel", (.135, end, RAM_Z), (-.020, end, RAM_Z), .014, 10, 0)
        rod("steel", (0, end - .03, RAM_Z), (0, head - .03, RAM_Z), .027, 12, 0)
        box("copper_old", (.140, .044, .090), (0, head - .022, RAM_Z - .008), edge=.008, rounds=1)
        for x in (-.05, .05):
            ps.nail((x, head, RAM_Z - .010), (0, 1, 0), .020)
        collar(0, head - .10, RAM_Z, (0, 1, 0), .027, .012, .018)
    # in the arch a cross bar: the guide of the ram hangs from it, and the beam of the fire door rocks on it
    box("iron_forged", (.50, .045, .030), (0, BEAM_Y, BEAM_Z - .085), edge=.003, rounds=1)
    for x in (-.045, .045):
        box("iron_forged", (.014, .040, .13), (x, BEAM_Y, BEAM_Z - .02), edge=.002, rounds=1)
        box("iron_forged", (.014, .040, .28), (x * .85, BEAM_Y, RAM_Z + .12), edge=.002, rounds=1)
    tube("bronze", (0, BEAM_Y - .05, RAM_Z), (0, BEAM_Y + .05, RAM_Z), .048, .029, 16)
    rod("steel", (-.06, BEAM_Y, BEAM_Z), (.06, BEAM_Y, BEAM_Z), .014, 10, 0)
    d = V((0, math.cos(tilt), math.sin(tilt)))
    p = V((0, BEAM_Y, BEAM_Z))
    with whole("fire_beam", p, oven="beam"):
        forged([p - d * BEAM_OUT, p, p + d * BEAM_IN], (1, 0, 0), .062, .028)
        rod("steel", p - d * BEAM_OUT + V((.02, 0, 0)), p - d * BEAM_OUT + V((-.29, 0, 0)), .011, 10, 0)
        rod("steel", p + d * BEAM_IN + V((-.03, 0, 0)), p + d * BEAM_IN + V((.03, 0, 0)), .011, 10, 0)


def make():
    shafts()
    for s in (-1, 1):
        frame_(s)
    oven_drive()
    thrift()
