"""The field and what stands still or turns beside it: strips of stalks, rails, the two chains, the main shaft, the slide and
the stone gutter with its screw. See plan.py for the way of the force and the goods."""
from farmstead.plan import *

STRIPS, HALF, FROM, TO = 6, 4.80, -5.66, -1.04          # strips, half the width of the field, its south and north
BOARD_TOP, BOARD_LOW = (-.345, .600), (.175, .352)      # upper and lower edge of the slide
POSTS = (-1.55, -2.45, -3.55, -4.45)                    # y of the posts that carry a chain's bed


def make():
    ground()
    stalks()
    for s in (-1, 1):
        rail(s)
        chain_works(s)
    main_shaft()
    slide()
    gutter()
    screw()
    fewer()


# ------------------------------------------------------------------------------------------------ field

def height(x):
    """The earth of a strip is drawn up a little in its middle, with furrows between the strips."""
    wide = 2 * HALF / STRIPS
    t = ((x + HALF) % wide) / wide
    return .030 + .100 * min(1, math.sin(pi * min(max(t, 0), 1)) * 1.7)


def ground():
    d = random.Random(3)
    xs = [-HALF + 2 * HALF * i / (STRIPS * 8) for i in range(STRIPS * 8 + 1)]
    ys = [FROM + (TO - FROM) * j / 14 for j in range(15)]
    points = [(x, y, height(x + 1e-6) + (d.uniform(-.012, .012) if 0 < j < 14 else -.01)) for x in xs for j, y in enumerate(ys)]
    n = len(ys)
    faces = [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(xs) - 1) for j in range(n - 1)]
    coarse(sheet("earth", points, faces, uv=[[(points[c][0], points[c][1]) for c in f] for f in faces]))
    # a kerb of cut stone in the south and in the north, open at the furrows so that rain runs off
    wide = 2 * HALF / STRIPS
    for y, deep in ((FROM - .06, .15), (TO + .05, .12)):
        for i in range(STRIPS):
            for k in range(2):
                a = -HALF + wide * i + .05 + (wide - .10) * k / 2
                stack("stone_cut", [(0, 0), (0, .105), (.014, .130)], (wide - .10) / 2 - .005, deep, (a + (wide - .10) / 4, y, 0), edge=.006)


def stalks():
    """Five rows a strip, furrows between the strips. Every row is one part of three-sided stalks with a plain pointed head, so that it can stand for any crop."""
    d, wide = random.Random(11), 2 * HALF / STRIPS
    for i in range(STRIPS):
        for r in range(5):
            x0 = -HALF + wide * (i + .5) + (r - 2) * .215
            points, faces, y = [], [], FROM + .12
            while y < TO - .10:
                x, z = x0 + d.uniform(-.035, .035), height(x0) - .015
                top = min(CROP - .004, CROP - .012 - abs(d.gauss(0, .035)))
                ear(points, faces, V((x, y, z)), V((x + d.gauss(0, .035), y + d.gauss(0, .035), top)), .0070, .0150, .135)
                k, a, q = len(points), d.uniform(0, 2 * pi), d.uniform(.25, .55)            # and one leaf
                stem, out = V((x, y, z + (top - z) * q)), V((math.cos(a), math.sin(a), 0))
                points += [stem - V((0, 0, .02)), stem + V((-out.y, out.x, 0)) * .010 + out * .05 + V((0, 0, .08)), stem + V((out.y, -out.x, 0)) * .010 + out * .05 + V((0, 0, .08)), stem + out * d.uniform(.10, .15) + V((0, 0, .055))]
                faces += [(k, k + 1, k + 2), (k + 1, k + 3, k + 2)]
                y += d.uniform(.034, .060)
            coarse(sheet("straw", points, faces, grain=2))


# ------------------------------------------------------------------------------------------------ rails and chains

