"""The roof: a book laid open face down. Its two covers are leaves of slate, the ridge is its spine of old copper with five
raised bands of bronze, and in the gables and under the eaves the pages show, thin courses of pale stone.

What carries it: under each band stands a pair of oak ribs, bent to the line of the leaf, which run down the walls to a
corbel; an iron tie with a ring keeps them together above the drying line. Purlins lie on the ribs, boards on the purlins,
slates on the boards. In the gables there are no ribs: there the pages themselves are the arch, nine thin courses laid over
each other as vaults of flat stones are, standing on the corner piers.
Bronze corners and a boss on each cover hold the edges down against the wind, as on a bound book. At the south end the
ribbon hangs out of the spine, forged from iron, and carries the lamp.
"""
from printing_house.tools import *
from printing_house.light import slim

HALF = 6.78                             # half the length of the covers
PAGES, EACH, GAP = 9, .0475, .0065      # courses, thickness, joint
STACK = PAGES * (EACH + GAP)
FACE = 6.54                             # the pages stand back behind the cover's edge
INSIDE = 6.12
SPINE = (.43, .46, 8.37)                # half its width, its height, where it starts


def along(deep):
    """The leaf's line at this depth as a function of the metres along it, and its length. It goes on straight to the middle."""
    line = [p.copy() for p in P.leaf(deep, 90)]
    d = (line[0] - line[1]).normalized()
    line.insert(0, line[0] + d * ((line[0].x - .004) / -d.x))
    run = [0]
    for a, b in zip(line, line[1:]):
        run.append(run[-1] + (b - a).length)

    def at_(s):
        k = 0
        while k < len(run) - 2 and run[k + 1] < s:
            k += 1
        t = (s - run[k]) / (run[k + 1] - run[k])
        d = (line[k + 1] - line[k]).normalized()
        return line[k].lerp(line[k + 1], t), d
    return at_, run[-1]


TOP, LONG = along(0)
START = LONG - sum((b - a).length for a, b in zip(P.leaf(0), P.leaf(0)[1:]))        # where the slates begin beside the spine


def on_leaf(side, s, y, up):
    """A place on the cover: s metres down from the middle, y north, up out of the slates."""
    p, d = TOP(s)
    return V((side * (p.x - d.y * up), y, p.y + d.x * up))


def lying(side, s, y, up=0.0, turn=0.0):
    """z out of the slates, x down the slope."""
    p, d = TOP(s)
    x = V((side * d.x, 0, d.y))
    z = V((side * -d.y, 0, d.x))
    m = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    return at(on_leaf(side, s, y, up)[:], m @ turned(0, 0, turn))


def laid(surface, side, outline, thick, up, holes=(), step=.16, edge=.003):
    """A plate cut out flat, in s and y, and hammered to the curve of the cover."""
    thing = plate(surface, outline, thick, holes=holes, edge=edge)
    shape = bmesh.new()
    shape.from_mesh(thing.data)
    a, b = min(v.co.x for v in shape.verts), max(v.co.x for v in shape.verts)
    for i in range(1, int((b - a) / step) + 1):
        bmesh.ops.bisect_plane(shape, geom=shape.verts[:] + shape.edges[:] + shape.faces[:], dist=1e-4, plane_co=(a + i * step, 0, 0), plane_no=(1, 0, 0))
    for v in shape.verts:
        v.co = on_leaf(side, v.co.x, v.co.y, up + v.co.z)
    if side < 0:
        bmesh.ops.reverse_faces(shape, faces=shape.faces)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(thing.data)
    shape.free()
    return thing


# ------------------------------------------------------------------------------------------------ slates and boards

WIDE, SHOW, SLATE, THICK = .405, .262, .47, .016


