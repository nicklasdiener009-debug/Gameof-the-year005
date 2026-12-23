"""The shed of the forester's lodge with all that stands still in it, the drive shaft and the way out for the logs.

The way of the force: the shaft runs from west to east at height 1.5. In the west a wide pulley and a strap turn the low
crank under the saw three times as fast. In the middle two wheels and a bevel pair turn the cup that drives the rollers of
the bed as long as that stands in the south. In the east a worm turns the program wheel (crane.py) once in 24 turns.
The way of the goods: trunks wait on the rack in the south-east, hang in the crane, lie on the bed, pass the saw (saw.py)
and roll as logs down the ramp here, through the leather of the marking box, onto the belt in the north.
"""
from foresters_lodge.common import *

HALF = 4.5
BEARINGS = (-4.265, -1.81, 1.15, 2.35, 3.80, 4.265)
WEST, MIDDLE, EAST = -4.0, -1.81, .38                   # the three frames of the shed
SOUTH, NORTH = .35, 3.05
EAVES, PITCH, OVER, ENDS, COAT, HIP = 2.75, 50, .45, .42, .27, .34
TAN = math.tan(math.radians(PITCH))
RIDGE = EAVES + (NORTH - SOUTH) / 2 * TAN
MID = (SOUTH + NORTH) / 2
STRAP, BIG, SMALL = -.85, .420, .140                    # x of the strap, radii of its pulleys
GEARS, LOWER = 1.52, m.REST - m.THICK - m.ROLLER        # x of the pair of wheels, height of the shaft below
CUP = m.ROLLERS[4]                                      # x of the roller that is driven
MODULE = (SHAFT - LOWER) * 2 / 48
FLOOR = .10
BELT = .95


def make():
    floor()
    shed()
    walls()
    drive()
    ramp()
    box_()
    belt_out("belt_out_1", 0, HALF, BELT)
    tools()
    yard()
    calm()


def floor():
    paving(-4.22, .10, .10, 3.32, FLOOR, .82, border=.28)
    for y in (m.SAW - .708, m.SAW + .708):                  # stones under the arch of the saw
        stack("stone_cut", [(0, 0), (0, .16), (.018, .185), (.018, .22)], .36, .30, (EAST, y, 0), edge=.006)


# ------------------------------------------------------------------------------------------------ the shed

