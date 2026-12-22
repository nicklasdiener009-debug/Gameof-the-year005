"""The bucket lift: takes the ore from the end of the belt up to the charging door.

Seen along the shafts (y to the right, z up) the chains run clockwise: up in the south, over the head wheels, then
drawn back under the head by a pair of snub wheels, so that each bucket hangs mouth down over the chute and the way
down keeps clear of the air ring. One turn of the main shaft lifts one bucket by one place.

    main shaft 24 teeth -> countershaft 24 | 16 -> head shaft 24 | 36 (gear) -> cam 24
    176 links, 11 buckets, one on every 16th link
"""
import kit
from kit import *
from hearth.frame import band, curl, drawn, forged, key, thin_end

# ---------------------------------------------------------------------------------------------- measures

STEP = pi / 60                      # one link, 52.4 mm; a wheel of n teeth has a radius of n / 120
R24, R16, R12 = .2, 16 / 120, .1
CHAIN_X = .26                       # middle of the two chains, 0.52 apart
UP_Y = -1.70                        # the rising chain
HEAD = (-1.50, 4.55)
SNUB = (-1.43, 4.0)
JACK = (-30 * STEP, 1.5)            # countershaft: 30 links from the main shaft
MAIN = (0, 1.5)
IN, OUT = .47, .62                  # the two drive chains
SIDE = .312                         # inner face of the side frames
STILES = (-1.72, -1.42)             # outer faces of their uprights
MID = -1.57
RUNGS = [.95 + .55 * i for i in range(7)]
CAM = (HEAD[0] + .18, HEAD[1])
CAM_X = -.446
HINGE = (-.957, 4.370)
DOOR = -.92                         # front of the door frame
ROLLER = .0135
COUNT, EVERY = 176, 16

SOOT = [((0, -.95, 4.45), .55, .85), ((0, -1.2, 4.6), .5, .45), ((0, -1.1, 3.0), .35, .3)]

_lathe = lathe


def lathe(surface, profile, place=(0, 0, 0), turn=None, sides=48, edge=0, **more):
    """Small round things need fewer sides."""
    small = max(q[0] for q in profile) < .06
    return _lathe(surface, profile, place, turn, min(sides, 20) if small else sides, 0 if small else edge, **more)


# x, y of an outline become y, z of the machine, its thickness lies along x
YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
MIRROR = Matrix.Diagonal((-1, 1, 1, 1))


# ---------------------------------------------------------------------------------------------- the way of a chain

class Way:
    """A closed way round wheels [(y, z, radius, sense)], sense -1 clockwise. Starts where it leaves the first."""

    def __init__(self, wheels):
        n, lines = len(wheels), []
        for i in range(n):
            (y0, z0, r0, s0), (y1, z1, r1, s1) = wheels[i], wheels[(i + 1) % n]
            far = math.hypot(y1 - y0, z1 - z0)
            t = math.atan2(z1 - z0, y1 - y0) - math.asin((s1 * r1 - s0 * r0) / far)
            left = (-math.sin(t), math.cos(t))
            lines.append((t, (y0 - s0 * r0 * left[0], z0 - s0 * r0 * left[1]), (y1 - s1 * r1 * left[0], z1 - s1 * r1 * left[1])))
        self.bits, self.long = [], 0
        for i in range(n):
            t, a, b = lines[i]
            self._add(("line", a, t), math.dist(a, b))
            y, z, r, s = wheels[(i + 1) % n]
            turn = (lines[(i + 1) % n][0] - t) * s % (2 * pi)
            self._add(("arc", (y, z, r, s), t), turn * r)

    def _add(self, bit, long):
        self.bits.append((self.long, long, bit))
        self.long += long

    def __call__(self, s):
        """Place and direction (an angle in y, z) after s metres."""
        s %= self.long
        for start, long, (kind, a, t) in self.bits:
            if s <= start + long:
                break
        s -= start
        if kind == "line":
            return (a[0] + s * math.cos(t), a[1] + s * math.sin(t)), t
        y, z, r, sense = a
        t += sense * s / r
        return (y + sense * r * math.sin(t), z - sense * r * math.cos(t)), t

    def tooth(self, wheel, count, start=0):
        """The angle at which a pin lies on this wheel."""
        for at_, long, (kind, a, t) in self.bits:
            if kind == "arc" and math.dist(a[:2], wheel) < 1e-6:
                step = self.long / count
                i = math.ceil((at_ - start) / step)
                (y, z), _ = self(start + i * step)
                return math.atan2(z - wheel[1], y - wheel[0])


def low_wheel():
    """The height of the lower wheel at which the chain closes with exactly 176 links."""
    a, b = .3, .9
    for _ in range(50):
        z = (a + b) / 2
        if Way([(UP_Y + R16, z, R16, -1), (*HEAD, R24, -1), (*SNUB, R12, 1)]).long > COUNT * STEP:
            a = z
        else:
            b = z
    return UP_Y + R16, z


LOW = low_wheel()
LOOP = Way([(*LOW, R16, -1), (*HEAD, R24, -1), (*SNUB, R12, 1)])
START = 6.5                         # link that carries the first bucket


def along(place, t, x=0):
    """The place of a link: x along the chain, y to its left, z along the shaft."""
    c, s = math.cos(t), math.sin(t)
    return Matrix(((0, 0, 1, x), (c, -s, 0, place[0]), (s, c, 0, place[1]), (0, 0, 0, 1)))


def bucket_place(s):
    """x along the shaft, z the way it travels, -y outwards."""
    (y, z), t = LOOP(s)
    return at((0, y, z), turned(t - pi / 2))


# ---------------------------------------------------------------------------------------------- small helpers

def flat(surface, outline, thick, x, **more):
    """A plate standing in y, z with its middle at x."""
    return plate(surface, outline, thick, (x, 0, 0), YZ, **more)


def out(s):
    return towards((s, 0, 0))


@contextmanager
def side(s):
    """Written for the east side, s -1 puts it in the west."""
    with placed(turn=Matrix() if s > 0 else MIRROR):
        yield


def loft(surface, sections, edge=.002, caps=True, closed=True, **more):
    n, k = len(sections), len(sections[0])
    points = [p for s in sections for p in s]
    faces = [(i * k + q, i * k + (q + 1) % k, (i + 1) * k + (q + 1) % k, (i + 1) * k + q) for i in range(n - 1) for q in range(k if closed else k - 1)]
    if caps:
        faces += [tuple(range(k - 1, -1, -1)), tuple(range((n - 1) * k, n * k))]
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, edge=edge, **more)


def rounded(corners, radius, steps=5):
    """An outline whose corners are rounded: radius is one number or one for each corner."""
    line, n = [], len(corners)
    for i, c in enumerate(corners):
        r = radius[i] if isinstance(radius, (list, tuple)) else radius
        c = V((*c, 0))
        a, b = (V((*corners[i - 1], 0)) - c).normalized(), (V((*corners[(i + 1) % n], 0)) - c).normalized()
        if r <= 0:
            line.append(c[:2])
            continue
        half = a.angle(b) / 2
        cut_ = r / math.tan(half)
        middle = c + (a + b).normalized() * r / math.sin(half)
        p, q = c + a * cut_ - middle, c + b * cut_ - middle
        whole = p.angle(q)
        for j in range(steps + 1):
            t = j / steps
            line.append((middle + (p * math.sin((1 - t) * whole) + q * math.sin(t * whole)) / math.sin(whole))[:2])
    return line


def cup(place, turn=None, size=.013):
    """An oil cup: a small hammered beaker with a wooden stopper."""
    s = size
    lathe("bronze", [(0, 0), (s * .45, 0), (s * .45, s * .4), (s * .9, s * .8), (s * 1.0, s * 1.9), (s * 1.12, s * 2.0), (s * 1.0, s * 2.1), (0, s * 2.0)], place, turn, sides=12)
    lathe("oak_dark", [(s * .55, s * 2.0), (s * .62, s * 2.7), (s * .4, s * 2.9), (0, s * 2.9)], place, turn, sides=8)


def turned_small(profile, n, points=None, faces=None):
    """A light lathe for things that come by the hundred: every ring n points, a flat top."""
    points, faces = points if points is not None else [], faces if faces is not None else []
    base = len(points)
    points += [(r * math.cos(2 * pi * i / n), r * math.sin(2 * pi * i / n), z) for r, z in profile for i in range(n)]
    faces += [(base + j * n + i, base + j * n + (i + 1) % n, base + (j + 1) * n + (i + 1) % n, base + (j + 1) * n + i) for j in range(len(profile) - 1) for i in range(n)]
    faces.append(tuple(base + (len(profile) - 1) * n + i for i in range(n)))
    return points, faces


def bolt(place, turn=None, size=.03, surface="iron_forged", washer=True):
    """A square nail or rivet with a rose head: four hammered faces."""
    def build():
        q = size
        return finish(raw(*turned_small([(q * .72, 0), (q * .74, q * .10), (q * .40, q * .34), (q * .10, q * .42)], 4)), surface, edge=0)
    kit._repeat(("rose", size, surface), build, at(place, turn) @ turned(0, 0, pi / 4 + dice().uniform(-.2, .2)))