def slates():
    n = dice()
    first, last = START + .10, LONG - .06
    rows = round((last - first) / SHOW)
    show = (last - first) / rows
    tilt = math.asin((THICK + .002) / show)
    count = round(2 * (HALF - .10) / WIDE)
    wide = 2 * (HALF - .10) / count
    for side in (-1, 1):
        for r in range(rows):
            tail = last - r * show
            for i in range(count + r % 2):
                a = -HALF + .10 + wide * (i - .5 * (r % 2))
                b = min(a + wide, HALF - .10)
                a = max(a, -HALF + .10)
                w, c = (b - a) / 2 - .002, .045 if b - a > .3 else .02
                long = min(SLATE, tail - START - .02)
                j = n.uniform(-.004, .005)
                if rows - r in (4, 5, 6) or r in (4, 5, 6):       # two bands of pointed slates, like the tooled lines on a cover
                    c = min(.15, w - .02)
                line = [(-long, -w), (j - c * .8, -w), (j, -w + c), (j, w - c), (j - c * .8, w), (-long, w)]
                t = THICK * n.uniform(.75, 1.05)
                points = [(x, y, z) for z in (0, t) for x, y in line]
                faces = [tuple(range(6, 12)), (0, 1, 7, 6), (1, 2, 8, 7), (2, 3, 9, 8), (3, 4, 10, 9), (4, 5, 11, 10)]
                m = lying(side, tail, (a + b) / 2, -.032 + n.uniform(0, .0015), n.uniform(-.006, .006)) 
                finish(raw(points, faces), "slate", m @ turned(0, tilt, 0), 0, grain=0)


def boards():
    """Seen from below: broad oak boards along the roof, on purlins."""
    at_, long = along(P.BOARD - .022)
    n = dice()
    count = 24
    for side in (-1, 1):
        for i in range(count):
            a, b = .02 + (long - .05) * i / count, .02 + (long - .05) * (i + 1) / count
            (p, d), = (at_((a + b) / 2),)
            m = Matrix((V((side * d.x, 0, d.y)), V((0, side, 0)), V((side * -d.y, 0, d.x)))).transposed().to_4x4()
            cuts = [-HALF + .06, -4.4 + 2.2 * n.randrange(0, 2), 2.2 * n.randrange(1, 3), HALF - .06]
            w, t = (b - a) / 2 - .002, .012
            for q, r in zip(cuts, cuts[1:]):                      # nobody sees their upper sides
                line = [(-w, t), (-w, -t + .004), (-w + .004, -t), (w - .004, -t), (w, -t + .004), (w, t)]
                points = [(x, y, z) for y in (q + .002, r - .002) for x, z in line]
                faces = [(k, k + 1, k + 7, k + 6)[::side] for k in range(5)]
                finish(raw(points, faces), "oak", at((side * p.x, 0, p.y), m if side > 0 else m @ Matrix.Diagonal((1, -1, 1, 1))), 0, grain=1)


def purlins():
    at_, long = along(P.BOARD + .055)
    for side in (-1, 1):
        for s in (1.05, 2.45, 3.85, 5.25, 6.35):
            p, d = at_(s)
            m = Matrix((V((side * d.x, 0, d.y)), V((0, side, 0)), V((side * -d.y, 0, d.x)))).transposed().to_4x4()
            for a, b in zip((-INSIDE,) + P.RIBS, P.RIBS + (INSIDE,)):
                box("oak", (.085, b - a - .004, .100), (side * p.x, (a + b) / 2, p.y), m, edge=.006, grain=1)


# ------------------------------------------------------------------------------------------------ ribs