def shed():
    under = .150 / math.cos(math.radians(PITCH))            # from the straw straight down to the underside of the rafters
    seat = EAVES - under - .012
    for x in (WEST, MIDDLE, EAST):
        for y in (SOUTH, NORTH):
            low = FLOOR if x < 0 else 0
            post(x, y, low, seat - .15, .18, .18, stone=.20)
            band(.18, .18, .034, (x, y, seat - .20))
    for y in (SOUTH, NORTH):
        s = -1 if y == SOUTH else 1
        tie("oak", (WEST - .30, y, seat - .075), (EAST + .22, y, seat - .075), .15, .15)
        for x, ways in ((WEST, (1,)), (MIDDLE, (-1, 1)), (EAST, (-1,))):
            for w in ways:
                brace((x + w * .09, y, seat - .15), (w, 0), .80, .92, .105, .080)
    for x in (WEST, MIDDLE):                                # trusses
        tie("oak", (x, SOUTH - .20, seat + .07), (x, NORTH + .20, seat + .07), .13, .17)
        timber("oak", (x, MID, seat + .155), (x, MID, RIDGE - .20), .12, .12, .012, .10)
        for s in (-1, 1):
            a = V((x, MID + s * (NORTH - SOUTH) / 2 - s * .10, seat + .15))
            b = V((x, MID + s * .06, RIDGE - .34))
            beam("oak", a, b, .10, .13, edge=.006, rounds=1)
            line = [(MID + s * (.062 + .40 * (1 - math.cos(t))), seat + .30 + .62 * math.sin(t)) for t in (pi / 2 * i / 8 for i in range(9))]
            sweep("oak", [(x, y, z) for y, z in line], rect(.065, .080), edge=.005, rounds=1)
    for s, y in ((1, SOUTH), (-1, NORTH)):
        brace((WEST, y + s * .09, seat - .02), (0, s), .70, .80, .105, .080)
    # rafters and laths
    long = (NORTH - SOUTH) / 2 / math.cos(math.radians(PITCH)) + OVER - .10
    for s in (-1, 1):
        plane = slope_plane(MID + s * (NORTH - SOUTH) / 2, EAVES, PITCH, s)
        for i in range(9):
            x = WEST - .28 + (EAST - WEST + .56) * i / 8
            with placed(turn=plane):
                box("oak", (.065, long, .105), (x if s < 0 else -x, long / 2 - OVER + .10, -.095), edge=.006, rounds=1, grain=1)
        for i in range(8):
            y = -OVER + .16 + (long - .12) * i / 7
            with placed(turn=plane):
                box("oak", (EAST - WEST + .74, .045, .026), ((WEST + EAST) / 2 * -s, y, -.029), edge=.003, rounds=1, grain=0)
    timber("oak", (WEST - .34, MID, RIDGE - .20), (EAST + .34, MID, RIDGE - .20), .10, .14, .010, .10)
    # the eastern frame: principals, a collar over the arch of the saw, boards above it
    collar_ = 3.40
    wide = (RIDGE - .16 - collar_) / TAN
    tie("oak", (EAST, MID - wide - .06, collar_), (EAST, MID + wide + .06, collar_), .12, .15)
    for s in (-1, 1):
        a = V((EAST, MID + s * ((NORTH - SOUTH) / 2 - .06), seat + .02))
        b = V((EAST, MID + s * .05, RIDGE - .26))
        beam("oak", a, b, .13, .14, edge=.006, rounds=1)
    for x, face, z in ((EAST + .05, 1, collar_ + .075), (WEST - .06, -1, seat + .155)):
        half = (RIDGE - .13 - z) / TAN
        plane = at((x, MID, 0), turned(0, 0, pi / 2 if face > 0 else -pi / 2) @ X90)
        hole = [] if face > 0 else [arch_hole(.34, z + .30, z + .52, 0, 1.0, 6)]
        boards([(-half, z), (half, z), (0, RIDGE - .13)], plane, .028, .19, holes=hole)
        if hole:
            with placed(turn=plane):
                pointed_frame("oak", .34, .22, .045, .050, (0, z + .30, .004), steps=8, rounds=1)
                box("oak", (.46, .040, .060), (0, z + .285, .006), edge=.004, rounds=1)
    with placed(((WEST + EAST) / 2, MID, 0)):
        thatch(EAST - WEST, NORTH - SOUTH, EAVES, PITCH, OVER, ENDS, COAT, HIP, grid=.26)
    for x in (WEST - ENDS - .02, EAST + ENDS + .02):        # crossed boards hold the straw at both ends
        for s in (-1, 1):
            a, b = V((x, MID + s * .24, RIDGE + .26)), V((x, MID - s * .20, RIDGE + .76))
            beam("oak", a + V((s * .017, 0, 0)), b + V((s * .017, 0, 0)), .032, .060, edge=.006, rounds=1)
        peg((x + (.034 if x > 0 else -.034), MID, RIDGE + .515), (1 if x > 0 else -1, 0, 0), .014)


def walls():
    """Boards against the weather: half high in the west, higher behind the tools in the north."""
    w, plane = (NORTH - SOUTH) / 2 - .09, at((WEST - .02, MID, 0), turned(0, 0, -pi / 2) @ X90)
    boards([(-w, FLOOR + .05), (w, FLOOR + .05), (w, 1.12), (-w, 1.12)], plane, .030, .20)
    timber("oak", (WEST - .03, SOUTH + .09, 1.16), (WEST - .03, NORTH - .09, 1.16), .13, .08, .012, .08)
    plane = at((0, NORTH + .045, 0), turned(0, 0, pi) @ X90)
    boards([(-WEST - .09, FLOOR + .05), (-WEST - .09, 2.02), (-MIDDLE + .09, 2.02), (-MIDDLE + .09, FLOOR + .05)][::-1], plane, .030, .20, seed=9)
    for z in (.42, 1.30, 1.98):
        timber("oak", (WEST + .09, NORTH - .025, z), (MIDDLE - .09, NORTH - .025, z), .070, .085, .010, .08)


# ------------------------------------------------------------------------------------------------ the drive

