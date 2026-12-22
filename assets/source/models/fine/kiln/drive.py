"""The way of the force. From the west shaft (z 1.5, y 0, -1) a pair of 36-tooth wheels hands it down to the low shaft (z .55, right
under the middle of the kiln, +1), an equal pair in the east hands it up again (-1). On the low shaft sit the pinion of the
turning floor (12 on 144) and, west of the wall, a bevel pair of 30 to 30 teeth; its upright shaft (-1) turns the cam ring
(12 on 288). The wheels lean by 14.7 degrees, because the low shaft lies .25 further north than the high ones.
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
        bevel("bronze", 30, 30, M, (-UPRIGHT, 0, 0), (1, 0, 0), (0, 0, 1), bore=.044, hub=.060)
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
        bars = [LOW - .115, SHAFT - .115] + ([.975, 2.14] if s < 0 else [2.14])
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


def upright():
    r = .016
    with moving("upright_shaft", (-UPRIGHT, YC, LOW), spin="z", ratio=-1.0):
        lathe("iron_forged", [(0, .072), (r, .072), (r, RING_Z + .030 - LOW), (r - .003, RING_Z + .034 - LOW), (0, RING_Z + .034 - LOW)], sides=16)
        bevel("bronze", 30, 30, M, (0, 0, 0), (0, 0, 1), (1, 0, 0), gap=True, bore=r, hub=.034)
        with placed((0, 0, RING_Z - LOW)):
            m = 2 * RING / 288
            gear("bronze", 12, m, .046, spokes=0, bore=r, hub=.036, phase=pi / 12)
        collar(0, 0, .975 + .034 - LOW, (0, 0, 1), r, .016, .011)
        collar(0, 0, 2.14 + .034 - LOW, (0, 0, 1), r, .016, .011)
    for z in (.975, 2.14):
        small_bearing((-UPRIGHT, YC, z), (0, 0, 1))
        forged([(-FRAME - .034, YC, z), (-FRAME + .060, YC, z), (-UPRIGHT - .032, YC, z)], (0, 0, 1), .028, .018)
        wedge((-FRAME - .027, YC, z), (0, -1, 0), (0, 0, 1), .070, .014, .007)


def make():
    shafts()
    for s in (-1, 1):
        frame_(s)
    upright()