def nut(place, turn=None, size=.03, surface="iron_forged"):
    """A square nut with the riveted end of its bolt."""
    def build():
        q = size
        points, faces = turned_small([(q * .80, 0), (q * .80, q * .46), (q * .70, q * .56)], 4)
        turned_small([(q * .34, q * .56), (q * .34, q * .74), (q * .20, q * .86)], 8, points, faces)
        return finish(raw(points, faces), surface, edge=0)
    kit._repeat(("square nut", size, surface), build, at(place, turn) @ turned(0, 0, pi / 4 + dice().uniform(-.12, .12)))


def rivet(place, turn=None, radius=.014, surface="iron_forged"):
    def build():
        r = radius
        return finish(raw(*turned_small([(r, 0), (r * .90, r * .42), (r * .52, r * .78)], 6)), surface, edge=0)
    kit._repeat(("light rivet", radius, surface), build, at(place, turn))


# ---------------------------------------------------------------------------------------------- ore

def ore(seed, size, surface="slate"):
    """One lump of broken ore, `size` long, its middle at 0. The same seed gives the same lump: 0, 1, 2 ...
    A few large faces where it split, small ones where corners were knocked off, none of them quite flat."""
    def build():
        rnd = random.Random(seed * 7919 + 13)
        shape = bmesh.new()
        bmesh.ops.create_cube(shape, size=2.4)
        ways, tries = [], 0
        while len(ways) < 12:
            tries += 1                                          # asks for less the longer it takes
            n = V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized()
            large = len(ways) < 6
            if all(n.dot(m) < (.30 if large else .80) + tries * .002 for m in ways):
                ways.append(n)
                bmesh.ops.bisect_plane(shape, geom=shape.verts[:] + shape.edges[:] + shape.faces[:], plane_co=n * (rnd.uniform(.48, .66) if large else rnd.uniform(.68, .84)), plane_no=n, clear_outer=True)
                bmesh.ops.holes_fill(shape, edges=[e for e in shape.edges if e.is_boundary], sides=0)
        bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=.05)
        # a point in the middle of each large face, so that it can bulge or lie hollow like a real break
        bmesh.ops.poke(shape, faces=[f for f in shape.faces if len(f.verts) > 3])
        bmesh.ops.subdivide_edges(shape, edges=[e for e in shape.edges if e.calc_length() > 1.0], cuts=1)
        bmesh.ops.triangulate(shape, faces=shape.faces)
        for v in shape.verts:
            v.co *= 1 + rnd.uniform(-.065, .035)
        bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
        big = [max(v.co[i] for v in shape.verts) - min(v.co[i] for v in shape.verts) for i in range(3)]
        middle = [(max(v.co[i] for v in shape.verts) + min(v.co[i] for v in shape.verts)) / 2 for i in range(3)]
        flat_ = (1, rnd.uniform(.72, .95), rnd.uniform(.58, .82))
        for v in shape.verts:
            v.co = V([(c - m) * f / b for c, m, f, b in zip(v.co, middle, flat_, big)])
        # stone breaks with hard edges: the faces are parted there, so that no light is smoothed over them
        bmesh.ops.split_edges(shape, edges=[e for e in shape.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(15)])
        mesh = bpy.data.meshes.new("part")
        shape.to_mesh(mesh)
        shape.free()
        return finish(mesh, surface, edge=0)
    return kit._repeat(("ore", seed, surface), build, Matrix.Diagonal((size, size, size, 1)))


def lump(place, size, seed=None):
    """A lump lying any way round: grey stone, some of it iron with rust and a metal glint."""
    d = dice()
    with placed(place, turned(d.random() * 6, d.random() * 6, d.random() * 6)):
        ore(d.randrange(9) if seed is None else seed, size, "slate" if d.random() < .62 else "iron_forged")


# ---------------------------------------------------------------------------------------------- chains and their wheels

def link_plates(thick, inner, chamfer):
    """Two side plates in the shape of an eight; the chamfer lies on the outside only."""
    h, w, r = STEP / 2, .0128, .0165

    def ring(by):
        line = []
        for s in (1, -1):
            line += [(s * (h + (r - by) * math.cos(a)), s * (r - by) * math.sin(a)) for a in (math.radians(q) for q in (-100, -40, 40, 100))]
            line.append((0, s * (w - by)))
        return line
    points, faces, k = [], [], 10
    rows = ((0, inner), (0, inner + thick))
    for s in (1, -1):
        base = len(points)
        for by, z in rows:
            points += [(x, y, s * z) for x, y in ring(by)]
        for j in range(len(rows) - 1):
            faces += [tuple(base + v for v in (j * k + q, j * k + (q + 1) % k, (j + 1) * k + (q + 1) % k, (j + 1) * k + q))[::s] for q in range(k)]
        faces += [tuple(base + (len(rows) - 1) * k + q for q in range(k))[::s]]
        faces += [] if chamfer else [tuple(base + q for q in range(k))[::-s]]
    return finish(raw(points, faces), "iron_forged", edge=0, grain=0)


def rollers():
    points, faces, n = [], [], 6
    for s in (-1, 1):
        base = len(points)
        points += [(s * STEP / 2 + ROLLER * math.cos(2 * pi * i / n), ROLLER * math.sin(2 * pi * i / n), z) for z in (-.0090, .0090) for i in range(n)]
        faces += [(base + i, base + (i + 1) % n, base + n + (i + 1) % n, base + n + i) for i in range(n)]
    return finish(raw(points, faces), "steel", edge=0, grain=2)


def pins():
    points, faces, n = [], [], 4
    for s in (-1, 1):
        for e in (-1, 1):
            base = len(points)
            for r, z in ((.0068, .0168), (.0060, .0205)):
                points += [(s * STEP / 2 + r * math.cos(2 * pi * i / n), r * math.sin(2 * pi * i / n), e * z) for i in range(n)]
            faces += [tuple(base + v for v in (i, (i + 1) % n, n + (i + 1) % n, n + i))[::e] for i in range(n)]
            faces += [tuple(base + n + i for i in range(n))[::e]]
    return finish(raw(points, faces), "steel", edge=0, grain=2)


def roller_chain(way, count, x, start=0):
    """count links round this way: every second one has its plates outside, with the pin heads."""
    step = way.long / count
    for i in range(count):
        (a, _), (b, _) = way(start + i * step), way(start + (i + 1) * step)
        here = along(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.atan2(b[1] - a[1], b[0] - a[0]), x)
        if i % 2:
            kit._repeat(("inner link",), lambda: link_plates(.0034, .0094, False), here)
            kit._repeat(("rollers",), rollers, here)
        else:
            kit._repeat(("outer link",), lambda: link_plates(.0036, .0134, True), here)
            kit._repeat(("pins",), pins, here)


def sprocket(teeth, phase=0, thick=.0120, hub=.042, bore=.022, windows=6, out_=.034, key=True):
    """A cast chain wheel round z with seats for the rollers; pointed windows between the spokes."""
    r, line = teeth / 120, []
    seat = ROLLER + .0006
    for i in range(teeth):
        a = phase + 2 * pi * i / teeth
        c = (r * math.cos(a), r * math.sin(a))
        half = pi / teeth
        line += [((r + q) * math.cos(a + h), (r + q) * math.sin(a + h)) for h, q in ((-half * .84, .0135), (-half * .66, .0085))]
        line += [(c[0] + seat * math.cos(a + pi + t), c[1] + seat * math.sin(a + pi + t)) for t in (1.2, 0, -1.2)]
        line += [((r + q) * math.cos(a + h), (r + q) * math.sin(a + h)) for h, q in ((half * .66, .0085), (half * .84, .0135))]
    holes, rim = [], r - ROLLER - (.022 if teeth > 16 else .016)
    if windows:
        low, arm = hub * 1.32, .0125 if teeth > 16 else .0095
        for i in range(windows):
            m, w = 2 * pi * (i + .5) / windows, pi / windows
            q = lambda rad: w - math.asin(arm / rad)
            shape = [(rim * math.cos(m + q(rim) * j / 3), rim * math.sin(m + q(rim) * j / 3)) for j in range(-3, 4)]
            for rad, f in ((low + (rim - low) * .42, 1), (low + (rim - low) * .20, .80), (low, 0), (low + (rim - low) * .20, -.80), (low + (rim - low) * .42, -1)):
                shape.append((rad * math.cos(m + q(rad) * f), rad * math.sin(m + q(rad) * f)))
            holes.append(rounded(shape, [.006 if j in (0, 6) else 0 for j in range(len(shape))], 2))
    plate("iron_cast", line, thick, holes=holes or [circle(bore, 20)], edge=0)
    if windows:                                                 # a raised band inside the teeth, both sides
        for s in (-1, 1):
            z = s * thick / 2
            lathe("iron_cast", [(rim + .0125, z), (rim + .011, z + s * .003), (rim + .003, z + s * .003), (rim + .0015, z)][::s], sides=48)
    h = out_ / 2
    lathe("iron_cast", [(bore, -h), (hub * .80, -h), (hub * .84, -h * .94), (hub * .84, -h * .62), (hub, -h * .45), (hub * 1.06, -thick / 2), (hub * 1.06, thick / 2),
                        (hub, h * .45), (hub * .84, h * .62), (hub * .84, h * .94), (hub * .80, h), (bore, h), (bore, -h)], sides=20)
    if key:
        box("steel", (.007, .008, out_ + .012), (bore + .001, 0, 0), edge=.001)