def rail(s):
    """An oak sill on stones with an iron tread; at its northern end the post that tips the tray."""
    x, a, b = s * RAIL_X, -5.96, -.36
    for i in range(6):
        stack("stone_cut", [(0, 0), (0, .100), (.012, .125)], .26, .30, (x, a + .16 + (b - a - .32) * i / 5, 0), edge=.006)
    timber("oak", (x, a, .2125), (x, b, .2125), .120, .175, .012, .05)
    box("iron_forged", (.052, b - a - .03, .020), (x, (a + b) / 2, RAIL - .010), edge=.003, rounds=1)
    for i in range(12):
        nail((x + (.018 if i % 2 else -.018), a + .2 + (b - a - .4) * i / 11, RAIL), (0, 0, 1), .014)
    for y in (a + .03, b - .03):                                # stops at the ends of the way
        box("iron_forged", (.052, .030, .060), (x, y, RAIL + .030), edge=.004, rounds=1)
    # the post stands beside the rail; a roller on its top meets the arm of the tray
    y = LAST - TIPS + HINGE[0] + .018 + .012
    z = HINGE[1] - ARM
    px = s * (RAIL_X - .115)
    sweep("iron_forged", bent([(s * (RAIL_X - .060), y, .20), (px, y, .20), (px, y, z + .02)], .035, 5), rect(.026, .020), edge=.002)
    rod("iron_forged", (px - .034, y, z), (px + .034, y, z), .018, 14)


def chain_works(s):
    """Wheel and chain at one side of the field. s: east or west."""
    y0, z0 = NORTH
    x, gx = s * CHAIN_X, s * GEAR_X
    side = "east" if s > 0 else "west"
    up = math.atan2(-y0, z0 - SHAFT)                            # where the pinion's tooth points, as the kit counts in a wheel stood up
    towards_ = math.atan2(y0, SHAFT - z0)
    with moving(f"{side}_wheel", (0, y0, z0), spin="x", ratio=SMALL / LARGE):
        gear("iron_forged", LARGE, MODULE, .045, (gx, 0, 0), Y90, spokes=6, hub=.062, bore=.026, phase=towards_ + pi + pi / LARGE)
        chain_wheel(x)
        a, b = sorted((s * (CHAIN_X - .030), s * (GEAR_X + .125)))
        rod("steel", (a, 0, 0), (b, 0, 0), .0265, 24, edge=.003)
    with moving(f"{side}_far_wheel", (0, *SOUTH), spin="x", ratio=SMALL / LARGE):
        chain_wheel(x)
        a, b = sorted((s * (CHAIN_X - .030), s * 5.585))
        rod("steel", (a, 0, 0), (b, 0, 0), .0225, 20, edge=.003)
    # posts either side of the gear with bronze bushes, on one stone
    stack("stone_cut", [(0, 0), (0, .110), (.014, .135)], .30, .34, (s * 5.54, y0, 0), edge=.007)
    for px in (5.452, 5.630):
        bearing_post(s * px, y0, z0, .135, .050, .115)
    # the southern wheel hangs on a post outside the chain
    bearing_post(s * 5.500, SOUTH[0], SOUTH[1], 0, .085, .120)
    for r in (-1, 1):
        sweep("oak", [(s * 5.500, SOUTH[0] + r * (.06 + .26 * math.sin(t)), .74 - .60 * (1 - math.cos(t))) for t in (pi / 2 * i / 8 for i in range(9))], rect(.050, .052), edge=.005, rounds=1)
        stack("stone_cut", [(0, 0), (0, .10), (.012, .13)], .15, .17, (s * 5.500, SOUTH[0] + r * .335, 0), edge=.005)
    # the bed: a slim beam between both runs, on which the upper one slides
    top = NORTH[1] + R - .0165
    a, b = NORTH[0] - R - .045, SOUTH[0] + R + .045
    timber("oak", (x, a, top - .050), (x, b, top - .050), .044, .088, .007, .05)
    box("iron_forged", (.024, a - b - .02, .006), (x, (a + b) / 2, top - .003), edge=.001, rounds=1)
    low = NORTH[1] - R - .0165
    for y in POSTS:
        px = s * 5.500
        foot_stone(px, y, .16, .17, .17)
        timber("oak", (px, y, .16), (px, y, top + .005), .066, .066, .009, .06)
        finial(px, y, top + .005)
        band(.066, .066, .030, (px, y, .20), .005)
        box("iron_forged", (.150, .034, .012), (s * (CHAIN_X + .070), y, top - .100), edge=.002, rounds=1)          # carries the bed
        sweep("iron_forged", [(s * (5.467 - .085 * (1 - math.cos(t))), y, top - .19 + .085 * math.sin(t)) for t in (pi / 2 * i / 6 for i in range(7))], rect(.020, .010), edge=.001)
        rod("iron_forged", (s * (CHAIN_X - .032), y, low - .012), (s * 5.470, y, low - .012), .012, 12)            # carries the lower run
        lathe("bronze", [(.012, s * CHAIN_X - .010), (.0165, s * CHAIN_X - .010), (.0165, s * CHAIN_X + .010), (.012, s * CHAIN_X + .010)], (0, y, low - .0165), Y90, sides=14)
        for q in (top - .100, low - .012):
            bolt((s * 5.533, y, q), towards((s, 0, 0)), .018)
    chain_(s, side)


