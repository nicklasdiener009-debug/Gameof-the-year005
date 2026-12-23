"""The bell: cast bronze, 2.2 m across the mouth, on a carved headstock with a full wheel; it swings round an axle that
runs north at z 7.15.

The profile is that of a true bell, measured in the thickness of its sound bow (a thirteenth of the mouth): the lip, the
thick sound bow where hammer and clapper strike, the waist that runs up slim, the shoulder, the crown with six loops
that hold it in the headstock. Fine raised lines part the zones; round the shoulder runs a frieze of 24 pointed arches,
below it the waist stays quiet. Places in here are seen from the axle: the crown lies at -.14, the mouth at -1.84.

Here everything rests, as in the states ready and felted; the nodes that swing are in ringing.py. The rope hangs from the north side of the wheel: with it the team sets the bell swinging.
"""
from parts.shared import *
from alarm_bell.light import each, gear, rivet
from alarm_bell.frame import AXLE, HIGH
from alarm_bell.light import slim

R = 1.10
CROWN, MOUTH = -.14, -1.84
OUTER = [(1.066, 0), (1.090, .012), (1.100, .040), (1.0985, .085), (1.083, .150), (1.043, .235), (.985, .330), (.918, .440), (.852, .565), (.795, .705), (.750, .860), (.716, 1.030), (.692, 1.200), (.674, 1.360),
         (.655, 1.480), (.622, 1.575), (.565, 1.640), (.480, 1.680), (.360, 1.697), (0, 1.700)]       # radius, height over the mouth
INNER = [(0, 1.585), (.44, 1.575), (.535, 1.530), (.585, 1.450), (.612, 1.320), (.640, 1.150), (.668, .980), (.705, .800), (.752, .640), (.802, .500), (.850, .380), (.888, .280), (.916, .190), (.958, .100), (1.010, .035), (1.045, .006), (1.066, 0)]
WHEEL_R, WHEEL_Y = 1.18, 1.15             # the rope hangs outside the reach of the lip (1.10)
ROPE_X = -(WHEEL_R - .012)


