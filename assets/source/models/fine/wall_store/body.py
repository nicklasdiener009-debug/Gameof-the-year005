"""Wall store, 4 x 4 x 4 m: a small tower of cut stone that feeds the walls around it. x east, y north, z up.

The goods: two belts come in from the south, 1 m above the ground, each through the pointed arch of its own gabled porch. The porch is
open at the sides, so one sees how a good drops off the drum of the belt onto an oak chute, which turns it towards the middle and
through a hatch with leather strips into the tower. There it lies on racks in the east and west: cut stone below, bricks on the
first shelf, iron on the second. Behind a tall pointed slot on either side three boards hang one behind the other, each with a
bronze edge. They hide the racks when the store is empty; as it fills, the lowest rises fastest, picks up the next and so on, and the
goods come into sight from the bottom up. When it is full all three stand one behind the other above the slot, inside the wall.

The upkeep: four iron rods leave the foot of the tower, one on each side, and run in channels of stone to the edge, where they go into
the ground.

What carries: buttresses take the thrust of the roof at the two free corners in the north. The load of the small crane goes from its jib
through the brace into the mast, and from there through two iron collars into the north-western buttress. Its chain runs over two
sheaves down to a windlass on the mast; it lifts stones from the stack in the west to the mason's bench in the north.
"""
from parts.belt_straight import AXLE, IN, OUT, TALL, TOP
from parts.house import arch_hole, brace, fill_board, gable_roof, hip_roof, verge
from parts.machine import *
from parts import house

T, MID = 1.150, .300                         # tower: half its side, y of its middle
THICK, THIN = .220, .130                     # its walls in the south and north, those with the slots
FLOOR, FOOT, ROWS, ROW = .100, .340, 8, .2325        # paving, plinth, courses above it
CORNICE = FOOT + ROWS * ROW                  # 2.20
EAVES, PITCH = 2.440, 49
SLOT = dict(m=0.0, wide=.80, low=FOOT, spring=1.250, sharp=.90)      # in the east and west wall
HATCH = dict(wide=.50, low=FOOT + ROW, spring=1.090, sharp=.80)      # in the south wall, at x -SHIFT and SHIFT
SHIFT = .740
NICHE = dict(m=-.360, wide=.960, low=FOOT + 2 * ROW, spring=1.240, sharp=.80)      # in the north wall, over the bench
house.KINDS["tile_small"] = dict(house.KINDS["tile"], wide=.160, show=.148, thick=.014)       # a small roof has small tiles
BAND = .095                                  # stones round an opening
GATE = dict(m=0.0, wide=.860, low=.745, spring=1.180, sharp=.66)     # the arch of a porch
PORCH, FRONT_Y, PORCH_EAVES, PORCH_PITCH = .600, -1.620, 1.420, 50   # half its width, front, its roof
SOUTH = MID - T                              # -.85, the tower's southern face
RODS = {"s": (0, -1), "n": (-.45, 1), "e": (-.30, 1), "w": (-.30, -1)}       # place along the wall, way
BOARD_LOW, BOARD_HIGH, BOARD_STEP = .420, .520, .490


# ------------------------------------------------------------------------------------------------ cut stone

def reach(z, hole, more=0.0):
    """Half the width of a pointed opening at height z, `more` further out; 0 above and below it."""
    if z < hole["low"] - 1e-6:
        return 0
    if z < hole["spring"]:
        return hole["wide"] / 2 + more
    r = hole["wide"] * hole["sharp"]
    left = (r + more) ** 2 - (z - hole["spring"]) ** 2
    return max(0, math.sqrt(left) - r + hole["wide"] / 2) if left > 0 else 0


def stone(z0, z1, left, right, thick, face=0.0, joint=.004, edge=.007):
    """One stone of a wall in x, z: its front at y = face, looking to -y. left(z), right(z): its sides."""
    a, b = z0 + joint / 2, z1 - joint / 2
    out = face + dice().uniform(-.003, .003)
    sides = [left(a), left(b), right(a), right(b)]
    if max(sides[:2]) - min(sides[:2]) < 1e-6 and max(sides[2:]) - min(sides[2:]) < 1e-6:
        if sides[2] - sides[0] > .03:
            box("stone_cut", (sides[2] - sides[0] - joint, thick, b - a), ((sides[0] + sides[2]) / 2, out + thick / 2, (a + b) / 2), edge=edge, rounds=1, grain=0)
        return
    zs = [a + (b - a) * i / 4 for i in range(5)]
    line = [(right(z) - joint / 2, z) for z in zs] + [(left(z) + joint / 2, z) for z in reversed(zs)]
    keep = [p for p, z in zip(line, zs + zs[::-1]) if right(z) - left(z) > joint * 1.5]
    keep = flat(keep) if len(keep) > 2 else []
    if len(keep) > 2 and area(keep) > 4e-4:
        plate("stone_cut", keep, thick, (0, out + thick / 2, 0), FRONT, edge=edge, rounds=1, grain=0)


def ashlar(rows, half, holes=(), thick=THICK, long=.42, face=0.0, odd=0):
    """Courses of stones, each half a stone further than the one below. half(c, z): half the width of course c.
    holes: openings, their stones around them are left free."""
    for c, (z0, z1) in enumerate(rows):
        middle = (z0 + z1) / 2
        cuts = [(lambda z, c=c: -half(c, z), None)]
        for hole in sorted(holes, key=lambda h: h["m"]):
            if max(reach(z, hole, BAND) for z in (z0 + .001, middle)) > 0:
                cuts.append((lambda z, h=hole: h["m"] + reach(z, h, BAND + .002), lambda z, h=hole: h["m"] - reach(z, h, BAND + .002)))
        cuts.append((None, lambda z, c=c: half(c, z)))
        for (start, _), (_, stop) in zip(cuts, cuts[1:]):
            a, b = start(middle), stop(middle)
            n = max(1, round((b - a) / long))
            if (c + odd) % 2 and n > 1:
                lines = [a + (b - a) * (i - .5) / (n - .0 if n > 2 else n) for i in range(1, n + 1)]
                lines = [x for x in lines if a + .09 < x < b - .09]
            else:
                lines = [a + (b - a) * i / n for i in range(1, n)]
            sides = [start] + [(lambda z, x=x + dice().uniform(-.02, .02): x) for x in lines] + [stop]
            for left, right in zip(sides, sides[1:]):
                stone(z0, z1, left, right, thick, face)