def finial(x, y, z, w=.066):
    """The pointed end of a slim post, a little wider below its tip."""
    stack("oak", [(0, 0), (-.007, .010), (-.007, .022), (.004, .034), (.012, .050), (w / 2 - .002, .115)], w, w, (x, y, z), edge=.002)


def bearing_post(x, y, z, foot, wide, deep):
    """A post with a bronze bush in its head, bound by a forged strap."""
    if not foot:
        foot = .15
        foot_stone(x, y, foot, wide + .10, deep + .10)
    line = [(-deep / 2, foot), (deep / 2, foot), (deep / 2, z - .02)] + [(deep / 2 * math.cos(t), z - .02 + (deep / 2 + .022) * math.sin(t)) for t in (pi * i / 12 for i in range(1, 12))] + [(-deep / 2, z - .02)]
    plate("oak", line, wide, (x, y, 0), SIDE, holes=[circle(.034, 20, (0, z))], edge=.005, grain=1)
    lathe("bronze", [(.0265, -wide / 2 - .005), (.041, -wide / 2 - .005), (.041, -wide / 2), (.033, -wide / 2), (.033, wide / 2), (.041, wide / 2), (.041, wide / 2 + .005), (.0265, wide / 2 + .005), (.0265, -wide / 2 - .005)], (x, y, z), Y90, sides=24)
    band(wide, deep, .028, (x, y, foot + .06), .005)
    band(wide, deep, .024, (x, y, z - .085), .005)


def chain_wheel(x):
    step, line = 2 * pi / TEETH, []
    for i in range(TEETH):
        for f, r in ((-.40, R - .0135), (-.27, R - .003), (-.12, R + .016), (.12, R + .016), (.27, R - .003), (.40, R - .0135)):
            a = pi + step * (i + f)                             # a tooth at the top
            line.append((r * math.cos(a), r * math.sin(a)))
    with placed((x, 0, 0), Y90):
        plate("iron_forged", line, .014, holes=[[((.052 if abs(q) < 2 else .090) * math.cos(a + q * d), (.052 if abs(q) < 2 else .090) * math.sin(a + q * d)) for q, d in ((-1, .42), (1, .42), (2, .20), (-2, .20))] for a in (2 * pi * k / 5 for k in range(5))], edge=.0015, rounds=1)
        lathe("iron_forged", [(.022, -.026), (.036, -.026), (.040, -.022), (.040, .022), (.036, .026), (.022, .026)], sides=24)


def link(pin=False):
    """One link seen along y: a roller at its back end, two plates that stand wider apart in front. As a list of raw parts."""
    points, faces = [], []
    h = PITCH / 2
    for q in (-1, 1):
        k = len(points)
        for y, x0, x1, z in ((-h - .010, .0105, .0155, .0105), (0, .0125, .0175, .0085), (h + .010, .0165, .0215, .0105)):
            points += [(q * x0, y, -z), (q * x1, y, -z), (q * x1, y, z), (q * x0, y, z)]
        for i in range(2):
            faces += [tuple(k + c for c in (i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j))[::q] for j in range(4)]
        faces += [tuple(k + c for c in (3, 2, 1, 0))[::q], tuple(k + c for c in (8, 9, 10, 11))[::q]]
    for r, x, n in ((.0125, .0100, 10), (.0060, .0240, 6)):
        k = len(points)
        points += [(q * x, -h + r * math.cos(2 * pi * j / n), r * math.sin(2 * pi * j / n)) for q in (-1, 1) for j in range(n)]
        faces += [(k + j, k + n + j, k + n + (j + 1) % n, k + (j + 1) % n) for j in range(n)] + [tuple(k + j for j in range(n)), tuple(k + n + j for j in range(n - 1, -1, -1))]
    return coarse(finish(raw(points, faces), "iron_forged", None, 0, sharp=30))


