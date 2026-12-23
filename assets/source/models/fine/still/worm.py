"""Head, swan's neck, worm and tower: where the vapour goes up, over, and comes down again as a liquid.

The hammered copper head sits on the bell's collar and narrows into the neck, one long curve of six riveted lengths that
runs without a corner into the worm. The worm goes seven times round the tower to the left as it falls, each turn wider
in its circle and narrower in its pipe. Six and a half of them lie in a gutter in which cooling water runs down with them;
at the end of the gutter the warm water goes off by a pipe, the worm goes on alone to its spout over the dial.

The tower stands on eight small columns on the wall of a stone well. A rope with leather balls comes up out of the well,
over a wheel in the lantern and down again: the balls draw the water up through a copper pipe, and it runs from a bowl
into the top of the gutter. Lancets climb round the stem in step with the worm, so that rope and pipe are seen inside.
Two iron stays from the lantern carry the neck.

The dial (dial.py) turns between the well and the lowest turn, z 3.2 to 3.9.
"""
from still.common import *

TURNS, HIGH, LOW = 7.0, 13.0, 4.95      # the worm: its turns, the height of its middle at both ends
START = -38.3                           # degrees where the neck runs in
GUTTER = 6.58                           # turns that lie in water
WELL, RIM = 1.08, 1.90                  # the well: its outside, the top of its wall
STEM, CROWN = 3.20, 13.30               # the stem's foot and top
FACE = pi / 8
SOOT = []


def wide(t):
    """Radius of the turns."""
    return 1.03 + .33 * (t / TURNS) ** 1.0


def pipe_r(t):
    """Radius of the pipe: it narrows at every full turn."""
    k = min(TURNS - 1, max(0, math.floor(t)))
    f = t - k
    here, before = .195 - .0195 * k, .195 - .0195 * max(0, k - 1)
    return before + (here - before) * smooth(0, .035, f) if k else here


def trough_r(t):
    return .050 + .195 - .0185 * t + .012


def worm(t, out=0.0, up=0.0):
    a = rad(START + 360 * t)
    return polar(wide(t) + out, a, HIGH - (HIGH - LOW) * t / TURNS + up)


def frame_at(t):
    """Place on the worm: the way it goes, outwards, up."""
    a = rad(START + 360 * t)
    d = (worm(t + .002) - worm(t - .002)).normalized()
    o = polar(1, a)
    o = (o - d * o.dot(d)).normalized()
    u = d.cross(o) * (1 if d.cross(o).z > 0 else -1)
    return d, o, u


def stem_r(z):
    """From the middle to a corner of the stem."""
    return .80 - .10 * (z - STEM) / (CROWN - STEM)


# ------------------------------------------------------------------------------------------------ head and neck

NECK_FOOT = V((BELL.x, BELL.y, 10.95))
SIZE = spline([(0, .640), (.10, .560), (.30, .440), (.55, .330), (.80, .245), (1, .195)])


def neck(t):
    """The curve: straight up out of the head, over, and into the first turn of the worm. In the still's directions."""
    end = TOWER + worm(0)
    d = frame_at(0)[0]
    a, b, c, e = NECK_FOOT, NECK_FOOT + V((0, 0, 4.05)), end - d * 4.9, end
    s = 1 - t
    return a * s ** 3 + b * 3 * s * s * t + c * 3 * s * t * t + e * t ** 3


def neck_way(t):
    return (neck(min(1, t + .003)) - neck(max(0, t - .003))).normalized()


