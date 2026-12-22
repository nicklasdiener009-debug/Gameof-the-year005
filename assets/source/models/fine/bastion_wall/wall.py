"""Bastion wall: a piece 4 m long, 2 m deep and 8 m high. The front looks south.

A foot of large dressed stones leans back on both sides (z 0 to 2.34). On its sloping course stands brick, laid with dark
headers in lozenges, between corner stones and a band of stone; in the front one pointed blind arch, .16 m deep, bridged
by two flat bars of steel. Pointed corbels carry the parapet in front and the walk behind, whose floor lies at z 6.05.
Two merlons in the shape of pointed arches, each with an arrow slit; between them the parapet is 1 m high. A row of
these walls ends in a row of pointed arches against the sky.

Pieces join at x -2 and 2: corner stones and foot are cut flush there, half a crenel lies on each side, half an arch of
the corbels too, and the steel straps of both pieces meet, each keyed by a wedge. Both ends are dressed, so a wall can stop, or
turn a corner: its end then lies flush in the face of the next one.

States: `whole`; `cracked`: a crack through the field, bricks gone, a corner of bricks fallen above the arch, two straps
sprung; `broken`: a ragged hole right through below the arch, which still stands, the bars torn and bent, a merlon snapped.
What changes lies in the nodes field_... and merlon_...; the damaged ones have files of their own, so that their shade doesn't fall on
the whole wall; brickwork keeps its courses over all pieces (row .075, see BRICK).
"""
from parts.shared import *

FY, BY, RY = -.660, .600, -.500             # brick faces: front, back, field in the arch
FOOT, BED = 2.34, 33 * .075                 # top of the stone foot, first course of brick
BAND = 5.175                                # stone band under the corbels
CORBEL, WALK = 5.325, 6.05
BREAST = 7.00
ROW = .075
WIDE, SPRING, SHARP, RING = 2.30, 3.00, .90, .22
QUOIN = (.30, .235)
OUT = .985                                  # outer face of the parapet
BARS = (2.95, 3.76)                         # height of the bars in the field
STRAPS = (3.18, 4.62)


def reach(z, more=0.0):
    """Half the width of the blind arch at height z."""
    if z <= SPRING:
        return WIDE / 2 + more
    r = WIDE * SHARP + more
    left = r * r - (z - SPRING) ** 2
    return max(0, math.sqrt(left) - (WIDE * SHARP - WIDE / 2)) if left > 0 else 0


def brick(outline, y, thick, holes=(), front=True, surface="brick_laid", edge=0):
    """Brickwork cut to an outline in x, z. Its outer face lies at y, its courses are the same in every piece."""
    outline = flat(outline)
    if area(outline) < 0:
        outline = outline[::-1]
    middle = y + thick / 2 if front else y - thick / 2
    thing = plate(surface, outline, thick, (0, middle, 0), X90, holes=holes, edge=edge, rounds=1)
    mesh = thing.data
    layer = mesh.uv_layers["UVMap"].data
    for face in mesh.polygons:
        n = [abs(q) for q in face.normal]
        for loop in face.loop_indices:
            p = mesh.vertices[mesh.loops[loop].vertex_index].co
            layer[loop].uv = (p.x + 1.8, p.y) if n[2] > .5 else (p.z + 1.8, p.y) if n[0] > n[1] else (p.x + 1.8, p.z)
    return thing


# ------------------------------------------------------------------------------------------------ what always stands