def chain_(s, side):
    """Four pieces that each go on by one link and step back: two straight runs, two bends. And the link with the pin."""
    def spot(k):
        y, z, a = way(k)
        return at((0, y, z), turned(a))
    half = TEETH // 2
    with placed((s * CHAIN_X, 0, 0)):
        with moving(f"{side}_chain_top", run="top"):
            many(link, [spot(k) for k in range(RUN)])
        with moving(f"{side}_chain_low", run="low"):
            many(link, [spot(RUN + half + k) for k in range(RUN)])
        for name, c, first in (("south", SOUTH, RUN), ("north", NORTH, 2 * RUN + half)):
            with moving(f"{side}_chain_{name}", (0, *c), run="bend"):
                many(link, [at((0, -c[0], -c[1])) @ spot(first + k) for k in range(half)])
        with moving(f"{side}_pin", (0, *way(0)[:2]), run="pin"):
            t = -s
            for q in (-1, 1):
                box("bronze", (.006, .046, .030), (q * .0265, 0, 0), edge=.002, rounds=1)
            rod("steel", (t * .029, 0, 0), (t * (CHAIN_X - SLOT_X + .016), 0, 0), .0110, 16)
            lathe("bronze", [(.011, -.013), (.0175, -.013), (.0175, .013), (.011, .013)], (t * (CHAIN_X - SLOT_X), 0, 0), Y90, sides=20)


# ------------------------------------------------------------------------------------------------ main shaft, slide, gutter

LIFT_BELT, DRUM_BELT, SCREW_BELT = (-.480, .085), (.800, .195), (-5.180, .090)       # pulleys on the main shaft: x, radius


def main_shaft():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(6, BEARINGS)
        for s in (-1, 1):
            gear("iron_forged", SMALL, MODULE, .050, (s * GEAR_X, 0, 0), Y90, spokes=0, hub=.085, bore=.045, phase=math.atan2(NORTH[0], SHAFT - NORTH[1]))
        for x, r in (LIFT_BELT, DRUM_BELT, SCREW_BELT):
            pulley(x, r)
    for x in BEARINGS:
        stand(x, 0, braced=abs(x) > 3, sign=x == BEARINGS[0])


def slide():
    """Waxed boards on which the ears slide from the tray into the gutter; under their upper edge a row of small pointed arches."""
    (ya, za), (yb, zb) = BOARD_TOP, BOARD_LOW
    turn = turned(math.atan2(zb - za, yb - ya))
    long = math.dist(BOARD_TOP, BOARD_LOW)
    for a, b in ((-4.86, -2.115), (-1.885, 1.885), (2.115, 4.86)):
        n = round((b - a) / .235)
        with placed((0, (ya + yb) / 2, (za + zb) / 2), turn):
            for i in range(n):
                x0, x1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                box("oak", (x1 - x0 - .003, long, .022), ((x0 + x1) / 2, 0, -.011), edge=.003, rounds=1, grain=1)
            for x in (a - .012, b + .012):                      # sides that keep the ears off the bearings
                plate("oak", [(-long / 2, -.045), (long / 2, -.045), (long / 2, .050), (-long / 2 + .03, .085), (-long / 2, .070)], .022, (x, 0, 0), SIDE, edge=.004, rounds=1, grain=0)
        m = round((b - a) / .46)
        each = (b - a) / m
        with placed((0, ya + .045, 0), FRONT):
            for i in range(m):
                x = a + each * (i + .5)
                hole = arch_hole(each - .085, .072, .22, x, .80, 6)
                plate("oak", [(x - each / 2 + .001, .055), (x + each / 2 - .001, .055), (x + each / 2 - .001, za - .040), (x - each / 2 + .001, za - .040)], .036, holes=[hole], edge=.004, rounds=1, grain=0)
        for i in range(m + 1):
            x = a + each * i
            x += .04 if i == 0 else -.04 if i == m else 0
            stack("stone_cut", [(0, 0), (0, .040), (.010, .055)], .13, .13, (x, ya + .045, 0), edge=.005)


