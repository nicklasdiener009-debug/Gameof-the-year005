"""The simple shapes of the hearth for greater distances, see far.py. Metres; x east, y north, z up."""
import math

from mathutils import Matrix

pi = math.pi
AXIS = -.15                                 # the furnace stands at y -0.15
OCTAGON = pi / 8                            # its corners lie at 22.5 degrees and every 45 from there
SLOPE = 1.407                               # rise of the roof over its run
EAVE, HALF, TOP = 4.735, 1.475, .49         # roof: height of the eaves, half its width there and at the top
GABLE, VERGE = .82, -2.135                  # half width of the hoist gable, its southern edge
RIDGE = EAVE + GABLE * SLOPE
CEILING = .17                               # from the slates straight down to the underside of the rafters
POSTS = ((-1.45, -1.95), (1.45, -1.95), (1.75, 1.05), (-1.75, 1.05))
WHEEL = (0, 1.55, 1.80)

# Nodes that stay by themselves in level 1: triangles they may have, below zero for one outline round all of it, 0 for
# drawn by hand below or left out.
OWN = {"mould_wheel": 1150, "crank": 750, "bellows_south_plate": 130, "bellows_north_plate": 130, "bellows_south_pleats": 0, "bellows_north_pleats": 0,
       **{f"bar_{i}": -12 for i in range(6)}, **{f"bucket_{i}": -22 for i in range(1, 12)}, **{f"ore_{i}": 0 for i in range(1, 7)}, "stream": 0}
MARKS = {"fire_1": "fire_1", "fire_2": "fire_2", "fire_3": "fire_3", "smoke_1": "smoke_1", "light_dial": "light_1", "light_lantern": "light_2"}
POINTS = {"port_belt_in_1": ((0, -2.5, 1), {}), "way_in_1_1": ((0, -2.22, 1), {"wait": True}), "way_in_1_2": ((0, -1.62, .62), {"at": .1}),     # under the ore in the boot
          "port_belt_out_1": ((0, 2.5, 1), {}), "way_out_1_1": ((0, 1.55, 1), {"at": .1, "hot": .6}),
          "port_drive": ((-3, 0, 1.5), {}), "slot_drive": ((-2.95, 0, 1.5), {}), "slot_key_part": ((1.05, -2.05, 1.65), {}),
          "slot_tool": ((0, 1.55, 2.6), {}), "slot_mount": ((2.6, .15, 1.1), {})}
INSIDE = {f"bucket_{i}": (f"ore_{i}",) for i in range(1, 7)}


STEPS = (.0025, .004, .006, .008, .010, .012)


def near(area, node, low, high, size):
    """How far the surface of a part may move in level 0. size: square metres of it that show."""
    if node == "bar_out":                               # the game draws what lies on a belt
        return None
    long, thin, middle = max(high - low), min(high - low), (low[2] + high[2]) / 2
    if size < (1.2e-4 if long < .3 else 4e-6):
        return None
    if area == "dial":                                  # the clock face of the machine, looked at closely
        most = .003 if size > 3e-3 else .0045
    elif middle > 4.7:
        most = .010
    elif middle > 2.6:
        most = .010
    else:
        most = {"furnace": .006, "frame": .008, "arcade": .012}.get(area, .012)
    if long > .06:                                      # thin bars keep their thickness
        most = min(most, max(.004 if area != "dial" else .003, thin * .6))
    return min(STEPS, key=lambda s: abs(s - most))


# ------------------------------------------------------------------------------------------------ pieces for several levels