def wheel(teeth, x, middle, phase, **more):
    with placed((x, 0, 0), YZ):
        sprocket(teeth, phase, **more)


def collar(x, r, wide=.016):
    """A ring on a shaft with its set screw."""
    with placed((x, 0, 0), Y90):
        h, q = wide / 2, r + .010
        lathe("iron_forged", [(r, -h), (q - .002, -h), (q, -h + .002), (q, h - .002), (q - .002, h), (r, h)], sides=24)
        lathe("iron_forged", [(.0045, 0), (.0045, .004), (.003, .0055), (0, .0055)], (q - .001, 0, 0), Y90, sides=8)


def shaft_x(profile):
    """A turned shaft along x: [(radius, x) ...] from the west."""
    lathe("iron_forged", [(0, profile[0][1])] + profile + [(0, profile[-1][1])], turn=Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))), sides=32)


# ---------------------------------------------------------------------------------------------- buckets

WIDE, DEEP0, DEEP1 = .42, .018, .118


def bucket_ring(h, by=0.0, points=9):
    """The outline at a share h of the height, `by` inside the outer face."""
    low, back, front = -.085, .085, .046
    round_ = .030
    d1 = .092 + (DEEP1 - .092) * max(0, h)
    if h < 0:                                                   # the rounded bottom, h -1 .. 0
        a = -h * pi / 2
        inset, s = round_ * (1 - math.cos(a)), low + round_ * (1 - math.sin(a))
    else:
        inset, s = 0, None
    w = WIDE / 2 - inset - by
    y0, y1 = DEEP0 + inset * .35 + by, d1 - inset - by
    r = max(.004, .026 - by - inset * .4)
    line = [(-w, y0 + .010), (-w + .003, y0 + .003), (-w + .010, y0), (w - .010, y0), (w - .003, y0 + .003), (w, y0 + .010)]
    line += [(w - r + r * math.cos(t), y1 - r + r * math.sin(t)) for t in (pi / 2 * i / 3 for i in range(4))]
    across = []
    for i in range(1, 4):
        x = (w - r) * (1 - 2 * i / 4)
        across.append((x, y1))
    line += across
    line += [(-w + r - r * math.cos(t), y1 - r + r * math.sin(t)) for t in (pi / 2 * i / 3 for i in range(3, -1, -1))]
    out_ = []
    for x, y in line:
        if s is None:
            top = back + (front - back) * (y - DEEP0) / (DEEP1 - DEEP0)
            z = low + round_ + (top - low - round_) * h
        else:
            z = s + by
        out_.append((x, -y, z))
    return out_


def bucket():
    """Sheet iron bent and riveted: a rim turned over, a bar along the lip, two straps that run down the front and under
    the bottom, a lapped seam at each side, and a flat bar on its back that goes to both chains."""
    t = .0035
    outer = [bucket_ring(h) for h in (-1, -.45, .15, 1)]
    inner = [bucket_ring(h, t) for h in (1, 0, -1)]
    loft("iron_forged", outer + inner, edge=0)
    sweep("iron_forged", bucket_ring(1, -.0005), .0052, closed=True, round_=-2)
    # wearing strip round the front
    a, b, c, d = bucket_ring(.80, -.0035), bucket_ring(.985, -.0035), bucket_ring(.985, .0005), bucket_ring(.80, .0005)
    use = range(6, len(a))
    loft("iron_forged", [[a[i], b[i], c[i], d[i]] for i in use], edge=0)
    # straps: down the front, round the bottom
    front = lambda x, h, by: V((x, *bucket_ring(h, by)[11][1:]))
    for x in (-.107, .107):
        path = []
        for h in (.80, .55, .3, 0, -.3, -.6, -.85, -1):
            p, q = front(math.copysign(.0915, x), h, 0), front(math.copysign(.0915, x), h, -.0028)
            path.append((p, q))
        loft("iron_forged", [[V((x + e, p.y, p.z)), V((x - e, p.y, p.z)), V((x - e, q.y, q.z)), V((x + e, q.y, q.z))] for i, (p, q) in enumerate(path) for e in (.013 if i else .017,)], edge=0)
        for h in (.62, .12):
            q = front(math.copysign(.0915, x), h, -.0028)
            rivet((x, q.y, q.z), towards((0, -1, .2)), .0062)
    # the seam where the side is lapped over the back
    for s in (-1, 1):
        x = s * WIDE / 2
        loft("iron_forged", [[(x, y, z), (x + s * .003, y, z), (x + s * .003, y - .030, z), (x, y - .030, z)] for y, z in ((-.030, -.050), (-.030, .070))], edge=.0008)
        for z in (-.036, .010, .056):
            rivet((x + s * .003, -.045, z), out(s), .0050)
    for x in (-.17, -.045, .045, .17):
        i = min(use, key=lambda q: abs(a[q][0] - x) + (0 if a[q][1] < -.1 else 9))
        rivet(tuple((V(a[i]) + V(b[i])) / 2), towards((0, -1, .08)), .0058)
    # bar on the back, lugs to the chains
    with placed((0, -.0150, .012), X90):
        plate("iron_forged", rounded([(-.240, -.019), (.240, -.019), (.240, .019), (-.240, .019)], .006, 3), .0060, edge=.0012)
    for x in (-.17, -.06, .06, .17):
        for z in (0, .024):
            rivet((x, -DEEP0 - t, z), towards((0, -1, 0)), .0055)
    for s in (-1, 1):
        x = s * (CHAIN_X - .0187)
        with placed((x, 0, 0), YZ):
            plate("iron_forged", rounded([(-.0120, -.021), (.006, -.021), (.006, .021), (-.0120, .030)], [.002, .007, .007, .002], 3), .0034, edge=.0008)
        box("iron_forged", (.028, .0036, .046), (x - s * .0145, -.0102, .010), edge=.001)
        for z in (-.001, .023):
            bolt((x - s * .016, -.0180, z), towards((0, -1, 0)), size=.0125, surface="steel")


def settled(count, small, large, floor, x_wide, front, rounds=260):
    """Lumps dropped into a bucket and left to settle: [(place, size)]. front(z) is the inside of the front wall."""
    d = dice()
    size = [d.uniform(small, large) for _ in range(count)]
    p = [V((d.uniform(-x_wide, x_wide) * .85, d.uniform(-.09, -.05), floor + .04 + .16 * i / count)) for i in range(count)]
    for step in range(rounds):
        for q in p:
            q.z -= .0012 if step < rounds - 40 else .0003
        for i in range(count):
            for j in range(i):
                way = p[i] - p[j]
                near = (size[i] + size[j]) * .385
                if way.length < near:
                    push = way.normalized() * (near - way.length) * .5
                    p[i] += push
                    p[j] -= push
        for q, w in zip(p, size):
            r = w * .47
            q.x = min(x_wide - r, max(-x_wide + r, q.x))
            q.z = max(floor + r, q.z)
            back, wall = -DEEP0 - .006 - r, front(q.z) + r
            q.y = (back + wall) / 2 if wall > back else min(back, max(wall, q.y))
    return list(zip(p, size))


def load(tipping=False):
    """What lies in a bucket. It is heaped a little over the rim; where the bucket hangs over the chute only the last
    of it still lies on the front wall."""
    d = dice()
    if tipping:
        for i in range(7):
            size = d.uniform(.040, .054)
            lump(((i - 3) * .050 + d.uniform(-.005, .005), -DEEP1 + .036 + size * .30, .026 - .022 * (i % 2)), size)
        return
    for place, size in (q for q in settled(30, .044, .074, -.016, .200, lambda z: -(.0885 + .026 * min(1, max(0, (z + .055) / .10)))) if q[0].z > .012):
        lump(place, size)


def buckets():
    first, rising = START * STEP, LOOP.bits[0][1]
    for i in range(11):
        s = first + i * EVERY * STEP
        m = bucket_place(s)
        share = round(s / LOOP.long % 1, 6)
        with moving(f"bucket_{i + 1}", m.translation, m.to_3x3().to_4x4(), way="lift", share=share):
            bucket()
        if s < rising + R24 * 2.7:
            with moving(f"ore_{i + 1}", m.translation, m.to_3x3().to_4x4(), way="lift", share=share, load=1):
                load(tipping=s > rising)


# ---------------------------------------------------------------------------------------------- side frames

def rung(z, high=.036, holes=()):
    flat("iron_forged", [(STILES[0] + .007, z - high / 2), (STILES[1] - .007, z - high / 2), (STILES[1] - .007, z + high / 2), (STILES[0] + .007, z + high / 2)], .008, SIDE + .010, holes=holes, edge=.0015)
    for y in (STILES[0] + .026, STILES[1] - .026):
        bolt((SIDE + .014, y, z), out(1), size=.015)


COLLARS = (.245, 1.225, 1.775, 2.32, 2.87, 3.42, 3.95)