def dressed(hole, deep, face=0.0, rows=(), stones=5, out=.018):
    """The stones round an opening: jambs that reach out in turn, wedge stones above, a roll at the inner edge."""
    m, w = hole["m"], hole["wide"] / 2
    for s in (-1, 1):
        for z0, z1 in rows:
            box("stone_cut", (BAND - .002, deep, z1 - z0 - .004), (m + s * (w + BAND / 2), face - out + deep / 2, (z0 + z1) / 2), edge=.007, rounds=1, grain=2)
    pointed_stones("stone_cut", hole["wide"], hole["spring"], BAND - .002, deep, (m, face - out + deep / 2, 0), sharp=hole["sharp"], stones=stones, joint=.003, edge=.007)
    peak = tip(hole["wide"], hole["spring"], hole["sharp"])     # a keystone closes the point
    plate("stone_cut", [(m, peak - .004), (m + .042, peak + .030), (m + .050, peak + BAND + .030), (m, peak + BAND + .062), (m - .050, peak + BAND + .030), (m - .042, peak + .030)],
          deep + .012, (0, face - out + deep / 2 - .006, 0), FRONT, edge=.006, rounds=1)
    line = [(-w, hole["low"] + .008)] + pointed(hole["wide"], hole["spring"], 12, hole["sharp"]) + [(w, hole["low"] + .008)]
    sweep("stone_cut", [(m + x, face - out - .002, z) for x, z in outward(line, .020)], .013, round_=0)


def core(half, low, high, holes, thick=.170, back=.014):
    """Mortar and rubble behind the stones: no light comes through the joints."""
    rings = [[(h["m"] + x, z) for x, z in arch_hole(h["wide"], h["low"], h["spring"], 0, h["sharp"], 10, BAND * .5)] for h in holes]
    plate("stone_cut", [(-half, low), (half, low), (half, high), (-half, high)], thick, (0, back + thick / 2, 0), FRONT, holes=rings, edge=0)


def side(name):
    """Place of a wall of the tower: x along it, its outer face at y 0, y into the tower."""
    a = {"s": 0, "e": pi / 2, "n": pi, "w": -pi / 2}[name]
    return at((0, MID, 0), turned(0, 0, a)) @ at((0, -T, 0))


COURSES = [(FOOT + ROW * i, FOOT + ROW * (i + 1)) for i in range(ROWS)]


