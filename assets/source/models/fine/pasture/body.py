"""The hall and the byre: oak frames on stones, each a pointed arch under its rafters, one coat of thatch over both.

The hall is open to the south, west and east, so that wheel, hooks and belt can be seen; boards close only its gables and the
north. The byre has stalls, a manger and a hay rack for the animals, open to the yard in the south.
"""
from pasture.shape import *

BAND = .11


def make():
    hall_roof()
    byre_roof()
    for y in FRAMES:
        frame(y, HALL, HALL_EAVES)
    with byre():
        for y in STALLS:
            frame(y, BYRE, BYRE_EAVES)
    long_timbers()
    floors()
    gables()
    stalls()
    lamps()
    eight()


def byre():
    """Inside, y runs east along the byre's middle and x south."""
    return placed((0, BYRE_Y, 0), turned(0, 0, -pi / 2))


# ------------------------------------------------------------------------------------------------ roofs

def trimmed(things, planes, all_of=False):
    """Cuts flat sheets. planes: (point, normal), what lies on the side of the normal goes; all_of: only what lies on that side
    of every plane."""
    for thing in things:
        turn, shape = thing.matrix_world.copy(), bmesh.new()
        shape.from_mesh(thing.data)
        shape.transform(turn)
        for point, normal in planes:
            bmesh.ops.bisect_plane(shape, geom=shape.verts[:] + shape.edges[:] + shape.faces[:], dist=1e-5, plane_co=point, plane_no=normal)
        rule = all if all_of else any
        gone = [f for f in shape.faces if rule((f.calc_center_median() - V(p)).dot(V(n)) > 0 for p, n in planes)]
        bmesh.ops.delete(shape, geom=gone, context="FACES")
        shape.transform(turn.inverted())
        shape.to_mesh(thing.data)
        shape.free()


HALF_COAT = STRAW / COS * .5


def slope(side):
    """The middle of the hall's coat (east 1, west -1), then of the byre's (south "s", north "n"): a point, the way up out of it."""
    if side in (1, -1):
        return V((side * HALL, 0, HALL_EAVES + HALF_COAT)), V((side * TAN, 0, 1)).normalized()
    s = -1 if side == "s" else 1
    return V((0, BYRE_Y + s * BYRE, BYRE_EAVES + HALF_COAT)), V((0, s * TAN, 1)).normalized()


def hall_roof():
    first = len(parts)
    middle = sum(HALL_Y) / 2
    with placed((0, middle, 0), turned(0, 0, pi / 2)):
        thatch(HALL_Y[1] - HALL_Y[0], 2 * HALL, HALL_EAVES, PITCH, over=OVER, thick=STRAW, ends=.34, seed=5)
    # it stops where the byre's roof joins it
    trimmed([t for t, _ in parts[first:]], [(p, -n) for p, n in (slope("s"), slope("n"))] + [(V((.3, 0, 0)), V((1, 0, 0)))], all_of=True)
    for side in (-1, 1):
        for y in rows_of(HALL_Y[0] - .24, HALL_Y[1] + .24, .58):
            joined_ = side > 0 and BYRE_Y - BYRE < y < BYRE_Y + BYRE
            rafter((side * HALL, y), (-side, 0), HALL, HALL_EAVES, 0 if joined_ else OVER - .10)
        for k in range(7):
            h = HALL / COS * k / 6.4 + .10
            if side < 0:
                lath((side * HALL, 0), (-side, 0), HALL_EAVES, h, *(v + d for v, d in zip(HALL_Y, (-.32, .32))), "y")
            else:
                end = BYRE_Y - BYRE + max(0, HALL_EAVES + h * COS * TAN - BYRE_EAVES) / TAN
                lath((side * HALL, 0), (-side, 0), HALL_EAVES, h, HALL_Y[0] - .32, min(end, BYRE_Y), "y")
                lath((side * HALL, 0), (-side, 0), HALL_EAVES, h, max(2 * BYRE_Y - end, BYRE_Y), HALL_Y[1] + .32, "y")