def smooth_end(t):
    return max(0, 1 - t / .03) + max(0, 1 - (1 - t) / .03)


def side_frame():
    top = 4.30
    for y, s in ((STILES[0], 1), (STILES[1], -1)):
        # two forged flat bars, one flat and one on edge, bound by collars; the outer one ends in a scroll at the foot
        loft("iron_forged", [[(x, q, z) for x, q in ((SIDE, y + s * .0095), (SIDE + .006, y + s * .0095), (SIDE + .006, y + s * .044), (SIDE, y + s * .044))] for z in (.016, top)], edge=.0012, grain=2)
        mid_ = y + s * .0045
        forged([(SIDE + .021, mid_, z) for z in (.016, .5, 1.6, 2.7, 3.8, top - .06, top)], (1, 0, 0), lambda t: .042 + .010 * smooth_end(t), .009)
        for z in COLLARS:
            box("iron_forged", (.052, .0175, .024), (SIDE + .0265, mid_, z), edge=.002)
        # foot
        mid = y + s * .034
        plate("iron_forged", rounded(rect(.118, .096), .014, 2), .016, (SIDE + .030, y + s * .056, .008), edge=.003)
        bolt((SIDE + .068, y + s * .078, .016), size=.022)
        flat("iron_forged", [(y + s * .006, .016), (y + s * .092, .016), (y + s * .088, .026), (y + s * .014, .115), (y + s * .006, .115)], .007, SIDE + .0095, edge=.0015)
        for z in (.05, .095):
            rivet((SIDE + .013, y + s * .020, z), out(1), .006)
    for i, z in enumerate(RUNGS):
        if abs(z - JACK[1]) < .01:
            continue
        rung(z)
    # a pointed arch in every bay, standing on the rung
    wide = STILES[1] - STILES[0] - .012 - .026
    for low, high in list(zip(RUNGS[:-1], RUNGS[1:])):
        a = low + (.018 if abs(low - JACK[1]) > .01 else .066)
        b = high - (.018 if abs(high - JACK[1]) > .01 else .066)
        spring = b - a - .013 - tip(wide, 0) + .001
        pointed_frame("iron_forged", wide, spring, .013, .008, (SIDE + .010, MID, a), YZ, steps=8, edge=0)
        for s in (-1, 1):
            for z in (a + .05, a + spring - .02):
                rivet((SIDE + .014, MID + s * (wide / 2 + .0065), z), out(1), .0055)
        # a round between the two halves of the arch, touching both
        clear = wide
        up = clear * .42
        r = clear - math.hypot(clear / 2, up) + .0015
        zc = a + spring + up
        lathe("iron_forged", [(r - .010, -.0035), (r, -.0035), (r, .0035), (r - .010, .0035), (r - .010, -.0035)], (SIDE + .010, MID, zc), Y90, sides=28)
        t = math.atan2(up, clear / 2)
        for m in (-1, 1):
            rivet((SIDE + .014, MID + m * (r + .003) * math.cos(t), zc + (r + .003) * math.sin(t)), out(1), .0045)


def inside_y(z):
    """Where the falling chain runs at this height."""
    t, a = LOOP.bits[4][2][2], LOOP.bits[4][2][1]
    return a[0] + (z - a[1]) / math.tan(t)


def rails():
    """Steel strips between the side plates of the chain: the rollers run on them. They hang on the rungs."""
    deep = .018
    for s in (-1, 1):
        x = s * CHAIN_X
        off = ROLLER + .0006 + deep / 2
        a, b = .74, 4.42
        y = UP_Y + off
        up = [(y + .012, a), (y, a + .06), (y, b - .06), (y + .012, b)]
        lo, hi = LOW[1] + .22, 3.86
        down = [(inside_y(lo) - off - .012, lo), (inside_y(lo + .06) - off, lo + .06), (inside_y(hi - .06) - off, hi - .06), (inside_y(hi) - off - .012, hi)]
        for line, turn in ((up, 1), (down, -1)):
            loft("steel", [[(x + p, q + r, z) for p, r in ((-.0055, -deep / 2), (.0055, -deep / 2), (.0055, deep / 2), (-.0055, deep / 2))] for q, z in line], edge=0, grain=2)
        for z in RUNGS:
            for down_ in (0, 1):
                if down_ and (z > 3.8 or z < lo):
                    continue
                q = inside_y(z) - off - deep / 2 - .004 if down_ else y + deep / 2 + .004
                high = .026 if abs(z - JACK[1]) > .01 else .022
                zz = z if abs(z - JACK[1]) > .01 else z + (.085 if not down_ else -.085)
                box("iron_forged", (SIDE + .006 - CHAIN_X + .010, .008, high), (s * (CHAIN_X - .010 + (SIDE + .006 - CHAIN_X + .010) / 2), q, zz), edge=.0015)
                rivet((x, q + (.004 if not down_ else -.004), zz), towards((0, 1 if not down_ else -1, 0)), .0050)
                bolt((s * (SIDE + .014), q, zz), out(s), size=.012)


def ties():
    """Round bars across, inside the loop of the chains: they keep the two side frames apart."""
    for z in RUNGS:
        if abs(z - JACK[1]) < .01 or z > 4.0:
            continue
        y = (UP_Y + inside_y(z)) / 2 if z < 4 else MID
        lathe("iron_forged", [(0, -SIDE - .012), (.0085, -SIDE - .012), (.0085, -SIDE + .0005), (.015, -SIDE + .0005), (.015, -SIDE + .010), (.0095, -SIDE + .020), (.0085, -.05), (.011, -.026), (.0145, -.013), (.0155, 0),
                              (.0145, .013), (.011, .026), (.0085, .05), (.0095, SIDE - .020), (.015, SIDE - .010), (.015, SIDE - .0005), (.0085, SIDE - .0005), (.0085, SIDE + .012), (0, SIDE + .012)], (0, y, z), Y90, sides=10)
        for s in (-1, 1):
            nut((s * (SIDE + .014), y, z), out(s), size=.018)


def stays():
    """Two flat irons that tie the lift to the ring beam of the furnace."""
    z, a = 2.398, math.radians(-73)
    foot = V((.978 * math.cos(a), -.15 + .978 * math.sin(a), 0))
    for s in (1, -1):
        with side(s):
            path = [(foot.x, foot.y + .024, z), (foot.x + .002, foot.y - .05, z), (.306, -1.30, z), (.306, STILES[1] + .001, z)]
            loft("iron_forged", [[(x - .020, y, q - .006), (x + .020, y, q - .006), (x + .020, y, q + .006), (x - .020, y, q + .006)] for x, y, q in path], edge=.0015, grain=1)
            bolt((foot.x + .001, foot.y, z + .006), size=.018)
            # an angle on the upright takes its end
            box("iron_forged", (.040, .010, .066), (.306, STILES[1] + .0055, z - .0385), edge=.0015)
            flat("iron_forged", [(STILES[1] + .010, z - .006), (STILES[1] + .060, z - .006), (STILES[1] + .010, z - .060)], .008, .306, edge=.0015)
            for q in (.293, .319):
                bolt((q, STILES[1] + .0105, z - .052), towards((0, 1, 0)), size=.012)


def ties_to_frame():
    """Forged arms from the uprights to the oak beams of the platform, each on a small scroll."""
    x, z = SIDE + .024, 3.668
    for s in (1, -1):
        with side(s):
            for y0, y1, w in ((STILES[0], -1.89, -1), (STILES[1], -1.2475, 1)):
                # y0: the upright, y1: the face of the oak
                forged([(x, y0 + w * .0005, z - .11), (x, y0 + w * .004, z - .03), (x, y0 + w * .016, z - .008), (x, y0 + w * .03, z), (x, y1 - w * .03, z), (x, y1 - w * .012, z + .002), (x, y1 - w * .0045, z + .012), (x, y1 - w * .0045, z + .032)][:5]
                       + [(x, y1 - w * .012, z - .004), (x, y1 - w * .0045, z - .016), (x, y1 - w * .0045, z - .105)], (1, 0, 0), drawn(.030, 1.35, .15), .008)
                line = [(y0 + w * .040, z - .006)] + curl((y0 + w * .040, z - .006), math.radians(-90 + w * 35), .024, 1.15, w, 18)
                forged([(x, p, q) for p, q in line], (1, 0, 0), .018, thin_end(.006))
                for q in (-.042, -.085):
                    bolt((x, y1 - w * .0085, z + q), towards((0, -w, 0)), size=.017)
                box("iron_forged", (.036, .030, .020), (x, y0 + w * .002, z - .075), edge=.002)


# ---------------------------------------------------------------------------------------------- boot