def rib(y):
    deep = .24
    mid = P.BOARD + .11 + deep / 2
    line = [V((p.x, p.y)) for p in P.leaf(mid, 26)]
    d = (line[0] - line[1]).normalized()
    line.insert(0, line[0] + d * ((line[0].x - .002) / -d.x))
    x = P.WALL_IN - .115
    line = [p for p in line if p.x < x - .28]
    foot = 2.42 if y else 2.86
    turn_ = [(x - .13, line[-1].y - .42), (x - .03, line[-1].y - .66), (x, line[-1].y - .95 if y else foot + .10), (x, foot)]
    line = [p for p in line] + [V(q) for q in turn_ if q[1] >= foot]
    fine = []
    for i in range(len(line) - 1):
        fine.append(line[i])
    fine.append(line[-1])
    n = len(fine)
    for side in (-1, 1):
        for q, w, inset, surface in ((0, .150, 0, "oak"),):
            rings = []
            for i, p in enumerate(fine):
                e = (fine[min(i + 1, n - 1)] - fine[max(i - 1, 0)]).normalized()
                out = V((-e.y, e.x))
                h = deep / 2
                c = .020
                ring = [(-w / 2 + c, -h), (w / 2 - c, -h), (w / 2, -h + c), (w / 2, h), (-w / 2, h), (-w / 2, -h + c)]
                if i == 0:
                    rings.append([(side * .002, y + a, p.y + b * 1.18) for a, b in ring])
                else:
                    rings.append([(side * (p.x + out.x * b), y + a, p.y + out.y * b) for a, b in ring])
            loft("oak", rings, edge=.003, grain=2)
        # hoops with a wedge
        for k in (.10, .30, .50, .70, .86):
            i = round(k * (n - 1))
            p = fine[i]
            e = (fine[i + 1] - fine[i - 1]).normalized()
            m = Matrix((V((0, side, 0)), V((side * -e.y, 0, e.x)), V((side * e.x, 0, e.y)))).transposed().to_4x4()
            plate("iron_forged", rect(.150 + .016, deep + .016), .040, (side * p.x, y, p.y), m, holes=[rect(.149, deep - .001)], edge=.002)
            with placed((side * p.x, y, p.y), m):
                for t in (-1, 1):
                    bolt((t * .083, 0, 0), towards((t, 0, 0)), .020)
        # corbel
        x0 = P.WALL_IN + .02
        shape = [(0, foot), (-.27, foot), (-.27, foot - .055), (-.25, foot - .075), (-.225, foot - .085)]
        shape += [(-.225 + .20 * (1 - math.cos(t)), foot - .085 - .22 * math.sin(t)) for t in (pi / 2 * i / 7 for i in range(1, 8))] + [(0, foot - .33)]
        plate("stone_cut", flat([(side * (x0 + a), b) for a, b in shape]), .30, (0, y, 0), FRONT, edge=.006)
        box("iron_forged", (.20, .19, .014), (side * (P.WALL_IN - .115), y, foot + .004), edge=.003)
    # the tie: two rods to a ring, a king rod to the ridge
    z = 6.62
    x = next(p.x for p in fine if p.y < z + .02) - .06
    for side in (-1, 1):
        rod("iron_forged", (side * .15, y, z), (side * x, y, z), .013, 10)
        lathe("bronze", [(.013, -.07), (.022, -.06), (.022, -.04), (.016, -.03), (.016, .03), (.022, .04), (.022, .06), (.013, .07)], (side * x * .55, y, z), Y90, sides=12)
    ring_gear(y, z)
    rod("iron_forged", (0, y, z + .14), (0, y, fine[0].y - .06), .013, 10)
    lathe("iron_forged", [(0, -.05), (.05, -.04), (.075, 0), (.075, .02), (0, .02)], (0, y, fine[0].y - .13), sides=12)


def ring_gear(y, z):
    teeth = [(r * math.cos(a), r * math.sin(a)) for i in range(12) for f, r in ((-.30, .135), (-.18, .160), (.18, .160), (.30, .135)) for a in (2 * pi * (i + f) / 12,)]
    plate("bronze", teeth, .022, (0, y, z), FRONT, holes=[circle(.100, 32)], edge=.003)
    for i in range(6):
        a = 2 * pi * i / 6
        rod("bronze", (0, y, z), (.102 * math.cos(a), y, z + .102 * math.sin(a)), .006, 8)
    lathe("bronze", [(0, -.018), (.026, -.014), (.026, .014), (0, .018)], (0, y, z), X90, sides=16)


# ------------------------------------------------------------------------------------------------ pages

def page_course(at_, a, b, y0, y1, side, surface="marble"):
    """A flat stone of the arch, bent as the course runs: from a to b metres along it."""
    k = max(1, round((b - a) / .36))
    c = .2
    corners_ = [(y0, -1), (y1, -1), (y1, 1), (y0, 1)] if y1 - y0 > 1 else [(y0, c - 1), (y0 + .006, -1), (y1 - .006, -1), (y1, c - 1), (y1, 1 - c), (y1 - .006, 1), (y0 + .006, 1), (y0, 1 - c)]
    rings = []
    for i in range(k + 1):
        p, d = at_(a + (b - a) * i / k)
        n = V((-d.y, d.x)) * (EACH / 2)
        rings.append([(side * (p.x + q * n.x), y, p.y + q * n.y) for y, q in corners_])
    return loft(surface, rings, grain=1)