def head():
    """Raised from one sheet with the hammer: its face is all small flat dents."""
    line = bowed([(.93, 0, 9.17), (.955, 0, 9.24), (1.13, 0, 9.42), (1.30, 0, 9.72), (1.33, 0, 9.96), (1.20, 0, 10.24), (.96, 0, 10.48), (.775, 0, 10.70), (.660, 0, 10.95)], 4)
    d = random.Random(5)
    n, rings = 84, []
    for i, p in enumerate(line):
        ring = []
        for k in range(n):
            dent = d.uniform(-.0085, .0) if 3 < i < len(line) - 3 else 0
            ring.append(polar(p.x + dent, 2 * pi * (k + .5 * (i % 2)) / n, p.z))
        rings.append(ring)
    with placed(BELL):
        points, faces = [p for r in rings for p in r], []
        for i in range(len(rings) - 1):
            for k in range(n):
                a, b, c, e = i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k
                faces += [(a, b, e), (b, c, e)] if i % 2 == 0 else [(a, b, c), (a, c, e)]
        mesh = raw(points, faces)
        layer = mesh.uv_layers.new(name="UVMap")
        for f in mesh.polygons:
            for l in f.loop_indices:
                p = mesh.vertices[mesh.loops[l].vertex_index].co
                q = math.atan2(p.y, p.x)
                if q < 0 and f.center.y > 0 or q < -pi + .2 and f.center.y >= 0:
                    q += 2 * pi
                layer.data[l].uv = (q * 1.1, p.z * 1.3)
        finish(mesh, "copper", edge=0, uv=False, sharp=20)
        lathe("bronze", [(.95, 9.155), (1.02, 9.160), (1.035, 9.175), (1.03, 9.20), (1.00, 9.215), (.985, 9.235), (.94, 9.24)], sides=84)
        for i in range(24):
            a = 2 * pi * i / 24
            bolt(polar(1.0, a, 9.195), towards((0, 0, 1)), .026, washer=False)
        # the belt where both halves of the head are riveted over each other
        lathe("copper_old", [(1.318, 9.80), (1.338, 9.800), (1.350, 9.84), (1.350, 9.90), (1.340, 9.945), (1.32, 9.945)], sides=84)
        for i in range(48):
            a = 2 * pi * i / 48
            rivet(polar(1.348, a, 9.872), towards(polar(1, a)), .016, "copper_old")


def neck_tube():
    n, sides = 78, 28
    section = [(math.cos(2 * pi * k / sides), math.sin(2 * pi * k / sides)) for k in range(sides)]
    joints = [0, .16, .32, .48, .64, .82, 1.0]
    side = V((1, -1, 0)).normalized()
    before = neck_way(0)
    rings = []
    for i in range(n + 1):
        t = i / n
        d = neck_way(t)
        side = before.rotation_difference(d) @ side
        side = (side - d * side.dot(d)).normalized()
        before = d
        r = SIZE(t)
        near = min(abs(t - j) for j in joints[1:-1])
        rings.append([neck(t) + (side * x + side.cross(d) * y) * r for x, y in section])
    loft("copper", rings, caps=False)
    for k, t in enumerate(joints[:-1]):
        r = SIZE(t)
        flange(neck(t), neck_way(t), r, .060 if k < 3 else .048, .024, 16 if k < 3 else 10, "bronze", .024)
        # the seam below each length, folded over and riveted
        a, b = t + .012, joints[k + 1] - .012
        path = []
        for i in range(9):
            q = a + (b - a) * i / 8
            d = neck_way(q)
            low = (V((0, 0, -1)) if k else V((-.62, -.78, 0)))
            low = (low - d * low.dot(d)).normalized()
            path.append((neck(q) + low * (SIZE(q) + .003), d.cross(low), low))
        loft("copper_old", [[p + s * x + o * y for x, y in ((-.026, -.004), (-.022, .006), (.022, .006), (.026, -.004))] for p, s, o in path])
        for p, s, o in path:
            rivet(p + o * .005, towards(o), .010, "copper_old")
    flange(TOWER + worm(0), frame_at(0)[0], .195, .048, .022, 10, "bronze", .022)