def boot():
    """The trough the buckets dig through, with the chute from the belt in front of it."""
    y0, z0 = LOW
    r, t = .269, .005
    turn = [(y0 + r * math.cos(a), z0 + r * math.sin(a)) for a in (math.radians(-152 + 152 * i / 14) for i in range(15))]
    lip, rise = (-1.938, .806), .845
    # inner line of the sheet: down the chute, round under the wheel, up at the back
    line = [lip] + turn + [(y0 + r, rise - .03)]
    away = outward(line[::-1], t)[::-1]
    sheet = [(-(SIDE - .008)), SIDE - .008]
    loft("iron_forged", [[(x, y, z) for x in sheet[:1] for y, z in line + away[::-1]], [(sheet[1], y, z) for y, z in line + away[::-1]]], edge=.0012, grain=0)
    # wearing plate in the chute and a rolled lip
    a, b = V((*lip, 0)), V((*turn[0], 0))
    d = (b - a).normalized()
    n = V((-d.y, d.x, 0))
    slope = math.atan2(d.y, d.x)
    mid = a + d * .115 + n * .0026
    with placed((0, mid.x, mid.y), turned(slope)):
        box("steel", (.56, .20, .004), edge=.001)
        for x in (-.25, -.125, 0, .125, .25):
            for q in (-.082, .082):
                rivet((x, q, .002), None, .006)
        # oak boards lie under the sheet and take the knocks, held by two straps
        thick, q = .026, -.108
        for wide in (.098, .104, .092, .088):
            box("oak", (2 * SIDE - .017, wide - .003, thick), (0, q + wide / 2, -.0078 - thick / 2), edge=.004)
            q += wide
        low = -.0078 - thick
        for q in (-.058, .196):
            x = SIDE + .0035
            forged([(-x, q, .05), (-x, q, low), (-x + .006, q, low - .0045), (x - .006, q, low - .0045), (x, q, low), (x, q, .05)], (0, 1, 0), .034, .007)
            for i in range(5):
                bolt(((i - 2) * .128, q, low - .008), turned(pi), .020)
    rod("iron_forged", (-SIDE + .008, lip[0] - .001, lip[1]), (SIDE - .008, lip[0] - .001, lip[1]), .0065, sides=14)
    # each strap has a tail that goes back to the upright; a wedge behind the tail draws the boards tight
    for q in (-.058, .196):
        c = mid + d * q - n * .012
        for s in (-1, 1):
            x = s * (SIDE + .0045)
            end = STILES[0] - .002
            forged([(x, c.x, c.y), (x, c.x + .04, c.y - .006), (x, end - .055, c.y - .02), (x, end - .001, c.y - .02)] if end - c.x > .09 else [(x, c.x, c.y), (x, end - .001, c.y - .008)], (0, 0, 1), .030, .008)
    ore_in_boot()
    rod("iron_forged", (-SIDE + .008, y0 + r + .0025, rise - .03), (SIDE - .008, y0 + r + .0025, rise - .03), .0065, sides=14)
    # side plates with a band of rivets along the sheet
    grow = outward(line[::-1], .0135)[::-1]
    edge_ = [(lip[0] - .018, lip[1] - .012)] + grow[1:-1] + [(y0 + r + .017, rise - .03)]
    head = [(y0 + r + .017, rise + .01), (y0 + r - .07, rise + .025), (y0 + .06, .915), (UP_Y - .02, 1.085), (-1.795, 1.105), (-1.838, 1.090), (-1.846, .900), (-1.875, .846), (-1.950, .822)]
    for s in (1, -1):
        with side(s):
            flat("iron_forged", rounded(edge_ + head, [0] * len(edge_) + [.012, .03, .06, .06, .018, .02, .02, .02, .008], 4), .007, SIDE - .0042, holes=[circle(.034, 28, LOW)], edge=.0015)
            run, last = 0, None
            for p in [(q[0] * .5 + g[0] * .5, q[1] * .5 + g[1] * .5) for q, g in zip(line, grow)]:
                if last is None or math.dist(p, last) > .062:
                    if not (STILES[0] - .012 < p[0] < STILES[0] + .055 or STILES[1] - .055 < p[0] < STILES[1] + .012) or p[1] > 5:
                        rivet((SIDE - .0007, *p), out(1), .0062)
                    last = p
            for k in range(1, 4):
                p = V((*lip, 0)).lerp(V((*turn[0], 0)), k / 4)
                rivet((SIDE - .0007, p.x + .006 * 0 - .006, p.y - .006), out(1), .0062)
            # a flat iron along the free edge of the cheek
            rim = rounded(head[::-1], [.008, .02, .02, .02, .018, .06, .06, .03, .012], 4)[4:-4]
            rim = outward(rim, .0065)
            loft("iron_forged", [[(SIDE - .0077 - .0060, *(V(p) + V(n) * .0065)), (SIDE - .0077 - .0060, *(V(p) - V(n) * .0065)), (SIDE - .0077, *(V(p) - V(n) * .0065)), (SIDE - .0077, *(V(p) + V(n) * .0065))]
                                 for i, p in enumerate(rim) for w in (V(rim[min(i + 1, len(rim) - 1)]) - V(rim[max(0, i - 1)]),) for n in ((V((-w.y, w.x)).normalized()),)], edge=.0012, grain=1)
            # maker's plate: a little gear in a pointed field
            with placed((SIDE - .0007, MID, .735), YZ):
                field = [(-.040, -.036)] + pointed(.080, -.004, 8) + [(.040, -.036)]
                plate("bronze", field, .004, (0, 0, .002), edge=.001)
                sweep("bronze", [(p, q, .004) for p, q in outward(field[::1], -.004)[1:-1]], .0016, round_=-1)
                gear("bronze", 12, .0036, .005, (0, .004, .0055), spokes=0, bore=.006, hub=.011)
                for p in (-.031, .031):
                    rivet((p, -.028, .004), None, .0035, "steel")
            # lower bearing: a cast flange with its bush
            lower_bearing(1)
            # packing pieces between the boot and the uprights
            for y in (STILES[0] + .024, STILES[1] - .024):
                for z in (.40, .74):
                    bolt((SIDE + .006, y, z), out(1), size=.015)


def ore_in_boot():
    """Loose ore that waits on the chute, clear of the rising buckets."""
    d = dice()
    a, b = V((-1.938, .806)), V((LOW[0] - .235, LOW[1] - .125))
    for i in range(46):
        t, size = d.uniform(.12, .74), d.uniform(.030, .056)
        p = a.lerp(b, t)
        room = -1.842 - p.x
        if size * .95 > room + .02:
            size = max(.022, room * .9)
        y = min(p.x + size * .62 + (d.uniform(0, .03) if t < .35 else 0), -1.842 - size * .5)
        lump((d.uniform(-.27, .27), y, p.y + size * .55 * (1 + .5 * (y - p.x) / .06)), size)


def lower_bearing(s):
    y, z = LOW
    with placed((SIDE - .0007, y, z), YZ):
        shape = rounded([(.074, 0), (0, .074), (-.074, 0), (0, -.074)], [.017] * 4, 6)
        plate("iron_forged", shape, .012, (0, 0, .006), edge=.0025, holes=[circle(.026, 24)])
        lathe("iron_cast", [(.026, .010), (.046, .010), (.042, .014), (.038, .024), (.038, .040), (.041, .042), (.041, .048), (.038, .051), (.026, .051)], sides=32)
        lathe("bronze", [(.0185, .010), (.0185, .056), (.030, .056), (.031, .054), (.031, .051), (.026, .051), (.026, .010)], sides=32)
        for a in range(4):
            q = pi / 2 * a
            bolt((.054 * math.cos(q), .054 * math.sin(q), .012), size=.014)
        cup((0, .036, .032), towards((0, 1, 0)))


def boot_wheel():
    phase = LOOP.tooth(LOW, COUNT)
    with moving("lift_foot", (0, *LOW), spin="x", ratio=1.0):
        shaft_x([(.0165, -SIDE - .066), (.018, -SIDE - .064), (.018, -.24), (.024, -.238), (.024, -.05), (.027, -.03), (.029, 0), (.027, .03), (.024, .05), (.024, .238), (.018, .24), (.018, SIDE + .064), (.0165, SIDE + .066)])
        for s in (-1, 1):
            wheel(16, s * CHAIN_X, LOW, phase, bore=.024, hub=.038, windows=5, out_=.050)


# ---------------------------------------------------------------------------------------------- countershaft

