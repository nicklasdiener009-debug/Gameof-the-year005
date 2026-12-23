"""Storehouse, 6 x 10 x 6 m high: frame, walls, floor and the fill boards. x east, y north, z up.

What carries: four frames of oak posts stand on a stone foot; tie beams lie on them, the plates and the roof on these. In
every bay of the long sides two curved timbers meet in a point.

How full it is: behind that arch hangs a fill board between two notched iron bars. It covers the rack when the store is
empty; its four bronze pawls climb one notch for every ten places filled, in front of the brick, until all goods stand
in sight. Over the middle door a hand goes round a dial with sixty places in twelve steps.
"""
from storehouse.sizes import *

BOARD_LOW, TALL, RISE = .372, 1.090, 1.020       # fill board: lower edge, height, way up
BOARD_Y = -2.497
NOTCH = RISE / 10


def stones(a, b, y=-2.48, thick=.28):
    """The stone foot of a wall from x a to b."""
    n = max(1, round((b - a) / .70))
    for i in range(n):
        box("stone_cut", ((b - a) / n - .004, thick, FOOT), (a + (b - a) * (i + .5) / n, y, FOOT / 2), edge=.010, rounds=2, grain=0)


def notched(x, s):
    """Forged bar with ten notches on the post, s: 1 when the board lies east of it."""
    low, top, line = .36, 2.50, []
    for i in range(12):
        z = BOARD_LOW + .10 + NOTCH * i
        line += [(.016, z - .030), (.004, z), (.016, z + .001)]
    shape = [(-.016, low), (.016, low)] + line + [(line[-1][0], top), (0, top + .03), (-.016, top)]
    shape = [(s * p, z) for p, z in shape][::s]
    plate("iron_forged", shape, .014, (x, BOARD_Y, 0), FRONT, edge=.0012, rounds=1)
    for z in (.62, 1.36, 2.10):         # held by a staple driven into the post
        box("iron_forged", (.022, .034, .030), (x - s * .012, BOARD_Y, z), edge=.002, rounds=1)


def bay(name, m, brace_=True):
    """One bay of a long side, seen from outside; its middle at x m."""
    stones(m - HALF + .06, m + HALF - .06)
    for s in (-1, 1):                   # the arch, before the board
        shape = sprung(HALF, 1.10, .095)
        plate("oak", [(m + s * (x - HALF), z) for x, z in shape][::s], .066, (0, -2.566, HEAD), FRONT, edge=.006, rounds=2, grain=1)
        for x, z in ((.045, -.98), (.075, -.62), (.86, -.075), (1.20, -.045)):
            peg((m + s * (x - HALF), -2.599, HEAD + z), (0, -1, 0), .013)
    # rail over the rack, brick above it with one stud
    timber("oak", (m - HALF, -2.400, 1.480), (m + HALF, -2.400, 1.480), .11, .12, .010, .10)
    plate("brick_laid", [(m - HALF, 1.53), (m + HALF, 1.53), (m + HALF, HEAD + .02), (m - HALF, HEAD + .02)], .090, (0, -2.400, 0), FRONT, edge=0, grain=1)
    for x in (m - .455, m + .455):
        box("oak", (.090, .118, HEAD - 1.54), (x, -2.402, (HEAD + 1.54) / 2), edge=.005, rounds=1, grain=2)
    timber("oak", (m, -2.400, FOOT), (m, -2.400, 1.42), .090, .100, .010, .10)      # front post of the rack
    for z in SHELVES:
        planks(m - HALF, m + HALF, -2.440, -1.945, z, .030, .165, "x", nails=False)
        if z > .6:
            for x in (m - HALF + .03, m, m + HALF - .03):
                box("oak", (.055, .48, .055), (x, -2.19, z - .0575), edge=.004, rounds=1, grain=1)
    # back of the rack towards the aisle
    for x in (m - HALF + .035, m, m + HALF - .035):
        timber("oak", (x, -1.895, FLOOR), (x, -1.895, 2.02), .070, .060, .008, .10)
    boards([(m - HALF, .30), (m + HALF, .30), (m + HALF, 1.96), (m - HALF, 1.96)], at((0, -1.925, 0), X90), .022, .18, "oak_dark", seed=int(m * 10) + 60)
    # the board
    for s in (-1, 1):
        notched(m - s * (HALF - .026), s)
    fill_board(name, 2 * HALF - .100, TALL, RISE, (m, BOARD_Y, BOARD_LOW))
    with on(name):
        for s in (-1, 1):
            for z in (.0, .714):        # bronze pawls that rest in the notches
                x = s * (HALF - .050)
                plate("bronze", [(s * a, b) for a, b in ((-.085, .062), (-.085, .030), (-.02, .030), (.012, .092), (.012, .104), (-.012, .110), (-.045, .078))][::s], .012, (x, -.0215, z + .02), FRONT, edge=.0015, rounds=1)
                rivet((x - s * .066, -.0275, z + .066), towards((0, -1, 0)), .010, "iron_forged")
        wide = 2 * HALF - .100
        for s in (-1, 1):               # bronze edges, and a pointed line of bronze over the boards
            box("bronze", (.022, .034, TALL - .03), (s * (wide / 2 - .011), 0, TALL / 2 + .012), edge=.003, rounds=1, grain=2)
        box("bronze", (wide, .034, .022), (0, 0, TALL - .011), edge=.003, rounds=1, grain=0)
        arch = pointed(1.90, 0, 10, .62)
        arch = [(x, .150 + z * .62) for x, z in arch]
        for s in (-1, 1):
            some = arch[:11] if s < 0 else arch[10:]
            sweep("bronze", [(x, -.0145, z) for x, z in some], [(-.013, -.003), (.013, -.003), (.009, .003), (-.009, .003)], edge=0)
        for i in (-1, 1):               # rings to lift it by hand
            p = (i * .62, -.026, .56)
            plate("iron_forged", circle(.034, 14), .006, p, FRONT, edge=.0015, rounds=1)
            sweep("bronze", [(p[0] + .044 * math.sin(t), p[1] - .010, p[2] - .040 + .044 * math.cos(t)) for t in (2 * pi * k / 18 for k in range(18))], .0055, closed=True, round_=0)