def pages():
    n = dice()
    for k in range(PAGES):
        deep = P.BOARD + .012 + (EACH + GAP) * (k + .5)
        at_, long = along(deep)
        end = long - .16 - .012 * k
        for front in (-1, 1):
            for side in (-1, 1):
                s = .006
                step = n.uniform(.75, 1.2)
                while s < end - .02:
                    e = min(end, s + step)
                    if end - e < .35:
                        e = end
                    # the edges of the pages: never quite in line, and the outer ones a little shorter
                    out = FACE - .010 * abs(k - 4) + n.uniform(-.016, .010)
                    page_course(at_, s + .002, e - .002, *sorted((front * out, front * (INSIDE + n.uniform(-.004, .004)))), side)
                    s, step = e, n.uniform(.85, 1.35)
        for side in (-1, 1):                                      # and under the eaves, from gable to gable
            y = -INSIDE
            while y < INSIDE - .01:
                e = min(INSIDE, y + n.uniform(.9, 1.6))
                if INSIDE - e < .5:
                    e = INSIDE
                j = n.uniform(-.012, .008)
                page_course(at_, end - .50, end + j, y + .002, e - .002, side)
                y = e


# ------------------------------------------------------------------------------------------------ covers' edges, bronze

def binding():
    """A rounded edge of forged iron round each cover, as leather is turned in over a board."""
    at_, long = along(P.BOARD / 2 + .004)
    for side in (-1, 1):
        for front in (-1, 1):
            rings = []
            k = 34
            for i in range(k + 1):
                p, d = at_(START - .02 + (long - START + .02) * i / k)
                n = V((-d.y, d.x))
                ring = []
                for y, q in ((-.085, .072), (.0, .082), (.030, .070), (.045, .040), (.050, 0), (.045, -.045), (.030, -.066), (-.045, -.070), (-.045, -.062), (-.085, .060)):
                    ring.append((side * (p.x + n.x * q), front * (HALF + y - .02), p.y + n.y * q))
                rings.append(ring)
            loft("iron_forged", rings, grain=0)
            for i in range(17):
                s = START + .25 + (LONG - START - .4) * i / 16
                m = lying(side, s, front * (HALF - .055), .013)
                rivet(m.translation[:], m.to_3x3().to_4x4(), .014, "bronze")
        p, d = at_(long)
        n = V((-d.y, d.x))
        ring = [(p.x - d.x * .10 + n.x * .076, p.y - d.y * .10 + n.y * .076)]
        for a in range(9):
            t = pi / 2 - pi * a / 8
            q = p + d * (.022 * math.cos(t) - .010) + n * .074 * math.sin(t)
            ring.append(q[:])
        ring += [(p.x - d.x * .07 - n.x * .074, p.y - d.y * .07 - n.y * .074), (p.x - d.x * .07 - n.x * .060, p.y - d.y * .07 - n.y * .060), (p.x - d.x * .10 + n.x * .064, p.y - d.y * .10 + n.y * .064)]
        for a, b in ((-HALF, -2.3), (-2.3, 2.3), (2.3, HALF)):
            loft("iron_forged", [[(side * x, y, z) for x, z in ring] for y in (a + .03 * (a < -6), b - .03 * (b > 6))], grain=1)


