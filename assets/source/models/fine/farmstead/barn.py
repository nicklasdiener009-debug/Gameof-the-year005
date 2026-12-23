"""The thatched barn along the north side: a light oak frame on dressed stones, a great door under an eyebrow in the thatch, an
open store for sheaves in the west, boards on the weather sides. Beside it a rick of threshed straw on staddle stones."""
from farmstead.plan import *

MID, LONG, SPAN = (WEST + EAST) / 2, EAST - WEST, REAR - FACE
CROSS = (WEST, -3.48, -1.62, 1.62, EAST)                # x of the frames
CENTRE = (FACE + REAR) / 2
PLATE = EAVES - .29                                     # middle of the beams on which the rafters rest
POST = .18


def make():
    ground()
    frame()
    roof()
    walls()
    sheaves()
    tools()
    rick()
    fewer()


def ground():
    """Flagstones between gutter and barn, inside a floor of beaten clay."""
    d = random.Random(8)
    y0, y1 = .70, 1.52
    for a, b in ((-5.30, -.56), (.56, 3.40)):
        x = a
        while x < b - .2:
            e = min(b, x + d.uniform(.62, .95))
            e = b if b - e < .35 else e
            m = y0 + d.uniform(.34, .48)
            for c, f in ((y0, m), (m, y1)):
                box("stone_cut", (e - x - .008, f - c - .008, .060), ((x + e) / 2, (c + f) / 2, .028 - d.uniform(0, .006)), edge=.008, rounds=1, grain=0)
            x = e
    xs, ys = [WEST + LONG * i / 16 for i in range(17)], [1.53 + (REAR - 1.53) * j / 8 for j in range(9)]
    points = [(x, y, .045 + d.uniform(-.008, .008)) for x in xs for y in ys]
    faces = [(i * 9 + j, i * 9 + 9 + j, i * 9 + 10 + j, i * 9 + j + 1) for i in range(16) for j in range(8)]
    coarse(sheet("earth", points, faces, uv=[[(points[c][0], points[c][1]) for c in f] for f in faces]))


def frame():
    for x in CROSS:
        for y in (FACE, REAR):
            post(x, y, 0, PLATE - .09, POST, stone=.24)
        truss_(x)
    for y in (FACE, REAR):
        for a, b in zip(CROSS, CROSS[1:]):
            tie("oak", (a - (.10 if a == WEST else 0) + .001, y, PLATE), (b + (.10 if b == EAST else 0) - .001, y, PLATE), .150, .180, pegs=False)
    low = PLATE - .09
    for a, b in zip(CROSS, CROSS[1:]):                          # braces to both sides; over the great door a tall pointed arch
        door = a < 0 < b
        for x, w in ((a + POST / 2, 1), (b - POST / 2, -1)):
            for y in (FACE, REAR):                              # not where boards stiffen the wall already
                if door or (y == FACE and b < 0):
                    brace((x, y, low), (w, 0), min(1.44, (b - a - POST) / 2 - .02) if door else .58, .95 if door else .70, .115, .080)
    for x in CROSS:
        for y, w in ((FACE + POST / 2, 1), (REAR - POST / 2, -1)):
            brace((x, y, low), (0, w), .62, .72, .11, .080)


def truss_(x):
    """Tie beam, two principals that carry the thatch, a collar and a pointed arch below it."""
    t = math.radians(PITCHED)
    tie("oak", (x, FACE - .16, PLATE + .165), (x, REAR + .16, PLATE + .165), .140, .150)
    under = .115 / math.cos(t)                                  # the straw lies on the rafters
    top = EAVES + SPAN / 2 * math.tan(t) - under
    foot = PLATE + .165
    for s in (-1, 1):
        a = V((x, CENTRE + s * (SPAN / 2 - .06), foot + .02))
        b = V((x, CENTRE + s * .055, top - .06))
        beam("oak", a, b, .115, .130, edge=.006, rounds=1)
    z = foot + (top - foot) * .56
    half = (top - z) / math.tan(t) + .04
    timber("oak", (x, CENTRE - half, z), (x, CENTRE + half, z), .085, .115, .010, .08)
    timber("oak", (x, CENTRE, z), (x, CENTRE, top - .03), .100, .100, .010, .06)


def lifted(x, y):
    """How much the eyebrow raises the straw's underside here, as in parts/house.py."""
    bx, wide, lift = BROW
    u, v = (x - bx) / wide, (CENTRE - y - SPAN * .15) / (SPAN / 2 + .45 * math.cos(math.radians(PITCHED)) - SPAN * .15)
    return lift * (.5 + .5 * math.cos(pi * u)) * v * v * (3 - 2 * v) if abs(u) < 1 and v > 0 else 0