def drive():
    for x in BEARINGS:
        stand(x, 0, braced=x == BEARINGS[0], sign=False)
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(HALF, BEARINGS)
        pulley("oak", BIG, .110, (STRAP, 0, 0), Y90, spokes=6, bore=.043, hub=.085)
        for s in (-1, 1):
            tube("iron_forged", (STRAP + s * .052, 0, 0), (STRAP + s * .056, 0, 0), BIG - .003, BIG - .020, 64, edge=0)
            for i in range(12):
                a = pi / 6 * i
                rivet((STRAP + s * .055, (BIG - .012) * math.sin(a), (BIG - .012) * math.cos(a)), towards((s, 0, 0)), .006)
        gear("iron_forged", 32, MODULE, .036, (GEARS, 0, 0), Y90, spokes=5, bore=.043, hub=.070)
        # the worm: two threads, one turn moves the wheel on by two of its 48 teeth
        x, pitch = m.WHEEL[0], 2 * pi * m.PITCH / 48
        r = m.WHEEL[1] - m.PITCH
        lathe("bronze", [(.042, -.170), (.060, -.170), (.066, -.164), (.066, .164), (.060, .170), (.042, .170), (.042, -.170)], (x, 0, 0), Y90, sides=36)
        tooth = [(-.017, -.006), (-.008, .036), (.008, .036), (.017, -.006)]
        for k in range(2):
            turns, n = 2.35, 96
            points = []
            for i in range(n + 1):
                a = 2 * pi * turns * (i / n - .5)
                along, slim = x + 2 * pitch * a / (2 * pi), min(1, 8 * i / n + .15, 8 * (1 - i / n) + .15)
                for u, h in tooth:
                    q, b = r - .012 + (h if h < 0 else h * slim), a + pi * k
                    points.append((along + u, q * math.cos(b), q * math.sin(b)))
            faces = [(3, 2, 1, 0), tuple(range(4 * n, 4 * n + 4))] + [(4 * i + q, 4 * i + (q + 1) % 4, 4 * i + 4 + (q + 1) % 4, 4 * i + 4 + q) for i in range(n) for q in range(4)]
            mesh = raw(points, faces)
            shape = bmesh.new()
            shape.from_mesh(mesh)
            bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
            shape.to_mesh(mesh)
            shape.free()
            coarse(finish(mesh, "bronze", None, .002, rounds=1))
        for s in (-1, 1):
            collar(x + s * .188, 0, 0, (1, 0, 0), .046, .030, .015)
    # the strap to the crank
    a, b = V((0, SHAFT)), V((m.SAW, m.CRANK))
    way = b - a
    base, lean = math.atan2(way.y, way.x), math.acos((BIG - SMALL) / way.length)
    line = [a + V((math.cos(t), math.sin(t))) * (BIG + .0035) for t in (base + lean + (2 * pi - 2 * lean) * i / 40 for i in range(41))]
    line += [b + V((math.cos(t), math.sin(t))) * (SMALL + .0035) for t in (base - lean + 2 * lean * i / 18 for i in range(19))]
    sweep("leather", [(STRAP, y, z) for y, z in line], rect(.080, .007), closed=True, edge=0)
    with moving("crank", (0, m.SAW, m.CRANK), spin="x", ratio=-m.FAST):
        lathe("iron_forged", [(0, -1.38), (.030, -1.38), (.030, .215), (0, .215)], turn=Y90, sides=28, edge=.002)
        pulley("iron_forged", SMALL, .095, (STRAP, 0, 0), Y90, spokes=0, bore=.029, hub=.050)
        with placed((-1.26, 0, 0), Y90):                    # flywheel
            lathe("iron_forged", [(.190, -.036), (.232, -.036), (.236, -.030), (.236, .030), (.232, .036), (.190, .036), (.190, -.036)], sides=64)
            curved_spokes(5, .040, .196, .016, bend=.5, slim=.022, wide=(.040, .050))
            lathe("iron_forged", [(.029, -.045), (.050, -.045), (.055, -.038), (.055, .038), (.050, .045), (.029, .045), (.029, -.045)], sides=24)
        # the crank: a web with a counterweight and its pin
        web = hull([(0, 0, .062), (0, m.THROW, .040)], 8)
        plate("iron_forged", web, .034, (.232, 0, 0), SIDE, edge=.004)
        fan = [(.045 * math.cos(a), .045 * math.sin(a)) for a in (pi * 1.10, pi * 1.90)] + [(.215 * math.cos(a), .215 * math.sin(a)) for a in (pi * (1.88 - .76 * i / 12) for i in range(13))]
        plate("iron_forged", fan[::-1], .034, (.232, 0, 0), SIDE, edge=.004)
        rod("steel", (.240, 0, m.THROW), (.432, 0, m.THROW), .024, 24)
        lathe("iron_forged", [(.020, 0), (.036, 0), (.036, .012), (.020, .014)], (.418, 0, m.THROW), Y90, sides=20)
        for x in (.02, -.10, -1.03, -1.15):
            collar(x, 0, 0, (1, 0, 0), .030, .020, .011)
    for x in (-.04, -1.09):
        pillow(x, m.SAW, m.CRANK, (1, 0, 0), FLOOR, .031, .11, stone=False)
        box("stone_cut", (.26, .34, .10), (x, m.SAW, FLOOR + .05), edge=.008, rounds=1)
        plate("oak", rect(.16, .28), .10, (x, m.SAW, FLOOR + .150), edge=.006)
    # the shaft below and the cup that drives the rollers
    with moving("lower_shaft", (0, 0, LOWER), spin="x", ratio=2.0):
        gear("iron_forged", 16, MODULE, .040, (GEARS, 0, 0), Y90, spokes=0, bore=.021, hub=.040, phase=pi / 16)
        lathe("iron_forged", [(0, 1.32), (.022, 1.32), (.022, 2.02), (0, 2.02)], turn=Y90, sides=20, edge=.002)
        bevel("iron_forged", 18, 18, .0075, (CUP, 0, 0), (1, 0, 0), (0, 1, 0), bore=.021, hub=.040)
    with moving("cup", (CUP, 0, LOWER), spin="y", ratio=-2.0):
        bevel("iron_forged", 18, 18, .0075, (0, 0, 0), (0, 1, 0), (1, 0, 0), gap=True, bore=.021, hub=.040)
        south = m.START - .545
        lathe("iron_forged", [(0, -.03), (.022, -.03), (.022, south - .10), (.060, south - .085), (.072, south - .07), (.078, south), (.066, south), (.050, south - .06), (0, south - .06)][1:], turn=turned(-pi / 2), sides=28)
        lathe("leather", [(.0655, south - .001), (.0500, south - .058), (.044, south - .058), (.0600, south - .001)], turn=turned(-pi / 2), sides=28)
    pillow(1.36, 0, LOWER, (1, 0, 0), 0, .023)
    pillow(1.97, 0, LOWER, (1, 0, 0), 0, .023)
    for y in (.30, .66):
        pillow(CUP, y, LOWER, (0, 1, 0), 0, .023)