def stays():
    """Two forged stays with a tightener each, from the tip of the lantern to collars on the neck."""
    top = TOWER + V((0, 0, 16.42))
    lathe("iron_forged", [(.09, 16.36), (.125, 16.37), (.130, 16.42), (.125, 16.47), (.07, 16.48)], TOWER, sides=16)
    for t in (.36, .62):
        p, d, r = neck(t), neck_way(t), SIZE(t)
        ring_on(p, d, r, .085, .012, "iron_forged", 0, sides=32)
        up = (V((0, 0, 1)) - d * d.z).normalized()
        eye = p + up * (r + .055)
        plate("iron_forged", [(-.045, -.05), (.045, -.05), (.036, .02), (.020, .055), (-.020, .055), (-.036, .02)], .022, eye, Matrix((d, up, d.cross(up))).transposed().to_4x4(), holes=[circle(.015, 12, (0, .022))], edge=.003)
        eye = eye + up * .022
        flat_ = eye - TOWER
        a = math.atan2(flat_.y, flat_.x)
        start = top + polar(.10, a)
        rod("iron_forged", start, eye, .014, 10)
        way = (eye - start).normalized()
        m = start.lerp(eye, .42)
        for s in (-1, 1):
            lathe("iron_forged", [(.014, -.03), (.030, -.024), (.030, .024), (.014, .03)], m + way * .13 * s, towards(way), 12)
        side = way.cross(Z).normalized()
        for s in (-1, 1):
            beam("iron_forged", m - way * .13 + side * s * .024, m + way * .13 + side * s * .024, .010, .016, edge=.002)
        for q in (start, eye):
            lathe("iron_forged", [(.014, -.022), (.026, -.016), (.026, .016), (.014, .022)], q - way * (.05 if q is eye else -.05), towards(way), 12)


# ------------------------------------------------------------------------------------------------ worm and gutter

def worm_pipe():
    n, sides = 224, 14
    rings = []
    for i in range(n + 1):
        t = TURNS * i / n
        d, o, u = frame_at(t)
        r = pipe_r(t)
        rings.append([worm(t) + (o * math.cos(q) + u * math.sin(q)) * r for q in (2 * pi * k / sides for k in range(sides))])
    # the end leaves the round and bends down over the dial
    p, (d, o, u), r = worm(TURNS), frame_at(TURNS), pipe_r(TURNS)
    a = rad(-45)
    spout = polar(2.15, a, 4.16)
    end = [p, p + d * .22 + o * .03, p + d * .42 + o * .13 - Z * .05, polar(1.74, a + .16, 4.77), polar(1.98, a + .07, 4.70), polar(2.11, a + .02, 4.58), polar(2.15, a, 4.40), spout]
    tail = bowed(end, 5)[1:]
    before = d
    for i, q in enumerate(tail):
        way = (V(tail[min(len(tail) - 1, i + 1)]) - V(([p] + tail)[i])).normalized()
        turn = before.rotation_difference(way)
        o, u, before = turn @ o, turn @ u, way
        k = r * (1 - .35 * i / len(tail))
        rings.append([V(q) + (o * math.cos(b) + u * math.sin(b)) * k for b in (2 * pi * k_ / sides for k_ in range(sides))])
    loft("copper", rings)
    lathe("bronze", [(.030, -.03), (.062, -.03), (.066, -.02), (.056, 0), (.050, .05), (.058, .07), (.056, .085), (.030, .09)], spout, sides=20)
    for k in range(1, int(TURNS)):      # a bronze cone at every step of the pipe
        d, o, u = frame_at(k)
        flange(worm(k + .02), frame_at(k + .02)[0], pipe_r(k + .05) + .004, .040, .018, 8, "bronze", .018, 24)
    for k in range(int(TURNS * 2)):
        t = k / 2 + .27
        if t < TURNS:
            ring_on(worm(t), frame_at(t)[0], pipe_r(t), .050, .009, sides=24)