def foot():
    """Stones as deep as the wall. Two neighbours never share a joint above each other, but for the ends."""
    def front(z):
        return -(.985 - .245 * (z - .42) / (FOOT - .42))

    def back(z):
        return .885 - .205 * (z - .42) / (FOOT - .42)
    for i in range(3):
        a, b = -2 + 4 * i / 3, -2 + 4 * (i + 1) / 3
        plate("stone_cut", [(-1.0, 0), (.92, 0), (.92, .36), (.89, .42), (-.970, .42), (-1.0, .36)], b - a - .004, ((a + b) / 2, 0, 0), SIDE, edge=.010, rounds=1, grain=2)
    rows = [.42, .90, 1.38, 1.86, FOOT]
    for c, (z0, z1) in enumerate(zip(rows, rows[1:])):
        cuts = ([-2, -1.24, .02, 1.12, 2], [-2, -.72, .60, 2])[c % 2]
        for a, b in zip(cuts, cuts[1:]):
            p = dice().uniform(-.003, .003)
            plate("stone_cut", [(front(z0) + p, z0 + .003), (back(z0) + p, z0 + .003), (back(z1) + p, z1 - .003), (front(z1) + p, z1 - .003)], b - a - .005, ((a + b) / 2, 0, 0), SIDE, edge=.014, rounds=1, grain=2)
    slope = [(-.775, FOOT), (.715, FOOT), (.715, FOOT + .045), (.64, BED), (-.70, BED), (-.775, FOOT + .045)]
    for i in range(4):
        plate("stone_cut", slope, .996, (-1.5 + i, 0, 0), SIDE, edge=.007, rounds=1, grain=2)


def faces():
    """Brick beside and above the arch, brick at the back; the damaged parts are left open here."""
    top = BAND + .01
    inner = [(-reach(0, RING * .5), BED - .01)] + outward(pointed(WIDE, SPRING, 12, SHARP), RING * .5) + [(reach(0, RING * .5), BED - .01)]
    corner = outline_of(FALLEN)
    # in two halves, so that the opening for the arch reaches the foot
    half = len(inner) // 2
    left = [(-1.98, BED - .01), (-1.98, top), (0, top)] + inner[:half + 1][::-1]
    right = [(1.98, BED - .01), (1.98, top), (0, top)] + inner[half:]
    brick(left, FY, .14)
    brick(right, FY, .14, holes=[corner])
    field = [(-reach(0, .03), BED - .01)] + outward(pointed(WIDE, SPRING, 12, SHARP), .03) + [(reach(0, .03), BED - .01)]
    brick(field, RY, .12, holes=[outline_of(HOLE)])
    brick([(-1.98, BED - .01), (1.98, BED - .01), (1.98, top), (-1.98, top)], BY, .12, holes=[outline_of(HOLE)], front=False)
    # what is behind: only seen through a hole
    box("brick_fire", (.75, .02, .75), (1.32, FY + .15, 4.92), edge=0)
    for s, y in ((-1, FY), (1, BY)):                    # the band
        for i in range(3):
            a, b = -2 + 4 * i / 3, -2 + 4 * (i + 1) / 3
            h = [(0, BAND), (.035, BAND), (.050, BAND + .018), (.050, BAND + .050), (.040, BAND + .062), (.040, CORBEL), (0, CORBEL)]
            plate("stone_cut", [(y + s * o - s * .06 * (o == 0), z) for o, z in h], b - a - .004, ((a + b) / 2, 0, 0), SIDE, edge=.004, rounds=1, grain=2)


def quoins():
    """Corner stones, long and short in turn, through the whole wall: they make its ends."""
    n = 9
    for s in (-1, 1):
        for i in range(n):
            z0, z1 = BED + (BAND - BED) * i / n, BED + (BAND - BED) * (i + 1) / n
            w = QUOIN[i % 2]
            p = dice().uniform(-.002, .002)
            box("stone_cut", (w - .0025, BY - FY + .060, z1 - z0 - .005), (s * (2 - w / 2 - .0012), (FY + BY) / 2 + p, (z0 + z1) / 2), edge=.010, rounds=1, grain=0)