def roof(d, under=True):
    """The hipped roof with the hoist gable on its south side, slates outside, rafters inside."""
    def shell(drop, seen):
        a, n, s = HALF, AXIS + HALF, AXIS - HALF
        z, t = EAVE - drop, EAVE + (HALF - TOP) * SLOPE - drop
        g, r = RIDGE - drop, AXIS - (HALF - GABLE)
        faces = [((a, s, z), (a, n, z), (TOP, AXIS + TOP, t), (TOP, AXIS - TOP, t)), ((-a, n, z), (-a, s, z), (-TOP, AXIS - TOP, t), (-TOP, AXIS + TOP, t)),
                 ((a, n, z), (-a, n, z), (-TOP, AXIS + TOP, t), (TOP, AXIS + TOP, t)),
                 ((-a, s, z), (-GABLE, s, z), (0, r, g), (0, AXIS - TOP, t), (-TOP, AXIS - TOP, t)), ((GABLE, s, z), (a, s, z), (TOP, AXIS - TOP, t), (0, AXIS - TOP, t), (0, r, g)),
                 ((GABLE, VERGE, z), (GABLE, s, z), (0, r, g), (0, VERGE, g)), ((-GABLE, s, z), (-GABLE, VERGE, z), (0, VERGE, g), (0, r, g))]
        for face in faces:
            d.face(*(face if seen else face[::-1]), reach=.07)
    shell(0, True)
    if under:
        shell(CEILING, False)
    e, k = EAVE, EAVE - CEILING
    a, n, s = HALF, AXIS + HALF, AXIS - HALF
    for p, q in (((a, s), (a, n)), ((a, n), (-a, n)), ((-a, n), (-a, s)), ((-a, s), (-GABLE, s)), ((GABLE, s), (a, s)), ((GABLE, VERGE), (GABLE, s)), ((-GABLE, s), (-GABLE, VERGE))):
        d.face((*p, k), (*q, k), (*q, e), (*p, e), reach=.05)
    for x in (-1, 1):                       # the gable's edge
        line = ((x * GABLE, VERGE, k), (0, VERGE, RIDGE - CEILING), (0, VERGE, RIDGE), (x * GABLE, VERGE, e))
        d.face(*(line if x < 0 else line[::-1]), reach=.05)


def head(d, sides, fine):
    """The lead from the square of the roof to the round stack, the brick neck and the lantern."""
    m, n = (0, AXIS, 0), max(sides, 4)
    turns = [(math.cos(a), math.sin(a)) for a in (2 * pi * i / n + (pi / 4 if n == 4 else 0) for i in range(n))]

    def between(t, z):                      # t: 0 square, 1 round
        out = []
        for c, s in turns:
            square = .565 / max(abs(c), abs(s))
            k = square + (.435 - square) * t
            out.append((c * k, AXIS + s * k, z))
        return out
    d.skin([between(t, z) for t, z in (((0, 6.02), (.30, 6.05), (.75, 6.10), (1, 6.175), (1, 6.26)) if fine else ((0, 6.02), (.55, 6.07), (1, 6.26)))], reach=.05, fine=1.4)
    if fine:
        d.lathe([(.41, 6.26), (.40, 6.40), (.425, 6.42), (.425, 6.515), (.37, 6.53), (.365, 6.775)], m, sides, reach=.05, deep=.4, split=(1, 4), fine=1.6)
        d.lathe([(.425, 6.775), (.42, 6.80), (.24, 6.88), (.075, 6.925), (.05, 7.0), (.0, 7.04)], m, sides, reach=.04, split=(1,))
        d.disc(.425, (0, AXIS, 6.775), sides, down=True, reach=.04)
    else:
        d.lathe([(.42, 6.26), (.42, 6.52), (.38, 6.53), (.38, 6.77)], m, sides, reach=.07, deep=.4, split=(1,), fine=1.6)
        d.lathe([(.425, 6.77), (.40, 6.82), (.06, 6.93), (0, 7.04)], m, sides, reach=.06, split=(1,))


def lamps(d, sides):
    """The cage with the glowing key part, and the lantern beside the wheel."""
    d.lathe([(.10, 1.36), (.155, 1.46), (.155, 1.83), (.17, 1.85), (.07, 1.97), (.0, 2.09)], (1.05, -2.05, 0), sides, reach=.05, deep=.2, split=(3,), fine=1.8)
    if sides > 4:
        d.lathe([(.045, 1.14), (.055, 1.17), (.05, 1.31), (.07, 1.33), (0, 1.41)], (.945, 1.93, 0), sides, reach=.03, deep=.1, split=(2,), fine=1.8)


def plinths(d):
    for x, y in POSTS:
        d.lathe([(.304, 0), (.304, .135), (.20, .26), (.115, .30)], (x, y, 0), 4, pi / 4, reach=.05)


# Where the railing runs, seen from above.
RAILS = (((-1.815, -1.205), (-1.815, -2.235), (1.975, -2.235), (1.975, -1.745)), ((1.975, -1.055), (1.975, .872)))


def railing(d, step, bar, rail=True):
    """A hand rail over bars `step` apart, each as wide as those it stands for together."""
    for run in RAILS:
        if rail:
            d.bar([(*p, 4.775) for p in run], .062, .04, (0, 0, 1), 3, reach=.03)
        for (ax, ay), (bx, by) in zip(run, run[1:]):
            long = math.hypot(bx - ax, by - ay)
            along = ((bx - ax) / long, (by - ay) / long, 0)
            if not step:                    # so far off that all bars together are one thin band
                d.bar([(ax, ay, 4.23), (bx, by, 4.23)], .13, .03, (0, 0, 1), 2, reach=.02, bake=([(ax, ay, 4.775), (bx, by, 4.775)], .05, .03))
                continue
            n = max(1, round(long / step))
            for i in range(n):
                t = (i + .5) / n
                x, y = ax + (bx - ax) * t, ay + (by - ay) * t
                d.bar([(x, y, 3.75), (x, y, 4.76)], bar, bar, along, 2, reach=.02, bake=([(ax, ay, 3.80), (ax, ay, 4.70)], .019, .019))