def gutter():
    """A half round of beaten lead with bronze edges, hung in brackets; the pipe lies in the water with its lower third."""
    n = 200
    outer, inner, water, beads = [], [], [], ([], [])
    for i in range(n + 1):
        t = -.045 + (GUTTER + .045) * i / n
        d, o, u = frame_at(max(t, 0)) if t >= 0 else frame_at(0)
        c = worm(max(t, 0)) + d * (min(t, 0) * 6.4)
        r = trough_r(max(t, 0))
        ring = [c + o * math.cos(q) * r + u * (math.sin(q) * r + .01) for q in (pi + .30 + (pi - .60) * k / 8 for k in range(9))]
        ring += [c + o * math.cos(q) * (r - .012) + u * (math.sin(q) * (r - .012) + .01) for q in (2 * pi - .30 - (pi - .60) * k / 8 for k in range(9))]
        outer.append(ring)
        water.append([c + o * x * (r - .014) * .88 - u * (r * .44) for x in (-1, 1)])
        for s, bead in zip((-1, 1), beads):
            bead.append([c + o * (s * (r - .006) * math.cos(.30) + .013 * math.cos(q)) + u * (.010 - (r - .006) * math.sin(.30) + .013 * math.sin(q)) for q in (2 * pi * k / 5 for k in range(5))])
    loft("lead", outer)
    for bead in beads:
        loft("bronze", bead)
    mesh = raw([p for w in water for p in w], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)])
    finish(mesh, "liquid", edge=0)
    # the lower end: a box from which the drain goes, see pipes.py
    d, o, u = frame_at(GUTTER)
    turn = Matrix((o, -d, u)).transposed().to_4x4()
    box("lead", (.40, .22, .26), worm(GUTTER) + d * .08 - u * .10, turn, edge=.010)
    ring_on(worm(GUTTER) + d * .19, d, pipe_r(GUTTER), .05, .016)


def half_arch(reach, drop, band, thick, place):
    """As `bracket`, for the many small ones: sharp edges, few points."""
    inner = [(x + band, y - band) for x, y in quarter(reach - band, drop - band, 8)[0]]
    outer = outward(inner, band)
    hole = [(x, y) for x, y in outer if x > 1.2 * band and y < -1.2 * band]
    ring = [(0, 0), (0, -drop)] + inner + [(reach, 0)]
    plate("iron_forged", flat(ring), thick, place, X90, holes=[flat([(band, -band), (band, hole[0][1]), *hole, (hole[-1][0], -band)])] if len(hole) > 3 else (), edge=0)


def brackets():
    """Eight to a turn, in line below each other on the corners of the stem: half a pointed arch and a flat top."""
    k = 0
    for j in range(8 * 8):
        a = 22.5 + 45 * j
        t = (a - START) / 360
        if t > TURNS - .02:
            break
        z = worm(t).z - (trough_r(t) if t < GUTTER else pipe_r(t)) - .004
        r0 = stem_r(z) + .012
        far = wide(t) + (trough_r(t) if t < GUTTER else pipe_r(t)) * .72 - r0
        with placed((0, 0, 0), turned(0, 0, rad(a))):
            half_arch(far, .40 + far * .25, .024, .030, (r0, 0, z))
            r = trough_r(t) if t < GUTTER else pipe_r(t) + .02
            sweep("iron_forged", [(wide(t) + r * 1.03 * math.cos(q), 0, worm(t).z + (.01 if t < GUTTER else 0) + r * 1.03 * math.sin(q)) for q in (pi * 1.08 + pi * .84 * i / 8 for i in range(9))], rect(.032, .010))
            wedge((r0 + .03, 0, z - .20), Y, X, .07, .020, .010)


# ------------------------------------------------------------------------------------------------ tower

def octagon(r, turn=FACE):
    return circle(r, 8, start=turn)


def eight_ring(surface, profile, place=(0, 0, 0), edge=.004):
    """A moulding round the eight sides. profile: (corner radius, height)."""
    return kit.lathe(surface, profile, place, turned(0, 0, FACE), 8, edge, rounds=1)