def arch():
    stones = 8
    pointed_stones("stone_cut", WIDE, SPRING, RING, .245, (0, FY + .0875, 0), sharp=SHARP, stones=stones, joint=.005, edge=.012)
    for s in (-1, 1):
        for i in range(2):
            h = (SPRING - BED) / 2
            w = RING if i else RING + .045
            box("stone_cut", (w, .245, h - .005), (s * (WIDE / 2 + w / 2), FY + .0875, BED + h * (i + .5)), edge=.012, rounds=1)
        sweep("stone_cut", [(s * x, RY - .026, z) for x, z in [(WIDE / 2 + .004, BED + .02), (WIDE / 2 + .004, SPRING - .2)]] + [(-s * x, RY - .026, z) for x, z in outward(pointed(WIDE, SPRING, 10, SHARP), .004)[:10]] + [(s * .012, RY - .026, tip(WIDE, SPRING, SHARP) - .004)],
              .024, round_=-1)
    # keystone, with the gear cut into it
    t = tip(WIDE, SPRING, SHARP)
    plate("stone_cut", [(-.075, t - .035), (0, t - .085), (.075, t - .035), (.125, t + RING + .035), (0, t + RING + .075), (-.125, t + RING + .035)], .30, (0, FY + .035, 0), X90, edge=.010, rounds=1)
    gear("stone_cut", 12, .0125, .030, (0, FY - .122, t + .095), X90, spokes=0, bore=.030, hub=.048)
    plate("stone_cut", [(RY - .165, BED - .004), (RY + .02, BED - .004), (RY + .02, BED + .070), (RY - .13, BED + .012)], WIDE - .006, (0, 0, 0), SIDE, edge=.004, rounds=1, grain=2)


def header(x, z, y, s=-1):
    box("slate", (.112, .030, .067), (x, y - s * .0045, z), edge=0, grain=0)


def lozenges(where, y, s=-1, middle=0.0):
    """Dark headers, each course a quarter brick further: lozenges .96 wide and 1.2 high."""
    k0, k1 = 33, int(BAND / ROW)
    seen = set()
    for k in range(k0, k1):
        z = (k + .5) * ROW
        for d in (-1, 1):
            for j in range(-3, 4):
                x = round(middle + d * ((k - k0) % 16) * .06 + j * .96, 3)
                if abs(x) < 2 and (x, k) not in seen and where(x, z):
                    seen.add((x, k))
                    header(x, z, y, s)


def straps(which):
    """The strap at the joint of two pieces: it ends just at x 2, goes through a loop and is held by a wedge."""
    for s, z in which:
        y = FY - .030
        box("steel", (.42, .012, .085), (s * 1.79, y - .006, z), edge=.003, rounds=1)
        box("steel", (.090, .020, .150), (s * 1.955, y - .012, z), edge=.004, rounds=1)
        plate("iron_forged", [(-.016, -.125), (.016, -.125), (.026, .130), (-.026, .130)], .030, (s * 1.955, y - .026, z + .005), X90, edge=.004, rounds=1)
        with placed((s * 1.565, y, z), X90):            # its end is drawn out into a leaf, bolted through the wall
            plate("steel", [(s * p, q) for p, q in ((.03, .0425), (.03, -.0425), (-.03, -.060), (-.075, -.035), (-.135, 0), (-.075, .035), (-.03, .060))][::-s], .040, (0, 0, -.010), edge=.003, rounds=1)
        nut((s * 1.565, y - .010, z), towards((0, -1, 0)), .046)