def jack():
    y, z = JACK
    for s in (1, -1):
        with side(s):
            x = SIDE + .010
            flat("iron_forged", rounded([(STILES[0] + .007, z - .066), (STILES[1] - .007, z - .066), (STILES[1] - .007, z + .066), (STILES[0] + .007, z + .066)], .008, 3), .012, SIDE + .012, holes=[circle(.030, 28, JACK)], edge=.002)
            for q in (STILES[0] + .024, STILES[1] - .024):
                for w in (-.044, .044):
                    bolt((SIDE + .018, q, z + w), out(1), size=.015)
            with placed((SIDE + .018, y, z), YZ):
                lathe("iron_cast", [(.028, -.012), (.052, -.012), (.052, 0), (.047, .004), (.043, .010), (.042, .024), (.045, .026), (.045, .032), (.042, .035), (.028, .035)], sides=36)
                lathe("bronze", [(.0225, -.018), (.0225, .040), (.034, .040), (.035, .038), (.035, .035), (.028, .035), (.028, -.018)], sides=32)
                for i in range(6):
                    a = pi / 3 * i
                    with placed(turn=turned(0, 0, a) @ X90):
                        plate("iron_cast", [(.040, .0), (.060, .0), (.042, .022), (.040, .022)], .007, edge=.0012)
                cup((0, .040, .018), towards((0, 1, 0)))
    # a slim column carries the free end between the two wheels
    x = (IN + OUT) / 2
    with placed((x, y, 0)):
        # forged: a square bar on two bent straps, with a twist, spread at the top to carry the block
        plate("stone_cut", circle(.120, 8, start=pi / 8), .060, (0, 0, .030), edge=.006)
        for q in range(4):
            u = V((math.cos(pi / 2 * q), math.sin(pi / 2 * q), 0))
            forged([u * p + V((0, 0, h)) for p, h in ((.0225, .33), (.024, .25), (.030, .17), (.046, .105), (.070, .072), (.096, .064))], (-u.y, u.x, 0), drawn(.026, 1.35, .15), .008)
            bolt((u.x * .083, u.y * .083, .0685), size=.018)
        square = lambda w: [(-w / 2, -w / 2), (w / 2, -w / 2), (w / 2, w / 2), (-w / 2, w / 2)]
        loft("iron_forged", [[(p, q, h) for p, q in square(w)] for h, w in ((.060, .036), (.70, .036))], edge=.003, grain=2)
        loft("iron_forged", [[(p * math.cos(a) - q * math.sin(a), p * math.sin(a) + q * math.cos(a), .70 + .40 * i / 16) for p, q in square(.036)] for i in range(17) for a in (pi * i / 16,)], edge=0, grain=2)
        loft("iron_forged", [[(p, q * k, h) for p, q in square(w)] for h, w, k in ((1.10, .036, 1), (1.30, .036, 1), (1.35, .037, 1.5), (1.388, .040, 2.4), (1.390, .040, 2.4))], edge=.002, grain=2)
        for h in (.29, .70, 1.10, 1.29):
            band((0, 0, h), (0, 0, 1), (1, 0, 0), .036 if h > .3 else .053, .036 if h > .3 else .053, .024, .005)
        plate("iron_forged", rounded(rect(.050, .150), .008, 2), .014, (0, 0, 1.397), edge=.002)
        # pillow block, split at the shaft
        for up in (1, -1):
            body = [(-.075, 1.404), (.075, 1.404), (.075, 1.422), (.052, 1.430), (.046, 1.448), (.046, 1.4985)]
            seat = [(.030 * math.cos(q), 1.5 - .030 * math.sin(q)) for q in (pi * i / 14 for i in range(1, 14))]
            low = body + [(.030, 1.4985)] + seat + [(-.030, 1.4985), (-.046, 1.4985), (-.046, 1.448), (-.052, 1.430), (-.075, 1.422)]
            cap = [(.066, 1.5015), (.066, 1.516), (.046, 1.522)] + [(.046 * math.cos(q), 1.5 + .048 * math.sin(q)) for q in (math.radians(32 + 116 * i / 10) for i in range(11))] + [(-.046, 1.522), (-.066, 1.516), (-.066, 1.5015), (-.030, 1.5015)]
            cap += [(-.030 * math.cos(q), 1.5 + .030 * math.sin(q)) for q in (pi * i / 14 for i in range(1, 14))] + [(.030, 1.5015)]
            flat("iron_cast", low if up < 0 else cap, .040, 0, edge=.002)
        flat("iron_cast", [(.046, 1.4985), (.066, 1.4985), (.066, 1.486), (.046, 1.470)], .030, 0, edge=.001)
        flat("iron_cast", [(-.046, 1.4985), (-.066, 1.4985), (-.066, 1.486), (-.046, 1.470)], .030, 0, edge=.001)
        tube("bronze", (-.027, 0, 1.5), (.027, 0, 1.5), .031, .0225, sides=32)
        for q in (-.056, .056):
            nut((0, q, 1.518), size=.013)
        for q in (-.062, .062):
            bolt((0, q, 1.4245), size=.013, washer=False)
        cup((0, 0, 1.547))
    first, second = drive_ways()
    with moving("lift_jack", (0, y, z), spin="x", ratio=1.0):
        shaft_x([(.0205, -SIDE - .070), (.022, -SIDE - .068), (.022, -.27), (.022, .665), (.0205, .667)])
        collar(-SIDE + .034, .022)
        collar(SIDE - .034, .022)
        wheel(16, IN, JACK, second.tooth(JACK, 138), bore=.022, windows=5, hub=.036, out_=.052)
        wheel(24, OUT, JACK, first.tooth(JACK, 84), bore=.022, hub=.040, out_=.046)
        collar(OUT + .033, .022)


def drive_ways():
    return Way([(*MAIN, R24, -1), (*JACK, R24, -1)]), Way([(*JACK, R16, -1), (*HEAD, R24, -1)])


# ---------------------------------------------------------------------------------------------- head

SLOT = (.134, 4.405, 4.672)


def head_frame(s):
    """The cast head of one side frame: a pointed plate with a guide for the bearing, drawn up by a screw."""
    y, z = HEAD
    x = SIDE + .014
    w = .226
    r = w * 2 * .78
    arch = [(y + a, b) for a, b in pointed(2 * w, 4.62, 12, .78)]
    line = [(STILES[1] + .0, 4.225)] + [(STILES[1] + (y + w - STILES[1]) * math.sin(q), 4.225 + .20 * (1 - math.cos(q)) + .02) for q in (pi / 2 * i / 8 for i in range(1, 9))] + arch[::-1] + [(STILES[0] - .006, 4.225)]
    slot = rounded([(y - SLOT[0] / 2, SLOT[1]), (y + SLOT[0] / 2, SLOT[1]), (y + SLOT[0] / 2, SLOT[2]), (y - SLOT[0] / 2, SLOT[2])], .010, 4)
    window = [(y - .044, 4.738), *[(y + a, b) for a, b in pointed(.088, 4.782, 8)], (y + .044, 4.738)]
    lancets = []
    for t in ((-1, 1) if s > 0 else (-1,)):                     # in the west the cam's stud needs the full wall
        c = y + t * .143
        lancets.append([(c - .034, 4.440), *[(c + a, b) for a, b in pointed(.068, 4.625, 8)], (c + .034, 4.440)])
    rose = [(y + .0 + (.026 + .012 * math.cos(3 * (q - pi / 2))) * math.cos(q), 4.322 + (.026 + .012 * math.cos(3 * (q - pi / 2))) * math.sin(q)) for q in (2 * pi * i / 42 for i in range(42))]
    for shape in lancets + [rose, window]:                      # each opening has a bead round it
        for f in (1,):
            loop = shape[::-1] if shape is not rose else shape
            grown = outward(loop + loop[:1], .0055 if shape is not rose else -.0055)[:-1]
            sweep("iron_cast", [(x + f * .012, p, q) for p, q in grown], .0036, closed=True, round_=-2)
    flat("iron_forged", line, .024, x, holes=lancets + [rose] + [slot, window, circle(.0135, 20, CAM)] if s < 0 else [slot, window], edge=.003)
    face = x + .012
    # raised border on the outside
    edge_ = outward([(STILES[1], 4.225)] + line[1:-1][::1] + [(STILES[0] - .006, 4.225)], .008)
    for f in (1, -1):
        sweep("iron_cast", [(x + f * .012, p, q) for p, q in edge_], .0052, round_=0)
    # guide strips that hold the bearing in its slot
    for f in (1, -1):
        for t in (-1, 1):
            box("iron_forged", (.007, .026, .236), (x + f * .0155, y + t * (SLOT[0] / 2 + .002), (SLOT[1] + SLOT[2]) / 2 + .002), edge=.0015)
            if f > 0:
                for q in (-.095, 0, .095):
                    bolt((x + .019, y + t * (SLOT[0] / 2 + .005), (SLOT[1] + SLOT[2]) / 2 + q), out(1), size=.012)
    # boss of the screw between slot and window
    lathe("iron_cast", [(.012, SLOT[2] - .001), (.027, SLOT[2] - .001), (.027, 4.690), (.023, 4.700), (.023, 4.722), (.026, 4.734), (.026, 4.741), (.012, 4.741)], (x, y, 0), sides=24)
    # bolts to the uprights
    for p in (STILES[0] + .024, STILES[1] - .024):
        for q in (4.255, 4.282):
            bolt((x + .012, p, q), out(1), size=.014)
    bearing(x)


