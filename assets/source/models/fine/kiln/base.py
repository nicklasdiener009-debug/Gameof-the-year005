"""The house of the kiln: undercroft, buttresses, brick walls with twelve doors in carved stone, the cornice."""
from kiln.const import *

SOOT = [(tuple(polar(2.0, SIDES[k], 2.32)), .34, .8) for k in range(12)]

JAMB = .128                 # width of the carved frame


# The carved frame, (away from the opening, out of the wall): reveal, roll, hollow, label.
MOULD = [(0, -.078), (0, -.028), (.016, -.016), (.022, .010), (.033, .023), (.047, .023), (.058, .010),
         (.070, .001), (.086, .010), (.098, .038), (JAMB - .008, .041), (JAMB, .030), (JAMB, -.060)]


def frame_stone(line, tip_=False, mirror=1, slim=1.0):
    """One stone of a door frame. line: [(x, z, nx, nz)] points of the opening and the way outwards from there."""
    rings("stone_cut", [[(mirror * min(x + nx * o, -.002) if tip_ else mirror * (x + nx * o), -d, z + nz * o) for o, d in [(o * slim, d) for o, d in MOULD]] for x, z, nx, nz in line])


def door_frame(HALF=HALF, SPRING=SPRING, slim=1.0):
    gap = .0025
    cuts = [SILL, 1.13, 1.34, SPRING]
    r = 2 * HALF
    top = math.acos(.5)
    for m in (-1, 1):
        for a, b in zip(cuts, cuts[1:]):
            frame_stone([(-HALF, a + gap, -1, 0), (-HALF, b - gap, -1, 0)], mirror=m, slim=slim)
        n = 5
        for i in range(n):
            turns = [top * (i + q / 2) / n for q in range(3)]
            turns[0] += gap / r
            turns[-1] -= gap / r if i < n - 1 else 0
            line = [(HALF - r * math.cos(t), SPRING + r * math.sin(t), -math.cos(t), math.sin(t)) for t in turns]
            if i == n - 1:              # the last one ends in the middle, also outside
                line.append((0, SPRING + r * math.sin(top) + 0, -.001, 1.155))
            frame_stone(line, tip_=i == n - 1, mirror=m, slim=slim)
    # a sill with a nose, two stones
    for m in (-1, 1):
        shape = [(-.078, SILL - .075), (.030, SILL - .075), (.052, SILL - .062), (.058, SILL - .035), (.050, SILL - .016), (.020, SILL), (-.078, SILL)]
        length = HALF + JAMB * slim + (.012 if slim == 1 else .004)
        rings("stone_cut", [[(m * x, -o, z) for o, z in shape] for x in (.0015, length)], .003)


def outside(z, slot, HALF=HALF, SPRING=SPRING, JAMB=JAMB):
    """Half the width that the bricks leave free at height z."""
    if z <= SPRING:
        return HALF + JAMB
    r = 2 * HALF + JAMB
    h = z - SPRING
    w = math.sqrt(r * r - h * h) - HALF if h < math.sqrt(r * r - HALF * HALF) else 0
    if slot and SLOT[0] - .054 < z < SLOT[1] + .001:
        w = max(w, .070)
    return max(0, w)


def bricks(slot, door=(HALF, SPRING, JAMB)):
    """The outer skin: each brick on its own, cut to the arch where it meets it."""
    course, long, joint, deep = .0745, .238, .006, .062
    half = A * T15
    rows = round((WALL_TOP - SILL) / course)
    course = (WALL_TOP - SILL) / rows
    for row in range(rows):
        z0, z1 = SILL + row * course + joint / 2, SILL + (row + 1) * course - joint / 2
        w0, w1 = outside(z0, slot, *door), outside(z1, slot, *door)
        if min(w0, w1) == 0 and row * course + SILL < SLOT[0] - .1:
            w0 = w1 = max(w0, w1)
        # joints alternate; the last brick at a corner is a half
        edges = [-half + .001] + [x for i in range(-4, 5) for x in ((i + (.5 if row % 2 else 0)) * long,) if -half + .07 < x < half - .07] + [half - .001]
        for a, b in zip(edges, edges[1:]):
            a, b = a + joint / 2 * (a > -half + .01), b - joint / 2 * (b < half - .01)
            pieces = []
            if w0 == 0 == w1:
                pieces.append(((a, b), (a, b)))
            else:
                if a < -min(w0, w1) - .02:
                    pieces.append(((a, min(b, -w0 - .003)), (a, min(b, -w1 - .003))))
                if b > min(w0, w1) + .02:
                    pieces.append(((max(a, w0 + .003), b), (max(a, w1 + .003), b)))
            for (a0, b0), (a1, b1) in pieces:
                if max(b0 - a0, b1 - a1) < .022:
                    continue
                b0, b1, a0, a1 = max(b0, a0 + .002), max(b1, a1 + .002), a0, a1
                out = dice().uniform(-.0025, .003)
                c = .0045
                p = [(x, -out + c, z) for x, z in ((a0, z0), (b0, z0), (b1, z1), (a1, z1))]
                p += [(x, -out, z) for x, z in ((a0 + c, z0 + c), (b0 - c, z0 + c), (b1 - c, z1 - c), (a1 + c, z1 - c))]
                uv = [(x, z) for x, _, z in p]
                piece("brick_fire", p, [(4, 5, 6, 7)] + [(q, (q + 1) % 4, (q + 1) % 4 + 4, q + 4) for q in range(4)], uv)