def corbels():
    """In front a row of small pointed arches on corbels, at the back slim corbels alone; both carry a course of stone."""
    n = 6
    pitch = 4 / n
    top = WALK - .13
    wide = pitch - .20
    spring = 5.56
    for i in range(n):                                  # one stone from crown to crown, so that two pieces meet in a crown
        x = -2 + pitch * i
        a = pointed(wide, spring, 6, .85)
        half = len(a) // 2
        m = x + pitch / 2
        left = [(m - pitch / 2 + p, z) for p, z in a[half:]]         # right half of the arch on the left
        right = [(m + pitch / 2 + p, z) for p, z in a[:half + 1]]
        shape = [(m - pitch / 2 + .0015, top), (m - pitch / 2 + .0015, left[0][1])] + left[1:] + right[:-1] + [(m + pitch / 2 - .0015, right[-1][1]), (m + pitch / 2 - .0015, top)]
        plate("stone_cut", flat(shape)[::-1] if area(flat(shape)) < 0 else flat(shape), .15, (0, -OUT + .075, 0), X90, edge=.007, rounds=1)
        for y0, y1, s in ((FY + .04, -OUT, -1), (BY - .04, .985, 1)):
            deep = abs(y1 - y0)
            w = .190 if s < 0 else .150
            low = CORBEL - .02
            rise = (spring if s < 0 else top) - low
            line = [(0, low)] + [(deep * (.12 + .88 * (1 - math.cos(t))), low + rise * (.10 + .80 * math.sin(t))) for t in (pi / 2 * q / 6 for q in range(7))] + [(deep, low + rise), (0, low + rise)]
            plate("stone_cut", [(y0 + s * o, z) for o, z in line], w, (m, 0, 0), SIDE, edge=.008, rounds=1, grain=1)
    # what the arches lie against
    box("stone_cut", (3.996, .30, top - CORBEL), (0, FY + .13, (top + CORBEL) / 2), edge=0)
    box("stone_cut", (3.996, .20, top - CORBEL), (0, BY - .10, (top + CORBEL) / 2), edge=0)
    for s in (-1, 1):                                   # and what closes the ends
        box("stone_cut", (.24, BY - FY - .012, top - CORBEL), (s * 1.878, (FY + BY) / 2, (top + CORBEL) / 2), edge=.006, rounds=1, grain=0)
    # moulded course round it, front and back
    for s, face in ((-1, OUT), (1, .985)):
        for i in range(4):
            line = [(face - .34, top), (face, top), (face + .015, top + .02), (face + .015, top + .055), (face - .006, top + .075), (face - .006, WALK), (face - .34, WALK)]
            plate("stone_cut", [(s * o, z) for o, z in line], .996, (-1.5 + i, 0, 0), SIDE, edge=.005, rounds=1, grain=2)


def walk():
    """Flags with a fall to the back, a low kerb there with outlets."""
    y0, y1 = -OUT + .34, .985 - .34
    cuts = ([-2, -1.05, .10, 1.10, 2], [-2, -.45, .55, 2])
    n = 2
    for r in range(n):
        for a, b in zip(cuts[r], cuts[r][1:]):
            d = (y1 - y0) / n
            box("stone_cut", (b - a - .005, d - .005, .12), ((a + b) / 2, y0 + d * (r + .5), WALK - .060 + dice().uniform(-.003, 0)), edge=.008, rounds=1, grain=0)
    for a, b in ((-2, -1.08), (-.92, .92), (1.08, 2)):
        box("stone_cut", (b - a - .003, .17, .10), ((a + b) / 2, .895, WALK + .050), edge=.012, rounds=1)


def parapet():
    y0, y1 = -OUT + .015, -OUT + .325
    y, thick = (y0 + y1) / 2, y1 - y0
    rows = [WALK, WALK + .47, BREAST - .115]
    for c, (z0, z1) in enumerate(zip(rows, rows[1:])):
        cuts = ([-2, -1.0, .06, 1.02, 2], [-2, -1.42, -.5, .52, 1.44, 2])[c]
        for a, b in zip(cuts, cuts[1:]):
            box("stone_cut", (b - a - .004, thick, z1 - z0 - .004), ((a + b) / 2, y, (z0 + z1) / 2), edge=.008, rounds=1, grain=0)
    # coping in the crenels, it sheds the rain to both sides
    cope = [(y0 - .012, BREAST - .115), (y1 + .030, BREAST - .115), (y1 + .030, BREAST - .070), (y, BREAST), (y0 - .012, BREAST - .070)]
    for a, b in ((-2, -1.60), (-.40, .40), (1.60, 2)):
        plate("stone_cut", cope, b - a - .004, ((a + b) / 2, 0, 0), SIDE, edge=.006, rounds=1, grain=2)
    for x in (-1, 1):                                   # sills of the merlons
        box("stone_cut", (1.196, thick + .042, .115), (x, y + .009, BREAST - .0575), edge=.010, rounds=1)