def corners():
    """Pierced bronze on the outer corners of each cover, and a boss with twelve lancets in its middle."""
    end = LONG - .045
    for side in (-1, 1):
        for front in (-1, 1):
            f = lambda pts: [(end - a, front * (HALF - .06 - b)) for a, b in pts]
            r = 1.25
            arc = [(.02 + r * math.sin(t) ** 1.0 * (1 - .30 * math.sin(2 * t)), .02 + r * math.cos(t) * (1 - .30 * math.sin(2 * t))) for t in (pi / 2 * i / 24 for i in range(25))]
            edge_ = []                                            # the inner side in leaves
            for i, (a, b) in enumerate(arc):
                w = 1 + .045 * abs(math.sin(pi * i / 4))
                edge_.append((a * w, b * w))
            line = [(0, 0), (0, r)] + edge_ + [(r, 0)]
            holes = []
            for c, turn, big in (((.22, .22), pi / 4, 1.0), ((.16, .62), pi / 2 - .10, .8), ((.62, .16), .10, .8)):
                up = pointed(.15 * big, .10 * big, 7, 1.1)
                shape = [(0, -.13 * big), (.075 * big, -.02 * big)] + [(x, z) for x, z in up[::-1]] + [(-.075 * big, -.02 * big)]
                e, g = V((math.cos(turn), math.sin(turn))), V((-math.sin(turn), math.cos(turn)))
                holes.append(f([(V(c) + e * z + g * x)[:] for x, z in flat(shape)]))
            laid("bronze", side, flat(f(line)), .012, .016, holes=holes)
            for a, b in ((.07, .07), (.07, .45), (.45, .07), (.07, .95), (.95, .07), (.42, .42)):
                (s, y), = f([(a, b)])
                m = lying(side, s, y, .022)
                with placed(m.translation[:], m.to_3x3().to_4x4()):
                    lathe("bronze", [(.052, 0), (.054, .008), (.044, .016), (.036, .034), (.018, .050), (0, .054)] if a == b == .42 or a == b else [(.030, 0), (.030, .006), (.020, .018), (0, .024)], sides=16)
        s0 = START + (end - START) * .56
        r = .80
        teeth = [(s0 + q * math.cos(a), q * math.sin(a)) for i in range(24) for g, q in ((-.30, r - .055), (-.17, r), (.17, r), (.30, r - .055)) for a in (2 * pi * (i + g) / 24,)]
        holes = []
        for i in range(12):
            a = 2 * pi * (i + .5) / 12
            e, g = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
            up = pointed(.21, .50, 6, 1.0)
            holes.append([(V((s0, 0)) + e * z + g * x)[:] for x, z in [(-.034, .27), (.034, .27)] + up[::-1]])
        laid("bronze", side, teeth, .014, .018, holes=holes)
        m = lying(side, s0, 0, .024)
        with placed(m.translation[:], m.to_3x3().to_4x4()):
            lathe("bronze", [(.225, 0), (.23, .012), (.20, .030), (.17, .034), (.155, .050), (.13, .095), (.08, .125), (.03, .135), (0, .136)], sides=36)
            for i in range(12):
                a = 2 * pi * i / 12
                rivet((.735 * math.cos(a), .735 * math.sin(a), -.002), None, .018, "bronze")


# ------------------------------------------------------------------------------------------------ spine and ribbon

def hood(grow, k=20, low=0.0):
    w, h, z = SPINE
    return [((w + grow) * math.cos(t) * (1.0 + .05 * math.sin(2 * t) ** 2), z + (h + grow) * math.sin(t)) for t in (low + (pi - 2 * low) * i / k for i in range(k + 1))]


def spine():
    cuts = [-HALF + .02] + [q for y in P.RIBS for q in (y - .13, y + .13)] + [HALF - .02]
    fields = list(zip(cuts[::2], cuts[1::2]))
    for a, b in fields:                                           # old copper, a little hollow between the bands
        rings = []
        for i in range(7):
            t = i / 6
            g = .018 * (2 * t - 1) ** 4 - .006
            out, inn = hood(g), hood(g - .010)
            rings.append([(x, a + (b - a) * t, z) for x, z in out + inn[::-1]])
        loft("copper_old", rings, grain=1)
        m = (a + b) / 2                                           # a fine double line round each field
        for q in (a + .10, a + .135, b - .10, b - .135):
            sweep("bronze", [(x, q, z) for x, z in hood(.006, 18, .10)], .0065, round_=-1)
    for a, b in ((-HALF + .02, HALF - .02),):                     # lead in the joint between spine and cover
        for side in (-1, 1):
            p = TOP(START + .03)[0]
            line = [(SPINE[0] + .012, SPINE[2] + .10), (SPINE[0] + .020, SPINE[2] - .005), (SPINE[0] + .045, SPINE[2] - .030), (p.x + .06, p.y - .028), (p.x + .16, TOP(START + .22)[0].y + .024),
                    (p.x + .16, TOP(START + .22)[0].y + .018), (p.x + .06, p.y - .036), (SPINE[0] + .040, SPINE[2] - .040), (SPINE[0] + .004, SPINE[2] - .008), (SPINE[0] + .004, SPINE[2] + .10)]
            for c, d in zip((a, -4.4, 0, 4.4), (-4.4, 0, 4.4, b)):
                loft("lead", [[(side * x, y, z) for x, z in line] for y in (c + .001, d - .001)], grain=1)
    for y in P.RIBS:
        band_(y)
    for front in (-1, 1):
        head_band(front)