def tower():
    base = [(-.14, .036), (.060, .036), (.060, FOOT - .070), (.044, FOOT - .052), (.018, FOOT - .020), (.012, FOOT - .004), (-.14, FOOT - .004)]
    top = [(-.16, CORNICE + .002), (.004, CORNICE + .002), (.012, CORNICE + .018)] + [(.012 + .046 * (1 - math.cos(t)), CORNICE + .018 + .034 * math.sin(t)) for t in (pi / 2 * i / 4 for i in range(1, 5))] + [(.062, CORNICE + .086), (-.16, CORNICE + .086)]
    for i, name in enumerate("senw"):
        holes = [SLOT] if name in "ew" else [dict(HATCH, m=s * SHIFT) for s in (-1, 1)] if name == "s" else [NICHE]
        thick, other = (THIN, THICK) if name in "ew" else (THICK, THIN)
        with placed((0, 0, 0), side(name)):
            ashlar(COURSES, lambda c, z, i=i: T if (c + i) % 2 else T - other - .004, holes, thick, odd=i // 2)
            core(T - .014, .05, CORNICE + .08, [] if name == "n" else holes, thick - .030, .066 if name == "n" else .014)
            for line in (base, top):
                n = 4
                for k in range(n):
                    a, b = -T + 2 * T * k / n, -T + 2 * T * (k + 1) / n
                    mitred("stone_cut", line, a + .002 * (k > 0), b - .002 * (k < n - 1), k == 0, k == n - 1, edge=.006)
            for hole in holes:
                rows = [(z0, z1) for z0, z1 in COURSES if z0 >= hole["low"] - .01 and z1 <= hole["spring"]]
                rows.append((rows[-1][1], hole["spring"]))
                dressed(hole, thick + .015 if name != "n" else .085, rows=rows, stones=4 if name == "s" else 6)
            if name == "n":                                 # the back of the niche, thin stones
                w = lambda z: reach(z, NICHE) + .02
                for c, (z0, z1) in enumerate(COURSES[2:]):
                    lines = (-.17, .16) if c % 2 else (0,)
                    ends = [lambda z: -w(z)] + [lambda z, x=x: max(-w(z), min(w(z), x)) for x in lines] + [w]
                    with placed((NICHE["m"], 0, 0)):
                        for left, right in zip(ends, ends[1:]):
                            stone(z0, min(z1, tip(NICHE["wide"], NICHE["spring"], NICHE["sharp"]) + .02), left, right, .030, .050)
            timber("oak", (-T - .02, .085, CORNICE + .148), (T + .02, .085, CORNICE + .148), .120, .120, .014, .10)     # wall plate
            for k in range(6):                              # rafters under the eaves, their ends cut to a nose
                x = (k / 5 - .5) * 2 * (T - .10)
                t = math.radians(PITCH)
                with placed((0, 0, 0), at((x, 0, EAVES), turned(t))):
                    plate("oak", [(-.205, -.026), (-.205, -.045), (-.185, -.075), (-.135, -.100), (.26, -.100), (.26, -.026)], .058, turn=SIDE, edge=.004, rounds=1, grain=1)
    for x in (-1, 1):                                       # halved corners of the wall plate
        for y in (-1, 1):
            for q in (-.025, .025):
                peg((x * (T - .085) + q, MID + y * (T - .025), CORNICE + .148 + q), (0, y, 0), .011)


def buttress(x):
    """Stands across the corner, two slopes shed the rain."""
    t = math.radians(45) * x
    with placed((x * T, MID + T, 0), turned(0, 0, pi - t)):     # outwards is -y
        def block(z0, z1, wide, deep, parts_=1):
            for k in range(parts_):
                a = -wide / 2 + wide * k / parts_
                box("stone_cut", (wide / parts_ - .004 * (parts_ > 1), deep + .10, z1 - z0 - .004), (a + wide / parts_ / 2, .05 - deep / 2 + dice().uniform(-.002, .002), (z0 + z1) / 2), edge=.007, rounds=1, grain=0)

        def slope(z0, z1, wide, deep, less):
            line = [(.10, z0 + .002), (-deep - .022, z0 + .002), (-deep - .022, z0 + .026), (-deep + .004, z0 + .034), (less, z1), (.10, z1)]
            plate("stone_cut", line[::-1], wide + .030, turn=SIDE, edge=.006, rounds=1, grain=2)
        for wide, deep, high in ((.300, .38, .31), (.235, .325, 1.10), (.215, .185, 1.68)):      # no light through the joints
            box("stone_cut", (wide, deep, high - .04), (0, -deep / 2, (high + .04) / 2), edge=0)
        block(.036, .27, .36, .44)
        slope(.27, .36, .34, .42, -.36)
        for i in range(3):
            block(.36 + .235 * i, .36 + .235 * (i + 1), .270, .36, 1 + i % 2)
        slope(1.065, 1.240, .270, .36, -.23)
        for i in range(2):
            block(1.240 + .215 * i, 1.240 + .215 * (i + 1), .250, .22, 2 - i % 2)
        slope(1.670, 1.930, .250, .22, .03)


def roofs():
    with placed((0, MID, 0)):
        top = hip_roof("tile_small", 2 * T, 2 * T, EAVES, PITCH, over=.225, rafters=False, wood="oak")
        t = math.radians(PITCH)
        for x in (-1, 1):                                   # oak under the hip tiles
            for y in (-1, 1):
                q = T + .20 * math.cos(t)
                beam("oak_dark", (x * q, y * q, EAVES - .20 * math.sin(t) + .036), (x * .06, y * .06, top - .06 * math.tan(t) + .036), .110, .075, edge=0)
    # a bronze hood closes the hips, on it a spindle with the pointer
    z = top - .160
    with placed((0, MID, z)):
        slope = 1 / math.tan(math.radians(PITCH))
        skirt = [(((.160 - h) * slope + .125 + .022 * max(0, 1 - h / .06) ** 2) * math.sqrt(2), h) for h in (0, .02, .04, .07, .11, .155)]
        lathe("bronze", [(skirt[0][0] - .012, -.004)] + skirt + [(.095, .215), (.050, .245)], sides=4, start=pi / 4, end=pi / 4 + 2 * pi, edge=.004, rounds=2)
        for a in range(4):                                  # rolls on its corners
            with placed(turn=turned(0, 0, pi / 4 + pi / 2 * a)):
                sweep("bronze", [(q + .001, 0, h) for q, h in skirt] + [(.103, 0, .213)], .011, round_=0)
        lathe("bronze", [(.052, .216), (.062, .224), (.060, .238), (.034, .248), (.028, .266), (.048, .284), (.055, .304), (.048, .324), (.022, .342), (.013, .354), (.011, .402), (0, .428)], sides=28)
        high = .375
        with placed((0, 0, high), turned(0, 0, math.radians(35))):
            lathe("bronze", [(.010, -.016), (.018, -.012), (.018, .012), (.010, .016)], sides=14)
            head = [(.250, 0), (.150, .036), (.166, .008), (.018, .006), (.018, -.006), (.166, -.008), (.150, -.036)]
            tail = [(-.018, -.006), (-.018, .006), (-.110, .008), (-.150, .040), (-.230, .040), (-.200, 0), (-.230, -.040), (-.150, -.040), (-.110, -.008)]
            for line in (head, tail):
                plate("bronze", line if area(line) > 0 else line[::-1], .009, turn=X90, edge=.0015, rounds=1)


# ------------------------------------------------------------------------------------------------ the porches and the way in

def slab4(surface, top, down, **more):
    """A board with four corners anywhere, `down` is the way to its other face."""
    top = [V(p) for p in top]
    points = top + [p + V(down) for p in top]
    faces = [(0, 1, 2, 3), (7, 6, 5, 4)] + [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, None, .004, rounds=1, **more)


def porch(s):
    """Stands round x = s. Its outer side is that of s."""
    t = math.tan(math.radians(PORCH_PITCH))
    line = lambda z: min(PORCH, (PORCH_EAVES + PORCH * t - .045 - z) / t)        # the stone ends below the boards
    with placed((s, FRONT_Y, 0)):
        low = [(.036, .270), (.270, .480), (.480, .700)]
        ashlar(low[:1], lambda c, z: PORCH + .030, thick=.26, long=.50, face=-.030)
        ashlar(low[1:], lambda c, z: PORCH, thick=.20, long=.42, odd=1)
        box("stone_cut", (2 * PORCH - .03, .16, .66), (0, .105, .37), edge=0)
        # the sill that carries the belt: it juts out over a hollow
        sill = [(.20, .702), (-.030, .702)] + [(-.030 - .055 * (1 - math.cos(a)), .702 + .024 * math.sin(a)) for a in (pi / 2 * i / 4 for i in range(1, 5))] + [(-.090, .743), (.20, .743)]
        for k in range(2):
            plate("stone_cut", sill[::-1], PORCH + .015 - .003, ((k - .5) * (PORCH + .015), 0, 0), SIDE, edge=.006, rounds=1, grain=2)
        rows = [(.745, .962), (.962, GATE["spring"])]
        for w in (-1, 1):                                   # piers
            for i, (z0, z1) in enumerate(rows):
                x0, x1 = GATE["wide"] / 2 + BAND, PORCH
                box("stone_cut", (x1 - x0 - .004, .20, z1 - z0 - .004), (w * (x0 + x1) / 2, .10, (z0 + z1) / 2), edge=.006, rounds=1)
            box("stone_cut", (.030 + PORCH - GATE["wide"] / 2, .25, .036), (w * ((PORCH + GATE["wide"] / 2) / 2 + .012), .10, GATE["spring"] - .012), edge=.007, rounds=1)
        dressed(GATE, .235, rows=[(.745, .962), (.962, GATE["spring"] - .032)], stones=5)
        for z0, z1 in ((GATE["spring"] + .008, 1.420), (1.420, 1.640), (1.640, 2.060)):       # beside and above the arch
            arch = lambda z: max(.0015, reach(z, GATE, BAND + .002))
            stone(z0, z1, arch, lambda z: max(line(z), arch(z)), .20)
            stone(z0, z1, lambda z: -max(line(z), arch(z)), lambda z: -arch(z), .20)
        # low walls at the sides with a coping
        for w in (-1, 1):
            long = SOUTH - .062 - FRONT_Y - .202
            with placed((w * PORCH, .202 + long / 2, 0), turned(0, 0, w * pi / 2)):
                for i, (z0, z1) in enumerate(low):
                    cut_ = (.06, -.05, .03)[i]
                    for a, b in ((-long / 2, cut_), (cut_, long / 2)):
                        box("stone_cut", (b - a - .004, .13, z1 - z0 - .004), ((a + b) / 2, .065, (z0 + z1) / 2), edge=.006, rounds=1, grain=0)
                box("stone_cut", (long - .002, .160, .045), (0, .062, .7235), edge=.007, rounds=1, grain=0)
        box("stone_cut", (2 * PORCH - .1, SOUTH - FRONT_Y - .1, .06), (0, .40, .07), edge=0)
        # oak above them: plates from the arch to the tower, a post where there is no tower behind
        for w in (-1, 1):
            x, end = w * (PORCH - .055), SOUTH - FRONT_Y - .004
            if w == s:
                end -= .010
            timber("oak", (x, .203, PORCH_EAVES - .090), (x, end, PORCH_EAVES - .090), .080, .090, .010, .06)
        x, y = s * (PORCH - .055), SOUTH - FRONT_Y - .115
        timber("oak", (x, y, .747), (x, y, PORCH_EAVES - .136), .080, .080, .010, .08)
        shoe(x, y, .080, .080, .748, .085, faces=(1, 3))
        brace((x, y - .041, PORCH_EAVES - .136), (0, -1), .26, .30, .050, .045)
        for q in (-1, 1):
            peg((x + q * .040, y, PORCH_EAVES - .100), (q, 0, 0), .010)
    # its roof
    a, b = FRONT_Y - .130, SOUTH - .004
    with placed((s, (a + b) / 2, 0), turned(0, 0, pi / 2)):
        gable_roof("tile_small", b - a, 2 * PORCH, PORCH_EAVES, PORCH_PITCH, over=.105, ends=0, rafters=False, bargeboards=False, seed=5 + s)
        beam("oak_dark", (.01 - (b - a) / 2, 0, PORCH_EAVES + PORCH * math.tan(math.radians(PORCH_PITCH)) + .020), ((b - a) / 2, 0, PORCH_EAVES + PORCH * math.tan(math.radians(PORCH_PITCH)) + .020), .120, .070, edge=0)
        verge(-(b - a) / 2 + .001, 2 * PORCH, PORCH_EAVES + .020, PORCH_PITCH, .115, "oak", .125, .034)
    with placed((s, FRONT_Y, 0)):                           # the ends of the plates carry the bargeboards
        for w in (-1, 1):
            box("oak", (.080, .130, .080), (w * (PORCH - .055), -.0655, PORCH_EAVES - .085), edge=.006, rounds=1, grain=1)
    # north of the porch, beside the tower, a board closes the end of the tiles
    lean = turned(0, s * math.radians(PORCH_PITCH))
    top = PORCH_EAVES + PORCH * t
    x0, x1 = T + .006, 1 + PORCH + .062
    rise = lambda x: top - (x - 1) * t
    slab4("oak", [(s * x0, SOUTH + .001, rise(x0) + .020), (s * x1, SOUTH + .001, rise(x1) + .020), (s * x1, SOUTH + .001, rise(x1) - .075), (s * x0, SOUTH + .001, rise(x0) - .115)], (0, .030, 0), grain=0)


def way_in(s):
    """Belt, chute, and the hatch with its strips."""
    belt_in("belt_in_1" if s < 0 else "belt_in_2", s, -2.0, .65, trestle=False)
    # the chute: a hopper that narrows and turns, then a straight throat through the wall. (y, height, middle, half width)
    ways = ((-1.180, .905, s, .330), (-.875, .690, s * SHIFT, .226), (-.600, .600, s * SHIFT, .222))
    for part, ((y0, z0, m0, w0), (y1, z1, m1, w1)) in enumerate(zip(ways, ways[1:])):
        spot = lambda f, u, up=0.0: (m0 + (m1 - m0) * f + u * (w0 + (w1 - w0) * f), y0 + (y1 - y0) * f, z0 + (z1 - z0) * f + up)
        for i in range(4):                                  # floor of four boards along the way
            a, b = -1 + i / 2 + .006, -1 + (i + 1) / 2 - .006
            slab4("oak", [spot(0, a), spot(0, b), spot(.994, b), spot(.994, a)], (0, -.008, -.020), grain=1)
        for w in (-1, 1):                                   # cheeks, higher where the goods are turned, a band of iron on them
            high = .19 if w == s else .13
            slab4("oak", [spot(0, w, -.034), spot(1, w, -.034), spot(1, w, high), spot(0, w, high)], (w * .020, 0, 0), grain=1)
            sweep("iron_forged", [V(spot(f, w, high)) + V((w * .010, 0, .003)) for f in (0, 1)], rect(.024, .006), edge=0)
    y, z = -1.120, .800                                     # what carries it: a bearer from wall to wall, a trestle at the hatch
    timber("oak_dark", (s - PORCH + .126, y, z), (s + PORCH - .126, y, z), .055, .060, .006, .04)
    for w in (-1, 1):
        box("oak_dark", (.050, .055, z - .030 - .746), (s + w * (PORCH - .152), y, (z - .030 + .746) / 2), edge=.003, rounds=1)
    y, z = -.945, .690
    timber("oak_dark", (s * SHIFT - .27, y, z), (s * SHIFT + .27, y, z), .050, .055, .006, .04)
    for w in (-1, 1):
        box("oak_dark", (.050, .050, z - .0275 - .10), (s * SHIFT + w * .21, y, (z - .0275 + .10) / 2), edge=.003, rounds=1)
    hole = dict(HATCH, m=0.0)
    count, top = 5, tip(HATCH["wide"], HATCH["spring"], HATCH["sharp"])
    for i in range(count):
        x = HATCH["wide"] * ((i + .5) / count - .5)
        w = HATCH["wide"] / count * .47
        high = next(z for z in (top - q * .01 for q in range(200)) if reach(z, hole) >= max(0, abs(x) - w * .8)) + .03
        long = high - .800 - dice().uniform(0, .03)
        swing = dice().uniform(-.015, .015)
        path = [(s * SHIFT + x + swing * f * f, SOUTH + .175 + (i % 2) * .010 + .012 * math.sin(f * 3 + i), high - long * f) for f in (q / 5 for q in range(6))]
        sweep("leather", path, rect(2 * w, .007), edge=0)
    rod("iron_forged", (s * SHIFT - .29, SOUTH + .180, top - .02), (s * SHIFT + .29, SOUTH + .180, top + .035), .010, 10, edge=0)


# ------------------------------------------------------------------------------------------------ the racks and the fill boards

def bricks(x0, x1, y0, z0, rows, seed):
    """A stack laid dry, headers and stretchers in turn."""
    d = random.Random(seed)
    for r in range(rows):
        each = .118 if r % 3 != 1 else .238
        n = int((x1 - x0) / each)
        left = x0 + (x1 - x0 - n * each) / 2
        for i in range(n):
            deep = .238 if each < .2 else .113
            box("brick_fire", (each - .006, deep, .066), (left + each * (i + .5) + d.uniform(-.002, .002), y0 + deep / 2 + d.uniform(0, .008), z0 + .0335 + r * .067), turned(0, 0, d.uniform(-.015, .015)), edge=.004, rounds=1, grain=0)


def rack(name):
    """Behind the slot, seen from outside: x along the wall, y into the tower."""
    front, back, half = .345, .640, .520
    with placed((0, 0, 0), side(name)):
        for x in (-half, half):
            timber("oak", (x, front + .035, .10), (x, front + .035, 2.20), .065, .065, .008, .05)
            timber("oak", (x, back, .10), (x, back, 2.20), .065, .065, .008, .05)
        shelves = (.340, .860, 1.370)
        for z in shelves:
            for x in (-half, half):
                box("oak", (.050, back - front - .064, .055), (x, (front + back + .035) / 2, z - .058), edge=.004, rounds=1)
            for i in range(3):
                d = (back + .03 - front) / 3
                box("oak", (2 * half - .07, d - .004, .028), (0, front + d * (i + .5), z - .014), edge=.004, rounds=1, grain=0)
        box("oak_dark", (2.0, .020, 2.05), (0, back + .06, 1.20), edge=0)
        d = random.Random(3 if name == "e" else 8)
        for r in range(2):                                  # cut stones
            for x in ((-.30, 0, .30), (-.36, -.12, .16, .37))[r] if name == "e" else ((-.35, -.10, .17, .38), (-.29, .02, .32))[r]:
                w = .290 if (r == 0) == (name == "e") else {-.36: .20, -.35: .20, -.12: .27, -.10: .28, .16: .27, .17: .24, .37: .13, .38: .16}[x]
                box("stone_cut", (w, .230, .205), (x, front + .115 + d.uniform(0, .02), .445 + .208 * r), edge=.006, rounds=1)
        bricks(-.445, .445, front, .862, 5, 11 if name == "e" else 12)
        z = 1.372                                           # iron: plates that lie, bars whose ends show, a keg of nails would be next
        for r in range(4):
            for i in range(7 - r % 2):
                x = -.40 + .062 * i + .031 * (r % 2)
                box("iron_forged", (.046, .27, .046), (x, front + .140 + d.uniform(-.012, .012), z + .024 + r * .0475), edge=.003, rounds=1, grain=1)
        for r in range(9):
            box("iron_forged", (.330 + d.uniform(-.004, .004), .25, .016), (.235 + d.uniform(-.006, .006), front + .130 + d.uniform(-.008, .008), z + .009 + r * .0172), turned(0, 0, d.uniform(-.02, .02)), edge=.002, rounds=1)
        # guides of the boards: an iron channel on each side, in front of the posts
        for x in (-1, 1):
            for y in (.1360, .1880, .2400, .2920):
                box("iron_forged", (.040, .005, 1.98), (x * .505, y, .36 + .99), edge=0)
            box("iron_forged", (.006, .162, 1.98), (x * .526, .2140, .36 + .99), edge=0)
        sill = [(.133, FOOT - .002), (-.045, FOOT - .002), (-.045, FOOT + .018), (.02, FOOT + .056), (.133, FOOT + .066)]
        plate("stone_cut", sill, SLOT["wide"] - .004, turn=SIDE, edge=.005, rounds=1, grain=2)
        full = tip(SLOT["wide"], SLOT["spring"], SLOT["sharp"]) + .020
        for i in range(3):
            low = BOARD_LOW + BOARD_STEP * i
            fill_board(f"fill_{'east' if name == 'e' else 'west'}_{('low', 'middle', 'high')[i]}", .985, BOARD_HIGH, full - low, (0, .1620 + .052 * i, low), foot=.075)


# ------------------------------------------------------------------------------------------------ paving and rods

def ground():
    box("stone_cut", (3.94, 3.94, .036), (0, 0, .018), edge=.006, rounds=1)
    d = random.Random(5)
    e, g = 1.985, .100                                      # outer edge, half a channel

    def flags(x0, x1, y0, y1, nx=1, ny=1):
        for r in range(ny):
            shift = 0 if r % 2 == 0 or nx < 2 else .22
            cuts = [x0] + [x0 + (x1 - x0) * (i + shift + d.uniform(-.05, .05)) / nx for i in range(1, nx)] + [x1]
            for a, b in zip(cuts, cuts[1:]):
                p, q = y0 + (y1 - y0) * r / ny, y0 + (y1 - y0) * (r + 1) / ny
                high = FLOOR - .036 - d.uniform(0, .003)
                box("stone_cut", (b - a - .005, q - p - .005, high), ((a + b) / 2, (p + q) / 2, .036 + high / 2), edge=.008, rounds=1, grain=0 if b - a > q - p else 1)
    f, o, w = FRONT_Y - .032, 1 + PORCH + .032, T + .062     # front of the porches, their outer side, the plinth
    ry = RODS["e"][0]
    for s in (-1, 1):
        def both(x0, x1, *more):
            flags(*((x0, x1) if s > 0 else (-x1, -x0)), *more)
        both(g, e, -e, f, 3)
        both(g, 1 - PORCH - .032, f, SOUTH - .062, 1, 2)
        both(o, e, f, SOUTH - .062, 1, 2)
        both(w, e, SOUTH - .062, ry - g, 1, 1)
        both(w, e, ry + g, MID + T + .062, 2, 3)
    rn = RODS["n"][0]
    flags(-e, rn - g, MID + T + .062, e, 3)
    flags(rn + g, e, MID + T + .062, e, 4)
    for name, (along, way) in RODS.items():
        wall = {"s": -SOUTH, "n": MID + T, "e": T, "w": T}[name]
        turn = {"s": 0, "e": pi / 2, "n": pi, "w": -pi / 2}[name]
        x = {"s": along, "e": along, "n": -along, "w": -along}[name]
        with placed((0, 0, 0), turned(0, 0, turn)):         # outwards is -y
            r, z = .021, .036 + .0225
            path = [(x, .02 - wall, .47), (x, -wall - .055, .47)]
            path += [(x, -wall - .055 - .065 * math.sin(a), .405 + .065 * math.cos(a)) for a in (pi / 2 * i / 6 for i in range(1, 7))]
            path += [(x, -wall - .120 - .080 * (1 - math.cos(a)), z + .080 - .080 * math.sin(a)) for a in (pi / 2 * i / 6 for i in range(7))]
            path += [(x, -1.900, z), (x, -1.930, z - .006), (x, -1.948, z - .022)]
            sweep("iron_forged", path, r, round_=2)
            with placed((x, -wall, .47), towards((0, -1, 0))):       # a bronze rose where it leaves the wall
                plate("bronze", [(q * math.cos(a), q * math.sin(a)) for i in range(8) for h, q in ((-.30, .058), (-.17, .074), (.17, .074), (.30, .058)) for a in (2 * pi * (i + h) / 8,)], .010, (0, 0, .008), edge=.002, rounds=1)
                lathe("bronze", [(.040, .012), (.040, .022), (.030, .034), (.0215, .038)], sides=20)
            for y in {"s": (-1.25, -1.72), "n": (-1.76,), "e": (-1.52, -1.80), "w": (-1.52, -1.80)}[name]:     # clips let into the channel
                box("iron_forged", (.196, .032, .007), (x, y, z + r + .0035), edge=.0015, rounds=1)
                for q in (-.075, .075):
                    box("iron_forged", (.020, .030, r + .021), (x + q, y, .036 + (r + .021) / 2), edge=0)
                    rivet((x + q, y, z + r + .007), radius=.009)
            tube("bronze", (x, -1.905, z + .004), (x, -1.945, z + .004), .040, .0215, 20)
            box("stone_cut", (.196, .075, .062), (x, -1.947, .067), edge=.006, rounds=1)


# ------------------------------------------------------------------------------------------------ the mason's place

def crane():
    out = V((-math.sqrt(.5), math.sqrt(.5), 0))
    m = V((-T, MID + T, 0)) + out * .525
    load = V((-1.690, .900, 0))
    way = (load - m).normalized()
    long = (load - m).length
    turn = turned(0, 0, math.atan2(way.y, way.x))
    ARM, WIDE = 1.985, .100
    box("stone_cut", (.230, .230, .070), (m.x, m.y, FLOOR + .035), turned(0, 0, pi / 4), edge=.008, rounds=1)
    lathe("bronze", [(.052, FLOOR + .070), (.052, FLOOR + .084), (.030, FLOOR + .092), (0, FLOOR + .092)], tuple(m), sides=20)
    with placed(tuple(m), turn):                            # x towards the load
        timber("oak", (0, 0, .210), (0, 0, 2.130), WIDE, WIDE, .012, .16)
        rod("iron_forged", (0, 0, .188), (0, 0, .212), .020, 12)
        shoe(0, 0, WIDE, WIDE, .211, .10)
        lathe("bronze", [(.074, 2.130), (.074, 2.138), (.040, 2.170), (.016, 2.190), (0, 2.192)], sides=4, start=pi / 4, end=pi / 4 + 2 * pi, edge=.002, rounds=1)
        timber("oak", (WIDE / 2 - .012, 0, ARM), (long + .050, 0, ARM), .070, .085, .009, .07)
        brace((WIDE / 2, 0, ARM - .0425), (1, 0), .56, .62, .062, .050)
        for z in (-.022, .022):
            peg((.085, -.035, ARM + z), (0, -1, 0), .009)
        for s in (-1, 1):                                   # straps from the mast over the arm
            box("iron_forged", (.40, .006, .030), (.145, s * .0385, ARM), edge=.0015, rounds=1)
            for x in (.10, .20, .31):
                nail((x, s * .0415, ARM), (0, s, 0), .012)

        def sheave(x, z, r=.046):
            lathe("bronze", [(.010, -.013), (r, -.013), (r, -.009), (r - .010, -.003), (r - .010, .003), (r, .009), (r, .013), (.010, .013), (.010, -.013)], (x, 0, z), X90, sides=24)
            rod("iron_forged", (x, -.034, z), (x, .034, z), .0085, 10, edge=0)
        high = ARM + .0425 + .062
        for x in (long - .040, -.082):
            sheave(x, high)
            for s in (-1, 1):
                plate("iron_forged", [(-.022, -.090 if x > 0 else -.075), (.022, -.090 if x > 0 else -.075), (.022, .010), (.012, .022), (-.012, .022), (-.022, .010)], .006, (x, s * .0245 if x < 0 else s * .0385, high), X90, edge=.0015, rounds=1)
        box("iron_forged", (.070, .058, .008), (-.075, 0, ARM + .030), edge=.0015, rounds=1)
        # the chain: from the load up over both sheaves, down behind the mast to the windlass
        r, drum = .042, (-.107, .980)
        stone_top = .905
        chain("iron_forged", (long - .040 + r, 0, stone_top + .150), (long - .040 + r, 0, high), .052, .0055)
        chain("iron_forged", (long - .055, 0, high + r), (-.070, 0, high + r), .052, .0055)
        chain("iron_forged", (-.082 - r, 0, high), (-.082 - r, 0, drum[1] + .030), .052, .0055)
        with placed((drum[0], 0, drum[1])):
            lathe("oak_dark", [(0, -.050), (.034, -.050), (.034, .050), (0, .050)], turn=X90, sides=18)
            for q in (-.034, -.018, 0, .018, .034):
                lathe("iron_forged", [(.034, q - .007), (.042, q - .004), (.042, q + .004), (.034, q + .007)], turn=X90, sides=14)
            rod("iron_forged", (0, -.085, 0), (0, .085, 0), .010, 12, edge=0)
            for s in (-1, 1):
                plate("iron_forged", [(-.022, -.018), (0, -.026), (.150, -.020), (.150, .020), (0, .026), (-.022, .018)], .007, (0, s * .0545, 0), X90, edge=.0015, rounds=1)
                nail((.135, s * .058, 0), (0, s, 0), .012)
            sweep("iron_forged", [(0, .080, 0), (0, .088, -.020), (0, .088, -.150), (0, .094, -.164), (0, .110, -.168)], .0075, round_=0)
            lathe("oak", [(0, 0), (.012, 0), (.015, .030), (.012, .062), (0, .066)], (0, .106, -.168), towards((0, 1, 0)), sides=12)
            gear("bronze", 14, .0075, .010, (0, -.070, 0), X90, spokes=0, bore=.011)       # ratchet and its pawl
            plate("iron_forged", [(-.012, -.010), (.095, -.008), (.095, .008), (-.004, .010)], .007, (.018, -.070, .052), X90 @ turned(0, 0, .28), edge=.001, rounds=1)
        # the load: a dressed stone in tongs
        with placed((long - .040 + r, 0, stone_top), turned(0, 0, math.radians(24))):
            box("stone_cut", (.300, .220, .200), (0, 0, -.100), edge=.008, rounds=1)
            ring = [(.019 * math.cos(a), 0, .138 + .019 * math.sin(a)) for a in (2 * pi * i / 16 for i in range(16))]
            sweep("iron_forged", ring, .0055, closed=True, round_=0)
            for s in (-1, 1):
                arm = [(-s * .012, s * .009, .128), (-s * .050, s * .009, .108), (0, s * .007, .062), (s * .095, s * .006, .030), (s * .158, s * .002, -.018), (s * .166, 0, -.055), (s * .149, 0, -.082)]
                drawn("iron_forged", bent_line(arm), rect(.018, .012), lambda f: 1.0 - .35 * f, edge=0)
            rod("iron_forged", (0, -.020, .062), (0, .020, .062), .009, 12)
    # two collars hold the mast to the buttress
    for z, deep in ((.700, .355), (1.560, .215)):
        lathe("iron_forged", [(.0725, -.022), (.084, -.022), (.084, .022), (.0725, .022), (.0725, -.022)], (m.x, m.y, z), sides=28, edge=.002, rounds=1)
        lathe("oak", [(.049, -.030), (.0715, -.030), (.0715, .030), (.049, .030)], (m.x, m.y, z), sides=20)
        with placed((-T, MID + T, z), turned(0, 0, math.radians(135))):       # x outwards
            box("iron_forged", (.525 - .083 - deep + .002, .030, .024), ((.525 - .083 + deep) / 2, 0, 0), edge=.003, rounds=1)
            box("iron_forged", (.010, .150, .075), (deep + .006, 0, 0), edge=.002, rounds=1)
            for y in (-.052, .052):
                nut((deep + .011, y, 0), Y90, .022)
    # the stack it takes from, on two bearers
    with placed((-1.590, .905, FLOOR), turned(0, 0, math.radians(90))):
        for x in (-.21, .21):
            box("oak_dark", (.055, .50, .045), (x, 0, .0225), edge=.004, rounds=1)
        for x, y, w, l in ((-.165, -.125, .32, .235), (.165, -.125, .32, .235), (-.165, .120, .32, .235), (.165, .120, .32, .235)):
            box("stone_cut", (w, l, .200), (x, y, .146), turned(0, 0, dice().uniform(-.02, .02)), edge=.008, rounds=1)
        box("stone_cut", (.32, .235, .180), (.150, .110, .337), turned(0, 0, .06), edge=.008, rounds=1)


def bent_line(points, steps=3):
    """A soft line through these points."""
    p = [V(q) for q in points]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        for i in range(steps):
            t = i / steps
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [p[-2]]


def bench():
    """In the north, seen from there: x to the west, y towards the wall."""
    with placed((.350, MID + T + .062, FLOOR), turned(0, 0, pi)):
        # local -y points north, away from the wall
        long, top, deep = 1.020, .690, .400
        for i in range(2):
            box("oak", (long, deep / 2 - .003, .060), (0, -deep / 2 * (i + .5) - .012, top - .030), edge=.006, rounds=1, grain=0)
        for x in (-1, 1):
            for y in (-.065, -.360):
                timber("oak", (x * (long / 2 - .12), y, 0), (x * (long / 2 - .12), y, top - .061), .070, .070, .009, .07)
            timber("oak", (x * (long / 2 - .12), -.100, .150), (x * (long / 2 - .12), -.325, .150), .045, .065, .006, .04)
            brace((x * (long / 2 - .155), -.360, top - .061), (-x, 0), .22, .26, .042, .040)
        timber("oak", (-long / 2 + .120, -.2125, .150), (long / 2 - .120, -.2125, .150), .045, .065, .006, .06)
        # the stone in work: a piece of a moulding, half cut
        line = [(-.10, 0), (.10, 0), (.10, .100)] + [(.10 - .060 * math.sin(a), .100 + .060 * (1 - math.cos(a))) for a in (pi / 2 * i / 5 for i in range(1, 6))] + [(-.10, .160)]
        with placed((-.120, -.205, top), turned(0, 0, .10)):
            plate("stone_cut", line, .190, (-.096, 0, 0), SIDE, edge=.004, rounds=1)
            box("stone_cut", (.190, .205, .172), (.096, 0, .086), edge=.007, rounds=1)
        # mallet and two chisels beside it
        with placed((.220, -.225, top), turned(0, 0, .55)):
            lathe("oak_dark", [(0, -.062), (.040, -.062), (.047, -.050), (.047, .050), (.040, .062), (0, .062)], (0, 0, .047), X90, sides=20)
            rod("oak", (.044, 0, .047), (.215, 0, .024), .0115, 12)
        for i, (x, y, a) in enumerate(((.330, -.085, .20), (.350, -.130, .10))):
            with placed((x, y, top + .010), turned(0, 0, a)):
                lathe("iron_forged", [(0, -.085), (.008, -.085), (.009, .060), (.013, .068), (.013, .078), (0, .080)], turn=Y90, sides=8)
                box("iron_forged", (.040, .024 - .010 * i, .006), (-.095, 0, 0), edge=.0015, rounds=1)
        # rail with hooks on the wall: square, compasses, trowel, saw
        z = 1.300 - FLOOR
        timber("oak", (-.462, .112, z), (.462, .112, z), .034, .080, .008, .04)
        for x in (-.425, .425):
            nut((x, .098, z), towards((0, -1, 0)), .022)
        for x in (-.340, -.080, .130, .330):
            sweep("iron_forged", [(x, .097, z), (x, .061, z - .002), (x, .047, z + .010), (x, .045, z + .024)], .0045, round_=0)
        y = .079
        plate("iron_forged", [(-.018, .012), (.018, .012), (.018, -.250), (.200, -.250), (.200, -.284), (-.018, -.284)][::-1], .005, (-.340, y - .016, z - .004), FRONT, holes=[circle(.008, 12, (0, 0))], edge=.001, rounds=1)
        for s in (-1, 1):
            plate("iron_forged", [(-.009, .010), (.009, .010), (s * .058 + .006, -.270), (s * .058, -.285), (s * .058 - .006, -.270)][::-1], .005, (-.080, y - .012 + s * .0035, z - .004), FRONT, edge=.001, rounds=1)
        lathe("bronze", [(.015, 0), (.015, .004), (.010, .009), (0, .010)], (-.080, y - .019, z), towards((0, -1, 0)), sides=16)
        plate("iron_forged", [(0, -.320), (.058, -.190), (.040, -.165), (-.040, -.165), (-.058, -.190)], .004, (.130, y - .012, z), FRONT, edge=.001, rounds=1)
        rod("iron_forged", (.130, y - .012, z - .168), (.130, y - .012, z - .110), .005, 8, edge=0)
        lathe("oak", [(0, 0), (.012, 0), (.015, .040), (.012, .090), (.008, .105), (0, .106)], (.130, y - .012, z - .114), sides=12)
        plate("oak", [(-.012, .016), (.012, .016), (.012, -.290), (.020, -.300), (-.020, -.300), (-.012, -.290)][::-1], .012, (.330, y - .014, z - .004), FRONT, edge=.002, rounds=1)


def mark_of_the_guild():
    """Between the porches: the mason's wheel in a round stone."""
    with placed((0, SOUTH, 1.700), towards((0, -1, 0))):
        lathe("stone_cut", [(0, .010), (.112, .010), (.118, .022), (.150, .026), (.158, .012), (.158, -.004)][::-1], sides=36)
        gear("bronze", 16, .0110, .014, (0, 0, .020), spokes=6, bore=.012, hub=.026, rim=.014)
        lathe("iron_forged", [(.014, .020), (.014, .034), (.008, .040), (0, .041)][::1], sides=12)


def delivery():
    """In the east: bricks that somebody brought by hand."""
    with placed((1.590, 1.080, FLOOR)):
        for y in (-.15, .15):
            box("oak_dark", (.46, .060, .045), (0, y, .0225), edge=.004, rounds=1)
        for i in range(4):
            box("oak", (.108, .44, .020), (-.171 + .114 * i, 0, .055), edge=.003, rounds=1, grain=1)
        d = random.Random(9)
        for r in range(4):
            for i in range(2 if r % 2 else 4):
                for k in range(4 if r % 2 else 2):
                    if r == 3 and k > 1:
                        continue
                    size = (.198, .098, .066) if r % 2 else (.098, .198, .066)
                    x, y = ((i - .5) * .203, (k - 1.5) * .102) if r % 2 else ((i - 1.5) * .102, (k - .5) * .203)
                    box("brick_fire", size, (x + d.uniform(-.002, .002), y + d.uniform(-.002, .002), .0985 + .067 * r), turned(0, 0, d.uniform(-.02, .02)), edge=.004, rounds=1, grain=0 if r % 2 else 1)


def make():
    ground()
    tower()
    for x in (-1, 1):
        buttress(x)
    roofs()
    for s in (-1, 1):
        porch(s)
        way_in(s)
    for name in "ew":
        rack(name)
    crane()
    bench()
    mark_of_the_guild()
    delivery()