# ------------------------------------------------------------------------------------------------ the way out

def ramp():
    line = [(p.x, p.y - m.THICK) for p in m.WAY[2:5]]
    line = [(2.262, line[0][1] + .006)] + line
    line = [line[0], line[2], (3.42, line[2][1])]
    for s in (-1, 1):
        x = s * .165
        with placed((x, 0, 0)):
            sweep("oak", [(0, y, z - .012 - .045) for y, z in line], rect(.060, .090), edge=.005, rounds=1)
            sweep("iron_forged", [(0, y, z - .006) for y, z in line], rect(.040, .012), edge=.002, rounds=1)
        for y in (2.52, 3.10):
            z = line[0][1] + (line[1][1] - line[0][1]) * (y - line[0][0]) / (line[1][0] - line[0][0]) - .102
            low = FLOOR if y < 3.3 else 0
            timber("oak", (s * .235, y, low), (x, y, z), .070, .070, .009, .06)
        # cheeks that keep the logs on their way
        guard = [(s * .315, y, z + .075) for y, z in line[:2]]
        timber("iron_forged", guard[0], guard[1], .010, .034, 0, edge=.002)
        for t in (.06, .5, .94):
            p = V(guard[0]).lerp(V(guard[1]), t)
            sweep("iron_forged", bent([p + V((s * .006, 0, 0)), p + V((s * .006, 0, -.155)), p + V((-s * .150, 0, -.155))], .030, 4), rect(.028, .008), edge=.0015)
    for y in (2.52, 3.10):
        z = .52
        timber("oak", (-.21, y, z), (.21, y, z), .055, .075, .008, .06)