MERLON = 1.03                               # its width without the coping


def merlon(x, snapped=False):
    """A pointed slab of stone round a field of brick, a slit with a cross arm and a round foot, a moulded coping, a gilded ball."""
    y0, y1 = -OUT + .030, -OUT + .310
    y, thick = (y0 + y1) / 2, y1 - y0
    spring, sharp = BREAST + .004, 1.0
    w = MERLON
    slit = [(-.030, 7.215), (-.030, 7.40), (-.115, 7.40), (-.115, 7.46), (-.030, 7.46), (-.030, 7.655), (0, 7.70), (.030, 7.655), (.030, 7.46), (.115, 7.46), (.115, 7.40), (.030, 7.40), (.030, 7.215)] + \
           [(.055, 7.185), (.055, 7.135), (.030, 7.105), (-.030, 7.105), (-.055, 7.135), (-.055, 7.185)]
    whole = arch_outline(w, BREAST + .001, spring, sharp, 9)
    with placed((x, 0, 0)):
        if not snapped:
            plate("stone_cut", whole, thick, (0, y, 0), X90, holes=[slit], edge=.007, rounds=1)
            line = pointed(w, spring, 10, sharp)
            half = len(line) // 2
            hood = [(-.030, -thick / 2 - .025), (.018, -thick / 2 - .025), (.052, -.05), (.052, .05), (.018, thick / 2 + .025), (-.030, thick / 2 + .025)]
            for s in (-1, 1):
                path = [(-s * w / 2, y, BREAST + .004)] + [(s * p, y, z) for p, z in line[:half + 1]]
                sweep("stone_cut", path, [(-s * p, q) for p, q in hood], edge=.005, rounds=1)
            top = tip(w, spring, sharp)
            lathe("gold", [(0, -.03), (.020, -.03), (.022, .012), (.036, .030), (.036, .048), (.022, .064), (0, .068)], (0, y, 7.932), sides=16)
            assert top < 7.9, top
        else:                                           # broken off along a rough line through the slit
            jag = [(-w / 2, BREAST + .001), (w / 2, BREAST + .001), (w / 2, 7.13), (.42, 7.20), (.33, 7.16), (.24, 7.29), (.13, 7.27), (.055, 7.35), (.030, 7.33)]
            low = [(.030, 7.215), (.055, 7.185), (.055, 7.135), (.030, 7.105), (-.030, 7.105), (-.055, 7.135), (-.055, 7.185), (-.030, 7.215)]
            left = [(-.030, 7.40), (-.115, 7.40), (-.115, 7.46), (-.18, 7.50), (-.27, 7.46), (-.33, 7.52), (-.40, 7.45), (-.434, 7.39), (-.485, 7.24)]
            plate("stone_cut", jag + low + left, thick, (0, y, 0), X90, edge=.007, rounds=1)
            for p, q, sx, sz, a in ((.30, .46, .30, .17, .3), (-.12, .62, .22, .14, -.5), (.62, .30, .16, .13, .9)):       # pieces on the walk
                shape = [(-sx / 2, -sz / 2), (sx * .3, -sz * .5), (sx / 2, -.1 * sz), (sx * .2, sz / 2), (-sx * .4, sz * .35)]
                plate("stone_cut", shape, .20, (p, q - .2, WALK + .10), turned(0, 0, a), edge=.012, rounds=1)


# ------------------------------------------------------------------------------------------------ what gets damaged