def byre_roof():
    first = len(parts)
    x0, x1 = .30, BYRE_X[1]
    with placed(((x0 + x1) / 2, BYRE_Y, 0)):
        thatch(x1 - x0, 2 * BYRE, BYRE_EAVES, PITCH, over=OVER - .05, thick=STRAW, ends=.30, seed=8)
    p, n = slope(1)
    trimmed([t for t, _ in parts[first:]], [(p, -n), (V((.02, 0, 0)), V((-1, 0, 0)))])
    for s in (-1, 1):
        for x in rows_of(2.45, x1 + .20, .58):
            rafter((x, BYRE_Y + s * BYRE), (0, -s), BYRE, BYRE_EAVES, OVER - .15)
        for k in range(6):
            h = BYRE / COS * k / 5.4 + .10
            start = HALL - (BYRE_EAVES + h * COS * TAN - HALL_EAVES) / TAN
            lath((0, BYRE_Y + s * BYRE), (0, -s), BYRE_EAVES, h, start + .10, x1 + .28, "x")
        # the timber in the valley
        top = BYRE_EAVES + BYRE * TAN - .16
        beam("oak", (HALL - .08, BYRE_Y + s * (BYRE - .28), HALL_EAVES - .16), (HALL - (top - HALL_EAVES) / TAN - .16, BYRE_Y + s * .05, top - .13), .09, .13, edge=.005, rounds=1)


def rafter(foot, inward, half, eaves, over):
    """A split pole from beyond the eave to the ridge; its upper side carries the laths."""
    low = -.028 - .045
    a = V((foot[0], foot[1], eaves)) + V((-inward[0] * over * COS, -inward[1] * over * COS, -over * COS * TAN))
    b = V((foot[0] + inward[0] * half, foot[1] + inward[1] * half, eaves + half * TAN))
    off = V((-inward[0] * TAN, -inward[1] * TAN, 1)).normalized() * low
    beam("oak", a + off, b + off - (b - a).normalized() * .06, .070, .090, edge=.006, rounds=1)


def lath(foot, inward, eaves, up, a, b, along):
    p = V((foot[0] + inward[0] * up * COS, foot[1] + inward[1] * up * COS, eaves + up * COS * TAN))
    p += V((-inward[0] * TAN, -inward[1] * TAN, 1)).normalized() * -.018
    ends = [p.copy(), p.copy()]
    for e, v in zip(ends, (a, b)):
        setattr(e, along, v)
    if b - a > .2:
        beam("oak", *ends, .022, .038, edge=0, roll=0)


# ------------------------------------------------------------------------------------------------ frames

def under(half, eaves, x):
    """Middle of the principal rafters at x."""
    return eaves - .19 / COS + (half - abs(x)) * TAN


def frame(y, half, eaves):
    """Two posts, two principals, between them a pointed arch of two curved timbers, a collar on its tip, a short king post."""
    foot, wide = half - .10, .20
    top = eaves + .10 * TAN - .15 / COS                             # upper side of the wall plates
    for s in (-1, 1):
        post(s * foot, y, 0 if half == HALL else .0, top - .17, wide, stone=.30)
        a, b = (s * (half - .06), y, under(half, eaves, half - .06)), (s * .02, y, under(half, eaves, .02))
        beam("oak", a, b, .15, .12, edge=.007, rounds=1) if False else beam("oak", a, b, .12, .15, edge=.007, rounds=1)
    inner = foot - wide / 2 - BAND
    spring = eaves - 1.0
    high = under(half, eaves, 0) - .075 / COS - .60 - spring        # the arch stays close below the principals
    r = (high * high + inner * inner) / (2 * inner)
    with placed((0, y, 0), X90):
        pointed_frame_flat("oak", 2 * (inner + BAND), spring - .42, spring, BAND, .10, 0, r / (2 * inner))
    for s in (-1, 1):
        for z in (spring - .34, spring - .10):
            for t in (-1, 1):
                peg((s * (inner + BAND * .5), y + t * .05, z), (0, t, 0), .012)
    z = spring + high + BAND * .55 + .075
    x = half - (z - eaves + .19 / COS) / TAN
    beam("oak", (-x, y, z), (x, y, z), .10, .14, edge=.006, rounds=1)
    king = under(half, eaves, 0) - .02
    beam("oak", (0, y, z + .06), (0, y, king), .11, .11, edge=.006, rounds=1)
    for s in (-1, 1):
        for t in (-1, 1):
            peg((s * (x - .10), y + t * .06, z), (0, t, 0), .012)
            peg((s * foot, y + t * wide / 2, top - .30), (0, t, 0), .014)