def box_():
    """The marking box over the beginning of the belt. In it a hammer strikes the forester's leaf into every log."""
    y0, y1, wide, low, spring = 3.44, 4.02, .960, .0, 1.300
    top = tip(wide - .10, spring, .80)
    for y in (y0, y1):
        with placed((0, y, 0), X90):
            pointed_frame("oak", wide - .10, spring, .070, .070, sharp=.80, steps=10, edge=.006, rounds=1)
        for s in (-1, 1):
            stack("stone_cut", [(0, 0), (0, .06), (.012, .08)], .15, .15, (s * (wide / 2 - .015), y, 0), rounds=1)
    line = outward([(-(wide - .10) / 2, .98)] + pointed(wide - .10, spring, 10, .80) + [((wide - .10) / 2, .98)], .076)
    half = len(line) // 2
    for side in (line[:half + 1], line[half:]):             # boards on the arches, along the way
        run = [0]
        for a, b in zip(side, side[1:]):
            run.append(run[-1] + math.dist(a, b))
        n = 7
        spot = lambda d: next(V(a).lerp(V(b), (d - u) / (w - u)) for a, b, u, w in zip(side, side[1:], run, run[1:]) if d <= w + 1e-9)
        for i in range(n):
            a, b = spot(run[-1] * i / n + .002), spot(run[-1] * (i + 1) / n - .002)
            d = (b - a).normalized()
            q = (a + b) / 2 + V((-d.y, d.x)) * .012
            box("oak", ((b - a).length, y1 - y0 + .14, .024), (q.x, (y0 + y1) / 2, q.y), turned(0, -math.atan2(d.y, d.x), 0), edge=.004, rounds=1, grain=1)
    for y in (y0 + .045, y1 - .045):                        # leather over both openings
        count = 9
        for i in range(count):
            w = .84 / count
            x = -.42 + w * (i + .5)
            high = 1.30 + (tip(wide - .10, 0, .80)) * (1 - (abs(x) / .43) ** 1.5) - .01
            d = dice().uniform(-.012, .012)
            path = [(x + d * t, y + (i % 2) * .008 + .010 * math.sin(3 * t + i), high - (high - 1.035) * t) for t in (q / 5 for q in range(6))]
            sweep("leather", path, rect(w * .94, .006), edge=0)
    # the forester's sign: an oak leaf of bronze above the southern opening
    with placed((0, y0 - .037, top + .02), X90):
        leaf("bronze", .17, .008)
    for s in (-1, 1):
        timber("oak", (s * .47, y0, .62), (s * .47, y1, .62), .050, .070, .008, .06)


def leaf(surface, long, thick, edge=.0015):
    """A lobed oak leaf in x, y, its stalk at the bottom, its middle at 0."""
    half = [(.012, -.50), (.030, -.36), (.13, -.31), (.17, -.22), (.10, -.15), (.21, -.10), (.25, .00), (.13, .06), (.22, .13), (.22, .23), (.11, .26), (.14, .35), (.09, .44), (0, .50)]
    line = [(x * long, y * long) for x, y in half] + [(-x * long, y * long) for x, y in half[-2::-1]]
    return plate(surface, line, thick, edge=edge, rounds=1)


# ------------------------------------------------------------------------------------------------ what lies and hangs about

def axe(long=.78, head=.19):
    """A felling axe, its helve along y from 0, the edge to -x at its end."""
    with placed():
        path = [(.012 * math.sin(3.0 * t) * (1 - t), long * t, 0) for t in (i / 12 for i in range(13))]
        sweep("oak", path, [(.017 * math.cos(a), .011 * math.sin(a)) for a in (2 * pi * i / 10 for i in range(10))], edge=0)
        blade_ = [(.035, -.028), (.035, .028), (-.030, .026), (-.085, .046), (-head * .72, .088), (-head * .76, .02), (-head * .74, -.06), (-.085, -.024), (-.030, -.026)]
        plate("iron_forged", blade_[::-1], .026, (0, long - .045, 0), edge=.007)
        plate("steel", [(-head * .72, .088), (-head * .79, .092), (-head * .85, .015), (-head * .80, -.068), (-head * .74, -.06), (-head * .76, .02)][::-1], .006, (0, long - .045, 0), edge=.002)