BROW = (0, 1.80, .55)
UNDER = 1.05                                            # the underside of the straw is drawn in a little at its edge


def roof():
    t = math.radians(PITCHED)
    tan = math.tan(t)
    with placed((MID, CENTRE, 0)):
        thatch(LONG, SPAN, EAVES, PITCHED, over=.45, ends=.36, thick=.27, hip=.36, brows=[(BROW[0] - MID, -1, BROW[1], BROW[2])], grid=.24)
    # rafters: they lie under the straw, the southern ones follow the eyebrow
    n = 15
    hipped = LONG / 2 + .36 - SPAN / 2 * .36 / 1.12
    ridge = EAVES + SPAN / 2 * tan
    for i in range(n + 1):
        x = WEST + .02 + (LONG - .04) * i / n
        if min(abs(x - c) for c in CROSS) < .10:
            x += .13 if x < c_near(x) or x < WEST + .2 else -.13
        for s in (-1, 1):
            y1 = CENTRE + s * (SPAN / 2 + .13)
            y0 = CENTRE + s * .03
            top = ridge if abs(x - MID) < hipped else ridge - (abs(x - MID) - hipped) * tan * 1.12
            y0 = CENTRE + s * max(.03, (ridge - top) / tan)
            z = lambda y: EAVES + (SPAN / 2 - abs(y - CENTRE) * UNDER) * tan - .056 / math.cos(t)
            beam("oak", (x, y0, z(y0) - .02), (x, y1, z(y1) + lifted(x, CENTRE + (y1 - CENTRE) * UNDER)), .062, .085, edge=.004, rounds=1)
    timber("oak", (MID - hipped - .05, CENTRE, ridge - .19), (MID + hipped + .05, CENTRE, ridge - .19), .050, .150, .008, .1)
    # in the eyebrow a little arcade closes the gap above the beam and lets light in
    top = lambda x: EAVES + lifted(x, CENTRE - SPAN / 2 * UNDER) - .19
    foot = PLATE + .09
    for x in (-1.08, -.72, -.36, 0, .36, .72, 1.08):
        timber("oak", (x, FACE, foot), (x, FACE, top(x) + .02), .058, .070, .007, .05)
    line = [(x, FACE, top(x) + .02) for x in (-1.45 + 2.9 * i / 16 for i in range(17))]
    sweep("oak", line, rect(.085, .060), edge=.005, rounds=1)


def c_near(x):
    return min(CROSS, key=lambda c: abs(c - x))


def foot_wall(a, b, y=None, x=None, high=.34, thick=.20):
    """Two courses of dressed stone under a wall of boards."""
    mid = (a + b) / 2
    flat_wall("stone_cut", b - a, high, thick, high / 2, .62, (mid, y, 0) if x is None else (x, mid, 0), None if x is None else turned(0, 0, pi / 2), edge=.007)
    sill = high + .045
    if x is None:
        timber("oak", (a, y, sill), (b, y, sill), .125, .090, .010, .10)
    else:
        timber("oak", (x, a, sill), (x, b, sill), .125, .090, .010, .10)