def wall(k):
    slot = False
    wide = k == WIDE
    half_o, spring_o, slim = (WIDE_HALF, WIDE_SPRING, .75) if wide else (HALF, SPRING, 1.0)
    with placed(turn=side(SIDES[k], A)):
        door_frame(half_o, spring_o, slim)
        bricks(slot, (half_o, spring_o, JAMB * slim))
        half = A * T15 - .002
        rim = .07 if wide else .10
        door = [(-half_o - rim, SILL - .06)] + [(x, z) for x, z in outward(pointed(2 * half_o, spring_o, 8), rim)] + [(half_o + rim, SILL - .06)]
        slit = [(-.028, SLOT[0]), (.028, SLOT[0]), (.028, SLOT[1] - .06), (0, SLOT[1] - .015), (-.028, SLOT[1] - .06)]
        box_ = [(-half, SILL - .07), (half, SILL - .07), (half, WALL_TOP + .05), (-half, WALL_TOP + .05)]
        ring = [box_[0], (-half_o - rim, SILL - .07)] + door[1:-1] + [(half_o + rim, SILL - .07), *box_[1:]]
        only(plate("lime", ring, .014, (0, .0135, 0), X90, holes=[slit] if slot else (), edge=0), lambda n, m: n.z > .5)
        # inner skin
        half = 1.88 * T15 - .001
        inner = [(-half, .80), (-HALF, .80), (-HALF, SPRING)] + pointed(2 * HALF, SPRING, 10)[1:-1] + [(HALF, SPRING), (HALF, .80), (half, .80), (half, WALL_TOP), (-half, WALL_TOP)]
        only(plate("brick_fire", ps.flat(inner), .10, (0, A - 1.825, 0), X90, edge=0), lambda n, m: n.z < .5 and abs(m.x) < half - .01)
        if k not in SHUT and not wide:              # over the three open doors a fixed leaf, so that the goods pass and the glow stays in
            half_ = HALF + .03
            leaf = [(-half_, 1.665)] + [q for q in pointed(2 * half_, SPRING, 9) if q[1] > 1.67] + [(half_, 1.665)]
            holes = [[(x + dx, y) for x, y in ps.arch_outline(.085, 1.725, 1.83 + (0 if dx else .11), 1.0, 5)] for dx in (-.15, 0, .15)]
            plate("iron_forged", leaf, .010, (0, .100, 0), X90, holes=holes, edge=.0015, rounds=1)
            box("iron_forged", (2 * half_, .026, .034), (0, .096, 1.675), edge=.003, rounds=1)
            for x in (-.30, -.225, -.075, .075, .225, .30):
                ps.nail((x, .083, 1.675), (0, -1, 0), .014)
        if slot:                    # the slit in its slim stone frame
            for m in (-1, 1):
                cuts = [SLOT[0] - .045, 2.78, 3.08, SLOT[1] - .055]
                for a, b in zip(cuts, cuts[1:]):
                    box("stone_cut", (.040, .086, b - a - .004), (m * .048, .021, (a + b) / 2), edge=.006, rounds=1)
                plate("stone_cut", [(m * x, z) for x, z in ((.068, SLOT[1] - .055), (.068, SLOT[1] + .012), (.001, SLOT[1] + .012), (.001, SLOT[1] - .012), (.028, SLOT[1] - .055))][::m], .080, (0, .024, 0), X90, edge=.004, rounds=1)
            box("stone_cut", (.170, .098, .040), (0, .015, SLOT[0] - .030), edge=.006, rounds=1)


def under(k):
    """One bay of the undercroft: a low pointed arch between two piers."""
    out, thick = A + .055, .25
    wide, spring, sharp = .62, .30, .74
    band_, high = .105, .775
    half = out * T15
    with placed(turn=side(SIDES[k], out - thick / 2)):
        for m in (-1, 1):
            for a, b in ((.03, .165), (.165, spring)):
                block((half - wide / 2 - .001, thick, b - a - .004), (m * (half + wide / 2) / 2, 0, (a + b) / 2), .006)
        pointed_stones("stone_cut", wide, spring, band_, thick, sharp=sharp, stones=4, edge=.005)
        r = wide * sharp + band_
        c = wide * sharp - wide / 2
        arc = [(c - r * math.cos(t), spring + r * math.sin(t)) for t in (math.acos(c / r) * i / 9 for i in range(10))]
        for m in (-1, 1):
            shape = [(-half + .001, spring + .002), (arc[0][0] - .004, spring + .002)] + [(min(-.002, x - .003), z + .003) for x, z in arc[1:]] + [(-.002, high), (-half + .001, high)]
            only(plate("stone_cut", [(m * x, z) for x, z in ps.flat(shape)][::m], thick - .012, (0, .006, 0), X90, edge=.004, rounds=1), lambda n, m: n.z > -.5)