def tools():
    y = NORTH - .062
    # the long saw for two, on two hooks
    with placed((-2.90, y - .02, 1.62), X90):
        n, long = 44, 1.50
        low = lambda x: -.050 - .050 * (1 - (2 * x / long) ** 2)
        teeth = [p for i in range(n) for p in ((-long / 2 + long * i / n, low(-long / 2 + long * i / n)), (-long / 2 + long * (i + .5) / n, low(-long / 2 + long * (i + .5) / n) - .024))]
        plate("steel", teeth + [(long / 2, -.050), (long / 2, .040), (-long / 2, .040)], .004, edge=0)
        for s in (-1, 1):
            plate("iron_forged", [(s * (long / 2 - .05), -.035), (s * (long / 2 + .035), -.020), (s * (long / 2 + .035), .020), (s * (long / 2 - .05), .030)][::s], .009, edge=.002)
            lathe("oak", [(0, 0), (.014, .004), (.019, .05), (.015, .11), (.019, .20), (.013, .235), (0, .240)], (s * (long / 2 + .030), -.030, 0), turned(-pi / 2), sides=14)
            sweep("iron_forged", bent([(s * .45, .035, -.03), (s * .45, .035, .02), (s * .45, .062, .02)], .010, 3), .005, round_=0)
    for i, x in enumerate((-3.62, -3.42)):
        with placed((x, y - .015, .78 + .03 * i), X90 @ turned(0, 0, .03 - .05 * i)):
            axe(.72 + .05 * i, .19 - .03 * i)
        for s in (-1, 1):
            rod("iron_forged", (x + s * .026, NORTH - .01, 1.345), (x + s * .026, NORTH - .13, 1.355), .006, 8)
    # a hook lever for turning trunks
    with placed((-2.12, y - .02, .55), X90):
        lathe("oak", [(0, 0), (.017, .004), (.022, .10), (.024, .7), (.021, 1.2), (.016, 1.30), (0, 1.302)], turn=turned(-pi / 2), sides=14)
        lathe("iron_forged", [(.019, 1.16), (.026, 1.165), (.023, 1.27), (.010, 1.36), (0, 1.40)], turn=turned(-pi / 2), sides=14)
        sweep("iron_forged", bent([(.024, 1.02, 0), (.13, 1.06, 0), (.16, 1.22, 0), (.085, 1.32, 0)], .05, 6), rect(.018, .010), edge=.002)
    rod("iron_forged", (-2.12, NORTH - .01, 1.40), (-2.05, NORTH - .12, 1.41), .006, 8)
    # split wood along the northern wall
    d = random.Random(5)
    for row in range(3):
        for i in range(10 - row):
            billet((-3.72 + .165 * i + .082 * row, 2.72, FLOOR + .02 + .135 * row), .46, .085, d.random() * 6, d)
    for x in (-3.83, -2.05):
        timber("oak", (x, 2.56, FLOOR), (x, 2.56, .72), .055, .055, .008, .05)
    grindstone()
    # block with an axe in it
    with placed((-2.95, 1.10, FLOOR)):
        trunk_end(.27, .46, 3)
        with placed((.02, -.02, .455), turned(0, .12, .9) @ turned(math.radians(118))):
            with placed((0, -.70, 0)):
                axe(.72, .20)
    for i, (x, y_, a) in enumerate(((-2.45, .86, .3), (-3.42, .92, 2.1), (-2.62, 1.46, 1.2))):
        with placed((x, y_, FLOOR + .06), turned(0, 0, a)):
            billet((0, 0, 0), .40, .080, a * 3, d)


def billet(place, long, r, roll, d):
    """A split quarter of a log, along y."""
    with placed(place, X90 @ turned(0, 0, roll)):
        arc = [(r * 1.5 * math.cos(a) - r * .6, r * 1.5 * math.sin(a) - r * .6) for a in (pi / 2 * i / 5 for i in range(6))]
        plate("oak", [(-r * .6, -r * .6)] + arc, long, edge=.003, rounds=1, grain=2)
        rim = [(x * 1.01 + .004, y * 1.01 + .004) for x, y in arc] + [(x * .97, y * .97) for x, y in arc[::-1]]
        plate("bark", rim, long * .995, edge=0, grain=2)


