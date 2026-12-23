"""What turns: the lifted shaft with the striking wheel, the train up to the count wheel over the arch, and the fly in the
lantern. Ratios for a turn of the drive: upper shaft +1, upright -1, level arbor -1, count wheel +1/3 (12 : 36), cross
arbor +3 (36 : 12), fly -6 (24 : 12). Four blows a turn, twelve to a round of the count wheel, a turn and a half of the
fly to a blow.

Changed from DESIGN.md: the count wheel stands over the arch like the face of a tower clock, not beside it.
"""
from mill.const import *
from mill.light import lighten
from mill import work
from workshops.portal import lifted_shaft, upper_bearing
from workshops.shared import *
from hearth.dial import curve
from hearth.drive import YZ, box, gear, hull, lathe, nail, nut, plate, rivet, tube

B = .0088                                        # module of the bevel wheels
A = FLY_Y                                        # where the arbor turns off to the fly
FLY_Z = 7.02
BEGIN = 0.0


def carried():
    work.striking_wheel()
    bevel("bronze", 24, 24, B, (TRAIN_X, 0, 0), (1, 0, 0), (0, 0, 1), bore=.044, hub=.066)
    for x, y in ((-ARMS, 0), (ARMS, 0)):
        for s in (-1, 1):
            collar(x + s * .078, 0, 0, (1, 0, 0), .046, .030, .015)


def shaft(a, b, r=.018, marks=()):
    rod("iron_forged", a, b, r, 14, .002)


def arm(place, foot, way, z_low=.42):
    """A forged bracket from the tower's front to an eye: a bar with half an arch and a scroll below it."""
    p, f = V(place), V(foot)
    d = (p - f)
    d.z = 0
    long, d = d.length, d.normalized()
    side = d.cross(V((0, 0, 1)))
    turn = Matrix((d, V((0, 0, 1)), side)).transposed().to_4x4()
    with placed(f, turn):
        leaf = [(-.022, -z_low), (0, -z_low - .045), (.022, -z_low), (.026, -z_low + .06), (.026, .06), (.022, .11), (0, .155), (-.022, .11), (-.026, .06), (-.026, -z_low + .06)]
        plate("iron_forged", leaf, .009, (.0045, 0, 0), Matrix(((0, 0, 1, 0), (0, 1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1))), edge=.002)
        for z in (.09, -.03, -z_low + .03):
            nail((.009, z, 0), towards((1, 0, 0)), .022)
        forged([(.006, 0, 0), (long * .5, 0, 0), (long - .034, 0, 0)], (0, 0, 1), .030, .016)
        arc = [(.012 + (long - .10) * (1 - math.cos(t)), -z_low + .07 + (z_low - .08) * math.sin(t), 0) for t in (pi / 2 * i / 12 for i in range(13))]
        forged(arc, (0, 0, 1), .022, lambda t: .015 - .004 * t)
        ring_ = min(.36 * z_low, .30 * long) * .5
        mx, mz = .012 + (long - .10) * .20 + ring_ * .55, -ring_ - .010
        tube("iron_forged", (mx + ring_ * .1, mz, -.007), (mx + ring_ * .1, mz, .007), ring_, ring_ - .009, 24, .001)


def upright():
    """From the upper shaft up to the level arbor."""
    x = TRAIN_X
    with moving("upright", (x, 0, HIGH), spin="z", ratio=-1.0):
        bevel("bronze", 24, 24, B, (0, 0, 0), (0, 0, 1), (1, 0, 0), gap=True, bore=.018)
        shaft((0, 0, .066), (0, 0, COUNT_Z - HIGH - .066))
        bevel("bronze", 24, 24, B, (0, 0, COUNT_Z - HIGH), (0, 0, -1), (0, 1, 0), bore=.018)
        for z in (.290, 1.18):
            collar(0, 0, z - .040, (0, 0, 1), .018, .020, .010)
        mid = .80
        lathe("iron_forged", [(.017, mid - .05), (.024, mid - .04), (.030, mid), (.024, mid + .04), (.017, mid + .05)], sides=20)
    for z in (HIGH + .290, HIGH + 1.18):
        small_bearing((x, 0, z), (0, 0, 1), .0185, 1.25)
        arm((x, 0, z), (x, FACE, z), None, .34 if z < 4 else .30)