def tower(d, sides):
    """Iron crucible, brick shaft, string course, stack."""
    m = (0, AXIS, 0)
    d.lathe([(1.05, 2.03), (1.08, 2.13), (1.125, 2.20), (1.125, 2.29), (1.045, 2.30), (1.045, 2.375), (.985, 2.385), (.985, 2.44), (.94, 2.46), (.94, 3.28), (.87, 3.285), (.665, 4.77)], m, sides,
            pi / sides, split=(5, 7, 9), reach=.07)
    d.lathe([(.73, 4.775), (.73, 4.90), (.56, 4.945), (.495, 4.95), (.415, 6.0)], m, sides, pi / sides, split=(2,), reach=.05)


def torus(d, radius, z, pipe, sides, round_, **more):
    d.bar([(radius * math.cos(2 * pi * i / sides), AXIS + radius * math.sin(2 * pi * i / sides), z) for i in range(sides)], 2 * pipe, 2 * pipe, (0, 0, 1), round_, closed=True, **more)


def arcade(d, sides, steps):
    """Sole, eight piers and the wall with its pointed openings."""
    m = (0, AXIS, 0)
    d.lathe([(1.35, 0), (1.35, .15), (1.32, .16), (1.30, .30)], m, 8, OCTAGON, reach=.05)
    d.disc(1.30, (0, AXIS, .30), 8, OCTAGON, reach=.08)
    mid, half_angle = .945, pi / 8
    for i in range(8):
        a = OCTAGON + i * pi / 4
        at = (.95 * math.cos(a), AXIS + .95 * math.sin(a), 0)
        line = [(.176, .30), (.176, .40), (.125, .46), (.125, 1.15), (.17, 1.24), (.17, 1.345)] if steps > 2 else [(.15, .30), (.13, .5), (.13, 1.15), (.16, 1.345)]
        d.lathe(line, at, sides, a, reach=.06, fine=1.0 if steps > 2 else .8)
    # A side of the wall is drawn with t along it from -1 to 1 and r, the distance of its corners from the axis.
    wide, spring, bend = .2786 + .04, 1.345, .53
    out = bend - wide
    arch = [(-bend * math.cos(q) + out, spring + bend * math.sin(q)) for q in (math.acos(out / bend) * i / steps for i in range(steps + 1))]
    arch += [(-x, z) for x, z in arch[-2::-1]]
    for i in range(8):
        a = i * pi / 4
        ahead, side = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))

        def spot(x, z, face):
            return (ahead[0] * face + side[0] * x, AXIS + ahead[1] * face + side[1] * x, z)
        for face, turned in ((mid + .02, False), (.80, True)):
            half = face * math.tan(half_angle)
            low = [(-half, spring)] + arch + [(half, spring)]
            high = [(x, 2.06) for x, _ in low]
            # x runs to the left when seen from the axis, to the right from outside
            rings = [[spot(*p, face) for p in low], [spot(*p, face) for p in high]]
            if turned:
                rings = rings[::-1]
            d.skin(rings, closed=False, reach=.05)
        d.skin([[spot(x, z, .80) for x, z in arch], [spot(x, z, mid + .02) for x, z in arch]], closed=False, reach=.05)


def floor(d):
    """The platform round the lift's opening."""
    low, high = 3.705, 3.752
    for a, b, c, e, leave in ((-1.86, 2.02, -2.28, -1.9, ""), (-1.86, -.40, -1.9, -1.27, "ns"), (.53, 2.02, -1.9, -1.27, "ns"), (-1.86, 2.02, -1.27, -1.165, "s"), (1.03, 2.02, -1.165, .92, "s")):
        d.box((a, c, low), (b, e, high), leave, reach=.03)


def pleats(d, side, sides, folds, node=True):
    """The leather between the boards of a bellows."""
    low, high = (.48, 1.82) if side < 0 else (.48, 2.03)
    d.node = ("bellows_south_pleats" if side < 0 else "bellows_north_pleats") if node else ""
    if folds:
        line = [(.275 if i % 2 == 0 else .345, low + (high - low) * i / (2 * folds)) for i in range(2 * folds + 1)]
    else:
        line = [(.315, low), (.315, high)]
    d.lathe(line, (-2.15, side * .75, 0), sides, reach=.06)
    d.node = ""