def long_timbers():
    """Wall plates on the posts, purlins between the principals, ridge poles, braces along the walls."""
    top = HALL_EAVES + .10 * TAN - .15 / COS - .09
    for s in (-1, 1):
        x = s * (HALL - .10)
        timber("oak", (x, HALL_Y[0] - .22, top), (x, HALL_Y[1] + .22, top), .18, .18, .015, .25)
        purlin((s * 1.25, HALL_Y[0] - .22, under(HALL, HALL_EAVES, 1.25)), (s * 1.25, HALL_Y[1] + .22, under(HALL, HALL_EAVES, 1.25)))
        for y, w in ((FRAMES[0], 1), (FRAMES[1], -1), (FRAMES[2], 1), (FRAMES[3], -1)):
            if not (s > 0 and y > 4):
                brace((x, y + w * .10, top - .09), (0, w), .62, .72, .10, .075)
    purlin((0, HALL_Y[0] - .22, HALL_EAVES + HALL * TAN - .20), (0, HALL_Y[1] + .22, HALL_EAVES + HALL * TAN - .20))
    low = BYRE_EAVES + .10 * TAN - .15 / COS - .09
    for s in (-1, 1):
        y = BYRE_Y + s * (BYRE - .10)
        timber("oak", (HALL - .02, y, low), (BYRE_X[1] + .22, y, low), .18, .18, .015, .25)
        z = under(BYRE, BYRE_EAVES, 1.05)
        purlin((HALL - (z - HALL_EAVES) / TAN + .16, BYRE_Y + s * 1.05, z), (BYRE_X[1] + .20, BYRE_Y + s * 1.05, z))
        for x, w in ((STALLS[0], -1), (STALLS[0], 1), (STALLS[1], -1), (HALL, 1)):
            brace((x + w * (.10 if x != HALL else 0), y, low - .09), (w, 0), .62, .72, .10, .075)
    z = BYRE_EAVES + BYRE * TAN - .20
    purlin((HALL - (z - HALL_EAVES) / TAN + .10, BYRE_Y, z), (BYRE_X[1] + .20, BYRE_Y, z))


def purlin(a, b):
    beam("oak", a, b, .10, .13, edge=.006, rounds=1)


# ------------------------------------------------------------------------------------------------ floors, walls

def floors():
    paving(-2.20, 2.20, -2.95, 7.72, FLOOR, size=.80, border=.30)
    paving(2.21, 7.74, 3.80, 7.72, FLOOR - .02, size=.95, border=.28, seed=9)
    litter(3.0, 7.2, 5.0, 7.2, 9)


def litter(x0, x1, y0, y1, seed, count=420):
    """Straw that lies on a floor."""
    d = random.Random(seed)
    points, faces = [], []
    for _ in range(count):
        x, y, a, long = d.uniform(x0, x1), d.uniform(y0, y1), d.uniform(0, pi), d.uniform(.10, .24)
        way_, side = V((math.cos(a), math.sin(a), 0)) * long / 2, V((-math.sin(a), math.cos(a), 0)) * .005
        p, k = V((x, y, FLOOR - .02 + d.uniform(.004, .018))), len(points)
        points += [p - way_ - side, p + way_ - side, p + way_ + side, p - way_ + side, p + V((0, 0, .008))]
        faces += [(k, k + 1, k + 4), (k + 1, k + 2, k + 4), (k + 2, k + 3, k + 4), (k + 3, k, k + 4)]
    coarse(sheet("thatch", points, faces))