def band_(y):
    """A raised band: a bronze hoop over the spine that runs out on both covers as a strap with a leaf at its end."""
    rings = []
    for x0, g in ((-.13, -.004), (-.13, .018), (-.112, .030), (-.090, .030), (-.075, .046), (-.03, .064), (.03, .064), (.075, .046), (.090, .030), (.112, .030), (.13, .018), (.13, -.004)):
        rings.append([(x, y + x0, z) for x, z in hood(g, 24)])
    points = [p for r in rings for p in r]
    n, m = len(rings[0]), len(rings)
    faces = [(i * n + q, i * n + q + 1, (i + 1) * n + q + 1, (i + 1) * n + q) for i in range(m - 1) for q in range(n - 1)]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    if sum((f.normal.z for f in shape.faces if f.calc_center_median().z > SPINE[2] + .4)) < 0:
        bmesh.ops.reverse_faces(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    finish(mesh, "bronze", edge=0, sharp=30)
    for side in (-1, 1):
        a = START - .035
        half = [(a, .130), (a + .10, .130), (a + .17, .085), (a + .24, .062), (a + .72, .050), (a + .80, .058), (a + .84, .100), (a + .93, .125), (a + 1.02, .105), (a + 1.12, .060), (a + 1.30, 0)]
        line = [(s, y - w) for s, w in half] + [(s, y + w) for s, w in half[::-1][1:]]
        eye = [(a + .93 + .062 * math.cos(t) * (1.25 if math.cos(t) > 0 else 1), y + .048 * math.sin(t)) for t in (2 * pi * i / 16 for i in range(16))]
        laid("bronze", side, line, .014, .017, holes=[eye])
        for s in (a + .08, a + .30, a + .50, a + .70):
            for w in ((-.07, .07) if s < a + .2 else (0,)):
                m = lying(side, s, y + w, .023)
                rivet(m.translation[:], m.to_3x3().to_4x4(), .017, "bronze")


def head_band(front):
    """The end of the spine: a bronze plate with a gear, under it the roll sewn round the ends of the pages."""
    y = front * (HALF - .035)
    line = hood(-.012, 24)
    plate("bronze", [(x, z) for x, z in line] + [(-SPINE[0] * .72, SPINE[2] - .115), (0, SPINE[2] - .02), (SPINE[0] * .72, SPINE[2] - .115)], .022, (0, y, 0), FRONT, holes=[circle(.145, 36, (0, SPINE[2] + .20))], edge=.004)
    r = .118
    teeth = [(q * math.cos(a), SPINE[2] + .20 + q * math.sin(a)) for i in range(12) for f, q in ((-.30, r - .020), (-.18, r + .010), (.18, r + .010), (.30, r - .020)) for a in (2 * pi * (i + f) / 12,)]
    plate("bronze", teeth, .024, (0, y, 0), FRONT, holes=[circle(.062, 28, (0, SPINE[2] + .20))], edge=.003)
    for i in range(4):
        a = pi / 4 + pi / 2 * i
        rod("bronze", (.06 * math.cos(a), y, SPINE[2] + .20 + .06 * math.sin(a)), (.15 * math.cos(a), y, SPINE[2] + .20 + .15 * math.sin(a)), .008, 8)
    sweep("bronze", [(x, y + front * .012, z) for x, z in hood(-.002, 24)], .016, round_=1)
    for i in range(11):
        t = .20 + (pi - .40) * i / 10
        rivet(((SPINE[0] - .05) * math.cos(t), y + front * .011, SPINE[2] + (SPINE[1] - .05) * math.sin(t)), towards((0, front, 0)), .012, "bronze")


def ribbon():
    """The ribbon of the book, forged of iron, hangs out of the south end; a lamp on its cleft end."""
    y, z0, z1 = -HALF - .052, SPINE[2] + .055, 5.30
    path, count = [], 60
    path = [V((0, -HALF + .20, z0 + .02)), V((0, -HALF + .08, z0 + .035)), V((0, -HALF + .01, z0 + .030)), V((0, y + .010, z0 + .005))]
    rings = []
    w0 = .085

    def ring(p, a, w, t=.0045):
        c, s = math.cos(a), math.sin(a)
        return [(p[0] + w * x * c - q * s, p[1] + w * x * s + q * c, p[2]) for x, q in ((-1, -t), (-.92, -t - .003), (.92, -t - .003), (1, -t), (1, t), (-1, t))]
    for p, n in zip(path, ((0, 1), (0, 1), (-.5, .85), (-.9, .3))):
        t = .0045
        rings.append([(w0 * x, p.y + n[0] * q, p.z + n[1] * q) for x, q in ((-1, t), (-.92, t + .003), (.92, t + .003), (1, t), (1, -t), (-1, -t))])
    for i in range(count + 1):
        t = i / count
        a = pi * smooth(.30, .72, t)                              # half a turn on its way down
        p = (.030 * math.sin(pi * 2 * t) * t, y + .012 * math.sin(pi * t), z0 - .02 - (z0 - .02 - z1) * t)
        rings.append(ring(p, a, w0))
    loft("iron_forged", rings, grain=2)
    # the cleft end
    plate("iron_forged", [(-.085, 0), (.085, 0), (.100, -.30), (0, -.175), (-.100, -.30)], .009, (0, y, z1 + .002), X90, edge=.002)
    plate("bronze", hull([(0, z1 - .05, .040), (0, z1 - .11, .020)]), .016, (0, y, 0), FRONT, edge=.002)
    lamp((0, y, z1 - .16))
    mark("light_1", (0, y, z1 - .55))


def lamp(top):
    """A lantern with eight sides and pointed windows, open, a wick in it."""
    x, y, z = top
    sweep("iron_forged", [(x + .026 * math.sin(t), y, z + .022 * math.cos(t)) for t in (2 * pi * k / 16 for k in range(16))], .005, closed=True, round_=0)
    lathe("bronze", [(0, z - .018), (.012, z - .022), (.018, z - .040), (.030, z - .060), (.026, z - .075), (.060, z - .110), (.098, z - .170), (.150, z - .215), (.156, z - .222), (.150, z - .230), (0, z - .230)], (x, y, 0), sides=8)
    low = z - .60
    lathe("bronze", [(0, low - .085), (.012, low - .080), (.020, low - .060), (.012, low - .045), (.050, low - .025), (.105, low - .012), (.112, low), (.112, low + .014), (0, low + .014)], (x, y, 0), sides=8)
    for i in range(8):
        a = 2 * pi * i / 8
        rod("bronze", (x + .104 * math.cos(a), y + .104 * math.sin(a), low + .01), (x + .136 * math.cos(a), y + .136 * math.sin(a), z - .225), .006, 8)
        b = a + pi / 8                                            # each field closes in a point
        mid = V((math.cos(b), math.sin(b), 0))
        side_ = V((-math.sin(b), math.cos(b), 0))
        r = .125
        for s in (-1, 1):
            sweep("bronze", [V((x, y, z - .30)) + mid * r + side_ * s * .046, V((x, y, z - .262)) + mid * (r + .002) + side_ * s * .032, V((x, y, z - .235)) + mid * (r + .004)], .0035, round_=-1)
    lathe("lead", [(0, low + .014), (.050, low + .014), (.050, low + .070), (.020, low + .085), (0, low + .085)], (x, y, 0), sides=16)
    lathe("hot", [(0, low + .085), (.020, low + .10), (.028, low + .135), (.017, low + .19), (.006, low + .235), (0, low + .25)], (x, y, 0), sides=10)


@slim()
def make():
    slates()
    boards()
    purlins()
    for y in P.RIBS:
        rib(y)
    pages()
    binding()
    corners()
    spine()
    ribbon()