def trunk_end(r, high, seed):
    """An upright block: bark round it, sawn wood on top."""
    d = random.Random(seed)
    k = [1 + d.uniform(-.035, .035) for _ in range(20)]
    ring = lambda q, z: [(r * q * k[i] * math.cos(2 * pi * i / 20), r * q * k[i] * math.sin(2 * pi * i / 20), z) for i in range(20)]
    rows = [ring(1.05, 0), ring(1.0, high * .3), ring(1.0, high - .012), ring(.965, high)]
    finish(raw([p for w in rows for p in w], [(i * 20 + q, i * 20 + (q + 1) % 20, i * 20 + 20 + (q + 1) % 20, i * 20 + 20 + q) for i in range(3) for q in range(20)]), "bark", None, 0, grain=2)
    finish(raw(ring(.966, high), [tuple(range(20))]), "oak", None, 0)


def grindstone():
    """A grindstone in its trough, for axes and saws."""
    with placed((-3.15, -1.55, 0), turned(0, 0, .25)):
        for s in (-1, 1):
            for t in (-1, 1):
                timber("oak", (t * .40, s * .20, 0), (t * .30, s * .15, .66), .065, .065, .009, .06)
            timber("oak", (-.42, s * .15, .66), (.42, s * .15, .66), .070, .080, .010, .07)
            plate("iron_forged", [(-.05, 0), (.05, 0), (.03, .05), (-.03, .05)], .040, (0, s * .15, .70), X90, holes=[circle(.013, 14, (0, .026))], edge=.003)
        for t in (-1, 1):
            timber("oak", (t * .365, -.16, .30), (t * .365, .16, .30), .045, .060, .007, .05)
        lathe("stone_cut", [(.014, -.048), (.285, -.048), (.292, -.042), (.292, .042), (.285, .048), (.014, .048)], (0, 0, .726), X90, sides=48)
        rod("iron_forged", (0, -.27, .726), (0, .24, .726), .013, 14)
        for s in (-1, 1):
            lathe("iron_forged", [(.012, 0), (.055, 0), (.050, .012), (.012, .016)], (0, s * .048, .726), towards((0, s, 0)), sides=20)
        sweep("iron_forged", bent([(0, -.262, .726), (.0, -.275, .60), (.0, -.36, .585)], .02, 4), rect(.022, .014), edge=.002)
        lathe("oak", [(0, 0), (.014, .004), (.019, .05), (.016, .10), (0, .105)], (0, -.32, .588), X90, sides=12)
        # trough
        for s in (-1, 1):
            box("oak", (.60, .020, .15), (0, s * .085, .455), edge=.003, rounds=1)
            box("oak", (.020, .15, .15), (s * .30, 0, .455), edge=.003, rounds=1)
            timber("iron_forged", (s * .20, s * .098, .37), (s * .20, s * .098, .64), .030, .008, 0)
        box("oak", (.60, .17, .020), (0, 0, .385), edge=.003, rounds=1)


def yard():
    logs_between_stakes()
    saplings()


def logs_between_stakes():
    """Thin poles that wait for the cooper, between stakes, in the south-west."""
    d = random.Random(12)
    x0, y0 = -1.70, -2.75
    for t in (-.75, .75):
        timber("oak", (x0 + t, y0 - .56, .05), (x0 + t, y0 + .56, .05), .10, .10, .012, .08)
        for s in (-1, 1):
            timber("oak", (x0 + t, y0 + s * .50, .10), (x0 + t, y0 + s * .50, .80), .060, .060, .010, .06)
    r = .075
    for row in range(4):
        for i in range(6 - row % 2):
            y, z = y0 + (i - (5 - row % 2) / 2) * .156, .10 + r + row * .134
            k, long = r * d.uniform(.90, 1.0), 2.05 + d.uniform(-.06, .06)
            pole((x0 + d.uniform(-.05, .05), y, z), long, k, d)


def pole(place, long, r, d):
    with placed(place, Y90 @ turned(0, 0, d.random() * 6)):
        n = 9
        lathe("bark", [(r * d.uniform(.96, 1.04) * (1 - .10 * i / 5), -long / 2 + long * i / 5) for i in range(6)], sides=n)
        for s, q in ((-1, 1.0), (1, .90)):
            finish(raw([(r * q * math.cos(2 * pi * i / n) * 1.0, r * q * math.sin(2 * pi * i / n), s * (long / 2 - .001)) for i in range(n)], [tuple(range(n))[::s]]), "oak", None, 0)


BED = (1.05, 4.32, 2.92, 4.30)                          # the saplings' plot: x and y