def block(size, middle, edge=.006):
    """A dressed stone whose back nobody sees."""
    return only(box("stone_cut", size, middle, edge=edge, rounds=1), lambda n, m: n.y < .5)


def buttress(a, tall=False):
    """Thin and deep, stepping back twice, a slated slope on its head; the shelf behind carries a roller."""
    wide = .150
    with placed(turn=side(a)):
        # (from, to, front below, front above, width)
        stones = [(0, .20, 2.47, .185), (.20, .23, 2.455, .170), (.23, .50, 2.425, wide), (.50, .80, 2.425, wide)]
        for z0, z1, front, w in stones:
            block((w, front - 2.0, z1 - z0 - .004), (0, -(front + 2.0) / 2, (z0 + z1) / 2), .007)
        def slope(z0, z1, f0, f1, w, over=.0):
            points = [(q * w / 2, -r, z) for q in (-1, 1) for r, z in ((2.02, z0), (f0 + over, z0), (f0 + over, z0 + .022), (f1, z1), (2.02, z1))]
            closed("stone_cut", points, [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, (i + 1) % 5 + 5, i + 5) for i in range(5)], .004)
        slope(.80, .91, 2.425, 2.375, wide, .012)
        for z0, z1 in ((.91, 1.13), (1.13, 1.33), (1.33, 1.56)):
            block((wide - .012, .375, z1 - z0 - .004), (0, -2.19, (z0 + z1) / 2), .007)
        if tall:                    # the two in the south go straight up: they carry the heart and the lantern
            for z0, z1 in ((1.56, 1.80), (1.80, 2.06)):
                block((wide - .012, .375, z1 - z0 - .004), (0, -2.19, (z0 + z1) / 2), .007)
        else:
            slope(1.56, 1.67, 2.378, 2.325, wide - .012, .012)
            for z0, z1 in ((1.67, 1.88), (1.88, 2.06)):
                block((wide - .024, .325, z1 - z0 - .004), (0, -2.165, (z0 + z1) / 2), .007)
        slope(2.06, 2.262, 2.380 if tall else 2.328, 2.205, wide - .024)
        # four rows of small slates
        front = 2.380 if tall else 2.328
        way = V((0, front - 2.205, .180)).normalized()
        up_ = V((0, -way.z, way.y))
        turn = Matrix((V((1, 0, 0)), way, up_)).transposed().to_4x4()
        for i in range(4):
            for m, w in ((-.0360, .070), (.0360, .070)) if i % 2 == 0 else ((-.0545, .033), (0, .070), (.0545, .033)):
                p = V((m, -front, 2.082)) + way * (-.012 + .050 * i) + up_ * .009
                box("slate", (w, .080, .006), p + way * .040, turn @ turned(-.075), edge=0, grain=1)


def cornice():
    twelve("stone_cut", [(1.90, SILL - .155), (2.075, SILL - .155), (2.095, SILL - .135), (2.095, SILL - .110), (2.060, SILL - .078), (1.90, SILL - .078)], edge=0)
    twelve("stone_cut", [(1.80, WALL_TOP), (2.012, WALL_TOP), (2.020, WALL_TOP + .010), (2.050, WALL_TOP + .024), (2.066, WALL_TOP + .046), (2.090, WALL_TOP + .054), (2.105, WALL_TOP + .066), (2.105, WALL_TOP + .090), (1.80, WALL_TOP + .090)], edge=0)
    for k in range(12):             # small corbels under it, three on a side
        for x in (-.34, .34) if k in SHUT else (-.34, 0, .34):
            with placed(turn=side(SIDES[k], A)):
                plate("stone_cut", [(-.03, 0), (-.03, -.105), (.004, -.105), (.018, -.085), (.022, -.055), (.044, -.040), (.052, -.018), (.052, 0)], .062, (x, 0, WALL_TOP - .001), turned(0, 0, -pi / 2) @ X90, edge=0)


def make():
    lathe("stone_cut", [(1.70, .004), (2.36, .004), (2.36, .024), (2.34, .032), (1.70, .032)], C, sides=12, start=pi / 12, end=pi / 12 + 2 * pi, edge=.004, rounds=1)
    lathe("cobble", [(1.72, .018), (0, .018)], C, sides=24)
    for k in range(12):
        under(k)
        wall(k)
        buttress(CORNERS[k], k in (8, 9))
    cornice()
    thrift()