def ring(d, middle, radius, wide, high, axis, sides, bars=4, **more):
    """A flat ring round x or y: wide along the axis."""
    def at(a):
        x, y = radius * math.cos(a), radius * math.sin(a)
        return (middle[0], middle[1] + x, middle[2] + y) if axis == "x" else (middle[0] + x, middle[1], middle[2] + y)
    line = [at(2 * pi * i / sides) for i in range(sides)]
    d.bar(line if axis == "x" else line[::-1], wide, high, (1, 0, 0) if axis == "x" else (0, 1, 0), bars, closed=True, **more)


def chains(d, wide):
    """The two chains of the lift and those that drive it, as flat bars."""
    for x in (-.26, .26):
        d.bar([(x, -1.70, .50), (x, -1.70, 4.55)], wide, wide, (1, 0, 0), 3, reach=.02)
        d.bar([(x, -1.335, .55), (x, -1.44, 3.95)], wide, wide, (1, 0, 0), 3, reach=.02)
    d.bar([(.47, -1.71, 1.5), (.47, -1.68, 4.55)], wide, wide, (1, 0, 0), 3, reach=.02)
    d.bar([(.47, -1.45, 1.5), (.47, -1.30, 4.55)], wide, wide, (1, 0, 0), 3, reach=.02)
    for z in (1.29, 1.71):
        d.bar([(.62, -1.57, z), (.62, 0, z)], wide, wide, (1, 0, 0), 3, reach=.02)


# ------------------------------------------------------------------------------------------------ the levels

def one(d):
    roof(d)
    head(d, 16, True)
    tower(d, 16)
    torus(d, 1.10, 3.28, .085, 20, 6, reach=.02)
    arcade(d, 8, 4)
    floor(d)
    d.lathe([(.36, .30), (.47, .44), (.40, .45), (0, .52)], (0, AXIS, 0), 10, reach=.06, split=(1,))        # coals in the ash pan
    lamps(d, 8)
    d.node = "crank"
    ring(d, (-2.585, 0, 2.35), .605, .046, .080, "x", 28, 4, reach=.02)
    d.node = ""
    pleats(d, -1, 12, 9)
    pleats(d, 1, 12, 9)
    chains(d, .024)


def two(d):
    roof(d)
    head(d, 8, False)
    m = (0, AXIS, 0)
    d.lathe([(1.07, 2.03), (1.125, 2.20), (1.10, 2.30), (.95, 2.42), (.95, 3.28), (.87, 3.285), (.665, 4.77)], m, 10, split=(3, 4), reach=.09)
    d.lathe([(.73, 4.775), (.73, 4.90), (.50, 4.95), (.415, 6.0)], m, 8, split=(1,), reach=.08)
    torus(d, 1.10, 3.28, .08, 10, 3, reach=.03)
    arcade(d, 5, 2)
    floor(d)
    d.lathe([(.36, .30), (.47, .46), (0, .50)], m, 6, reach=.08, split=(1,))
    pleats(d, -1, 8, 0, False)
    pleats(d, 1, 8, 0, False)
    wheel(d, 12)
    lamps(d, 5)
    plinths(d)
    railing(d, .34, .042)
    d.face((-GABLE, VERGE + .1, EAVE - .1), (GABLE, VERGE + .1, EAVE - .1), (0, VERGE + .1, RIDGE - .15), reach=.06, deep=2)
    ring(d, (-2.585, 0, 2.35), .605, .045, .08, "x", 12, 3, reach=.02)
    for i in range(3):
        a = pi * i / 3 + .2
        p = (.6 * math.cos(a), .6 * math.sin(a))
        d.bar([(-2.585, -p[0], 2.35 - p[1]), (-2.585, *(p[0], 2.35 + p[1]))], .03, .05, (1, 0, 0), 3, reach=.02)
    chains(d, .03)
    boot(d)


def wheel(d, count):
    """The mould wheel: its moulds as one broad ring of blocks, spokes and hub between two rims."""
    x, y, z = WHEEL
    for i in range(count):
        a = 2 * pi * i / count
        c, s = math.cos(a), math.sin(a)
        d.bar([(x + c * .565, y - .25, z + s * .565), (x + c * .565, y + .25, z + s * .565)], .10, .17, (c, 0, s), 4, ends=True, reach=.04)
    for a in range(6):
        c, s = .5 * math.cos(pi * (a + .5) / 6), .5 * math.sin(pi * (a + .5) / 6)
        if a % 2:
            for q in (y - .215, y + .215):
                d.bar([(x - c, q, z - s), (x + c, q, z + s)], .03, .10, (0, 1, 0), 3, reach=.03)