def saplings():
    """Young oaks behind a woven hurdle, each tied to its stake; they still carry last year's leaves."""
    d = random.Random(21)
    x0, x1, y0, y1 = BED
    # soil under bark mulch, a little higher in the middle
    nx, ny = 14, 7
    points = [(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, .03 if i in (0, nx) or j in (0, ny) else .11 + d.uniform(-.02, .02)) for i in range(nx + 1) for j in range(ny + 1)]
    coarse(finish(raw(points, [(i * (ny + 1) + j, (i + 1) * (ny + 1) + j, (i + 1) * (ny + 1) + j + 1, i * (ny + 1) + j + 1) for i in range(nx) for j in range(ny)]), "bark", None, 0))
    for a, b in (((x0, y0), (x1, y0)), ((x0, y1), (x0, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1))):
        hurdle(a, b, .50 if a[1] == b[1] == y0 or a[0] == b[0] else .42, d)
    for i in range(6):
        for j in range(2):
            x, y = x0 + .34 + (x1 - x0 - .68) * (i + .25 * j) / 5.25, y0 + .38 + .62 * j
            sapling(x, y, d.uniform(1.15, 1.75), d)


def hurdle(a, b, high, d):
    a, b = V((*a, 0)), V((*b, 0))
    long = (b - a).length
    way = (b - a) / long
    side = V((-way.y, way.x, 0))
    n = max(2, round(long / .27))
    for i in range(n + 1):
        p = a + way * long * i / n
        lathe("bark", [(.017, 0), (.016, high + .05), (.004, high + .10), (0, high + .10)], p, sides=7)
    rows = round(high / .042)
    for r in range(rows):
        z = .03 + (high - .03) * (r + .5) / rows
        line = [a + way * long * i / (2 * n) + side * (.021 * math.cos(pi * (i / 2 + r)) if i % 2 == 0 else 0) + V((0, 0, z + d.uniform(-.004, .004))) for i in range(2 * n + 1)]
        coarse(sweep("bark", line, [(-.009, -.019), (.010, -.017), (.013, .003), (.005, .020), (-.010, .017)], edge=0))


def sapling(x, y, high, d):
    lean = V((d.uniform(-.05, .05), d.uniform(-.05, .05), 0))
    stem = [V((x, y, .08)) + lean * t * t + V((.012 * math.sin(5 * t + x), .012 * math.cos(4 * t), high * t)) for t in (i / 7 for i in range(8))]
    drawn("bark", stem, circle(.013, 6), lambda t: 1 - .72 * t)
    rod("oak", (x + .055, y, .04), (x + .055, y, high * .62), .011, 8, edge=.003)
    sweep("leather", [(x + .027 + .043 * math.cos(a), y + .020 * math.sin(a), high * .52 + .08) for a in (2 * pi * i / 10 for i in range(10))], rect(.004, .018), closed=True)
    shapes = []
    for i in range(6 + round(high * 3)):
        t = .40 + .60 * (i + d.random()) / (6 + high * 3)
        k = min(6, int(t * 7))
        p = stem[k].lerp(stem[k + 1], t * 7 - k)
        a = 2.4 * i + d.random()
        out = V((math.cos(a), math.sin(a), d.uniform(.5, 1.1))).normalized() * (.30 * (1.15 - t) + .06)
        coarse(drawn("bark", [p, p + out * .5 + V((0, 0, .01)), p + out], circle(.005, 4), lambda u: 1 - .5 * u))
        for q in (.45, .75, 1.0):
            for s in (-1, 1):
                way = (out.normalized() + V((-out.y, out.x, 0)).normalized() * s * .9 + V((0, 0, d.uniform(-.5, .2)))).normalized()
                shapes.append(at(p + out * q, towards(way, d.random() * 3)))
    half = [(0, 0), (.020, .020), (.014, .032), (.030, .052), (.020, .064), (.024, .080), (0, .100)]
    line = half + [(-px, z) for px, z in half[-2:0:-1]]
    points, faces = [], []
    for s in shapes:                                        # both sides of a folded leaf
        big, k = d.uniform(.8, 1.15), len(points)
        points += [s @ V((px * big, abs(px) * .5 * big, z * big)) for px, z in line]
        mid = [0, 6]
        faces += [tuple(k + q for q in range(0, 7)), tuple(k + q for q in (6, 7, 8, 9, 10, 11, 0))]
    both = len(points)
    coarse(sheet("leather", points + points, faces + [tuple(both + q for q in f[::-1]) for f in faces]))