def gables():
    """Boards over the arch in the south, a whole wall with the belt's opening in the north, a half door in the byre's east."""
    wide, spring = HALL - .20 - BAND, HALL_EAVES - 1.0
    high = under(HALL, HALL_EAVES, 0) - .075 / COS - .60 - spring
    sharp = (high * high + wide * wide) / (2 * wide) / (2 * wide)
    with placed((0, 0, 0), turned(0, 0, -pi / 2)):                  # here x runs south
        gable(-FRAMES[0] + .092, 2 * HALL - .30, HALL_EAVES + .15 * TAN, PITCH, 1, 2.36,
              holes=[arch_hole(2 * wide, 1.2, spring, 0, sharp, 9, .05)], each=.17, thick=.026)
        gable(-FRAMES[3] - .092, 2 * HALL - .30, HALL_EAVES + .15 * TAN, PITCH, -1, .42, holes=[arch_hole(1.16, .1, 1.35, 0, 1.0, 7)], each=.17, thick=.026)
    y = FRAMES[3] + .092
    for s in (-1, 1):                                               # plinth, cut for the belt
        for i in range(2):
            a, b = .60 + .56 * i, .60 + .56 * (i + 1) - .004
            box("stone_cut", (b - a, .17, .32), (s * (a + b) / 2, y - .02, FLOOR + .16), edge=.008, rounds=1, grain=0)
    with placed((0, y + .022, 0), X90):
        pointed_frame_flat("oak", 1.36, FLOOR, 1.35, .10, .07, 0, 1.0)
    # the byre's back: two bays of boards that lie, on a plinth, each with a small pointed window
    y = BYRE_Y + BYRE - .10
    for a, b in ((HALL, STALLS[0] - .10), (STALLS[0] + .10, STALLS[1] - .10)):
        m = (a + b) / 2
        n = max(2, round((b - a) / .85))
        for i in range(n):
            box("stone_cut", ((b - a) / n - .005, .20, .34), (a + (b - a) * (i + .5) / n, y, FLOOR + .15), edge=.008, rounds=1, grain=0)
        plane = at((0, y + .02, 0), turned(0, 0, pi) @ X90)         # looks north, x runs west
        boards([(-b, .42), (-a, .42), (-a, 2.02), (-b, 2.02)], plane, .028, .175, holes=[arch_hole(.44, 1.02, 1.30, -m, 1.0, 5)], upright=False)
        with placed((m, y + .012, 0), X90):
            pointed_frame_flat("oak", .56, 1.02, 1.30, .055, .07, 0, 1.05)
        box("oak", (.62, .10, .05), (m, y + .012, 1.00), edge=.005, rounds=1)
        for x in (-.075, .075):
            box("iron_forged", (.012, .012, .62), (m + x, y + .01, 1.33), edge=0)
        for x in (a + .25, b - .25):
            box("oak", (.08, .05, 1.60), (x, y - .032, 1.22), edge=.004, rounds=1)
    # east gable of the byre
    x = STALLS[1] + .092
    gable_at = placed((0, BYRE_Y, 0))
    with gable_at:
        gable(x, 2 * BYRE - .30, BYRE_EAVES + .15 * TAN, PITCH, 1, .30, holes=[arch_hole(1.0, .0, 1.40, 0, 1.0, 7)], each=.17, thick=.026)
        with placed((x + .022, 0, 0), SIDE):
            pointed_frame_flat("oak", 1.20, FLOOR, 1.40, .10, .07, 0, 1.0)
        half_door(x + .02)


def half_door(x):
    """The lower half stands shut, with two hinges and a latch."""
    for i in range(6):
        box("oak", (.028, .158, .96), (x, -.40 + .16 * i, .62), edge=.003, rounds=1)
    for z in (.30, .94):
        box("oak", (.026, .94, .09), (x + .027, 0, z), edge=.004, rounds=1)
        plate("iron_forged", [(-.52, -.018), (.10, -.012), (.20, -.028), (.26, 0), (.20, .028), (.10, .012), (-.52, .018)], .006, (x + .043, 0, z), SIDE, edge=.001, rounds=1)
        for y in (-.42, -.22, .0):
            nail((x + .046, y, z), (1, 0, 0), .013)
    sweep("iron_forged", [(x + .02, .38, .70), (x + .07, .38, .70), (x + .07, .38, .82), (x + .02, .38, .82)], .007, round_=0)


# ------------------------------------------------------------------------------------------------ inside the byre