def arbor():
    """Level, through the front of the tower: the pinion drives the count wheel, the bevel wheel behind the fly's cross arbor."""
    x = TRAIN_X
    with moving("arbor", (x, 0, COUNT_Z), spin="y", ratio=-1.0):
        bevel("bronze", 24, 24, B, (0, 0, 0), (0, 1, 0), (0, 0, -1), gap=True, bore=.018)
        shaft((0, .066, 0), (0, A - .02, 0))
        gear("bronze", 12, MODULE, .050, (0, COUNT_Y, 0), X90, spokes=6, bore=.018, hub=.040, rim=.040)
        bevel("bronze", 36, 12, B, (0, A, 0), (0, -1, 0), (-1, 0, 0), bore=.018)
        collar(0, .275, 0, (0, 1, 0), .018, .020, .010)
        collar(0, FACE - .035, 0, (0, 1, 0), .018, .020, .010)
    for y in (.235, FACE - .008, 1.55):
        small_bearing((x, y, COUNT_Z), (0, 1, 0), .0185, 1.15)
    # the outer eye hangs on two bars from the corner post, clear of the pinion and of the count wheel
    eye, foot = V((x, .235, COUNT_Z)), V((1.075, FACE, COUNT_Z))
    side_ = V((0, 0, 1))
    forged([eye + V((.040, 0, 0)), eye + V((.140, 0, 0)), eye + V((.225, .025, 0)), eye + V((.268, .100, 0)), V((foot.x, .52, foot.z)), foot], side_, drawn(.032, 1.3), .013)
    top = foot + V((0, 0, .34))
    low = eye + V((.030, 0, .034))
    sweep("iron_forged", [low, low.lerp(top, .12), low.lerp(top, .5) + V((0, 0, .010)), low.lerp(top, .92), top], .0085, round_=0)
    for q in (foot, top):
        plate("iron_forged", [(0, -.07), (.020, -.045), (.022, 0), (.020, .045), (0, .07), (-.020, .045), (-.022, 0), (-.020, -.045)], .010, q + V((0, -.005, 0)), X90, edge=.002)
        for z in (-.042, .042):
            nail(q + V((0, -.010, z)), X90, .018)


def count_wheel():
    """Brass, r .60: 36 teeth outside; on a ring before it the edge with twelve notches; twelve pointed lights within."""
    with moving("count_wheel", (0, COUNT_Y, COUNT_Z), spin="y", ratio=1 / 3):
        with placed((0, 0, 0), X90):
            m, r = MODULE, 18 * MODULE
            holes = []
            r0, r1, w = .150, .432, .150
            bud = pointed(w, 0, 7, .9)
            top = tip(w, 0, .9)
            for i in range(12):
                t = 2 * pi * (i + .5) / 12
                shape = [(r0, -.020), *[(r1 - top + z, p) for p, z in bud], (r0, .020)]
                holes.append([(p * math.cos(t) - q * math.sin(t), p * math.sin(t) + q * math.cos(t)) for p, q in shape])
            outline = []
            for i in range(36):
                for f, q in ((-.62, r - 1.25 * m), (-.50, r - .3 * m), (-.36, r + .45 * m), (-.22, r + m), (.22, r + m), (.36, r + .45 * m), (.50, r - .3 * m), (.62, r - 1.25 * m)):
                    a = 2 * pi * i / 36 + pi / 36 + pi / 36 * f
                    outline.append((q * math.cos(a), q * math.sin(a)))
            plate("brass", outline, .030, holes=holes, edge=.0025)
            # the notched ring before it, on the south
            n = 12 * 20
            ring_ = [(edge(a) * math.cos(a), edge(a) * math.sin(a)) for a in (2 * pi * i / n for i in range(n))]
            plate("iron_forged", ring_, .020, (0, 0, .026), holes=[circle(.434, 72)], edge=.0015)
            for i in range(12):
                a = 2 * pi * (i + .78) / 12
                rivet((.452 * math.cos(a), .452 * math.sin(a), .036), None, .0085, "brass")
            # raised arches round the lights, hub with a small rose
            for i in range(12):
                t = 2 * pi * (i + .5) / 12
                bud2 = outward(pointed(w, 0, 7, .9), .007)
                line = [(r0 + .015, -.030), *[(r1 - top + z, p) for p, z in bud2], (r0 + .015, .030)]
                sweep("brass", [(p * math.cos(t) - q * math.sin(t), p * math.sin(t) + q * math.cos(t), .016) for p, q in line], rect(.007, .007), edge=0)
            lathe("brass", [(.018, -.030), (.075, -.030), (.080, -.024), (.128, -.016), (.128, .017), (.120, .022), (.105, .022), (.098, .028), (.060, .030), (.052, .046), (.034, .050), (.018, .050)], sides=48)
            for i in range(12):
                a = 2 * pi * (i + .5) / 12
                rivet((.112 * math.cos(a), .112 * math.sin(a), .022), None, .007, "iron_forged")
    # the stub it turns on, wedged before the hub
    with placed((0, 0, COUNT_Z)):
        rod("steel", (0, COUNT_Y - .072, 0), (0, FACE + .02, 0), .0175, 16, .002)
        lathe("iron_forged", [(.0170, 0), (.036, 0), (.036, .008), (.0170, .012)], (0, COUNT_Y - .051, 0), X90, sides=20)
        wedge((0, COUNT_Y - .067, 0), (0, 0, -1), (0, 1, 0), .062, .014, .006)
        lathe("iron_forged", [(.0170, .0), (.075, .0), (.075, .008), (.045, .018), (.032, .060), (.026, FACE - COUNT_Y - .032), (.0170, FACE - COUNT_Y - .032)], (0, FACE, 0), X90, sides=32)
        for i in range(4):
            a = pi / 4 + pi / 2 * i
            nail((.062 * math.cos(a), FACE - .008, .062 * math.sin(a)), X90, .014)