def smooth(line, steps=3):
    """A finer line through the same points."""
    out = []
    for i in range(len(line) - 1):
        p = [V(line[max(0, min(len(line) - 1, i + k))]) for k in (-1, 0, 1, 2)]
        for s in range(steps):
            t = s / steps
            out.append(tuple(.5 * ((2 * p[1]) + (p[2] - p[0]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t * t + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * t ** 3)))
    return out + [line[-1]]


SKIN = smooth(OUTER, 3)


def radius(h):
    """Outside of the bell at height h over the mouth."""
    for (r0, z0), (r1, z1) in zip(SKIN[3:], SKIN[4:]):
        if z0 <= h <= z1:
            return r0 + (r1 - r0) * (h - z0) / max(1e-6, z1 - z0)
    return SKIN[3][0]


def line_round(h, big, sides=64):
    """A raised line cast round the bell."""
    r = radius(h)
    lathe("bronze", [(r - .004, -big * 1.2)] + [(r - .002 + big * math.cos(t), big * math.sin(t)) for t in (pi * (q / 4 - .5) for q in range(5))] + [(r - .004, big * 1.2)], (0, 0, MOUTH + h), sides=sides)


def on_skin(a, h, proud=.001):
    r = radius(h) + proud
    return V((r * math.sin(a), -r * math.cos(a), MOUTH + h))


def frieze():
    """24 pointed arches with a slim shaft between them and a small lily of three leaves in each."""
    count, low, spring = 24, 1.095, 1.215
    r = radius(1.2)
    pitch = 2 * pi / count
    wide = pitch * r * .84
    arch = [(-wide / 2, low)] + pointed(wide, spring, 6) + [(wide / 2, low)]
    many_path = [on_skin(x / r, z, .002) for x, z in arch]
    each("arch", lambda: sweep("bronze", many_path, .0068, round_=0), [turned(0, 0, i * pitch) for i in range(count)])
    shaft = [on_skin(pitch / 2, z, .002) for z in (low, low + .06, spring + .035, spring + .085)]
    each("shaft", lambda: sweep("bronze", shaft, .0075, round_=0), [turned(0, 0, i * pitch) for i in range(count)])
    for lean_ in (-1, 0, 1):
        tip_ = (lean_ * .030, .115 if not lean_ else .085)
        leaf = [(0, .012), (tip_[0] * .55 + .010, tip_[1] * .55 + .006 * abs(lean_)), tip_, (tip_[0] * .55 - .010, tip_[1] * .55 + .006 * abs(lean_))]
        slope = math.atan2(radius(1.1) - radius(1.25), .15)
        here = at(on_skin(0, 1.115, .001), turned(pi / 2 - slope))
        each(f"leaf{lean_}", lambda: plate("bronze", leaf, .012, edge=.002, rounds=1), [turned(0, 0, i * pitch) @ here for i in range(count)])


def rosettes():
    """Twelve small gears cast round the lower waist, one for each hour."""
    h = .565
    slope = math.atan2(radius(h - .05) - radius(h + .05), .10)
    star = [(r * math.cos(b), r * math.sin(b)) for i in range(12) for f, r in ((-.30, .030), (-.17, .039), (.17, .039), (.30, .030)) for b in (2 * pi * (i + f) / 12,)]
    here = at(on_skin(0, h, .001), turned(pi / 2 - slope))
    each("star", lambda: plate("bronze", star, .014, holes=[circle(.017, 16)], edge=.0015, rounds=1), [turned(0, 0, i * pi / 6) @ here for i in range(12)])


def cast():
    shell = [(r, MOUTH + z) for r, z in SKIN] + [(r, MOUTH + z) for r, z in smooth(INNER, 1)]
    lathe("bronze", flat(shell) + [shell[0]], sides=80)
    for h, big in ((.250, .0075), (.285, .012), (.320, .0075), (.500, .006), (.630, .006), (1.040, .0065), (1.066, .011), (1.092, .0065), (1.345, .0065), (1.372, .011), (1.399, .0065), (1.520, .008)):
        line_round(h, big)
    frieze()
    rosettes()
    # head plate and the six loops of the crown, that go up into the headstock
    lathe("bronze", [(0, CROWN - .01), (.30, CROWN - .01), (.30, CROWN + .018), (.285, CROWN + .030), (0, CROWN + .030)], sides=48, edge=.003)
    for i in range(6):
        a = i * pi / 3 + pi / 6
        c = V((math.cos(a), math.sin(a), 0))
        loop = [c * r + V((0, 0, CROWN + z)) for r, z in ((.250, .01), (.268, .07), (.262, .135), (.215, .185), (.150, .19), (.105, .15), (.090, .08))]
        drawn("bronze", loop, [(-.034, -.026), (.034, -.026), (.040, 0), (.034, .026), (-.034, .026), (-.040, 0)], lambda t: 1 - .18 * math.sin(pi * t))
    lathe("bronze", [(0, CROWN), (.075, CROWN), (.066, CROWN + .18), (0, CROWN + .18)], sides=20)


def headstock():
    """One balk of oak with a carved belly, straps of steel round it down to the crown, forged gudgeons in its ends."""
    top = []
    long = 1.17
    for i in range(17):
        t = -1 + 2 * i / 16
        top.append((t * long, .075 + .175 * max(0, math.cos(t * pi / 2)) ** .8 + (.03 if abs(t) < .07 else 0)))
    low = [(long, -.085), (.80, -.085), (.74, -.060), (.60, -.050), (.50, -.030), (.42, .032), (-.42, .032), (-.50, -.030), (-.60, -.050), (-.74, -.060), (-.80, -.085), (-long, -.085)]
    plate("oak_dark", flat(low[::-1] + top[::-1])[::-1], .30, (0, 0, 0), SIDE, edge=.014, grain=0)
    for y in (-1.02, -.80, .80):                        # hoops
        h = .075 + .175 * max(0, math.cos(y / long * pi / 2)) ** .8
        z0, z1 = -.092, h + .010
        for s in (-1, 1):
            box("steel", (.009, .060, z1 - z0), (s * .1545, y, (z0 + z1) / 2), edge=.002, rounds=1)
        box("steel", (.318, .060, .009), (0, y, z0), edge=.002, rounds=1)
        box("steel", (.318, .060, .009), (0, y, z1), turned(-.17 * (1 if y > 0 else -1)), edge=.002, rounds=1)
    for y in (-.27, .27):                               # straps that hold the crown, drawn tight with nuts on a plate above
        z = .075 + .175 * max(0, math.cos(y / long * pi / 2)) ** .8
        for s in (-1, 1):
            box("steel", (.012, .070, z - CROWN + .02), (s * .158, y, (z + CROWN) / 2), edge=.003, rounds=1)
            rod("steel", (s * .158, y, z), (s * .158, y, z + .075), .014, 12)
            nut((s * .158, y, z + .030), size=.045)
            for q in (-.05, .06):
                rivet((s * .164, y, q), towards((s, 0, 0)), .012)
        box("steel", (.40, .090, .016), (0, y, z + .018), edge=.003, rounds=1)
        box("bronze", (.36, .078, .026), (0, y, CROWN + .045), edge=.005, rounds=1)
    for s in (-1, 1):                                   # a gilded gear carved in on both flanks
        gear("gold", 24, .0085, .016, (s * .156, 0, .115), Y90, spokes=6, bore=.018, hub=.030, rim=.014)
        sweep("gold", [(s * .152, y, .045 + .165 * max(0, math.cos(y / long * pi / 2)) ** .8) for y in (-.95 + 1.9 * i / 20 for i in range(21))], .006, round_=0)
        # gudgeon: a square root in the wood, a turned neck that lies in the bearing
        box("steel", (.10, .16, .10), (0, s * 1.20, 0), edge=.006)
        rod("steel", (0, s * 1.26, 0), (0, s * 1.545, 0), .045, 32)
        lathe("steel", [(.045, 0), (.075, 0), (.075, .020), (.045, .026)], (0, s * 1.262, 0), towards((0, s, 0)), sides=32)
        lathe("gold", [(0, 0), (.036, 0), (.030, .014), (.012, .022), (0, .024)], (0, s * 1.545, 0), towards((0, s, 0)), sides=24)


def wheel():
    """A full wheel: a rim of oak with a groove for the rope between two rings of steel, held by twelve pointed arches."""
    r = WHEEL_R
    with placed((0, WHEEL_Y, 0), X90):
        for i in range(6):                              # six felloes
            a, b = i * pi / 3 + .003, (i + 1) * pi / 3 - .003
            lathe("oak", [(r - .095, -.030), (r + .012, -.030), (r + .012, -.019), (r - .018, -.010), (r - .018, .010), (r + .012, .019), (r + .012, .030), (r - .095, .030), (r - .095, -.030)], sides=16, start=a, end=b, edge=.003, rounds=1)
        for s in (-1, 1):
            tube("steel", (0, 0, s * .0315 - .003), (0, 0, s * .0315 + .003), r - .008, r - .046, 96, edge=.0015)
            for i in range(12):
                a = (i + .5) * pi / 6
                rivet(((r - .027) * math.cos(a), (r - .027) * math.sin(a), s * .0345), None if s > 0 else turned(pi), .011)
        for i in range(12):                             # spokes: slim, they fork into two halves of a pointed arch at the rim
            with placed((0, 0, 0), turned(0, 0, i * pi / 6)):
                drawn("oak", [(0, y, 0) for y in (.13, .40, .72)], rect(.050, .042), lambda t: 1.15 - .30 * t, edge=.004, rounds=1)
                for s in (-1, 1):
                    path = [(0, .66, 0), (s * .010, .72, 0), (s * .045, .82, 0), (s * .105, .92, 0), (s * .185, 1.015, 0), (s * .262, 1.062, 0)]
                    drawn("oak", path, rect(.030, .036), lambda t: 1.0 - .25 * t, edge=.003, rounds=1)
                box("gold", (.056, .030, .050), (0, .735, 0), edge=.006, rounds=1)
        for s in (-1, 1):
            lathe("steel", [(.17, 0), (.215, 0), (.215, .007), (.17, .007), (.17, 0)], (0, 0, s * .026 - (.007 if s < 0 else 0)), sides=48, edge=.0015)
            gear("gold", 24, .0108, .010, (0, 0, s * .034), spokes=0, bore=.10, hub=.1149)
    for s in (-1, 1):                                   # cheeks that hold the wheel on the headstock
        box("oak_dark", (.050, .05, .36), (s * .176, WHEEL_Y, .0), edge=.006)


def clapper(felt=False, drop=0.0):
    """Seen from its own pin, .30 below the axle. Ball .20 across at the height of the sound bow, flight below it."""
    z = MOUTH + .30 + .115                              # the ball's middle
    sweep("iron_forged", [(.045 * math.sin(t), 0, -.045 + .045 * math.cos(t)) for t in (2 * pi * i / 20 for i in range(20))], .017, closed=True, round_=1)
    drawn("iron_forged", [(0, 0, q) for q in (-.085, -.30, -.70, -1.05, z + .08)], circle(.034, 12), lambda t: .72 + .45 * t)
    lathe("iron_forged", [(0, z - .30), (.030, z - .295), (.040, z - .26), (.030, z - .20), (.034, z - .13), (.070, z - .095), (.098, z - .045), (.105, z), (.098, z + .045), (.070, z + .090), (.038, z + .125), (0, z + .13)], sides=32)
    if felt:                                            # wrapped in leather and wool, tied with cord
        lathe("leather", [(0, z - .165), (.060, z - .160), (.105, z - .125), (.150, z - .070), (.163, z - .010), (.160, z + .045), (.130, z + .105), (.075, z + .165), (.048, z + .215), (.062, z + .250), (.055, z + .262), (.030, z + .240)], sides=28)
        for q, r in ((-.060, .156), (.0, .1645), (.060, .155), (.185, .066), (.198, .064)):
            sweep("rope", [(r * math.cos(t), r * math.sin(t), z + q + .010 * math.sin(3 * t + q * 40)) for t in (2 * pi * i / 28 for i in range(28))], .0085, closed=True, round_=1)
        for a in (.3, 1.9, 3.6, 5.1):
            sweep("rope", [((r + .004) * math.cos(a + d), (r + .004) * math.sin(a + d), z + q) for r, q, d in ((.066, .19, 0), (.130, .105, .1), (.160, .045, .15), (.163, -.010, .2), (.150, -.070, .3), (.105, -.125, .4))], .0075, round_=0)


def hanger():
    """Loop inside the bell from which the clapper hangs."""
    sweep("iron_forged", [(0, -.050, -.20), (0, -.050, -.29), (0, -.030, -.325), (0, 0, -.338), (0, .030, -.325), (0, .050, -.29), (0, .050, -.20)], .016, round_=1)


def bearing():
    """Bronze shells in a forged block on the beam, with an oil cup; the cap is held by two wedges."""
    y = -HIGH
    z = AXLE - .115
    plate("iron_forged", [(-.27, 0), (.27, 0), (.27, .030), (.14, .042), (.105, .10), (.105, .170), (-.105, .170), (-.105, .10), (-.14, .042), (-.27, .030)], .13, (0, y, z), X90, holes=[circle(.060, 28, (0, .115))], edge=.005)
    tube("bronze", (0, y - .078, AXLE), (0, y + .078, AXLE), .062, .0455, 32)
    plate("steel", [(-.115, .166), (.115, .166), (.115, .186), (.05, .205), (0, .232), (-.05, .205), (-.115, .186)], .11, (0, y, z), X90, edge=.004)
    for s in (-1, 1):
        nut((s * .085, y, z + .180), size=.034)
        nut((s * .215, y, z + .032), size=.040)
    lathe("brass", [(0, .225), (.012, .225), (.012, .245), (.028, .262), (.030, .295), (.024, .298), (0, .298)], (0, y, z), sides=20)
    lathe("brass", [(.031, 0), (.031, .006), (.015, .018), (.006, .022), (.008, .032), (0, .034)], (0, y, z + .298), sides=20)


def rope_run(low, high, radius_=.0125):
    """Straight hanging rope in the plane of the wheel."""
    sweep("rope", [(ROPE_X, WHEEL_Y, z) for z in (high, (high + low) / 2, low)], radius_, round_=0)


def rope_end():
    """The part that goes up and down, with the woollen grip and a loop. Its middle is the end at z 1.60."""
    sweep("rope", [(0, 0, z) for z in (3.05, 1.6, .30)], .0120, round_=0)
    lathe("leather", [(.014, .55), (.030, .57), (.036, .70), (.034, .95), (.037, 1.10), (.030, 1.24), (.014, 1.26)], sides=16)
    for z in (.60, .74, .90, 1.05, 1.20):
        lathe("rope", [(.030, z - .012), (.043, z), (.030, z + .012)], sides=16)
    sweep("rope", [(0, 0, .32), (.035, 0, .20), (.045, 0, .09), (.020, 0, .01), (-.018, 0, .015), (-.040, 0, .10), (-.030, 0, .21), (0, 0, .33)], .0115, round_=0)
    lathe("rope", [(.012, .28), (.026, .29), (.026, .36), (.012, .37)], sides=12)


@slim()
def make():
    for turn in (Matrix(), turned(0, 0, pi)):
        with placed((0, 0, 0), turn):
            bearing()
    rope_run(3.30, AXLE)
    hanging("", state="ready felted", states="ready ringing felted")
    with moving("clapper", (0, 0, AXLE - .30), state="ready"):
        clapper()


def hanging(name, **extras):
    """The bell with its headstock and wheel, and the end of its rope."""
    with moving("bell" + name, (0, 0, AXLE), **extras):
        cast()
        headstock()
        wheel()
        hanger()
    extras.pop("states", None)
    with moving("bell_rope" + name, (ROPE_X, WHEEL_Y, 1.65), **extras):
        rope_end()