def long_sides():
    for w in "ew":
        with side(w):
            for i, m in enumerate(BAYS):
                bay(f"fill_{'east' if w == 'e' else 'west'}_{'abc'[i if w == 'e' else 2 - i]}", m)
                a, b = (m - HALF, m + HALF)
                timber("oak", (a - .01, -2.480, HEAD + .10), (b + .01, -2.480, HEAD + .10), .17, .20, .014, .16)      # wall plate
    for x in (-POST_X, POST_X):
        for y in FRAMES:
            post(x, y, 0, HEAD, .21, .20, stone=FOOT)


def frames():
    """The two inner frames with arched braces over the aisle."""
    with placed(turn=turned(0, 0, pi / 2)):
        for y in FRAMES[1:3]:
            truss(y, SPAN, EAVES, PITCH)
    for y in FRAMES[1:3]:
        for s in (-1, 1):
            brace((s * (POST_X - .105), y, HEAD), (-s, 0), .78, .62, .11, .080)


def belt_gate(x, seed):
    """Pointed opening for a belt in a brick field: oak arch, stone sill, a curtain of leather strips."""
    sill, wide, spring, band = .700, .900, 1.400, .075
    pointed_frame_flat_up("oak", wide + 2 * band, sill, spring, band, .200, x, -4.400)
    box("stone_cut", (wide + 2 * band + .10, .270, .075), (x, -4.405, sill - .0375), edge=.010, rounds=2, grain=0)
    d = random.Random(seed)
    top = lambda q: next((z for (a, z), (b, _) in zip(line, line[1:]) if a <= q <= b), spring)
    line = pointed(wide, spring, 40, .80)
    n = 8
    for i in range(n):
        a, b = wide * (i / n - .5) + .003, wide * ((i + 1) / n - .5) - .003
        low = 1.085 + d.uniform(0, .02)
        shape = [(a, low), (b, low), (b, top(b - .001)), ((a + b) / 2, top((a + b) / 2)), (a, top(a + .001))]
        plate("leather", flat(shape), .006, (x, -4.340 + .008 * (i % 2), 0), FRONT, edge=.0012, rounds=1, grain=1)


def pointed_frame_flat_up(surface, wide, low, spring, band, thick, x, y):
    with placed((0, y, 0), X90):
        pointed_frame_flat(surface, wide, low, spring, band, thick, x, .80)


def low_field(a, b, x):
    """Brick between two posts of a gable wall, with the opening for the belt."""
    outline = [(a, FOOT), (b, FOOT), (b, HEAD + .02), (a, HEAD + .02)]
    plate("brick_laid", outline, .100, (0, -4.400, 0), FRONT, holes=[arch_hole(.96, .66, 1.400, x, .80, 9, .03)], edge=0, grain=1)
    stones(a - .02, b + .02, -4.42, .26)
    outer = b if b > 0 else a                        # a stud and a rail in the strip beside the gate
    m = (outer + x + math.copysign(.525, x)) / 2
    w = abs(outer - x) - .525
    for z in (1.10, 1.85):
        box("oak", (w, .170, .090), (m, -4.400, z), edge=.005, rounds=1, grain=0)
    for z in (2.22,):
        timber("oak", (a, -4.400, z), (b, -4.400, z), .180, .100, .010, .10)