def stalls():
    """Three stalls between pointed partitions, along the back a manger with a rack for hay above it."""
    y1 = BYRE_Y + BYRE - .24
    for x in (3.35, STALLS[0], 6.10):
        if x != STALLS[0]:
            for y in (y1 - .02, 5.35):
                timber("oak", (x, y, FLOOR), (x, y, 1.42 if y > 6 else 1.30), .09, .09, .012, .10)
                lathe("oak", [(.050, 0), (.050, .02), (.030, .035), (.046, .070), (.030, .105), (0, .120)], (x, y, 1.42 if y > 6 else 1.30), sides=8)
        a, b = 5.40 if x != STALLS[0] else 5.35, y1 - .07
        for z, h in ((.38, .19), (.60, .19), (.82, .19)):
            box("oak", (.030, b - a, h), (x, (a + b) / 2, z), edge=.004, rounds=1, grain=1)
        # a row of small pointed openings under the top rail
        beam("oak", (x, a, 1.16), (x, b, 1.16), .05, .07, edge=.005, rounds=1)
        for y in rows_of(a + .10, b - .10, .17):
            box("oak", (.022, .030, .24), (x, y, 1.02), edge=0)
    for a, b in ((HALL + .30, 3.30), (3.40, 4.68), (4.82, 6.05), (6.15, 7.25)):
        m = (a + b) / 2
        front = [(-.02, .62), (.04, .62), (.12, .98), (.06, .98)]
        with placed((0, y1 - .42, 0)):
            plate("oak", [(-p, z) for p, z in front][::-1], b - a, (m, 0, 0), SIDE, edge=.004, rounds=1, grain=2)
        box("oak", (b - a, .42, .03), (m, y1 - .22, .63), edge=.003, rounds=1, grain=0)
        for x in (a + .06, b - .06):
            box("oak", (.05, .40, .52), (x, y1 - .22, .36), edge=.004, rounds=1, grain=2)
        # the rack: two rails and thin staves that lean out, hay behind them
        low, high = V((0, y1 - .10, 1.22)), V((0, y1 - .40, 1.74))
        for p in (low, high):
            beam("oak", p + V((a, 0, 0)), p + V((b, 0, 0)), .045, .045, edge=.004, rounds=1)
        for x in rows_of(a + .07, b - .07, .15):
            coarse(rod("oak", low + V((x, 0, 0)), high + V((x, 0, 0)), .011, 6, 0))
        hay([(a + .05, y1 - .14, 1.24), (b - .05, y1 - .14, 1.24), (b - .05, y1 - .05, 1.80), (a + .05, y1 - .05, 1.80)], .13, round(m * 10))
    # what hangs where somebody uses it: a fork and a rake on the hall's post
    for x, kind in ((5.15, "fork"), (5.50, "rake")):
        tool((x, BYRE_Y + BYRE - .30, .16), kind) if False else None


def hay(corners, deep, seed, each=.16):
    """A cushion of hay over four corners, thick in the middle, with ends that stand out."""
    d = random.Random(seed)
    a, b, c, e = (V(p) for p in corners)
    n, m = max(2, round((b - a).length / each)), max(2, round((e - a).length / each))
    out = (b - a).cross(e - a).normalized()
    points = []
    for j in range(m + 1):
        for i in range(n + 1):
            u, v = i / n, j / m
            p = a.lerp(b, u).lerp(e.lerp(c, u), v)
            points.append(p + out * deep * min(1, 5 * min(u, 1 - u, v, 1 - v)) * d.uniform(.6, 1.1))
    w = n + 1
    faces = [(j * w + i, j * w + i + 1, j * w + w + i + 1, j * w + w + i) for j in range(m) for i in range(n)]
    ends = []
    for _ in range(n * m * 3):
        p = points[d.randrange(len(points))].lerp(points[d.randrange(len(points))], .12)
        k = len(points) + len(ends)
        side, tip_ = V((d.uniform(-1, 1), d.uniform(-1, 1), d.uniform(-1, 1))).normalized() * .007, out * d.uniform(.03, .08) + V((d.uniform(-.09, .09), d.uniform(-.09, .09), d.uniform(-.09, .05)))
        ends += [p - side, p + side, p + tip_]
        faces.append((k, k + 1, k + 2))
    coarse(sheet("thatch", points + ends, faces))


def lamps():
    lantern((0, -1.60, spring_tip(HALL, HALL_EAVES) - .02), 1, .16)
    lantern((3.55, BYRE_Y - BYRE + .10, BYRE_EAVES - .20), 2, .10)
    # the guild's sign over the arch: shears in a ring
    y = FRAMES[0] - .105
    with placed((0, y, 3.86), towards((0, -1, 0))):
        plate("oak", circle(.19, 12), .03, edge=.005, rounds=1)
        tube("bronze", (0, 0, .012), (0, 0, .026), .175, .150, 28, .002)
        for s in (-1, 1):
            plate("bronze", [(s * x, z) for x, z in ((.004, -.125), (.030, -.080), (.034, -.010), (.016, .030), (.040, .085), (.020, .122), (-.002, .126), (-.002, .112), (.014, .108), (.026, .084), (.004, .030), (.004, .0))][::s], .010, (0, 0, .020 + .004 * s), edge=.0015, rounds=1)


def spring_tip(half, eaves):
    return under(half, eaves, 0) - .075 / COS - .60