def well():
    """An eight-sided well: steps, a panelled wall, a rim worn round; the water a hand below it."""
    for r, z0, z1 in ((1.62, -.02, .17), (1.38, .172, .34)):
        for i in range(8):
            a0, a1 = rad(22.5 + 45 * i), rad(22.5 + 45 * (i + 1))
            g = .004
            p, q = polar(r, a0), polar(r, a1)
            i0, i1 = polar(.6, a0), polar(.6, a1)
            m = polar(g, (a0 + a1) / 2)
            finish(raw([v + m + Z * z for z in (z0, z1) for v in (i0, p, q, i1)], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]), "stone_cut", None, .010, rounds=2)
    eight_ring("stone_cut", [(.88, .34), (1.20, .34), (1.205, .42), (1.18, .46), (1.12, .49), (1.09, .54), (1.05, .56), (.88, .56)])
    eight_ring("stone_cut", [(.88, 1.62), (1.05, 1.62), (1.08, 1.66), (1.11, 1.68), (1.16, 1.74), (1.17, 1.80), (1.165, 1.86), (1.13, RIM), (.86, RIM), (.84, 1.86), (.84, 1.62)])
    lathe("lead", [(.86, .56), (.86, 1.88)][::-1], sides=8, turn=turned(0, 0, FACE))
    side = 2 * 1.04 * math.sin(FACE)
    for i in range(8):
        a = pi / 4 * i
        with placed(polar(1.04 * math.cos(FACE), a, 0), turned(0, 0, a + pi / 2)):
            w, z0, z1 = side - .006, .562, 1.618
            out = [(-w / 2, z0), (w / 2, z0), (w / 2, z1), (-w / 2, z1)]
            if i == 6:                  # the side where the pump's axle goes in: plain, with its gland
                plate("stone_cut", out, .16, (0, .08, 0), X90, holes=[circle(.075, 20, (0, SHAFT))], edge=.005)
            else:
                holes = [[(x + .165 * s, z) for x, z in flat([(-.115, z0 + .13), (.115, z0 + .13)] + pointed(.23, z0 + .60, 6)[::-1])] for s in (-1, 1)]
                plate("stone_cut", out, .055, (0, .030, 0), X90, holes=holes, edge=.006)
                plate("stone_cut", out, .10, (0, .115, 0), X90, edge=0)
    lathe("liquid", [(.82, 1.74), (0, 1.74)], sides=8, turn=turned(0, 0, FACE))


def columns():
    """Eight slim columns on the rim and the beam that the stem stands on."""
    for i in range(8):
        a = rad(22.5 + 45 * i)
        with placed(polar(.905, a)):
            lathe("stone_cut", [(.105, RIM), (.105, RIM + .035), (.090, RIM + .045), (.094, RIM + .065), (.080, RIM + .085), (.066, RIM + .095), (.062, RIM + .11), (.060, 2.80), (.072, 2.805), (.072, 2.83), (.062, 2.84), (.068, 2.90), (.100, 2.965), (.112, 2.97), (.112, 3.02), (0, 3.02)], sides=20)
            with placed(turn=turned(0, 0, a)):
                for k in range(5):
                    work_leaf(rad(-100 + 50 * k))
    for i in range(8):                  # pointed arches between them, cut from slabs
        a = pi / 4 * i
        w = 2 * .905 * math.sin(FACE)
        with placed(polar(.905 * math.cos(FACE), a), turned(0, 0, a + pi / 2)):
            arch = [(x, z) for x, z in pointed(w - .15, 2.72, 8, .62)]
            plate("stone_cut", [(-w / 2, 3.018), (-w / 2, 2.98), (-(w - .15) / 2 - .02, 2.98)] + [p for p in arch if p[1] > 2.98] + [((w - .15) / 2 + .02, 2.98), (w / 2, 2.98), (w / 2, 3.018)], .15, (0, 0, 0), X90, edge=0)
    eight_ring("stone_cut", [(.72, 3.02), (1.01, 3.02), (1.02, 3.05), (1.00, 3.075), (.955, 3.09), (.945, 3.12), (.96, 3.15), (.955, 3.18), (.88, STEM), (.72, STEM), (.72, 3.02)])


def work_leaf(a):
    """A stiff leaf under the slab of a capital."""
    def build():
        rib = [(.060, 2.845, .016, .006), (.066, 2.885, .024, .009), (.082, 2.925, .026, .012), (.106, 2.945, .022, .014), (.118, 2.930, .014, .012), (.114, 2.918, .004, .004)]
        return loft("stone_cut", [[(r, -w, z), (r + t, 0, z + t * .4), (r, w, z), (r - t * .3, 0, z - .002)] for r, z, w, t in rib])
    kit._repeat(("leaf of the well",), build, turned(0, 0, a))