def gable_wall(hatch=None):
    """Brick and timber under the roof, seen from outside."""
    low, top = HEAD + .20, lambda x: EAVES + (SPAN / 2 - abs(x)) * TAN - .036
    c = SPAN / 2 - .02
    outline = [(-c, low - .02), (c, low - .02), (c, max(low, top(c))), (0, top(0)), (-c, max(low, top(c)))]
    plate("brick_laid", outline, .100, (0, -4.400, 0), FRONT, holes=[hatch] if hatch else [], edge=0, grain=1)
    tie("oak", (-SPAN / 2 - .10, -4.400, HEAD + .10), (SPAN / 2 + .10, -4.400, HEAD + .10), .200, .200)
    t = math.radians(PITCH)
    h = .150 / math.cos(t)
    for s in (-1, 1):                   # principals under the rafters, in one piece from the plate to the ridge
        foot = SPAN / 2 - .06
        shape = [(s * foot, low), (s * foot, under(foot) - .004), (s * .0008, under(0)), (s * .0008, under(0) - h), (s * ((under(0) - h - low) / TAN), low)]
        plate("oak", shape[::-s], .190, (0, -4.405, 0), FRONT, edge=.006, rounds=1, grain=1)


def south():
    """Belts in, the door to the aisle, the dial; above it the hatch of the loft under the hoist beam."""
    inner, outer = DOOR_X + .09, POST_X - .105
    for s, a, b in ((-1, -outer, -inner), (1, inner, outer)):
        low_field(a, b, s * LANE)
        belt_gate(s * LANE, 3 + s)
        post(s * DOOR_X, -4.400, 0, HEAD, .18, .20, stone=FOOT)
    door()
    wide, low, spring = .92, 2.980, 3.760
    gable_wall(arch_hole(wide + .10, low - .04, spring, 0, .80, 9, 0))
    pointed_frame_flat_up("oak", wide + .20, low - .02, spring, .100, .200, 0, -4.405)
    box("oak", (wide + .34, .260, .070), (0, -4.430, low - .045), edge=.007, grain=0)
    top = tip(wide + .20, spring, .80)
    # studs and rails that frame the hatch, two curved braces beside it
    for s in (-1, 1):
        x = s * .92
        timber("oak", (x, -4.400, HEAD + .20), (x, -4.400, under(x) - .19), .120, .185, .010, .12)
        with placed((s * .98, -4.400, HEAD + .20), turned(0, 0, 0 if s > 0 else pi)):
            plate("oak", [(x_, z) for x_, z in rising(1.02, .62, .095)], .180, (0, 0, 0), FRONT, edge=.006, rounds=1, grain=0)
        box("oak", (.92 - .06 - wide / 2 - .10 + .01, .180, .100), (s * (wide / 2 + .10 + .92 - .06) / 2, -4.400, spring), edge=.005, rounds=1, grain=0)
        shutter(s, wide, low, spring)
    timber("oak", (0, -4.400, top - .02), (0, -4.400, under(0) - .2), .130, .185, .010, .08)
    hoist(top)
    dial()


def rising(reach, high, band):
    """A brace that springs from a stud at (0, high) and runs out level at (reach, 0) along the tie beam."""
    line = [(reach * (1 - math.cos(a)) , high * (1 - math.sin(a))) for a in (pi / 2 * i / 10 for i in range(11))]
    line = [(x + 0, z) for x, z in line]
    away = outward(line, -band)
    shape = clipped(flat(line[::-1] + [(max(0, x), z + 0) for x, z in away]) if area(flat(line[::-1] + away)) > 0 else flat(line + away[::-1]), [(0, 0), (reach, 0), (reach, high), (0, high)])
    return shape