def ragged(middle, half_x, low, high, seed, shift=0.0, shrink=0.0):
    """Courses of a rough hole: [(row, left, right)], cut at bricks and half bricks."""
    rnd = random.Random(seed)
    out = []
    k0, k1 = round(low / ROW), round(high / ROW)
    for k in range(k0, k1):
        t = ((k + .5) - (k0 + k1) / 2) / ((k1 - k0) / 2)
        h = half_x * math.sqrt(max(0, 1 - abs(t) ** 2.4))
        odd = .06 * (k % 2)
        a = round((middle + shift - h + rnd.uniform(-.07, .07) - odd) / .12) * .12 + odd
        b = round((middle + shift + h + rnd.uniform(-.07, .07) - odd) / .12) * .12 + odd
        out.append((k, a, max(b, a + .24)))
    return out


def outline_of(rows):
    """Its outline, turning left."""
    right, left = [], []
    for k, a, b in rows:
        right += [(b, k * ROW), (b, (k + 1) * ROW)]
        left += [(a, k * ROW), (a, (k + 1) * ROW)]
    line = flat(right + left[::-1])
    return [p for i, p in enumerate(line) if not (abs(p[0] - line[i - 1][0]) < 1e-6 and abs(p[0] - line[(i + 1) % len(line)][0]) < 1e-6)]


HOLE = ragged(.12, .66, 2.625, 4.50, 5)
FALLEN = [(k, a, b) for k, a, b in ((62, 1.44, 1.56), (63, 1.32, 1.62), (64, 1.26, 1.68), (65, 1.08, 1.62), (66, 1.14, 1.68), (67, .96, 1.62), (68, 1.02, 1.56))]


def within(rows, x, z, more=0.0):
    for k, a, b in rows:
        if k * ROW <= z < (k + 1) * ROW:
            return a - more < x < b + more
    return False


def in_field(x, z):
    return abs(x) + .075 < reach(z + .035)


def bar(path, ends=(True, True)):
    """A flat bar of steel in the field, its ends under a cross of two leaves."""
    drawn("steel", path, rect(.075, .012) if abs((V(path[1]) - V(path[0])).normalized().z) < .9 else rect(.012, .075), lambda t: 1.0, edge=.002, rounds=1)
    for end, on in zip((path[0], path[-1]), ends):
        if on:
            plate("iron_forged", [(-.026, 0), (-.045, -.10), (0, -.175), (.045, -.10), (.026, 0), (.045, .10), (0, .175), (-.045, .10)], .016, (end[0], RY - .020, end[2]), X90, edge=.003, rounds=1)
            nut((end[0], RY - .028, end[2]), towards((0, -1, 0)), .042)


def loose(count, spots, seed, surface="brick_fire"):
    rnd = random.Random(seed)
    for i in range(count):
        x, y, z = spots(rnd)
        box(surface, (rnd.choice((.23, .23, .115)), .108, .064), (x, y, z), turned(rnd.uniform(-.35, .35), rnd.uniform(-.3, .3), rnd.uniform(-1.2, 1.2)), edge=.007, rounds=1, grain=0)


def bars_whole():
    for z in BARS:
        x = reach(z) - .13
        bar([(-x, RY - .009, z), (0, RY - .009, z), (x, RY - .009, z)])


def whole():
    brick(outline_of(HOLE), RY, .12)
    brick(outline_of(HOLE), BY, .12, front=False)
    brick(outline_of(FALLEN), FY, .14)
    lozenges(lambda x, z: in_field(x, z) and within(HOLE, x, z, .06), RY)
    lozenges(lambda x, z: within(HOLE, x, z, .06), BY, 1)
    bars_whole()
    straps([(1, STRAPS[1])])


def crack(line, wide):
    """A crack along the joints: a chain of steps, thin at both ends."""
    n = len(line) - 1
    w = [max(.004, wide * math.sin(pi * (.08 + .84 * i / n)) * (1 if i % 2 else .8)) for i in range(n + 1)]
    return [(x - q, z) for (x, z), q in zip(line, w)] + [(x + q, z + .012) for (x, z), q in reversed(list(zip(line, w)))]