def count_lever():
    """Falls into each notch: a lever with a round nose, its tail with a small weight."""
    ax, az = LEVER
    y = COUNT_Y - .026
    nx, nz = NOTCH_R * math.cos(NOSE_A), COUNT_Z + NOTCH_R * math.sin(NOSE_A)
    turn = lambda T: 2 * pi * (T / 3 + BEGIN)
    first = lever(0, turn)
    with moving("count_lever", (ax, y, az), turned(0, -first), lifts="lever", begin=BEGIN):
        n = V((nx - ax, 0, nz - az))
        d = n.normalized()
        up = V((-d.z, 0, d.x))
        def spot(a, b):
            return (n * a + up * b)
        with placed((0, 0, 0), X90):
            p = [(spot(a, b).x, spot(a, b).z) for a, b in ((0, .024), (.30, .034), (.62, .040), (.86, .030), (.985, .012), (.985, -.012), (.93, -.010), (.84, .008), (.62, .018), (.30, .014), (0, -.024))]
            t = V((-.150, .040))
            plate("iron_forged", p + [(t.x, t.y - .008), (t.x, t.y + .010)], .012, edge=.002)
            lathe("steel", [(0, -.012), (NOSE_R, -.012), (NOSE_R, .012), (0, .012)], (n.x, n.z, 0), sides=16)
            lathe("iron_forged", [(.0085, -.016), (.022, -.016), (.022, .016), (.0085, .016)], sides=20)
            lathe("brass", [(0, -.052), (.016, -.046), (.030, -.026), (.034, 0), (.030, .020), (.012, .034), (.010, .046), (0, .048)], (t.x, t.y, 0), turned(-pi / 2), sides=24)
    rod("steel", (ax, y - .030, az), (ax, FACE + .01, az), .0085, 12, .001)
    lathe("iron_forged", [(.0085, 0), (.040, 0), (.040, .007), (.020, .014), (.015, FACE - y - .020), (.0085, FACE - y - .020)], (ax, FACE, az), X90, sides=20)
    wedge((ax, y - .024, az), (0, 0, -1), (0, 1, 0), .036, .008, .004)


def fly():
    """Two iron wings on an upright arbor in the lantern; they brake the train by the air they stir."""
    x = TRAIN_X
    with moving("cross_arbor", (x, A, COUNT_Z), spin="x", ratio=3.0):
        bevel("bronze", 12, 36, B, (0, 0, 0), (-1, 0, 0), (0, -1, 0), gap=True, bore=.014)
        shaft((-.13, 0, 0), (-x + .05, 0, 0), .014)
        bevel("bronze", 24, 12, B, (-x, 0, 0), (1, 0, 0), (0, 0, 1), bore=.014)
    small_bearing((x - .40, A, COUNT_Z), (1, 0, 0), .0145, 1.0)
    with moving("fly", (0, A, COUNT_Z), spin="z", ratio=-6.0):
        bevel("bronze", 12, 24, B, (0, 0, 0), (0, 0, 1), (1, 0, 0), gap=True, bore=.014)
        h = FLY_Z - COUNT_Z
        shaft((0, 0, .10), (0, 0, h + .24), .014)
        lathe("iron_forged", [(.013, h - .055), (.030, h - .050), (.034, h - .040), (.034, h + .040), (.030, h + .050), (.013, h + .055)], sides=24)
        for s in (-1, 1):
            for z in (-.028, .028):
                forged([(s * .028, 0, h + z), (s * .10, 0, h + z), (s * .275, 0, h + z * 1.6)], (0, 1, 0), .014, .008)
            wing = [(.085, -.105), (.225, -.125), (.283, -.100), (.296, 0), (.283, .100), (.225, .125), (.085, .105), (.070, .060), (.070, -.060)]
            with placed((0, 0, h), turned(0, 0, 0 if s > 0 else pi) @ X90 @ turned(.20)):
                plate("brass", wing, .004, (0, 0, .009), edge=.0012)
                for p in (.10, .25):
                    for q in (-.032, .032):
                        rivet((p, q, .011), None, .007)
    small_bearing((0, A, 5.42), (0, 0, 1), .0145, 1.1)
    small_bearing((0, A, FLY_Z + .20), (0, 0, 1), .0145, 1.1)


def make():
    lifted_shaft(3.5, HIGH, PORTAL, (-ARMS, ARMS), carried)
    upright()
    arbor()
    count_wheel()
    count_lever()
    fly()
    lighten()