def window_z(face, turn_):
    """Foot of the lancet in this side of the stem: they climb with the worm, half way between two of its turns."""
    a = 45 * face
    t = ((a - START) / 360) % 1 + turn_
    return HIGH - (HIGH - LOW) * (t + .5) / TURNS - .30


def stem():
    """Every side is laid of its own stones, with a slim round shaft on each corner."""
    unit = (HIGH - LOW) / TURNS
    course = unit / 4
    for face in range(8):
        a = pi / 4 * face
        lancets = [window_z(face, k) for k in range(-1, int(TURNS) + 1)]
        lancets = [z for z in lancets if STEM + .30 < z < CROWN - .95]
        first = lancets[-1] - .30 * course
        while first > STEM:
            first -= course
        z = first
        while z < CROWN:
            z0, z1 = max(z, STEM), min(z + course, CROWN)
            z += course
            if z1 - z0 < .04:
                continue
            r0, r1 = (stem_r(q) * math.sin(FACE) - .002 for q in (z0, z1))
            lean = math.atan((stem_r(z0) - stem_r(z1)) * math.cos(FACE) / (z1 - z0))
            z0, z1 = z0 + .002, z1 - .002
            hit = [q for q in lancets if q < z1 and q + .72 > z0]

            def half(h, w=.115, tall=.72):
                """Half the width of the opening at this height."""
                q = hit[0]
                spring, r = q + tall - .30, .39
                if h < q or h > q + tall:
                    return 0
                return w if h < spring else max(0, math.sqrt(max(0, r * r - (h - spring) ** 2)) - (r - w))
            with placed(polar(stem_r(z0) * math.cos(FACE), a, z0), turned(0, 0, a + pi / 2) @ turned(-lean, 0, 0)):
                push = dice().uniform(-.002, .002)
                if not hit:
                    bond = dice().uniform(-.12, .12)
                    for x0, x1, y0, y1 in ((-r0, bond, -r1, bond), (bond + .003, r0, bond + .003, r1)):
                        plate("stone_cut", [(x0, 0), (x1, 0), (y1, z1 - z0), (y0, z1 - z0)], .14, (0, .07 + push, 0), X90, edge=.003)
                else:
                    steps = 6
                    hs = [z0 + (z1 - z0) * i / steps for i in range(steps + 1)]
                    if hit[0] > z0 and hit[0] < z1:
                        hs = sorted(set(hs + [hit[0] - .0005, hit[0] + .0005]))
                    for s in (-1, 1):
                        inner = [(s * max(.0015, half(h)), h - z0) for h in hs]
                        shape = flat([(s * r0, 0)] + inner + [(s * r1, z1 - z0)])
                        plate("stone_cut", shape if s < 0 else shape[::-1], .14, (0, .07 + push, 0), X90, edge=.003)
        for q in lancets:               # a bronze lattice in it, behind the face
            r = stem_r(q + .35) * math.cos(FACE)
            with placed(polar(r - .075, a, q), turned(0, 0, a + pi / 2)):
                for x in (-.04, .04):
                    box("bronze", (.008, .014, .62), (x, 0, .33), edge=0)
                for h in (.18, .36):
                    box("bronze", (.23, .010, .014), (0, 0, h), edge=0)
    for i in range(8):
        a = rad(22.5 + 45 * i)
        for k in range(9):
            z0, z1 = STEM + (CROWN - STEM) * k / 9 + .002, STEM + (CROWN - STEM) * (k + 1) / 9 - .002
            rod("stone_cut", polar(stem_r(z0) - .006, a, z0), polar(stem_r(z1) - .006, a, z1), .034, 10)