def shutter(s, wide, low, spring):
    """Half a pointed door, folded back on the wall."""
    w = wide / 2
    arch = [(x + w, z) for x, z in pointed(wide, spring, 9, .80)[:10]]          # 0 at the jamb, w at the tip
    line = [(0, low + .02), (w - .01, low + .02), (w - .01, arch[-1][1] - .03)] + [(min(x, w - .01), z - .02) for x, z in arch[::-1][1:]]
    hinge = w + .115
    with placed((s * hinge, -4.520, 0), turned(0, 0, -s * .10)):
        plane = at((0, 0, 0), X90)
        shape = flat([(s * x, z) for x, z in line])
        shape = shape if area(shape) > 0 else shape[::-1]
        boards(shape, plane, .028, .15, "oak_dark", seed=8 + s)
        for z in (low + .16, spring - .10):
            leaf = [(0, -.020), (.27, -.014), (.30, -.030), (.36, 0), (.30, .030), (.27, .014), (0, .020)]
            plate("iron_forged", [(s * x, y) for x, y in leaf][::s], .007, (0, -.003, z), FRONT, edge=.0015, rounds=1)
            for x in (.06, .16, .25):
                nail((s * x, -.0065, z), (0, -1, 0), .015)
            rod("iron_forged", (-s * .008, -.004, z - .035), (-s * .008, -.004, z + .035), .012, 10)


def hoist(top):
    """The hoist beam: a wheel in its fork, a chain, a crate in its sling before the hatch."""
    z, end = 5.070, -4.960
    timber("oak", (0, -3.30, z), (0, end, z), .140, .190, .014, .10)
    for s in (-1, 1):                   # held by two irons to the king stud, and a strut
        plate("iron_forged", [(0, -.03), (.42, -.03), (.45, 0), (.42, .03), (0, .03)], .008, (s * .074, end + .02, z), SIDE, edge=.0015, rounds=1)
        for y in (.06, .20, .36):
            nail((s * .078, end + .02 + y, z), (s, 0, 0), .016)
    sweep("oak", [(0, -4.50 - .30 * math.sin(a), z - .52 + .43 * (1 - math.cos(a)) ** .9) for a in (pi / 2 * i / 8 for i in range(9))], rect(.080, .085), edge=.006, rounds=1)
    y, wz = -4.760, z - .235
    for s in (-1, 1):                   # fork and wheel
        plate("iron_forged", [(-.022, .15), (.022, .15), (.022, 0), (.030, -.015), (.020, -.040), (0, -.050), (-.020, -.040), (-.030, -.015), (-.022, 0)][::-1], .008, (s * .030, y, wz), SIDE, edge=.0015, rounds=1)
        nut((s * .034, y, wz), towards((s, 0, 0)), .024)
    lathe("bronze", [(.012, -.018), (.026, -.018), (.030, -.010), (.078, -.012), (.090, -.018), (.090, -.013), (.080, -.002), (.080, .002), (.090, .013), (.090, .018), (.078, .012), (.030, .010), (.026, .018), (.012, .018), (.012, -.018)], (0, y, wz), Y90, sides=28)
    ty = y - .080
    chain("iron_forged", (0, ty, 3.90), (0, ty, wz + .010), .050, .0055)
    chain("iron_forged", (0, y + .080, wz + .010), (0, -4.44, 4.52), .050, .0055)        # the pull goes in through the tip of the hatch
    ring = V((0, ty, 3.87))
    sweep("iron_forged", [(.036 * math.sin(t), ty, 3.862 + .036 * math.cos(t)) for t in (2 * pi * i / 20 for i in range(20))], .007, closed=True, round_=1)
    size = (.44, .235, .30)
    low = 3.24
    crate((0, ty, low), size, seed=4)
    for s in (-1, 1):
        for t in (-1, 1):
            chain("iron_forged", (s * .236, ty + t * .09, low + .305), (s * .010, ty + t * .003, 3.832), .032, .0036)
            plate("iron_forged", [(-.013, 0), (.013, 0), (.013, .30), (0, .325), (-.013, .30)], .005, (s * (.44 / 2 + .0135), ty + t * .09, low), SIDE, edge=.001, rounds=1)
        box("iron_forged", (.020, size[1] + .03, .012), (s * .19, ty, low - .006), edge=.002, rounds=1)