GONE = [(48, .24, .36), (49, .18, .42), (50, .24, .48), (51, .42, .54), (40, -.12, .12), (41, -.06, .06), (56, .60 - .36, .72 - .36)]


def field_cracked():
    """The same field with a crack from the foot to the arch, bricks gone beside it, dark behind."""
    steps = [(-.24, 2.70), (-.23, 2.85), (-.11, 2.86), (-.10, 3.0)]
    left = [(-.27, 2.70), (-.26, 2.86), (-.14, 2.87), (-.13, 2.99)]
    line = outline_of(GONE[:4])
    upper = crack([(.34, 3.83), (.33, 3.92), (.27, 3.93), (.26, 4.07), (.20, 4.08), (.19, 4.19)], .013)
    lower = crack([(.24, 3.58), (.23, 3.46), (.11, 3.45), (.10, 3.31), (.02, 3.30), (.01, 3.16)][::-1], .016)
    foot_ = crack([(-.02, 2.98), (-.03, 2.86), (-.15, 2.85), (-.16, 2.72)][::-1], .012)
    brick(outline_of(HOLE), RY, .12, holes=[line, outline_of(GONE[4:6]), upper, lower, foot_])
    brick(outline_of(HOLE), BY, .12, front=False, holes=[outline_of([(50, -.12, .12), (51, -.06, .18)]), upper, lower])
    box("brick_fire", (1.5, .02, 1.9), (.1, RY + .125, 3.55), edge=0)
    box("brick_fire", (1.5, .02, 1.9), (.1, BY - .125, 3.55), edge=0)

    def stays(x, z):
        return not any(within(GONE[i:j], x, z, .05) for i, j in ((0, 4), (4, 6)))
    lozenges(lambda x, z: in_field(x, z) and within(HOLE, x, z, .06) and stays(x, z), RY)
    lozenges(lambda x, z: within(HOLE, x, z, .06) and not (3.74 < z < 3.91 and abs(x) < .2), BY, 1)
    x = reach(BARS[0]) - .13
    bar([(-x, RY - .009, BARS[0]), (0, RY - .009, BARS[0]), (x, RY - .009, BARS[0])])
    x, z = reach(BARS[1]) - .13, BARS[1]                # the upper bar has torn loose in the east and stands off
    bar([(-x, RY - .009, z), (-.45, RY - .009, z), (-.10, RY - .020, z), (.22, RY - .065, z - .006), (.50, RY - .150, z - .02), (.72, RY - .262, z - .05), (.80, RY - .335, z - .065)], (True, False))
    nut((x, RY - .004, z), towards((0, -1, 0)), .042)


def fallen(more=False):
    """The corner over the arch: rough broken bricks in the gap, the strap sprung out of its loop."""
    for k, a, b in FALLEN[::2]:
        for x in (a + .06, b - .05):
            box("brick_fire", (.10, .06, .064), (x, FY + .115, (k + .5) * ROW), turned(0, 0, dice().uniform(-.3, .3)), edge=.007, rounds=1, grain=0)
    z, y = STRAPS[1], FY - .036
    drawn("steel", [(1.998, y, z), (1.86, y, z), (1.76, y - .012, z), (1.66, y - .050, z - .004), (1.57, y - .120, z - .012), (1.51, y - .205, z - .02), (1.49, y - .27, z - .02)], rect(.085, .012), lambda t: 1 - .25 * max(0, t - .7) / .3, edge=.002, rounds=1)
    box("steel", (.090, .020, .150), (1.955, FY - .042, z), edge=.004, rounds=1)
    plate("iron_forged", [(-.016, -.125), (.016, -.125), (.026, .130), (-.026, .130)], .030, (1.955, FY - .058, z - .075), X90 @ turned(0, 0, .22), edge=.004, rounds=1)
    # bricks that lie on the ledge of the foot and in the arch
    loose(4, lambda r: (r.uniform(1.25, 1.85), FY - .055, BED - .005 + r.uniform(0, .03)), 3)