def lantern():
    """The bowl of the pump, eight bronze ribs in pointed arches round its wheel, a steep copper roof with a spike."""
    z = CROWN
    eight_ring("stone_cut", [(.58, z), (.73, z), (.74, z + .03), (.725, z + .05), (.72, z + .075), (.74, z + .11), (.79, z + .15), (.83, z + .165), (.84, z + .19), (.84, z + .24), (.82, z + .26), (.58, z + .26)])
    lathe("copper_old", [(.55, z + .10), (.74, z + .262), (.765, z + .30), (.775, z + .46), (.79, z + .475), (.785, z + .49), (.76, z + .485), (.75, z + .30), (.55, z + .27)], sides=48)
    lathe("liquid", [(.752, z + .43), (0, z + .43)], sides=32)
    for i in range(8):
        a = pi / 4 * i
        w = 2 * .70 * math.sin(FACE)
        with placed(polar(.70 * math.cos(FACE), a, z + .47), turned(0, 0, a + pi / 2)):
            pointed_frame("bronze", w - .06, .62, .030, .040, turn=X90, steps=7, sharp=1.1, edge=.004, rounds=1)
        with placed(polar(.70, a + FACE, 0)):
            lathe("bronze", [(.030, z + .44), (.046, z + .46), (.046, z + .49), (.030, z + .51), (.024, z + .55), (.022, z + 1.05), (.032, z + 1.07), (.022, z + 1.09), (.026, z + 1.66), (0, z + 1.66)], sides=12)
    top = 15.0
    eight_ring("bronze", [(.62, top - .06), (.78, top - .06), (.80, top - .04), (.80, top + .02), (.84, top + .05), (.90, top + .06), (.90, top + .09), (.62, top + .09), (.62, top - .06)])
    line = [(.90, top + .075), (.70, top + .24), (.50, top + .52), (.33, top + .88), (.19, top + 1.24), (.085, top + 1.52), (.055, top + 1.58)]
    kit.lathe("copper_old", line, (0, 0, 0), turned(0, 0, FACE), 8, 0)
    kit.lathe("copper_old", [(r - .02, h - .02) for r, h in line][::-1], (0, 0, 0), turned(0, 0, FACE), 8, 0)
    for i in range(8):                  # rolls on the hips, small crockets on them
        a = rad(22.5 + 45 * i)
        sweep("copper_old", [polar(r + .002, a, h) for r, h in line], .014, round_=0)
        for k in (1, 2, 3, 4):
            r, h = line[k]
            p = polar(r + .010, a, h)
            sweep("bronze", [p, p + polar(.045, a, .010), p + polar(.066, a, .045), p + polar(.050, a, .072), p + polar(.034, a, .058)], .010, round_=0)
    lathe("bronze", [(.060, 16.555), (.075, 16.57), (.060, 16.60), (.030, 16.62), (.024, 16.65), (.052, 16.69), (.058, 16.72), (.046, 16.75), (.018, 16.78), (.012, 16.84), (.004, 16.995), (0, 16.995)], sides=16)
    # a lamp under the roof
    lathe("glass_gold", [(.05, top - .42), (.10, top - .38), (.115, top - .30), (.09, top - .20), (.05, top - .16)], sides=16)
    lathe("bronze", [(0, top - .45), (.055, top - .44), (.055, top - .42), (0, top - .41)], sides=16)
    lathe("bronze", [(0, top - .16), (.055, top - .165), (.030, top - .12), (.010, top - .09), (.010, top - .02), (0, top - .02)], sides=16)
    lathe("fire", [(0, top - .37), (.022, top - .34), (.026, top - .30), (.012, top - .24), (0, top - .19)], sides=10)
    mark("light_1", (0, 0, top - .30))
    # the lip from which the water runs into the gutter
    a = rad(START - 14)
    p, q = polar(.76, a, z + .41), worm(0) - frame_at(0)[0] * .20 + V((0, 0, .20)) - polar(.12, rad(START))
    n = bowed([p - polar(.10, a), p, p.lerp(q, .5) + V((0, 0, .02)), q], 4)
    side = polar(1, a + pi / 2)
    loft("copper_old", [[V(c) + side * x + V((0, 0, h)) for x, h in ((-.055, .05), (-.045, 0), (.045, 0), (.055, .05), (.045, .05), (.036, .010), (-.036, .010), (-.045, .05))] for c in n], edge=0)
    loft("liquid", [[V(c) + side * x + V((0, 0, h)) for x, h in ((-.036, .02), (.036, .02), (.036, .014), (-.036, .014))] for c in n + [q + V((.02, .02, -.10)), q + V((.03, .03, -.25))]], caps=False)