def walls():
    foot, high = .43, PLATE - .09
    gap = POST / 2
    # north: boards; the middle bay stays open like the great door, for light and for the belt
    for a, b in zip(CROSS, CROSS[1:]):
        if a < 0 < b:
            continue
        a, b = a + gap, b - gap
        plane = at((0, REAR + .066, 0), turned(0, 0, pi) @ X90)         # x runs west here
        foot_wall(a, b, y=REAR)
        boards([(-b, foot + .03), (-a, foot + .03), (-a, high), (-b, high)], plane, .030, .20, seed=int(a * 10))
        timber("oak", (a, REAR + .087, 1.55), (b, REAR + .087, 1.55), .040, .100, .008, .06)          # a rail outside, nailed through
        n = max(2, round((b - a) / .20))
        for i in range(n):
            nail((a + .10 + (b - a - .20) * i / (n - 1), REAR + .107, 1.55), (0, 1, 0), .014)
    # gables: boards up to the half hip, a pointed slit for the owl
    t = math.radians(PITCHED)
    for x, face in ((WEST, -1), (EAST, 1)):
        foot_wall(FACE + gap, REAR - gap, x=x)
        plane = at((x + face * .066, CENTRE, 0), turned(0, 0, pi / 2 if face > 0 else -pi / 2) @ X90)
        half, top = SPAN / 2 - gap, EAVES + SPAN / 2 * math.tan(t) * (1 - .36) - .10
        slope = lambda z: SPAN / 2 - (z + .20 - EAVES) / math.tan(t)
        line = flat([(-half, foot + .03), (half, foot + .03), (half, high + .10), (min(half, slope(high + .42)), high + .42), (slope(top), top), (-slope(top), top), (-min(half, slope(high + .42)), high + .42), (-half, high + .10)])
        holes = [arch_hole(.24, 3.32, 3.56, 0, 1.0, 5), arch_hole(.52, 1.25, 1.75, 0, 1.0, 6)]
        boards(line, plane, .030, .20, holes=holes, seed=3 + face)
        for (w, lo, sp) in ((.24, 3.32, 3.56), (.52, 1.25, 1.75)):
            with placed((x + face * .080, CENTRE, lo), turned(0, 0, pi / 2) @ X90):
                pointed_frame("oak", w, sp - lo, .060, .046, sharp=1.0, steps=7, edge=.004, rounds=1, grain=1)
                if lo < 2:
                    box("oak", (w + .20, .055, .075), (0, -.026, 0), edge=.004, rounds=1)
                    for q in (-.13, 0, .13):                    # iron bars
                        rod("iron_forged", (q, 0, 0), (q, sp - lo + (.40 if q == 0 else .24), 0), .008, 8, edge=0)
        for z in (1.02, 2.25):
            for p, q in ((-half, half),):
                timber("oak", (x + face * .087, CENTRE + p, z), (x + face * .087, CENTRE + q, z), .040, .100, .008, .06)
                for i in range(17):
                    nail((x + face * .107, CENTRE - half + .10 + (2 * half - .20) * i / 16, z), (face, 0, 0), .014)
    # south-east bay: boards with a narrow pointed door, where the farmer goes in
    a, b = CROSS[3] + gap, CROSS[4] - gap
    m = (a + b) / 2
    plane = at((0, FACE - .066, 0), X90)
    for p, q in ((a, m - .43), (m + .43, b)):
        foot_wall(p, q, y=FACE)
    door = arch_hole(.78, 0, 1.28, m, .92, 7)
    boards([(a, foot + .03), (b, foot + .03), (b, high), (a, high)], plane, .030, .19, holes=[door], seed=9)
    pointed_frame("oak", .78, 1.28, .080, .110, (m, FACE - .050, 0), FRONT, sharp=.92, steps=8, edge=.005, rounds=1, grain=1)
    box("stone_cut", (.98, .34, .09), (m, FACE - .06, .045), edge=.010, rounds=1, grain=0)
    boards(arch_hole(.772, .095, 1.28, m, .92, 7), at((0, FACE - .010, 0), X90), .034, .155, seed=12)
    for z in (.42, 1.30):                                       # long hinges, a ring to pull
        line = [(-.385, -.022), (.18, -.016), (.24, -.034), (.31, 0), (.24, .034), (.18, .016), (-.385, .022)]
        plate("iron_forged", line, .008, (m, FACE - .048, z), FRONT, edge=.0015, rounds=1)
        for i in range(4):
            nail((m - .34 + .15 * i, FACE - .052, z), (0, -1, 0), .015)
    sweep("iron_forged", [(m + .27 + .042 * math.sin(q), FACE - .060, .90 + .042 * math.cos(q)) for q in (2 * pi * i / 16 for i in range(16))], .006, closed=True, round_=0)
    nail((m + .27, FACE - .048, .945), (0, -1, 0), .022)
    # west: the store for sheaves is open to the south, a woven hurdle keeps them in
    hurdle(CROSS[0] + gap, CROSS[1] - gap)
    hurdle(CROSS[1] + gap, CROSS[2] - gap)
    foot_wall(CROSS[0] + gap, CROSS[1] - gap, y=FACE, high=.22)
    foot_wall(CROSS[1] + gap, CROSS[2] - gap, y=FACE, high=.22)