def bearing(x):
    y, z = HEAD
    h = SLOT[0] / 2 - .0015
    low, high = z - .070, z + .068
    # the block fits the slot; a flange on both sides runs over the strips' edges
    body = rounded([(y - h, low), (y + h, low), (y + h, high), (y - h, high)], .012, 4)
    flat("iron_cast", body, .034, x, holes=[circle(.034, 32, HEAD)], edge=.002)
    for f in (-1, 1):
        with placed((x, y, z), YZ @ (turned() if f > 0 else turned(pi))):
            lathe("iron_cast", [(.034, .016), (.0515, .016), (.0515, .020), (.047, .024), (.045, .036), (.0475, .038), (.0475, .044), (.045, .046), (.034, .046)], sides=36)
            lathe("bronze", [(.0255, 0), (.0255, .052), (.038, .052), (.0395, .050), (.0395, .046), (.034, .046), (.034, 0)], sides=36)
    cup((x + .032, y, z + .043), towards((.35, 0, 1)), .012)
    # a flat drawbar holds the block; the wedge in its slot lifts it and so tightens the chains
    lathe("iron_forged", [(0, 0), (.024, 0), (.024, .010), (.016, .018), (0, .018)], (x, y, high - .001), sides=8)
    loft("iron_forged", [[(x + a * .0055, y + b * w, q) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, w in ((high, .0105), (4.800, .0105), (4.812, .0125), (4.826, .007))], edge=.0008, grain=2)
    box("iron_forged", (.040, .046, .006), (x, y, 4.744), edge=.0015)
    key((x, y, 4.7565), (1, 0, 0), (0, 0, 1), .078, .011, .017)


def head_shaft():
    phase = LOOP.tooth(HEAD, COUNT)
    _, second = drive_ways()
    with moving("lift_head", (0, *HEAD), spin="x", ratio=2 / 3):
        shaft_x([(.0215, -.432), (.023, -.430), (.023, -SIDE - .068), (.025, -SIDE - .066), (.025, -.235), (.033, -.233), (.033, -.20), (.029, -.195), (.029, -.055), (.033, -.050), (.036, -.036), (.036, .036), (.033, .050), (.029, .055),
                 (.029, .195), (.033, .20), (.033, .233), (.025, .235), (.025, SIDE + .066), (.023, SIDE + .068), (.023, .508), (.0215, .510)])
        for s in (-1, 1):
            wheel(24, s * CHAIN_X, HEAD, phase, bore=.0325, hub=.050, out_=.054)
        wheel(24, IN, HEAD, second.tooth(HEAD, 138), bore=.0228, hub=.040, out_=.056)
        gear("bronze", 36, .006, .014, (-.402, 0, 0), YZ, spokes=6, hub=.034, bore=.0228, rim=.014)
        for x, s in ((.508, 1), (-.430, -1)):
            nut((x - s * .002, 0, 0), out(s), size=.026, surface="steel")


def snubs():
    """The pair that draws the falling chain back: each on its own stud, so that the buckets pass between them."""
    phase = LOOP.tooth(SNUB, COUNT)
    y, z = SNUB
    for s in (1, -1):
        with side(s):
            with placed((SIDE, y, z), YZ):
                plate("iron_cast", rounded([(-.075, -.05), (.012, -.05), (.040, -.018), (.040, .018), (.012, .05), (-.075, .05)], [.01, .02, .02, .02, .02, .01], 4), .012, (0, 0, .014), edge=.0025)
                lathe("steel", [(0, -.081), (.024, -.081), (.024, -.076), (.0165, -.075), (.0165, -.0285), (.026, -.0285), (.026, -.016), (.020, -.012), (.020, .008), (0, .008)], sides=28)
                nut((0, 0, .020), size=.028, surface="steel")
                for q in (-.032, .032):
                    bolt((-.056, q, .020), size=.013)
    with moving("lift_snub", (0, y, z), spin="x", ratio=-4 / 3):
        for s in (-1, 1):
            with placed((s * CHAIN_X, 0, 0), YZ):
                sprocket(12, phase, bore=.017, hub=.030, windows=0, out_=.040, key=False)
                for f in (-1, 1):
                    lathe("iron_cast", [(.076, f * .006), (.074, f * .008), (.066, f * .008), (.064, f * .006)][::f], sides=40)
                lathe("bronze", [(.0168, -.0225), (.024, -.0225), (.024, .0225), (.0168, .0225), (.0168, -.0225)], sides=28)
                for i in range(6):
                    a = phase + pi / 6 + pi / 3 * i
                    for f in (-1, 1):
                        lathe("slate", [(0, f * .0064), (.0105, f * .0064)][::-f], (.050 * math.cos(a), .050 * math.sin(a), 0), sides=16)


# ---------------------------------------------------------------------------------------------- chute, flap and cam

def trough(surface, rows, thick=.005, **more):
    """A sheet bent to a U: rows of (y, z of the floor, half width inside, height of the cheeks)."""
    sections = []
    for y, z, w, h in rows:
        r = .022
        def u(by):
            line = [(-w - by, h)]
            line += [(-w + r - (r + by) * math.cos(a), r - (r + by) * math.sin(a)) for a in (pi / 2 * i / 5 for i in range(6))]
            return line + [(-x, q) for x, q in reversed(line)]
        ring = u(0) + u(thick)[::-1]
        sections.append([(x, y, z + q) for x, q in ring])
    loft(surface, sections, edge=.001, grain=1, **more)
    return sections


CHUTE = [(-1.225, 4.306, .222, .150), (-1.16, 4.255, .220, .165), (-1.06, 4.177, .200, .150), (-.985, 4.119, .185, .125), (-.955, 4.100, .183, .110), (-.90, 4.081, .183, .085), (-.80, 4.063, .183, .055), (-.70, 4.056, .183, .040)]


def chute():
    sections = trough("iron_forged", CHUTE)
    k = len(sections[0]) // 2
    for i in (0, k - 1):                                        # rolled edges of the cheeks
        sweep("iron_forged", [(V(s[i]) + V(s[-1 - i])) / 2 for s in sections], .0055, round_=1)
    # stiffening bands under it
    for a in (1, 2):
        ring = sections[a]
        low = [V(p) for p in ring[k:]]
        lift = V((0, 0, -.004))
        band = []
        for p in low:
            c = V((0, p.y, p.z))
            band.append(p)
        for q in (band,):
            sweep("iron_forged", [p + (V((p.x, 0, 0)).normalized() * .003 if abs(p.x) > .15 else V((0, 0, -.003))) for p in q], [(-.0035, -.013), (.0035, -.013), (.0035, .013), (-.0035, .013)], edge=.001)
    # steel wearing plate on the slope
    a, b = V((0, *CHUTE[1][:2])), V((0, *CHUTE[3][:2]))
    mid, d = (a + b) / 2, b - a
    with placed(mid + V((0, .0015, .0025)), turned(math.atan2(d.z, d.y))):
        with placed():
            loft("steel", [[(-.182, -.110, 0), (.182, -.110, 0), (.182, -.110, .003), (-.182, -.110, .003)], [(-.156, .108, 0), (.156, .108, 0), (.156, .108, .003), (-.156, .108, .003)]], edge=.0008)
        for q, w in ((-.094, .165), (.092, .142)):
            for i in range(5):
                rivet((w * (i - 2) / 2, q, .003), None, .0055)
    # arms to the head frames
    for s in (1, -1):
        with side(s):
            z = 4.372
            arm = [(.2275, -1.120), (.2275, -1.195), (.2315, -1.212), (.300, -1.262), (.3075, -1.276), (.3085, -1.292), (.3085, -1.345)]
            loft("iron_forged", [[(x + .0035 * n.x, y + .0035 * n.y, z - .016), (x - .0035 * n.x, y - .0035 * n.y, z - .016), (x - .0035 * n.x, y - .0035 * n.y, z + .016), (x + .0035 * n.x, y + .0035 * n.y, z + .016)]
                                 for i, (x, y) in enumerate(arm) for t in (V((*arm[min(i + 1, 6)], 0)) - V((*arm[max(i - 1, 0)], 0)),) for n in (V((-t.y, t.x, 0)).normalized(),)], edge=.001, grain=1)
            for y in (-1.135, -1.175):
                rivet((.231, y, z), out(1), .006)
            for y in (-1.308, -1.334):
                bolt((.305, y, z), out(-1), size=.012)
    # a saddle on the sill of the door
    flat("iron_cast", [(-.962, 4.044), (-.930, 4.044), (-.932, 4.056), (-.934, 4.086), (-.956, 4.094), (-.960, 4.056)], .30, 0, edge=.002)
    # ore on its way down
    d = dice()
    for x, y, size in ((-.10, -1.13, .062), (.03, -1.16, .056), (.12, -1.09, .066), (-.03, -1.05, .050), (.06, -1.02, .040), (-.13, -1.03, .036), (.09, -1.17, .034), (-.05, -1.12, .030)):
        for (y0, z0, *_), (y1, z1, *_) in zip(CHUTE, CHUTE[1:]):
            if y0 <= y <= y1:
                lump((x, y + size * .22, z0 + (z1 - z0) * (y - y0) / (y1 - y0) + .006 + size * .40), size)


def door_bar():
    """The bar across the door that carries the hinge, and the fixed field above it."""
    spring, wide = 4.65 - tip(.40, 0), .40
    y = DOOR - .010
    box("iron_forged", (.484, .012, .038), (0, y - .006, 4.430), edge=.002)
    for x in (-.213, .213):
        bolt((x, y - .012, 4.430), towards((0, -1, 0)), size=.016)
    arch = [p for p in outward(pointed(wide, spring, 16), -.007)]
    low = 4.402
    arch = [p for p in arch if p[1] > low + .004]
    half = math.sqrt((wide - .007) ** 2 - (low - spring) ** 2) - wide / 2
    eye = (0, 4.515)
    outline = [(-half, low)] + arch + [(half, low)]
    holes = [circle(.036, 28, eye)] + [rounded([(s * .060, 4.462), (s * .118, 4.462), (s * .070, 4.535)][::s], .006, 3) for s in (-1, 1)]
    plate("iron_cast", outline, .010, (0, DOOR - .004, 0), X90, holes=holes, edge=.002)
    with placed((0, DOOR - .004, 0), X90):
        with placed((*eye, 0)):
            gear("iron_cast", 12, .0056, .010, spokes=0, bore=.010, hub=.018)
    for x in (-.10, .10):
        rivet((x, y - .012, 4.430), towards((0, -1, 0)), .008)
    # lugs of the hinge
    for x in (-.198, .198):
        flat("iron_forged", rounded([(y - .012, 4.449), (y - .012, 4.411), (HINGE[0] + .015, HINGE[1] - .004), (HINGE[0], HINGE[1] - .016), (HINGE[0] - .015, HINGE[1] - .004), (HINGE[0] - .015, HINGE[1] + .02), (y - .022, 4.449)], [0, 0, .008, .008, .008, .01, .004], 3), .010, x, edge=.0015)


ARM, TILT = .072, math.radians(22)
PIN = (HINGE[0] + ARM * math.sin(TILT), HINGE[1] + ARM * math.cos(TILT))
LIFT = 2 * ARM * math.sin(TILT)


def cam_radius(t):
    """The cam pushes over a quarter of a turn, holds a little and lets go."""
    t = abs((t + pi) % (2 * pi) - pi)
    base = .030
    if t < .30:
        return base + LIFT
    if t < 1.45:
        q = (t - .30) / 1.15
        return base + LIFT * (1 + math.cos(pi * q)) / 2
    return base


def flap():
    with moving("flap", (0, *HINGE), swing="x", amount=44.0):
        rod("steel", (CAM_X - .018, 0, 0), (.222, 0, 0), .0075, sides=16, edge=.001)
        for x, s in ((.214, 1),):
            collar(x, .0075, .010)
        y = DOOR + .012 - HINGE[0]
        top, low = -.022, 4.110 - HINGE[1]
        leaf = rounded([(-.180, low), (.180, low), (.180, top), (-.180, top)], .008, 3)
        plate("iron_forged", leaf, .007, (0, y, 0), X90, edge=.0015)
        # two straps go round the rod
        for x in (-.115, .115):
            loft("iron_forged", [[(x + a, p, q) for a, p, q in ((-.014, y0, z0), (.014, y0, z0), (.014, y1, z1), (-.014, y1, z1))]
                                 for (y0, z0), (y1, z1) in ((((y - .0035), low + .03), ((y - .0095), low + .03)), ((y - .0035, top - .010), (y - .0095, top - .016)), ((y - .0055, -.008), (y - .013, -.014)), ((.008, .003), (.008, -.005)), ((0, .003), (0, -.005)))], edge=.001, grain=2)
            tube("iron_forged", (x - .017, 0, 0), (x + .017, 0, 0), .0145, .0076, sides=20)
            for q in (low + .055, low + .12, top - .035):
                rivet((x, y - .0095, q), towards((0, -1, 0)), .006)
        # a weight along the lower edge shuts it
        box("iron_cast", (.170, .012, .024), (0, y - .009, low + .020), edge=.003)
        # arm at the west end
        n = V((0, math.sin(TILT), math.cos(TILT)))
        with placed((CAM_X, 0, 0), YZ @ turned(0, 0, -TILT)):
            shape = [(.013 * math.cos(a), .013 * math.sin(a)) for a in (math.radians(180 + 180 * i / 10) for i in range(11))] + [(.0085 * math.cos(a), ARM + .0085 * math.sin(a)) for a in (math.radians(180 * i / 8) for i in range(9))]
            plate("iron_forged", shape, .009, (0, 0, .013), holes=[circle(.0072, 14), circle(.004, 10, (0, ARM))], edge=.0015)
            lathe("iron_forged", [(.0075, -.004), (.014, -.004), (.014, .017), (.0075, .017)], sides=20)
            rod("steel", (0, ARM, -.010), (0, ARM, .022), .0042, sides=12, edge=.0008)


def cam_gear():
    """One turn for each bucket: a cam behind a small gear on the head shaft."""
    x = -(SIDE + .026)
    with placed((0, *CAM)):
        lathe("steel", [(0, -SIDE + .010), (.020, -SIDE + .010), (.020, -SIDE - .002), (.0115, -SIDE - .002), (.0115, x - .001), (.022, x - .001), (.022, x - .010), (.0105, x - .012), (.0105, CAM_X - .027), (.0085, CAM_X - .030), (0, CAM_X - .030)][::1], turn=YZ, sides=24)
        nut((CAM_X - .020, 0, 0), out(-1), size=.017, surface="steel")
    # the cam's tooth starts opposite, the gears meet between the shafts
    with moving("flap_cam", (0, *CAM), spin="x", ratio=-1.0):
        gear("bronze", 24, .006, .014, (-.402, 0, 0), YZ, spokes=5, hub=.024, bore=.0112, rim=.012, phase=0)
        with placed((CAM_X, 0, 0), YZ):
            line = [(cam_radius(2 * pi * i / 72 - math.radians(95)) * math.cos(2 * pi * i / 72), cam_radius(2 * pi * i / 72 - math.radians(95)) * math.sin(2 * pi * i / 72)) for i in range(72)]
            plate("steel", line, .012, holes=[circle(.0112, 20)], edge=.0015)
            lathe("steel", [(.0112, .006), (.019, .006), (.019, .036), (.0112, .036)], sides=20)


def flap_rod():
    """A bar that rides on the hub of the cam with a long slot; the cam pushes its roller away and so opens the flap."""
    y0, z0 = CAM
    x = CAM_X - .0125
    a, b = V((PIN[0], PIN[1], 0)), V((y0, z0, 0))
    d = (b - a).normalized()
    n = V((-d.y, d.x, 0))
    roll = b + d * (.030 + .0115)
    end = roll + d * .022
    s0, s1 = b - d * .016, b + d * (LIFT + .004 - .0)

    def p(q, w):
        return (q + n * w)[:2]
    with moving("flap_rod", (0, 0, 0), slide="y", amount=round(-LIFT, 4)):
        eye = [((a + d * .011 * math.cos(t) * -1 + n * .011 * math.sin(t)))[:2] for t in (math.radians(-60 + 120 * i / 6) for i in range(7))]
        wide = .0225
        line = [p(a + d * .010, -.0065), p(b - d * .075, -.0065), p(b - d * .040, -wide), p(end, -wide), p(end + d * .008, -wide + .008), p(end + d * .008, wide - .008), p(end, wide), p(b - d * .040, wide), p(b - d * .075, .0065), p(a + d * .010, .0065)]
        slot = [p(s0 + (-d * math.cos(t) - n * math.sin(t)) * .0112, 0) for t in (pi * (i / 8 - .5) for i in range(9))]
        slot = [((s0 - d * .0112 * math.cos(t) + n * .0112 * math.sin(t)))[:2] for t in (pi * (i / 8 - .5) for i in range(9))][::-1]
        slot2 = [((b + d * .0125 + d * .0112 * math.cos(t) + n * .0112 * math.sin(t)))[:2] for t in (pi * (i / 8 - .5) for i in range(9))]
        flat("iron_forged", line + eye[::-1], .008, x, holes=[slot + slot2, circle(.0044, 12, a[:2])], edge=.0015)
        with placed((0, roll.x, roll.y)):
            rod("steel", (CAM_X - .024, 0, 0), (CAM_X + .009, 0, 0), .0045, sides=12)
            tube("steel", (CAM_X - .0065, 0, 0), (CAM_X + .0065, 0, 0), .0112, .0046, sides=24)
            nut((CAM_X - .0165, 0, 0), out(-1), size=.012, surface="steel")
        nut((x - .004, *a[:2]), out(-1), size=.010, surface="steel")


# ---------------------------------------------------------------------------------------------- all of it

def make():
    for s in (1, -1):
        with side(s):
            side_frame()
            head_frame(s)
    ties()
    rails()
    stays()
    ties_to_frame()
    boot()
    boot_wheel()
    snubs()
    jack()
    head_shaft()
    chute()
    door_bar()
    flap()
    cam_gear()
    flap_rod()
    buckets()
    for thing, _ in parts:                                      # small edges need one step only
        for change in thing.modifiers:
            if change.type == "BEVEL":
                change.segments = 1
    first, second = drive_ways()
    with moving("lift_chain", way="lift", links=COUNT):
        for s in (-1, 1):
            roller_chain(LOOP, COUNT, s * CHAIN_X)
    with moving("drive_chain_1", way="drive_1", links=84):
        roller_chain(first, 84, OUT)
    with moving("drive_chain_2", way="drive_2", links=138):
        roller_chain(second, 138, IN)
    # the way of the buckets for the game: share 0 .. 1 at equal steps, y and z of each
    mark("lift_way", (0, *LOOP(0)[0]), way="lift", metres=LOOP.long, points=[round(c, 4) for i in range(COUNT) for c in LOOP(i * LOOP.long / COUNT)[0]])