# ------------------------------------------------------------------------------------------------ the pump

WHEEL, BALLS = .25, 6                   # radius of its two wheels at the rope, balls on one round
PITCH = 2 * pi * WHEEL / BALLS
TOP = 14.18                             # axle of the upper wheel


def ball(place, turn=None):
    kit._repeat(("ball",), lambda: lathe("leather", [(.010, -.048), (.040, -.034), (.058, -.010), (.058, .010), (.040, .034), (.010, .048)], sides=14), at(place, turn))


def pump_wheel(name, z, tail):
    """Two rims with six forked arms between which the balls lie. Its axle runs from south to north."""
    with moving(name, (0, 0, z), spin="y", ratio=NORTH):
        with placed(turn=X90):
            for s in (-1, 1):
                tube("bronze", (0, 0, s * .075 - .006), (0, 0, s * .075 + .006), WHEEL + .055, WHEEL - .020, 36, 0)
                for k in range(BALLS):
                    a = 2 * pi * (k + .5) / BALLS
                    beam("bronze", polar(.03, a, s * .075), polar(WHEEL - .01, a, s * .075), .012, .026, edge=.002)
            for k in range(BALLS * 2):
                a = pi * k / BALLS
                rod("bronze", polar(WHEEL - .035, a, -.075), polar(WHEEL - .035, a, .075), .010, 8)
            sweep("rope", [polar(WHEEL, 2 * pi * k / 30) for k in range(30)], .013, closed=True, round_=0)
            for k in range(BALLS):
                a = 2 * pi * k / BALLS
                ball(polar(WHEEL, a), towards(polar(1, a + pi / 2)))
            lathe("bronze", [(.028, -.10), (.045, -.095), (.045, .095), (.028, .10)], sides=20)
        rod("iron_forged", (0, tail, 0), (0, .42, 0), .028, 16)


def pump():
    pump_wheel("pump_low", SHAFT, -.60)
    pump_wheel("pump_top", TOP, -.42)
    for y in (-.40, .40):               # bearings of the upper wheel on a bridge in the bowl
        plate("bronze", [(-.10, CROWN + .25), (.10, CROWN + .25), (.040, TOP + .03), (0, TOP + .06), (-.040, TOP + .03)], .030, (0, y, 0), X90, holes=[circle(.030, 16, (0, TOP))], edge=.003)
    # rising water runs in the pipe on the side where the wheel goes up; the rope comes down on the other
    s = 1 if NORTH > 0 else -1          # turning from z to x round +y: the west side goes up when it is positive
    up, down = -s * WHEEL, s * WHEEL
    tube("copper_old", (up, 0, 1.60), (up, 0, CROWN + .52), .070, .060, 20, 0)
    lathe("copper_old", [(.10, 1.50), (.072, 1.60), (.066, 1.60), (.094, 1.50)], (up, 0, 0), sides=20)
    for k in range(11):
        ring_on((up, 0, 2.3 + 1.05 * k), Z, .070, .05, .010, sides=20)
    rod("rope", (down, 0, SHAFT), (down, 0, TOP), .013, 8)
    with moving("pump_balls", (0, 0, 0), slide="z", way=-1, pitch=round(PITCH, 5), per=round(abs(NORTH) * 2 * pi * WHEEL, 5)):
        z = SHAFT + PITCH
        while z < TOP:
            ball((down, 0, z))
            z += PITCH


def make():
    head()
    neck_tube()
    stays()
    with placed(TOWER):
        worm_pipe()
        gutter()
        brackets()
        well()
        columns()
        stem()
        lantern()
        pump()


from still.slim import lighten  # noqa: E402
make = lighten(make)