def hurdle(a, b, low=.315, high=.88):
    """Split rods woven round upright stakes."""
    n = max(4, round((b - a) / .26))
    n += n % 2
    each = (b - a) / n
    for i in range(1, n):
        rod("oak", (a + each * i, FACE, low - .01), (a + each * i, FACE, high + .05 + .03 * (i % 2)), .0135, 8, edge=0)
    rows = 13
    for r in range(rows):
        z = low + .025 + (high - low - .03) * r / (rows - 1)
        line = []
        for i in range(2 * n + 1):
            x = a + each * i / 2
            k = 0 if i % 2 else (0 if i in (0, 2 * n) else (-1) ** (i // 2 + r) * .0215)
            line.append((x, FACE + k, z + dice().uniform(-.004, .004)))
        coarse(sweep("oak", line, [(-.0055, -.019), (.0055, -.019), (.0055, .019), (-.0055, .019)]))
    timber("oak", (a, FACE, high + .075), (b, FACE, high + .075), .075, .050, .009, .06)


def sheaf(place, turn, seed, long=.92, r=.135):
    """A full sheaf, bound round its waist, along x."""
    d = random.Random(seed)
    points, faces, sides = [], [], 11
    prof = [(-.5, 1.06), (-.30, .96), (-.06, .80), (.06, .80), (.26, 1.02), (.42, 1.12)]
    for t, k in prof:
        for q in range(sides):
            a = 2 * pi * q / sides
            w = r * k * (1 + .09 * math.sin(5 * a + seed) + d.uniform(-.05, .05))
            points.append((t * long, w * math.cos(a), w * math.sin(a) * .92))
    m = len(prof)
    faces = [(i * sides + (q + 1) % sides, i * sides + q, (i + 1) * sides + q, (i + 1) * sides + (q + 1) % sides) for i in range(m - 1) for q in range(sides)]
    faces += [tuple(range(sides)), tuple(range(m * sides - 1, (m - 1) * sides - 1, -1))]
    for i in range(34):
        a, k = 2.4 * i, math.sqrt((i + .5) / 34)
        y, z = r * 1.10 * k * math.cos(a), r * 1.02 * k * math.sin(a)
        ear(points, faces, V((.30 * long, y * .9, z * .9)), V((long * (.5 + .13 * (1 - k * k * .6)) + d.uniform(-.03, .03), y * 1.22, z * 1.22)), .005, .0110, .110)
    with placed(place, turn):
        coarse(sheet("straw", points, faces, grain=0))
        coarse(lathe("leather", [(r * .845, -.018), (r * .875, 0), (r * .845, .018)], (0, 0, 0), Y90, sides=14))


def sheaves():
    """In the store sheaves lie in rows on a grate of poles, their heads to the south."""
    d = random.Random(21)
    for a, b, rows, y in ((CROSS[0] + .14, CROSS[1] - .14, 5, 2.62), (CROSS[1] + .14, CROSS[2] - .20, 3, 2.62)):
        for q in (y - .28, y + .28):
            rod("oak", (a, q, .125), (b, q, .125), .045, 10, edge=0)
        n = int((b - a) / .29)
        for r in range(rows):
            count = n - r % 2
            for i in range(count):
                x = a + .145 + (b - a - .29) * (i + (.5 if r % 2 else 0)) / (n - 1)
                sheaf((x, y + d.uniform(-.05, .05), .30 + .232 * r), turned(0, 0, -pi / 2 + d.uniform(-.05, .05)) @ turned(d.random() * 6), d.randrange(99))
    # two more stand against the post of the door
    for x, y, lean in ((-1.98, 1.42, .16), (-2.24, 1.36, .20)):
        sheaf((x, y + .05, .50), turned(lean) @ Euler((0, -pi / 2, 0)).to_matrix().to_4x4() @ turned(.5), 7 + int(x * 10))


def tools():
    """What the farmer needs: a ladder to the thatch, two forks, a rake and a flail on pegs beside the door, a basket."""
    # ladder along the east gable
    a, b = V((EAST + .62, 2.62, .02)), V((EAST + .175, 2.62, 2.72))
    for s in (-1, 1):
        timber("oak", a + V((0, s * .20, 0)), b + V((0, s * .17, 0)), .036, .056, .006, .05)
    for i in range(9):
        p = a.lerp(b, (i + .7) / 9.6)
        w = .20 - .03 * (i + .7) / 9.6
        rod("oak", p + V((0, -w - .02, 0)), p + V((0, w + .02, 0)), .0145, 10, edge=0)
    # a fork and a rake lean on the hurdle
    fork((-3.05, FACE - .40, .03), (-2.96, FACE - .055, 1.62))
    rake((-4.55, FACE - .42, .03), (-4.66, FACE - .055, 1.66))
    # flail on a peg at the great door's western post: a staff, a leather joint, a short club
    x, y = CROSS[2], FACE - POST / 2
    rod("oak", (x, y + .02, 1.95), (x, y - .10, 1.97), .012, 8, edge=.002)
    sweep("oak", [(x - .012, y - .045, .62), (x - .004, y - .045, 1.94)], .0150, round_=0)
    sweep("leather", [(x - .004, y - .045, 1.93), (x, y - .050, 1.990), (x + .020, y - .055, 2.000), (x + .036, y - .050, 1.960)], .006, round_=0)
    sweep("oak", [(x + .038, y - .046, 1.955), (x + .042, y - .042, 1.25)], .0200, round_=0)


def fork(a, b):
    a, b = V(a), V(b)
    way_ = (b - a).normalized()
    rod("oak", a, b, .0155, 10, edge=.002)
    for q in (-1, 0, 1):
        sweep("iron_forged", bent([b - way_ * .05, b + V((q * .010, 0, .05)), b + V((q * .085, .0, .10)), b + V((q * .095, -.02, .36))] if q else [b - way_ * .05, b + V((0, -.004, .15)), b + V((0, -.02, .38))], .03, 3), .0065, round_=0)
    lathe("iron_forged", [(.016, -.09), (.0195, -.085), (.0195, .02), (.012, .045)], b, towards(way_), sides=14)


def rake(a, b):
    a, b = V(a), V(b)
    way_ = (b - a).normalized()
    rod("oak", a, b, .0150, 10, edge=.002)
    timber("oak", b + V((-.30, 0, .02)), b + V((.30, 0, .02)), .034, .034, .006, .03)
    for i in range(9):
        p = b + V((-.27 + .0675 * i, 0, .02))
        rod("oak", p, p + V((0, -.095, .012)), .0065, 6, edge=0)


def rick():
    """A round rick of threshed straw on six staddle stones, under a pointed cap of thatch."""
    x, y, r = 4.72, 4.38, .84
    for k in range(6):
        a = pi / 3 * k + .3
        c = (x + (r - .20) * math.cos(a), y + (r - .20) * math.sin(a), 0)
        lathe("stone_cut", [(0, 0), (.105, 0), (.070, .235), (0, .235)], c, sides=14, edge=.004, rounds=1)
        lathe("stone_cut", [(0, .235), (.140, .235), (.150, .250), (.140, .275), (.080, .315), (0, .325)], c, sides=18)
    for k in range(3):
        a = pi / 3 * k + .3
        d = V((math.cos(a), math.sin(a), 0)) * (r - .02)
        timber("oak", V((x, y, .365 + .001 * k)) - d, V((x, y, .365 + .001 * k)) + d, .085, .080, .009, .05)
    tube("oak", (x, y, .405), (x, y, .435), r + .01, .05, 40, .004)
    d = random.Random(6)
    sides, prof = 30, [(r - .03, .435), (r + .005, .60), (r + .045, 1.00), (r + .075, 1.40), (r + .06, 1.62)]
    points = [(x + q * (1 + d.uniform(-.012, .012)) * math.cos(2 * pi * i / sides), y + q * (1 + d.uniform(-.012, .012)) * math.sin(2 * pi * i / sides), z) for q, z in prof for i in range(sides)]
    faces = [(k * sides + i, k * sides + (i + 1) % sides, (k + 1) * sides + (i + 1) % sides, (k + 1) * sides + i) for k in range(4) for i in range(sides)]
    coarse(sheet("straw", points, faces, uv=[[(q[0], q[1]) for q in ((i * .2, points[f[0]][2]), (i * .2 + .2, points[f[1]][2]), (i * .2 + .2, points[f[2]][2]), (i * .2, points[f[3]][2]))] for i, f in enumerate(faces)]))
    lathe("thatch", [(r - .05, 1.55), (r + .14, 1.50), (r + .165, 1.545), (r + .12, 1.66), (r - .06, 1.98), (r - .32, 2.40), (.30, 2.78), (.10, 3.06), (0, 3.12)], (x, y, 0), sides=34, edge=0)
    fr = r + .150
    pts = [(x + (fr if q == 0 else fr - .04) * math.cos(2 * pi * i / 34), y + (fr if q == 0 else fr - .04) * math.sin(2 * pi * i / 34), 1.535 - .025 * q) for q in (0, 1) for i in range(34)]
    fringe(pts, [(i, (i + 1) % 34, i + 34, (i + 1) % 34 + 34) for i in range(34)], "thatch", d, each=24)
    sweep("oak", [(x, y, 3.05), (x, y, 3.50)], .014, round_=0)
    for z, q in ((2.74, .335), (2.10, .735)):                     # hazel rods hold the cap down
        sweep("oak", [(x + q * math.cos(2 * pi * i / 30), y + q * math.sin(2 * pi * i / 30), z + .012 * math.sin(6 * 2 * pi * i / 30)) for i in range(30)], rect(.020, .016), closed=True)