def dial():
    """Bronze ring on the tie beam over the door: twelve studs for sixty places and a hand that goes round as it fills."""
    y, z, r = -4.502, HEAD + .115, .235
    lathe("oak_dark", [(0, 0), (r, 0), (r, .022), (r - .006, .028), (0, .028)], (0, y, z), X90, sides=48)
    lathe("bronze", [(r - .034, .028), (r - .034, .036), (r - .026, .042), (r + .004, .042), (r + .010, .034), (r + .010, 0), (r, 0)], (0, y, z), X90, sides=56)
    for i in range(13):
        a = math.radians(-150 + 25 * i)
        p = (math.sin(a), math.cos(a))
        big = i % 3 == 0
        rivet((p[0] * (r - .013), y - .0415, z + p[1] * (r - .013)), towards((0, -1, 0)), .010 if big else .006)
        if big:
            with placed((p[0] * (r - .060), y - .028, z + p[1] * (r - .060)), turned(0, a, 0)):
                box("bronze", (.008, .004, .036), edge=.001, rounds=1)
    lathe("iron_forged", [(0, .028), (.012, .028), (.012, .056), (0, .060)], (0, y, z), X90, sides=14)
    a = math.radians(-150)
    with moving("dial_hand", (0, y - .044, z), motion="level", axis="y", amplitude=300):
        with placed(turn=turned(0, a, 0) @ X90):
            plate("iron_forged", [(-.010, -.085), (0, -.105), (.010, -.085), (.007, 0), (.020, .115), (0, .172), (-.020, .115), (-.007, 0)], .006, (0, 0, 0), edge=.0012, rounds=1)
            lathe("bronze", [(.013, -.005), (.024, -.005), (.024, .004), (.018, .010), (.013, .010)], sides=20)


def door():
    """The way into the aisle: two curved timbers that meet under the tie beam, a worn threshold."""
    half = DOOR_X - .09
    for s in (-1, 1):
        plate("oak", [(s * (x - half), z) for x, z in sprung(half, 1.38, .095)][::s], .150, (0, -4.415, HEAD), FRONT, edge=.006, rounds=2, grain=1)
        box("oak", (.095, .150, HEAD - 1.38 - FOOT - .002), (s * (half - .0475), -4.415, (HEAD - 1.38 + FOOT) / 2), edge=.006, rounds=2, grain=2)
        for x, z in ((.045, -1.27), (.045, -1.95), (.62, -.085)):
            peg((s * (x - half), -4.490, HEAD + z), (0, -1, 0), .013)
    box("stone_cut", (2 * DOOR_X - .34, .50, .090), (0, -4.42, .045), edge=.012, grain=0)


def north():
    """Belts out, and between them the aisle is open too, so that light falls on the works."""
    inner, outer = DOOR_X + .09, POST_X - .105
    for s, a, b in ((-1, -outer, -inner), (1, inner, outer)):
        low_field(a, b, s * LANE)
        belt_gate(s * LANE, 13 + s)
        post(s * DOOR_X, -4.400, 0, HEAD, .18, .20, stone=FOOT)
    door()
    gable_wall(arch_hole(1.56, HEAD + .16, 2.86, 0, .80, 9))
    for s in (-1, 1):
        x = s * .92
        timber("oak", (x, -4.400, HEAD + .20), (x, -4.400, under(x) - .19), .120, .185, .010, .12)
        with placed((s * .98, -4.400, HEAD + .20), turned(0, 0, 0 if s > 0 else pi)):
            plate("oak", rising(1.02, .62, .095), .180, (0, 0, 0), FRONT, edge=.006, rounds=1, grain=0)
    timber("oak", (-.86, -4.400, 3.95), (.86, -4.400, 3.95), .185, .110, .010, .10)
    timber("oak", (0, -4.400, 4.00), (0, -4.400, under(0) - .2), .130, .185, .010, .08)
    pointed_frame_flat_up("oak", 1.72, HEAD + .20, 2.86, .095, .170, 0, -4.400)
    line = pointed(1.53, 2.86, 40, .80)                     # an open window with four slim bars lights the works
    for i in range(-2, 3):
        x = i * .255
        timber("oak", (x, -4.400, HEAD + .20), (x, -4.400, min(z for a, z in line if abs(a - x) < .03)), .042 if i else .060, .070, .008, .06)
    timber("oak", (-.70, -4.400, 3.34), (.70, -4.400, 3.34), .055, .042, .006, .05)


def tally():
    """A board with bronze pegs where the keeper counts the crates, beside the eastern belt."""
    x, y = 2.225, -4.475
    plate("oak_dark", [(-.105, 0), (.105, 0), (.105, .42), (0, .50), (-.105, .42)], .022, (x, y, 1.23), FRONT, edge=.003, rounds=1, grain=1)
    for i in range(5):
        for j in range(3):
            lathe("bronze" if (i * 3 + j) % 4 else "iron_forged", [(0, -.004), (.006, -.004), (.006, .022), (.009, .026), (0, .030)], (x - .062 + .062 * j, y - .011, 1.29 + .068 * i), X90, sides=8)
    nail((x, y - .011, 1.675), (0, -1, 0), .018)


def make():
    paving(-2.34, 2.34, -4.28, 4.28, FLOOR, .90)
    long_sides()
    frames()
    with side("s"):
        south()
        tally()
    with side("n"):
        north()