def gutter():
    """The trough in which the screw turns, cut from stone, on low feet of its own. In the middle it is open to the north, where the lift takes over."""
    (y, z), r, rim = SCREW, SCREW_R + .016, .345
    lathe_ = [(y - r * math.cos(t), z - r * math.sin(t)) for t in (pi * i / 12 for i in range(13))]
    full = [(y - .245, 0), (y + .245, 0), (y + .245, rim - .02), (y + .235, rim), (y + r, rim)] + lathe_[::-1] + [(y - r, rim), (y - .235, rim), (y - .245, rim - .02)]
    low = lathe_[:9]
    open_ = [(y - .245, 0), (y + .205, 0), (low[-1][0] + .012, low[-1][1] - .010)] + low[::-1] + [(y - r, rim), (y - .235, rim), (y - .245, rim - .02)]
    cuts = [-GUTTER_X + (GUTTER_X - .40) * i / 5 for i in range(6)]
    for a, b in zip(cuts, cuts[1:]):
        for q in (-1, 1):
            m = q * (a + b) / 2
            plate("stone_cut", full, b - a - .005, (m, 0, 0), SIDE, edge=.006, rounds=1, grain=0)
        for q in (-1, 1):
            if b < -.5:
                cramp(q * b, y + .200, rim, turned(0, 0, 0))
    plate("stone_cut", open_, .795, (0, 0, 0), SIDE, edge=.006, rounds=1, grain=0)
    for q in (-1, 1):                                           # end stones with the bearings
        x = q * (GUTTER_X + .035)
        plate("stone_cut", [(y - .245, 0), (y + .245, 0), (y + .245, rim), (y + .10, rim + .055), (y - .10, rim + .055), (y - .245, rim)], .065, (x, 0, 0), SIDE, holes=[circle(.036, 20, (y, z))], edge=.006, rounds=1, grain=0)
        bush((x, y, z), .0225, .068)


def flight(a, b, hand, sides=14):
    """The blade of a screw round x from a to b: thin, seen from both sides."""
    n = round((b - a) / SCREW_PITCH * sides)
    points, faces = [], []
    for i in range(n + 1):
        x, t = a + (b - a) * i / n, hand * 2 * pi * (b - a) * i / n / SCREW_PITCH
        c, s = math.cos(t), math.sin(t)
        for r, w in ((.020, .005), (SCREW_R, .0025)):
            points += [(x - w, r * c, r * s), (x + w, r * c, r * s)]
    for i in range(n):
        k, m = 4 * i, 4 * i + 4
        faces += [(k, k + 2, m + 2, m), (k + 3, k + 1, m + 1, m + 3), (k + 2, k + 3, m + 3, m + 2)]
    faces += [(0, 1, 3, 2), (4 * n + 2, 4 * n + 3, 4 * n + 1, 4 * n)]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return coarse(finish(mesh, "iron_forged", None, 0, sharp=40))


def screw():
    """Left-handed in one half, right-handed in the other, so that both bring the ears to the middle, where four paddles throw them on the lift."""
    y, z = SCREW
    a, b = .46, 4.90
    with moving("screw", (0, y, z), spin="x", ratio=-SCREW_TURNS):
        rod("iron_forged", (-5.225, 0, 0), (5.075, 0, 0), .0225, 16)
        flight(a, b, -1)
        flight(-b, -a, 1)
        for k in range(4):
            with placed(turn=turned(pi / 2 * k + .3)):
                box("oak", (.70, .012, .085), (0, 0, .090), edge=.003, rounds=1)
                for x in (-.24, .24):
                    box("iron_forged", (.030, .010, .110), (x, .011, .075), edge=.002, rounds=1)
        pulley(SCREW_BELT[0], .180, bore=.0225)
        for x in (5.068, -5.225):
            collar(x, 0, 0, (1, 0, 0), .0225, .020, .012)
    strap(SCREW_BELT[0], (0, SHAFT, SCREW_BELT[1]), (y, z, .180))
    # what lies between the turns of the screw goes with them; after one pitch it looks the same again
    for s, name in ((1, "east"), (-1, "west")):
        count = int((b - a) / SCREW_PITCH) - 1
        first = a + .10
        with moving(f"{name}_ears", (0, y, z), run="screw", side=s):
            for v in range(2):
                many(lambda: handful(.215, .040, 12, 20 + v + s), [at((s * (first + SCREW_PITCH * (i + .92)), .010 - .045 * v, .066 + .012 * v), turned(0, 0, pi / 2 + .25 * (-1) ** (i + v))) for i in range(count)])