def cracked():
    field_cracked()
    fallen()
    loose(5, lambda r: (r.uniform(-.7, .8), RY - .075, BED + .085 + r.uniform(0, .02)), 8)


def broken():
    """Torn through: seven layers of masonry, each with its own rough edge, brick outside and rubble in the core."""
    n = 7
    deep = (BY - RY) / n
    whole_ = outline_of(HOLE)
    for i in range(n):
        y = RY + deep * i
        outer = i in (0, n - 1)
        t = abs(i - (n - 1) / 2) / ((n - 1) / 2)
        rows = ragged(.12 + .05 * math.sin(i * 2.1), .52 + .06 * t, 2.775 + .075 * (i % 2), 4.275 + .075 * ((i + 1) % 2), 20 + i)
        if outer:                                       # stays inside the opening of the standing face
            limit = {k: (a, b) for k, a, b in HOLE}
            rows = [(k, max(a, limit[k][0] + .06), min(b, limit[k][1] - .06)) for k, a, b in rows if k in limit]
            brick(whole_, y, deep, holes=[outline_of(rows)], edge=.0)
        else:
            edge_ = [(-.86, 2.50), (1.06, 2.50), (1.06, 4.62), (-.86, 4.62)]
            brick(edge_, y + .001, deep - .002, holes=[outline_of(rows)], surface="brick_laid" if i in (1, 5) else "cobble")
    torn = ragged(.12, .60, 2.70, 4.35, 20)
    lozenges(lambda x, z: in_field(x, z) and within(HOLE, x, z, .06) and not within(torn, x, z, .11), RY)
    lozenges(lambda x, z: within(HOLE, x, z, .06) and not within(ragged(.10, .62, 2.70, 4.35, 26), x, z, .12), BY, 1)
    # rubble on the lower edge and on the sill
    loose(16, lambda r: (r.uniform(-.28, .52), r.uniform(RY + .02, BY - .06), 2.86 + r.uniform(0, .10)), 4)
    loose(7, lambda r: (r.uniform(-.75, .85), RY - .070, BED + .085 + r.uniform(0, .05)), 9)
    loose(6, lambda r: (r.uniform(-.25, .5), r.uniform(-.3, .5), 2.93 + r.uniform(0, .10)), 14, "stone_cut")
    # the bars: torn in the middle, their ends bent out by what went through
    y = RY - .009
    x, z = reach(BARS[0]) - .13, BARS[0]
    bar([(-x, y, z), (-.62, y, z), (-.46, y - .03, z - .01), (-.33, y - .11, z - .035), (-.25, y - .22, z - .09), (-.23, y - .30, z - .16)], (True, False))
    bar([(x, y, z), (.86, y, z), (.72, y - .025, z + .005), (.60, y - .10, z + .03), (.53, y - .21, z + .08), (.52, y - .31, z + .15)], (True, False))
    x, z = reach(BARS[1]) - .13, BARS[1]
    bar([(-x, y, z), (-.52, y, z), (-.40, y - .04, z + .005), (-.30, y - .14, z + .03), (-.26, y - .26, z + .07)], (True, False))
    bar([(x, y, z), (.70, y, z), (.60, y - .02, z - .01), (.50, y - .09, z - .05), (.45, y - .17, z - .13), (.45, y - .22, z - .24), (.48, y - .22, z - .33)], (True, False))
    fallen()


def make():
    foot()
    faces()
    quoins()
    arch()
    corbels()
    walk()
    parapet()
    lozenges(lambda x, z: in_field(x, z) and not within(HOLE, x, z, .06), RY)
    lozenges(lambda x, z: abs(x) < 1.62 and not within(HOLE, x, z, .06), BY, 1)
    straps([(-1, STRAPS[0]), (-1, STRAPS[1]), (1, STRAPS[0])])
    merlon(-1)
    with moving("field_whole", state="whole", states="whole cracked broken"):
        whole()
    with moving("merlon_whole", state="whole cracked"):
        merlon(1)