def boot(d):
    """The ore box at the foot of the lift and its lowest part."""
    d.skin([[(x, y, z) for x, y in ((-.31, s), (.31, s), (.31, n), (-.31, n))] for s, n, z in ((-1.72, -1.42, .20), (-1.94, -1.30, .80))], reach=.05)


def three(d):
    m = (0, AXIS, 0)
    top = EAVE + (HALF - TOP) * SLOPE
    c = [(HALF * a, AXIS + HALF * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    t = [(TOP * a, AXIS + TOP * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        j = (i + 1) % 4
        d.face((*c[i], EAVE), (*c[j], EAVE), (*t[j], top), (*t[i], top), reach=.1)
        d.face((*c[i], EAVE - CEILING), (*c[j], EAVE - CEILING), (*c[j], EAVE), (*c[i], EAVE), reach=.08)
    d.face(*[(*p, EAVE - CEILING) for p in c[::-1]], reach=.05)
    r = AXIS - (HALF - GABLE)
    d.face((GABLE, VERGE, EAVE), (GABLE, r - GABLE, EAVE), (0, r, RIDGE), (0, VERGE, RIDGE), reach=.1)
    d.face((-GABLE, r - GABLE, EAVE), (-GABLE, VERGE, EAVE), (0, VERGE, RIDGE), (0, r, RIDGE), reach=.1)
    d.face((-GABLE, VERGE, EAVE), (GABLE, VERGE, EAVE), (0, VERGE, RIDGE), reach=.05)
    head(d, 4, False)
    d.lathe([(1.33, 0), (1.08, .32), (1.08, 2.25), (.97, 3.28), (.70, 4.60)], m, 8, OCTAGON, reach=.10, deep=1.5, split=(1, 2, 3))
    for x, y in POSTS:
        d.bar([(x, y, 0), (x, y, 4.93)], .175, .175, (1, 0, 0), 3, reach=.04)
    for i in range(4):
        a, b = POSTS[i], POSTS[(i + 1) % 4]
        d.bar([(*a, 3.62), (*b, 3.62)], .16, .14, (0, 0, 1), 3, reach=.04)
    d.box((-1.86, -2.28, 3.70), (2.02, -1.17, 3.755), "nwe", reach=.04)
    d.box((1.03, -1.17, 3.70), (2.02, .92, 3.755), "snw", reach=.04)
    railing(d, 0, 0)
    d.bar([(2.47, -1.40, 0), (1.99, -1.40, 4.3)], .17, .05, (0, 1, 0), 2, reach=.02, bake=([(2.49, -1.61, 0), (1.98, -1.61, 4.3)], .04, .05))      # ladder
    for side, high in ((-1, 2.0), (1, 2.2)):
        d.bar([(-2.15, side * .75, .30), (-2.15, side * .75, high)], .60, .60, (1, 0, 0), 4, ends=True, reach=.10, deep=.6)
        d.bar([(-2.15, side * .75, high), (-2.15, side * .75, 3.1)], .30, .09, (0, 1, 0), 2, reach=.02, bake=([(-2.42, side * .33, .5), (-2.42, side * .33, 1.6)], .034, .046))
    d.bar([(-2.585, 0, 1.75), (-2.585, 0, 2.95)], .50, .05, (0, 1, 0), 2, reach=.03, bake=([(-2.585, -.03, 1.78), (-2.585, .03, 1.78)], .08, .05))     # the gear
    x, y, z = WHEEL
    d.lathe([(.46, -.25), (.59, -.18), (.59, .18), (.46, .25)], WHEEL, 6, turn=Matrix.Rotation(-pi / 2, 4, "X"), reach=.06, deep=.4, split=(1, 2))
    for q, down in ((.25, False), (-.25, True)):
        d.disc(.46, (x, y + q, z), 6, down=down, turn=Matrix.Rotation(-pi / 2, 4, "X"), reach=.04, deep=.4)
    d.bar([(0, -1.62, .2), (0, -1.62, 1.0)], .60, .55, (1, 0, 0), 4, reach=.10, deep=.5)
    d.bar([(0, -1.57, 1.0), (0, -1.57, 3.7)], .34, .26, (1, 0, 0), 4, reach=.20, deep=1.0)
    d.bar([(1.05, -2.05, 1.40), (1.05, -2.05, 1.95)], .27, .27, (1, 0, 0), 3, reach=.05, deep=.3, fine=2)


LEVELS = {1: (one, 12000, 1, .012), 2: (two, 2300, 3, .04), 3: (three, 0, 1, 0)}
