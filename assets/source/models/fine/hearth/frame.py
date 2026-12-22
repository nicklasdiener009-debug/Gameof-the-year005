"""The oak frame of the hearth, its platform, ladder and slate roof, the tools, the slag cart and the key part.

Four posts with carved heads stand free outside the roof. Two tie beams between them carry the long plates, these
carry the rafters. The head of the bucket lift stands in a small hoist gable on the south side: same slope and same
eaves as the roof, so its valleys run at 45 degrees.
"""
import kit
from kit import *

SOOT = [((0, -.15, 6.3), .85, .9), ((0, -.95, 4.35), .95, .7), ((0, -.15, 5.1), 1.0, .6), ((0, -1.3, 5.3), .7, .6),
        ((1.6, -.15, .62), .42, .8), ((1.82, .65, .55), .40, .9),
        # over the tap: the north beams and the upper half of the north posts, on the side that looks to the fire
        ((0, 1.05, 3.72), 1.15, .85), ((0, 1.08, 4.62), 1.25, .85), ((-1.45, .85, 3.35), .80, .62), ((1.45, .85, 3.35), .80, .62),
        # round the charging door
        ((0, -1.75, 3.75), .80, .70), ((0, -1.90, 4.62), .95, .75), ((-1.20, -1.70, 3.45), .70, .55), ((1.20, -1.70, 3.45), .70, .55)]

AX = -.15                           # the furnace stands at y -0.15
PS, PN = -1.95, 1.05                # the posts: south and north
PX, NX = 1.45, 1.75                 # how far they stand from the middle there
FLOOR, PLANK = 3.75, .045
BED = FLOOR - PLANK                 # top of the beams under the planks
WEST, EAST, FRONT = -1.86, 2.02, -2.28      # edges of the floor
HOLE, HOLE_Y = (-.395, .525), (-1.90, -1.27)    # opening for the lift's frame and, on the east, its drive chain
TIE = 4.62                          # top of the tie beams
YZ = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # a plate's x, y become y, z
QUARTER = turned(0, 0, pi / 4)
UP = V((0, 0, 1))
LEAD = "iron_cast"


# ------------------------------------------------------------------------------------------------ helpers

def _light(make_):
    """One step in the round edges is enough here: there are two thousand parts, and most are small."""
    def made(*a, **more):
        more.setdefault("rounds", 1)
        return make_(*a, **more)
    return made


box, plate, lathe, rod, tube, sweep = map(_light, (box, plate, lathe, rod, tube, sweep))


box, plate, lathe, rod, tube, sweep = map(_light, (box, plate, lathe, rod, tube, sweep))
_lathe = lathe


def lathe(surface, profile, place=(0, 0, 0), turn=None, sides=48, edge=0, **more):
    """Small round things need fewer sides."""
    small = max(q[0] for q in profile) < .05
    return _lathe(surface, profile, place, turn, min(sides, 16) if small else sides, 0 if small else edge, **more)


def loft(surface, rings, closed=False, caps=True, **more):
    """A skin over rings of points, all with the same count."""
    n, m = len(rings[0]), len(rings)
    faces = [(i * n + q, i * n + (q + 1) % n, (i + 1) % m * n + (q + 1) % n, (i + 1) % m * n + q)
             for i in range(m if closed else m - 1) for q in range(n)]
    if caps and not closed:
        faces += [tuple(range(n - 1, -1, -1)), tuple(range((m - 1) * n, m * n))]
    mesh = raw([p for ring in rings for p in ring], faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, **more)


def eight(w, h, c):
    """A square section with its corners taken off by c."""
    x, y = w / 2, h / 2
    return [(x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y)]


def timber(surface, a, b, w, h, clear=(), c=.021, fine=.0035, run=.03):
    """Square timber from a to b. The corners are chamfered in the `clear` stretches only and run out before a joint."""
    a, b = V(a), V(b)
    long, turn = (b - a).length, towards(b - a)
    steps = [(0, fine)]
    for t0, t1 in clear:
        steps += [(t0, fine), (t0 + run, c), (t1 - run, c), (t1, fine)]
    steps.append((long, fine))
    return loft(surface, [[(x, y, z) for x, y in eight(w, h, e)] for z, e in steps], place=at(a, turn), edge=0, grain=2)


def hewn(surface, rings, place, still=None, cracks=()):
    """Squared oak along z that shows the adze: each face gives way by up to 2 mm. rings: [(z, width, depth, corner)].
    still(z, face) says how much of that is allowed, 0..1 (0 where iron or another timber lies on it); faces 0 east,
    1 north, 2 west, 3 south of its own directions. cracks: [(face, where across, z from, z to, widest)], open
    grooves that follow the grain."""
    d = dice()
    long = rings[-1][0] - rings[0][0]
    steps, all_ = int(long / .09), list(rings)
    for i in range(1, steps):                                   # where make.py cuts long parts anyway
        z = rings[0][0] + long * i / steps
        if min(abs(z - r[0]) for r in rings) > .006:
            k = next(k for k, r in enumerate(rings) if r[0] > z)
            a, b = rings[k - 1], rings[k]
            t = (z - a[0]) / (b[0] - a[0])
            all_.append((z, *(p + (q - p) * t for p, q in zip(a[1:], b[1:]))))
    all_.sort()
    ways = [(V((1, 0, 0)), V((0, 1, 0))), (V((0, 1, 0)), V((-1, 0, 0))), (V((-1, 0, 0)), V((0, -1, 0))), (V((0, -1, 0)), V((1, 0, 0)))]
    points, faces, grooves, rows = [], [], [], []
    drift = {c: 0 for c in cracks}
    for z, w, h, c in all_:
        row = []
        for f, (n, t) in enumerate(ways):
            deep, half = (w / 2, h / 2 - c) if f % 2 == 0 else (h / 2, w / 2 - c)
            give = still(z, f) if still else 1
            tilt, down = d.uniform(-.0007, .0007) * give, d.uniform(0, .0008) * give
            bite = lambda share: max(0, down + tilt * share + d.uniform(0, .0006) * give)
            near = [k[1] for k in cracks if k[0] == f]
            line = [(-1, -half, 0, None), (1, half, 0, None)]
            line += [(q, q * half, bite(q), None) for q in (-.36, .36) if all(abs(q - k) > .22 for k in near)]
            for crack in cracks:
                face, across, z0, z1, wide = crack
                if face == f:
                    q = (z - z0) / (z1 - z0)
                    open_ = wide * math.sin(pi * q ** .7) ** .6 if .001 < q < .999 else 0
                    drift[crack] = max(-.004, min(.004, drift[crack] + d.uniform(-.0022, .0022)))
                    u = (across + drift[crack] / .06) * half
                    e = down + .0002
                    line += [(across, u - open_ / 2, e, (crack, 0, open_)), (across + 1e-4, u + open_ / 2 + 1e-6, e, (crack, 1, open_))]
            line.sort(key=lambda p: p[0])
            for _, u, e, tag in line:
                row.append((len(points), tag))
                points.append(n * (deep - e) + t * u + UP * z)
        rows.append(row)
    count = len(rows[0])
    for low, high in zip(rows, rows[1:]):
        for q in range(count):
            r = (q + 1) % count
            (a, ta), (b, tb), (c, _), (e, te) = low[q], low[r], high[r], high[q]
            if ta and tb and ta[0] == tb[0]:                    # the crack: its walls are pieces of their own
                if ta[2] or te[2]:
                    n = ways[ta[0][0]][0]
                    base = len(points)
                    for i, j, o in ((a, b, ta[2]), (e, c, te[2])):
                        points += [points[i], (points[i] + points[j]) / 2 - n * o * 3.5, points[j]]
                    faces += [(base, base + 1, base + 4, base + 3), (base + 1, base + 2, base + 5, base + 4)]
            else:
                faces.append((a, b, c, e))
    faces += [tuple(i for i, _ in reversed(rows[0])), tuple(i for i, _ in rows[-1])]
    return finish(raw(points, faces), surface, place, edge=0, grain=2)


def hewn_beam(a, b, w, h, clear, c, still=None, cracks=()):
    """Like timber, from the axe."""
    a, b = V(a), V(b)
    long, rings = (b - a).length, [(0, .0035)]
    for t0, t1 in clear:
        rings += [(t0, .0035), (t0 + .03, c), (t1 - .03, c), (t1, .0035)]
    rings.append((long, .0035))
    return hewn("oak", [(z, w, h, e) for z, e in rings], at(a, towards(b - a)), still, cracks)


def end_grain(place, turn, wide, high, checks=3):
    """The sawn end of a timber: a skin whose picture is bent into growth rings round a heart below it, with a few
    drying cracks that point to the heart. x is the width, y goes up, z looks out."""
    d = dice()
    nx, ny = max(2, round(wide / .024)), max(2, round(high / .024))
    heart = V((d.uniform(-.3, .3) * wide, -high * d.uniform(.55, .8)))
    spots = [V((wide * (i / nx - .5), high * (j / ny - .5), 0)) for j in range(ny + 1) for i in range(nx + 1)]
    mesh = raw(spots, [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)])
    layer, du, dv = mesh.uv_layers.new(name="UVMap"), d.random() * 7, d.random() * 7
    for loop in mesh.loops:
        p = mesh.vertices[loop.vertex_index].co.xy - heart
        layer.data[loop.index].uv = (p.length * 1.6 + du, math.atan2(p.x, p.y) * .06 + dv)
    here = at(place, turn)
    finish(mesh, "oak", here @ at((0, 0, .0006)), edge=0, uv=False)
    for i in range(checks):
        a = math.atan2(-heart.x, -heart.y) + (i - (checks - 1) / 2) * .34 + d.uniform(-.1, .1)
        way = V((math.sin(a), math.cos(a)))
        side, line = V((way.y, -way.x)), []
        first = max(0, (-high / 2 + .004 - heart.y) / max(.2, way.y))
        reach, g = d.uniform(.45, .8) * high, d.uniform(.0008, .0013)
        for t, o in ((0, 0), (.4, g), (1, g * .7), (1, -g * .7), (.4, -g)):
            p = heart + way * (first + high * .92 - reach * (1 - t)) + side * o
            line.append((max(-wide / 2, min(wide / 2, p.x)), max(-high / 2, min(high / 2, p.y)), .0011))
        finish(raw(line, [(0, 4, 3, 2, 1)] if V(line[1]).cross(V(line[2])).z < 0 else [(0, 1, 2, 3, 4)]), "slate", here, edge=0)


def rivet(place, turn=None, radius=.014, surface="iron_forged"):
    kit._repeat(("dome", radius, surface), lambda: lathe(surface, [(radius, 0), (radius * .86, radius * .48), (radius * .48, radius * .78), (0, radius * .86)], sides=6), at(place, turn))


def shell(surface, outline, thick, place, **more):
    """One slate: a thin plate on z 0 with its edges dressed at a slant, as a slater's knife leaves them. Its back,
    which lies on the boards, is left open."""
    n, bite = len(outline), .0028
    inner = []
    for i, p in enumerate(outline):
        a, b = (V(p) - V(outline[i - 1])).normalized(), (V(outline[(i + 1) % n]) - V(p)).normalized()
        na, nb = V((-a.y, a.x)), V((-b.y, b.x))
        inner.append(V(p) + (na + nb) * bite / max(.4, 1 + na.dot(nb)))
    points = [(x, y, 0) for x, y in outline] + [(x, y, thick) for x, y in inner]
    faces = [tuple(range(n, 2 * n))] + [(q, (q + 1) % n, (q + 1) % n + n, q + n) for q in range(n)]
    return finish(raw(points, faces), surface, place, edge=0, **more)


def slab(surface, outline, thick, place=None, edge=.002, rounds=1, **more):
    """A thin flat piece lying on z 0: laths and sheets."""
    n = len(outline)
    points = [(x, y, z) for z in (0, thick) for x, y in outline]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(q, (q + 1) % n, (q + 1) % n + n, q + n) for q in range(n)]
    return finish(raw(points, faces), surface, place, edge, rounds, **more)


def clip(line, a, b, c):
    """Keeps the side where a x + b y <= c."""
    out = []
    for i, p in enumerate(line):
        q = line[i - 1]
        dp, dq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if (dp <= 0) != (dq <= 0):
            t = dq / (dq - dp)
            out.append((q[0] + (p[0] - q[0]) * t, q[1] + (p[1] - q[1]) * t))
        if dp <= 0:
            out.append(p)
    return out


def peg(place, out, radius=.011):
    """The end of an oak pin that holds a joint, cut off a little proud."""
    kit._repeat(("peg", radius), lambda: lathe("oak_dark", [(radius, -.003), (radius, .0045), (0, .0075)], sides=7), at(place, towards(out)))


def squared(surface, profile, place=(0, 0, 0), edge=.003, rounds=1):
    """Like lathe, with a square plan: (half width, height)."""
    return lathe(surface, [(r * math.sqrt(2), z) for r, z in profile], place, QUARTER, sides=4, edge=edge, rounds=rounds)


def twisted(surface, a, b, wide, turns):
    long, turn = (V(b) - V(a)).length, towards(V(b) - V(a))
    n = max(6, round(turns * 8))
    rings = []
    for i in range(n + 1):
        q = 2 * pi * turns * i / n
        rings.append([(x * math.cos(q) - y * math.sin(q), x * math.sin(q) + y * math.cos(q), long * i / n) for x, y in rect(wide, wide)])
    return loft(surface, rings, place=at(a, turn), edge=0, grain=2)


def brace(foot, side, below, reach, wide=.10, thick=.075, R=1.05):
    """Half a pointed arch from a post's face up to the underside of a beam. foot: the point on the face where its
    middle line leaves; side: level direction away from the post; below: height of the beam's underside."""
    foot, side = V(foot), V(side)
    a0 = .22
    cu, cz = R * math.cos(a0), foot.z - R * math.sin(a0)
    rise = below - foot.z
    across = side.cross(V((0, 0, 1)))
    fibres = [(R + x, y) for x, y in eight(wide, thick, .0035)]
    inside = [(R + x, y) for x, y in eight(wide, thick, .015)]
    rings, n = [], 8
    ends = [0, .10, .16] + [.16 + .68 * i / n for i in range(1, n)] + [.84, .90, 1]
    for t in ends:
        k = 0 if t <= .10 or t >= .90 else 1
        ring = []
        for (r0, y0), (r1, y1) in zip(fibres, inside):
            r, y = r0 + (r1 - r0) * k, y0 + (y1 - y0) * k
            first = math.acos(min(1, cu / r)) * (1 if r >= cu else 0)
            last = math.asin((below - cz) / r)
            q = first + (last - first) * t
            ring.append(V((foot.x, foot.y, 0)) + side * (cu - r * math.cos(q)) + across * y + V((0, 0, cz + r * math.sin(q))))
        rings.append(ring)
    loft("oak", rings, edge=0, grain=2)
    top = math.asin((below - cz) / R)
    for q in (a0 + .075, top - .055):
        for s in (-1, 1):
            peg(V((foot.x, foot.y, cz + R * math.sin(q))) + side * (cu - R * math.cos(q)) + across * s * thick / 2, across * s)


def bolt(place, turn=None, size=.03, surface="iron_forged", washer=True):
    """A square nail with a rose head: four hammered faces. The smith's way to fix nearly everything here."""
    kit._repeat(("rose", size, surface), lambda: lathe(surface, [(size * .70, 0), (size * .72, size * .10), (size * .40, size * .32), (0, size * .42)], (0, 0, 0), QUARTER, sides=4, edge=0),
                at(place, turn) @ turned(0, 0, dice().uniform(-.2, .2)))


def smooth(t):
    return t * t * (3 - 2 * t)


def forged(points, across, wide, thick, surface="iron_forged", edge=.0012, **more):
    """A flat bar on edge or flat, bent in the plane square to `across`. wide (along `across`) and thick are numbers or
    go along the bar: f(0..1)."""
    points, across = [V(p) for p in points], V(across).normalized()
    run = [0]
    for a, b in zip(points, points[1:]):
        run.append(run[-1] + (b - a).length)
    rings = []
    for i, p in enumerate(points):
        way = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        n = way.cross(across).normalized()
        w = (wide(run[i] / run[-1]) if callable(wide) else wide) / 2
        h = (thick(run[i] / run[-1]) if callable(thick) else thick) / 2
        rings.append([p + across * a * w + n * b * h for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return loft(surface, rings, edge=edge, grain=2, **more)


def curl(p, way, size, turns=1.25, hand=1, steps=26):
    """Points of a scroll in x, y: leaves p in the direction `way` (an angle) and rolls up. hand 1 turns left."""
    x, y = p
    line, each = [], 2 * pi * turns / steps
    for i in range(steps):
        r = size * (1 - .80 * (i + .5) / steps)
        way += hand * each / 2
        x, y = x + r * each * math.cos(way), y + r * each * math.sin(way)
        way += hand * each / 2
        line.append((x, y))
    return line


def drawn(wide, flare=1.5, share=.10):
    """The width of a bar whose two ends are hammered a little wider."""
    return lambda t: wide * (1 + (flare - 1) * (1 - smooth(min(1, min(t, 1 - t) / share))))


def thin_end(thick):
    """Thinner towards the eye of a scroll, with a small bead at its very end."""
    return lambda t: thick * (1 - .45 * smooth(max(0, (t - .4) / .6)) + (.9 if t > .985 else 0))


def band(place, way, across, wide, thick, long=.018, more=.0045):
    """A collar shrunk round bars: wide along `across`, thick square to it, `long` along the bar."""
    z, x = V(way).normalized(), V(across).normalized()
    turn = Matrix((x, z.cross(x), z)).transposed().to_4x4()
    box("iron_forged", (wide + 2 * more, thick + 2 * more, long), place, turn, edge=.002 if wide > .022 else 0)


def key(place, way, thick_way, long=.075, wide=.020, thick=.008):
    """A forged wedge driven through a slot, thinner towards `way`."""
    z, x = V(way).normalized(), V(thick_way).normalized()
    y = z.cross(x)
    rings = [[(a * w / 2, b * thick / 2, q * long) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for q, w in ((-.5, wide * 1.15), (-.42, wide * 1.15), (.5, wide * .6))]
    loft("iron_forged", rings, place=at(place, Matrix((y, -x, z)).transposed().to_4x4()), edge=.001)


def carved_end(h):
    """The lower side of a beam's end: a nose, a small step, then an ogee. (back from the end, up from below)"""
    line = [(0, h), (0, h * .60), (h * .07, h * .53), (h * .13, h * .53)]
    line += [(h * (.13 + .92 * t), h * (.08 + .45 * (.5 + .5 * math.cos(pi * t)))) for t in (i / 7 for i in range(1, 8))]
    return line + [(h * 1.12, h * .08), (h * 1.18, 0)]


def carved(a, b, wide, high, ends=(True, True), surface="oak", edge=.005):
    """A level beam from a to b (its middle line) whose free ends are carved."""
    a, b = V(a), V(b)
    x = (b - a).normalized()
    long, end = (b - a).length, carved_end(high)
    line = [(long - p, q) for p, q in end] if ends[1] else [(long, high), (long, 0)]
    line += [(p, q) for p, q in reversed(end)] if ends[0] else [(0, 0), (0, high)]
    turn = Matrix((x, UP, x.cross(UP))).transposed().to_4x4()
    plate(surface, line[::-1], wide, a - UP * high / 2, turn, edge=edge, grain=0)
    for p, way, there in ((a, -x, ends[0]), (b, x, ends[1])):
        if there:
            end_grain(p + UP * high * .30, Matrix((UP.cross(way), UP, way)).transposed().to_4x4(), wide - 2.4 * edge, high * .40 - 2.4 * edge, 2)


# ------------------------------------------------------------------------------------------------ frame

def side_x(y):
    """Middle of the side beams: the north posts stand further out than the south posts."""
    return PX + (NX - PX) * (y - PS) / (PN - PS)


POSTS = [(-PX, PS), (PX, PS), (-NX, PN), (NX, PN)]


def posts():
    head = [(4.700, .160, .004), (4.712, .150, .006), (4.722, .118, .008), (4.752, .114, .008), (4.764, .122, .008), (4.776, .150, .010), (4.786, .164, .010), (4.806, .164, .010),
            (4.816, .150, .012), (4.830, .128, .018), (4.862, .092, .019), (4.900, .060, .015), (4.935, .040, .011), (4.945, .052, .014), (4.960, .058, .016), (4.980, .040, .011), (4.992, .014, .004)]
    for x, y in POSTS:
        shaft = [(.30, .160, .0035)]
        for a, b in ((.86, 2.46), (2.60, 3.46)):                    # long chamfers that run out flat
            shaft += [(a, .160, .0035), (a + .07, .160, .0075), (a + .16, .160, .0165), (a + .24, .160, .020), (b - .24, .160, .020), (b - .16, .160, .0165), (b - .07, .160, .0075), (b, .160, .0035)]
        # where hands and shoulders pass, the corners are rubbed away further
        i = shaft.index((2.46 - .24, .160, .020))
        shaft[i:i] = [(z, .160, .020 + e) for z, e in ((1.16, .006), (1.27, .0075), (1.38, .010), (1.49, .005), (1.60, .001))]
        seats = [(0, 9, .29, .86), (0, 9, 3.50, 3.78), (0, 9, 4.42, 4.68)]        # straps, beams
        if x > 0:
            seats += [(2, 3, 1.22, 2.08)] if y < 0 else [(3, 3, 1.62, 2.10), (3, 3, .54, .68)]      # cage, tool rack

        def still(z, f):
            free = [min(1, max(0, a - z, z - b) / .05) for g, h, a, b in seats if h == 9 or g == f]
            return min(free) * min(1, max(0, (4.70 - z) / .02))
        s = 1 if x > 0 else -1
        out_, back = (0, 2) if s > 0 else (2, 0)
        ns = 3 if y < 0 else 1          # the side that looks away from the furnace, south or north
        cracks = [(ns, .22 * s, 2.72 + .1 * s, 4.40, .0036), (out_, -.30, 3.80, 4.69, .0030), (ns, -.45 * s, 4.05, 4.68, .0022), (4 - ns, .12, 1.72, 2.95, .0026), (out_, .35, 1.02 + .2 * s, 1.95, .0024)]
        hewn("oak", [(z, w, w, c) for z, w, c in shaft + head], at((x, y, 0)), still, cracks)
        for q in (-.022, .022):         # pins of the tie beams
            for f in (-1, 1):
                peg((x + q, y + f * .08, TIE - .08 - q), (0, f, 0), .010)
        # plinth of dressed stone with a hollow moulding
        hollow = [(.150 + .038 * (1 - math.sin(t)), .165 + .075 * (1 - math.cos(t))) for t in (pi / 2 * i / 6 for i in range(7))]
        squared("stone_cut", [(0, 0), (.215, 0), (.215, .135), (.200, .152), (.188, .152)] + hollow + [(.150, .262), (.142, .270), (.120, .300), (0, .300)], (x, y, 0), .005)
        # two straps come out of the stone; collars with wedges hold them to the oak
        s = 1 if x > 0 else -1
        for f in (-1, 1):
            leaf = [(-.021, .285), (.021, .285), (.021, .690), (.032, .715), (.030, .745), (.012, .785), (0, .812), (-.012, .785), (-.030, .745), (-.032, .715), (-.021, .690)]
            plate("iron_forged", leaf, .008, (x + f * .084, y, 0), YZ, edge=.0018)
            for z in (.455, .535, .728):
                bolt((x + f * .088, y, z), towards((f, 0, 0)), .020)
        for z in (.360, .625):
            tube_ = [(.0905, z - .018), (.0975, z - .016), (.0975, z + .016), (.0905, z + .018)]
            squared("iron_forged", tube_ + [(.0800, z + .018), (.0800, z - .018), (.0905, z - .018)], (x, y, 0), .0015)
            # the ends of the collar lie over each other on the outer side, a wedge goes through both
            for f in (-1, 1):
                box("iron_forged", (.010, .012, .040), (x + s * .1015, y + f * .020, z), edge=.002)
            key((x + s * .1035, y, z), (0, 1, 0), (1, 0, 0), .080, .018, .008)


def tusk(face, out, wide=.052, high=.10, long=.085):
    """The end of a tenon that comes through a post, held by an oak wedge."""
    face, out = V(face), V(out).normalized()
    side = UP.cross(out)
    turn = Matrix((out, side, UP)).transposed().to_4x4()
    box("oak", (long, wide, high), face + out * long / 2, turn, edge=.005, grain=0)
    end_grain(face + out * long, Matrix((UP.cross(out), UP, out)).transposed().to_4x4(), wide - .012, high - .012)
    rings = [[(.0135 + a, b * .011, z) for a, b in ((0, -1), (w, -1), (w, 1), (0, 1))] for z, w in ((-.085, .020), (.088, .036), (.095, .034))]
    loft("oak_dark", rings, place=at(face, turn), edge=.0015, grain=2)


def beams():
    low, mid = BED - .16, BED - .08
    # below the platform: south, north and the two sides
    for y, half in ((PS, PX), (PN, NX)):
        e = half - .08
        lies = lambda z, f: min(1, max(0, z - .72, 0) / .05, max(0, 2 * e - .72 - z) / .05) if f in (1, 3) else 1
        hewn_beam((-e, y, mid), (e, y, mid), .12, .16, ((.80, 2 * e - .80),), .016, lies, [(0, .3, .10, .95, .0030), (2, -.3, 1.3, 2.3, .0026), (2, .35, .06, .60, .0022)])
        for x in (-half, half):
            s = math.copysign(1, x)
            for q in (-.03, .03):
                for f in (-1, 1):
                    peg((x + q, y + f * .08, mid + q), (0, f, 0))
            brace((s * e, y, 2.92), (-s, 0, 0), low, .7)
        # above: the ties that carry the roof, their tenons come through the posts
        hewn_beam((-e, y, TIE - .08), (e, y, TIE - .08), .12, .16, ((.44, 2 * e - .44),), .016, lies, [(2, .25, .05, .80, .0030), (0, -.2, 1.5, 2.6, .0030)])
        for s in (-1, 1):
            tusk((s * (half + .08), y, TIE - .08), (s, 0, 0))
            brace((s * e, y, 3.98), (-s, 0, 0), TIE - .16, .3, .085, .06, .75)
    for s in (-1, 1):
        a, b = V((s * PX, PS, 0)), V((s * NX, PN, 0))
        d = (b - a).normalized()
        a, b = a + d * .0805, b - d * .0805
        long = (b - a).length
        lies = lambda z, f: min(1, max(0, z - .72, 0) / .05, max(0, long - .72 - z) / .05) if f in (1, 3) else 1
        hewn_beam(a + UP * mid, b + UP * mid, .12, .16, ((.80, long - .80),), .016, lies, [(0, .2, .08, .90, .0030), (2, -.25, 1.6, long - .06, .0030)])
        for p, w in ((a, 1), (b, -1)):
            for f in (-1, 1):
                for q in (-.025, .025):
                    peg(p - d * w * .08 + V((f * .08, q, mid - q)), (f, 0, 0))
            brace(p + UP * 2.92, d * w, low, .7)


def roof_timbers():
    """The long plates on the ties, the short ones that make room for the hoist gable, and its ridge."""
    z = TIE + .06                   # let 1 cm into the ties, 14 cm high
    for s in (-1, 1):
        x = s * 1.30
        carved((x, PS - .17, z), (x, 1.27, z), .11, .14)
        for y in (PS, PN):
            peg((x + s * .055, y, z - .01), (s, 0, 0))
        # a lead cap on the end that stands out in the rain
        slab(LEAD, [(-.062, -.175), (.062, -.175), (.062, .30), (-.062, .30)], .003, at((x, PS, z + .070)), edge=0)
        for f in (-1, 1):
            slab(LEAD, [(-.175, -.018), (.30, -.018), (.30, 0), (-.175, 0)], .003, at((x + f * .0555 - (0 if f > 0 else .003), PS, z + .072), YZ), edge=0)
        x = s * .65
        carved((x, PS - .13, z), (x, -.955, z), .09, .14, (True, False))
        peg((x + s * .045, PS, z - .01), (s, 0, 0))
        timber("oak", (s * .695, -1.45, z), (s * 1.245, -1.45, z), .10, .14, ((.04, .51),), .012)
        for q in (-.02, .02):
            peg((s * 1.355, -1.45 + q, z + q), (s, 0, 0), .009)
            peg((s * .605, -1.45 + q, z + q), (-s, 0, 0), .009)
            peg((s * 1.355, -1.0 + q, z + q), (s, 0, 0), .009)
            peg((s * 1.355, 1.15 + q, z + q), (s, 0, 0), .009)
    timber("oak", (-1.245, -1.0, z), (1.245, -1.0, z), .09, .14, ((.06, .50), (.70, 1.79), (1.99, 2.43)), .012)
    timber("oak", (-1.245, 1.15, z), (1.245, 1.15, z), .10, .14, ((.06, 2.43),), .012)


# ------------------------------------------------------------------------------------------------ platform

SOUTH_JOISTS = (-.95, -.455, .585)
EAST_JOISTS = (-1.68, -1.12, -.44, .22, .845)
ROWS = (FRONT, -2.09, HOLE_Y[0], -1.7425, -1.585, -1.4275, HOLE_Y[1], -1.165)


def joists():
    """Joists with carved ends stand out over the beams and carry the floor, a dragon beam goes to each corner."""
    z = BED - .055
    carved((WEST - .035, -1.205, z), (1.03, -1.205, z), .085, .11, (True, False))
    carved((1.07, PS + .055, z), (1.07, PN - .055, z), .08, .11, (False, False))
    for x in SOUTH_JOISTS:
        carved((x, FRONT - .035, z), (x, -1.245, z), .085, .11, (True, False))
    for y in EAST_JOISTS:
        carved((1.11, y, z), (EAST + .035, y, z), .085, .11, (False, True))
    for corner in (V((WEST + .03, FRONT + .03, z)), V((EAST - .03, FRONT + .03, z))):
        post = V((math.copysign(PX, corner.x), PS, z))
        d = (corner - post).normalized()
        carved(post + d * .09, corner, .085, .11, (False, True))
        for f in (-1, 1):           # a small half arch carries it from the post's corner
            side = V((-d.y, d.x, 0))
        way = post + d * .098
        forged([way + V((0, 0, -.43)), way + V((0, 0, -.30))] + [way + d * .30 * (1 - math.cos(t)) + V((0, 0, -.30 + .243 * math.sin(t))) for t in (pi / 2 * i / 10 for i in range(1, 11))] + [way + d * .38 + V((0, 0, -.057))],
               side, drawn(.036, 1.4, .12), .010)
        line = [(.12, -.19)] + curl((.12, -.19), math.radians(215), .052, 1.35, 1)
        line = [(.215, -.092)] + line
        forged([way + d * p + UP * q for p, q in line], side, .026, thin_end(.008))
        bolt(way + V((0, 0, -.40)) + d * .004, towards(d), .022)
        band(way + d * .195 + UP * -.098, V((d.x, d.y, .75)), side, .036, .020)
        bolt(way + d * .345 + V((0, 0, -.063)), towards((0, 0, -1)), .018)


def plank(x0, x1, y0, y1, along):
    """One plank with a gap to its neighbours. Where a post comes through it is notched or parted."""
    g, h = .0015, .083
    for px, py in POSTS:
        a, b, c, d = px - h, px + h, py - h, py + h
        if x0 < b and x1 > a and y0 < d and y1 > c:
            if along == "x":
                if y0 >= c and y1 <= d:
                    plank(x0, a - g, y0, y1, along), plank(b + g, x1, y0, y1, along)
                    return
                lo, hi = max(x0 + g, a), min(x1 - g, b)
                if c > y0:
                    line = [(x0 + g, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 - g), (hi, y1 - g), (hi, c), (lo, c), (lo, y1 - g), (x0 + g, y1 - g)]
                else:
                    line = [(x0 + g, y0 + g), (lo, y0 + g), (lo, d), (hi, d), (hi, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 - g), (x0 + g, y1 - g)]
            else:
                if x0 >= a and x1 <= b:
                    plank(x0, x1, y0, c - g, along), plank(x0, x1, d + g, y1, along)
                    return
                lo, hi = max(y0 + g, c), min(y1 - g, d)
                if a > x0:
                    line = [(x0 + g, y0 + g), (x1 - g, y0 + g), (x1 - g, lo), (a, lo), (a, hi), (x1 - g, hi), (x1 - g, y1 - g), (x0 + g, y1 - g)]
                else:
                    line = [(x0 + g, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 - g), (x0 + g, y1 - g), (x0 + g, hi), (b, hi), (b, lo), (x0 + g, lo)]
            break
    else:
        line = [(x0 + g, y0 + g), (x1 - g, y0 + g), (x1 - g, y1 - g), (x0 + g, y1 - g)]
    thick = PLANK - .001 + dice().uniform(-.0015, .0015)
    plate("oak", line, thick, (0, 0, BED + thick / 2), edge=.0045, grain=0 if along == "x" else 1)


def nailed(x, y):
    for px, py in POSTS:
        if abs(x - px) < .11 and abs(y - py) < .11:
            return
    bolt((x, y, FLOOR - .001), None, .016)


def floor():
    joists()
    cuts = ((-.95, .585), (-.455,), None, None, None, None, (-.95, .585))
    for i, (y0, y1) in enumerate(zip(ROWS, ROWS[1:])):
        if cuts[i] is None:
            runs = [(WEST, HOLE[0] - .010), (HOLE[1] + .010, 1.02)]
        else:
            stops = (WEST, *cuts[i], 1.02)
            runs = list(zip(stops, stops[1:]))
        for a, b in runs:
            plank(a, b, y0, y1, "x")
            for x in (WEST + .06, *SOUTH_JOISTS, .99) if i < 6 else (WEST + .06, -1.3, -.95, -.455, .06, .585, .99):
                for f in ((-1, 1) if x in cuts[i] else (0,)) if cuts[i] else (0,):
                    q = min(b - .03, max(a + .03, x + f * .028)) if abs(x - a) < .09 or abs(x - b) < .09 else x
                    if a < q < b:
                        for y in (y0 + .035, y1 - .035):
                            nailed(q, y)
    n = 6
    for i in range(n):
        x0, x1 = 1.02 + (EAST - 1.02) * i / n, 1.02 + (EAST - 1.02) * (i + 1) / n
        cut = EAST_JOISTS[1 + (i * 2) % 3]
        for a, b in ((FRONT, cut), (cut, .92)):
            plank(x0, x1, a, b, "y")
            for y in (PS, *EAST_JOISTS):
                q = min(b - .03, max(a + .03, y)) if min(abs(y - a), abs(y - b)) < .05 else y
                if a < q < b:
                    for x in (x0 + .035, x1 - .035):
                        nailed(x, q)
    # iron kerb round the opening, its corners lapped and nailed
    (a, b), (c, d) = HOLE, HOLE_Y
    for s, x in ((-1, a), (1, b)):
        box("iron_forged", (.008, d - c + .010, .100), (x + s * .004, (c + d) / 2, FLOOR + .004), edge=.002)
        for y in (c + .05, (c + d) / 2, d - .05):
            bolt((x, y, FLOOR - .024), towards((-s, 0, 0)), .016)
    for s, y in ((-1, c), (1, d)):
        box("iron_forged", (b - a + .010, .008, .100), ((a + b) / 2, y + s * .004, FLOOR + .004), edge=.002)
        for x in (a + .10, (a + b) / 2, b - .10):
            bolt((x, y, FLOOR - .024), towards((0, -s, 0)), .016)


def stanchion(x, y, high):
    """Forged square bar: a spread foot, a twist in the middle, a drawn neck under the hand rail."""
    lathe("iron_forged", [(0, 0), (.038, 0), (.036, .006), (.018, .014), (.0145, .030), (0, .030)], (x, y, FLOOR), QUARTER, sides=4, edge=.001)
    for a, b in ((-1, -1), (1, 1)):
        bolt((x + a * .020, y - b * .020, FLOOR + .0065), None, .011)
    rod_ = .019
    loft("iron_forged", [[(p, q, z) for p, q in rect(rod_, rod_)] for z in (.02, high * .42)], place=at((x, y, FLOOR)), edge=0, grain=2)
    twisted("iron_forged", (x, y, FLOOR + high * .42), (x, y, FLOOR + high * .66), rod_, .5)
    loft("iron_forged", [[(p, q, z) for p, q in rect(w, w)] for z, w in ((high * .66, rod_), (high - .10, rod_), (high - .055, rod_ * .8), (high - .046, .030), (high - .040, .030))], place=at((x, y, FLOOR)), edge=0, grain=2)
    for z in (high * .42, high * .66):
        band((x, y, FLOOR + z), UP, (1, 0, 0), rod_, rod_, .014, .0035)


def gate_post(x, y, high=1.05):
    """The post beside the ladder: a stouter bar on a nailed foot, a twist, a pointed knob above the hand rail."""
    w = .030
    lathe("iron_forged", [(0, 0), (.058, 0), (.056, .007), (.030, .016), (.0225, .042), (0, .042)], (x, y, FLOOR), QUARTER, sides=4, edge=.0012)
    for a in (-1, 1):
        for b in (-1, 1):
            bolt((x + a * .030, y + b * .030, FLOOR + .0105), None, .013)
    rings = [(z, w * k) for z, k in ((.03, 1), (.40, 1), (.70, 1), (high + .004, 1), (high + .012, .66), (high + .024, .62), (high + .034, 1.12), (high + .050, 1.16), (high + .062, .86), (high + .098, .10))]
    loft("iron_forged", [[(p, q, z) for p, q in rect(k, k)] for z, k in rings[:2]], place=at((x, y, FLOOR)), edge=0, grain=2)
    loft("iron_forged", [[(p, q, z) for p, q in rect(k, k)] for z, k in rings[2:]], place=at((x, y, FLOOR)), edge=0, grain=2)
    twisted("iron_forged", (x, y, FLOOR + .40), (x, y, FLOOR + .70), w, .5)
    for z in (.40, .70):
        band((x, y, FLOOR + z), UP, (1, 0, 0), w, w, .018, .004)


def hanging(a, b, sag, link=.046, wire=.0042):
    """A chain that hangs between two points."""
    a, b = V(a), V(b)
    spot = lambda t: a.lerp(b, t) - UP * sag * 4 * t * (1 - t)
    fine = [spot(i / 60) for i in range(61)]
    run = [0]
    for p, q in zip(fine, fine[1:]):
        run.append(run[-1] + (q - p).length)
    n = max(2, round(run[-1] / (link * .74)))
    w, h = link * .27, link * .23
    oval = [(w * math.cos(t), 0, h + w * math.sin(t)) for t in (pi * i / 4 for i in range(5))]
    oval += [(-x, 0, -z) for x, _, z in oval]
    for i in range(n):
        s = run[-1] * (i + .5) / n
        k = next(k for k in range(1, 61) if run[k] >= s)
        kit._repeat(("hanging link", link, wire), lambda: sweep("iron_forged", oval, rect(wire * 1.8, wire * 1.8), closed=True),
                    at(fine[k - 1].lerp(fine[k], (s - run[k - 1]) / (run[k] - run[k - 1])), towards(fine[k] - fine[k - 1]) @ turned(0, 0, pi / 2 * (i % 2) + .3)))


def gate(x):
    """The way in from the ladder: end posts, and a chain with a hook that the last one up closes behind him."""
    z = FLOOR + .93
    for s in (-1, 1):
        y = LADDER_Y + s * GATE
        gate_post(x, y)
        band((x, y, z), UP, (1, 0, 0), .030, .030, .022, .004)
        ring = [(.013 * math.cos(t), 0, .013 * math.sin(t)) for t in (2 * pi * i / 10 for i in range(10))]
        sweep("iron_forged", ring, .0036, (x - .031, y, z), closed=True, round_=-1)
    a, b = V((x - .034, LADDER_Y - GATE, z - .012)), V((x - .034, LADDER_Y + GATE, z - .012))
    hanging(a, b + V((0, -.066, -.030)), .15)
    # the hook: its eye holds the last link, its bill goes through the ring
    eye = b + V((0, -.062, -.024))
    d = (b - eye).normalized()
    up = V((1, 0, 0)).cross(d)
    sweep("iron_forged", [eye + d * .010 * math.cos(t) + up * .010 * math.sin(t) for t in (2 * pi * i / 10 for i in range(10))], .0034, closed=True, round_=-1)
    line = [(.010, 0), (.034, 0)] + [(.046 + .015 * math.cos(t), .013 + .015 * math.sin(t)) for t in (math.radians(-110 + 215 * i / 8) for i in range(9))] + [(.034, .030)]
    sweep("iron_forged", [eye + d * p + up * q for p, q in line], .0040, round_=-1)


def railing_run(points, high=1.05, first=True, last=True, gates=(False, False)):
    """Forged bars that meet in small pointed arches between stanchions, under a plain oak hand rail."""
    top = high - .150
    for i, p in enumerate(points):
        if (i or first) and (i < len(points) - 1 or last):
            stanchion(*p, high)
    for a, b in zip(points, points[1:]):
        a, b = V((*a, FLOOR)), V((*b, FLOOR))
        d, long = (b - a).normalized(), (b - a).length
        side = UP.cross(d)
        n = max(2, round((long - .02) / .118))
        w = long / n
        for z, h, th in ((.085, .009, .024), (top + .042, .009, .024)):     # flat bars through the stanchions
            forged([a + d * .008 + UP * z, b - d * .008 + UP * z], side, th, h, edge=.001)
        tall = tip(w, 0, 1.0)
        spring = top + .036 - tall - .004
        for k in range(1, n):
            p = a + d * w * k
            loft("iron_forged", [[p + d * x + side * y + UP * z for x, y in rect(.0095, .0095)] for z in (.0895, spring + .015)], edge=0, grain=2)
            band(p + UP * (spring - .012), UP, d, .0135, .0095, .014, .0025)
        for k in range(n):
            p = a + d * w * (k + .5)
            q = .004 if n > 2 else 0
            line = [(-w / 2 + q, spring - .02)] + pointed(w - 2 * q, spring, 4, 1.0) + [(w / 2 - q, spring - .02)]
            forged([p + d * x + UP * z for x, z in line], side, .0085, .007, edge=0)
    # hand rail: oak, flat below, round above, joined at each corner
    line = [(-.028, -.018), (.028, -.018), (.031, -.008), (.027, .010), (.014, .019), (-.014, .019), (-.027, .010), (-.031, -.008)]
    whole = [points[0]]
    for i in range(1, len(points) - 1):
        a, b, c = (V(points[j]) for j in (i - 1, i, i + 1))
        if abs((b - a).normalized().cross((c - b).normalized())) > .05:
            whole.append(points[i])
    whole.append(points[-1])
    for i, (a, b) in enumerate(zip(whole, whole[1:])):
        a, b = V((*a, FLOOR + high - .020)), V((*b, FLOOR + high - .020))
        d = (b - a).normalized()
        side = UP.cross(d)
        cut_a, cut_b = 0, 0
        for end, other in ((0, whole[i - 1] if i else None), (1, whole[i + 2] if i + 2 < len(whole) else None)):
            if other is not None:       # a mitre
                o = V((*other, a.z)) - (a if end == 0 else b)
                turn_ = side.dot(o.normalized())
                if end == 0:
                    cut_a = turn_
                else:
                    cut_b = -turn_
        ea = 0 if i else -.013 if gates[0] else .045       # beside the ladder the rail is let into the post
        eb = 0 if i + 2 < len(whole) else -.013 if gates[1] else .045
        rings = [[a - d * ea + d * (x * cut_a) + side * x + UP * z for x, z in line], [b + d * eb + d * (x * cut_b) + side * x + UP * z for x, z in line]]
        loft("oak", rings, edge=0, grain=0 if abs(d.x) > .5 else 1)


def railing():
    x, y = EAST - .045, FRONT + .045
    w = WEST + .045
    railing_run([(w, -1.205), (w, -1.72), (w, y), (-.95, y), (-HOIST, y)], last=False, gates=(False, True))
    railing_run([(HOIST, y), (1.07, y), (x, y), (x, LADDER_Y - GATE)], first=False, last=False, gates=(True, True))
    hoist_gate(y)
    railing_run([(x, LADDER_Y + GATE), (x, -.41), (x, .22), (x, .872)], first=False, gates=(True, False))
    gate(x)
    # lower where the plates of the roof pass over them, let into the corner posts
    railing_run([(x, .872), (1.07, .872)], .80, first=False, gates=(True, False))
    railing_run([(w, -1.205), (-1.22, -1.205), (-.62, -1.205)], .80, first=False, gates=(True, False))


HOIST = .50                           # half of the opening under the hoist


def hoist_gate(y):
    """A leaf in the railing under the hoist: it swings inwards, so that a load can be drawn onto the floor."""
    for s in (-1, 1):
        gate_post(s * HOIST, y)
    a = HOIST - .045
    railing_run([(-a, y), (0, y), (a, y)], .985, gates=(True, True))
    for z in (.11, .84):                # hinges: an eye round the post, a strap on the leaf
        band((-HOIST, y, FLOOR + z), UP, (1, 0, 0), .030, .030, .030, .005)
        forged([(-HOIST + .018, y - .013, FLOOR + z), (-HOIST + .16, y - .013, FLOOR + z)], (0, 0, 1), drawn(.022, 1.5, .3), .005)
    # the latch falls into a hook on the other post
    z = FLOOR + .70
    forged([(a - .10, y - .016, z), (HOIST + .030, y - .016, z)], (0, 0, 1), .018, .006)
    bolt((a, y - .020, z), towards((0, -1, 0)), .014)
    forged([(HOIST - .004, y - .016, z - .030), (HOIST - .004, y - .032, z - .022), (HOIST - .004, y - .034, z + .022)], (1, 0, 0), .014, .005)


LADDER_Y, GATE = -1.40, .345          # middle of the ladder, half of the opening in the railing


def ladder():
    """Oak stringers with forged rungs. The rungs end at the floor, the stringers go on as hand holds."""
    yc, half = LADDER_Y, .210
    reach, top = .425 / FLOOR, FLOOR + 1.02
    lean = lambda z: EAST + .060 + (FLOOR - z) * reach
    lo, hi = V((lean(0), 0, .0125)), V((lean(top), 0, top))
    d = (hi - lo).normalized()
    turn = Matrix((V((0, 1, 0)), d.cross(V((0, 1, 0))), d)).transposed().to_4x4()
    long = (hi - lo).length
    step = FLOOR / d.z                                          # where the floor is, along the stringer
    for s in (-1, 1):
        a = lo + V((0, yc + s * half, 0))
        # above the floor slimmer and round, as thick as a hand likes it, with a bead at the end
        rings = [(0, .040, .076, .003), (.16, .040, .076, .003), (.19, .040, .076, .009), (step - .16, .040, .076, .009), (step - .12, .040, .076, .003),
                 (step + .08, .040, .076, .003), (step + .13, .038, .060, .012), (long - .30, .037, .056, .013), (long - .055, .036, .054, .012), (long - .045, .030, .046, .009),
                 (long - .034, .030, .046, .009), (long - .024, .042, .060, .013), (long - .010, .038, .054, .014), (long, .018, .030, .007)]
        loft("oak", [[(x, y, z) for x, y in eight(w, h, c)] for z, w, h, c in rings], place=at(a, turn), edge=0, grain=2)
        with placed(a, turn):       # shoe: a strap bent round the end
            forged([(-.0225, 0, .15), (-.0225, 0, .004), (-.018, 0, -.003), (.018, 0, -.003), (.0225, 0, .004), (.0225, 0, .15)], (0, 1, 0), lambda t: .050 - .022 * abs(2 * t - 1) ** 8, .005)
            for f in (-1, 1):
                for z in (.05, .115):
                    bolt((f * .025, 0, z), towards((f, 0, 0)), .014)
        # one strap goes round the stringer; its two tails are twisted flat and nailed to the floor
        y, z = yc + s * half, FLOOR + .026
        out_ = lean(z) + .0385 + .0035
        w = .020 + .0035
        rings = []
        path = [(EAST - .235, -1, 0), (EAST - .110, -1, 0), (EAST - .085, -1, .25), (EAST - .060, -1, .5), (EAST - .035, -1, .75), (EAST - .010, -1, 1), (out_ - .010, -1, 1), (out_ - .003, -.87, 1), (out_, -.55, 1)]
        path += [(x, -q, k) for x, q, k in path[::-1]]
        for i, (x, q, k) in enumerate(path):
            a_, b_ = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
            way = V((b_[0] - a_[0], (b_[1] - a_[1]) * w, 0)).normalized()
            level_ = UP.cross(way)
            v = k * pi / 2
            across = level_ * math.cos(v) + UP * math.sin(v)
            thick = way.cross(across)
            wide = .034 * (1.25 if i in (0, len(path) - 1) else 1)
            mid = V((x, y + q * w, FLOOR + .0035 + (.0175 + .004) * math.sin(v)))
            rings.append([mid + across * e * wide / 2 + thick * g * .0035 for e, g in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        loft("iron_forged", rings, edge=.001, grain=0)
        for f in (-1, 1):
            for x in (EAST - .205, EAST - .135):
                bolt((x, y + f * w, FLOOR + .007), None, .015)
        bolt((out_ + .0035, y, z), towards((1, 0, 0)), .017)
        # and a stay to the end post at the height of the hand
        zz = FLOOR + .74
        x0, x1, y0, y1 = EAST - .045, lean(zz), yc + s * (GATE - .015), yc + s * (half + .0215)
        forged([(x0 - .012, y0 - s * .004, zz), (x0 + .010, y0 - s * .004, zz), (x0 + .017, y0 - s * .009, zz), (x1 - .036, y1 + s * .007, zz), (x1 - .030, y1, zz), (x1 + .026, y1, zz)], UP, drawn(.026, 1.3, .15), .006)
        bolt((x1 + .006, y1 + s * .003, zz), towards((0, s, 0)), .015)
        bolt((x0 - .001, y0 - s * .007, zz), towards((0, -s, 0)), .013)
    for k in range(13):
        z = .30 + k * .2875
        x = lean(z)
        # rungs: forged bars, square in the stringers, their ends beaten flat over a plate; the tread a little worn
        worn = .0012 * (1 + math.sin(k * 1.9))
        loft("iron_forged", [[(p, q - o, y) for p, q in eight(w, h, c)] for y, w, h, c, o in ((-.236, .013, .013, .003, 0), (-.231, .020, .020, .003, 0), (-.192, .020, .020, .003, 0), (-.188, .029, .029, .008, 0), (-.180, .029, .029, .008, 0), (-.172, .022, .022, .006, 0),
                                                                                          (0, .024, .022 - worn, .007, worn), (.172, .022, .022, .006, 0), (.180, .029, .029, .008, 0), (.188, .029, .029, .008, 0), (.192, .020, .020, .003, 0), (.231, .020, .020, .003, 0), (.236, .013, .013, .003, 0))],
             place=at((x, yc, z), X90), edge=0, grain=2)
        for s in (-1, 1):
            box("iron_forged", (.032, .0025, .032), (x, yc + s * .2312, z), edge=0)


# ------------------------------------------------------------------------------------------------ roof

EZ, TOPD = 4.75, .47
MAIN, GABLE = 1.45, .80             # half widths at the eaves of the roof and of the hoist gable
APEX = MAIN - GABLE                 # the gable's ridge meets the roof this far from the stack's axis
VERGE = -2.13                       # southern edge of the gable's slates
SLOPE = math.atan(1.407)
C, S = math.cos(SLOPE), math.sin(SLOPE)
GAUGE, LONG, THICK, WIDE = .115, .177, .009, .178
TILT = THICK / GAUGE                # each slate lies on the one below, so all lean by this
TAIL = LONG * TILT
OVER = TAIL + THICK                 # top of a tail above the battens
BATTEN, RAFTER = .022, .085
LOW, HIGH = -BATTEN - RAFTER, -BATTEN


def far(eave, y, n):
    """Distance from the middle line of a point y up the slope and n above the battens."""
    return eave + (n - OVER) * S - y * C


def up(eave, d, n):
    """The other way round: how far up the slope that is."""
    return (eave + (n - OVER) * S - d) / C


def level(eave, d, n):
    """Its height."""
    return EZ + up(eave, d, n) * S + (n - OVER) * C


def stack(z):
    return .50 - .12 * (z - 4.8) / 1.65


@contextmanager
def face(eave, k, middle=AX):
    """x along the eaves, y up the slope, z out of it. k: south, east, north, west."""
    with placed((0, middle, 0), turned(0, 0, k * pi / 2)), placed((0, -eave + OVER * S, EZ - OVER * C), turned(SLOPE)):
        yield


def cut_line(line, limits):
    for a, b, c in limits:
        line = clip(line, a, b, c) if len(line) > 2 else []
    return line


def slating(eave, top, limits, x0, x1, odd=()):
    """Boards and slates. odd: {(row, place): "slipped" or "chipped"}. limits: what the face ends at, as a x + b y <= c; `top`: how far up the slope it goes."""
    courses = int(top / GAUGE) + 1
    lath = lambda y, high_, thick, less=.012: [finish(raw([(*p, -BATTEN) for p in q], [tuple(range(len(q) - 1, -1, -1))]), "oak", edge=0, grain=0) for q in (cut_line([(x0 - 1, y - high_ / 2), (x1 + 1, y - high_ / 2), (x1 + 1, y + high_ / 2), (x0 - 1, y + high_ / 2)], [(a, b, c - less) for a, b, c in limits]),) if len(q) > 2]
    y = .018                        # close boarding: from the platform one looks up at it
    while y < top - .02:
        w = min(.163, top - y)
        lath(y + w / 2, w - .003, BATTEN - .0015, .008)
        y += w
    for i in range(-1, courses):
        base, pointy = i * GAUGE, i in (3, 4, 8, 9)
        for j in range(int(x0 / WIDE) - 2, int(x1 / WIDE) + 3):
            m, w = (j + .5 * (i % 2)) * WIDE, WIDE / 2 - .0012
            low = dice().uniform(0, .005)      # split by hand: no two are quite as long
            if pointy:
                line = [(m - w, .046), (m - w * .62, .019), (m, 0), (m + w * .62, .019), (m + w, .046)]
            else:
                line = [(m - w, low + .010), (m - w + .010, low), (m + w - .012, low + dice().uniform(0, .002)), (m + w, low + .012)]
            slip = Matrix()
            if (i, j) in odd:
                if odd[i, j] == "slipped":          # its nail has rusted through
                    slip = at((0, -.036, 0)) @ at((m, LONG, 0)) @ turned(0, 0, .055) @ at((-m, -LONG, 0))
                else:                               # frost took a corner
                    line = [(m - w, low + .010), (m - w + .010, low), (m + .012, low), (m + .020, low + .014), (m + .037, low + .020), (m + .046, low + .037), (m + .064, low + .043), (m + w, low + .060)]
            line += [(m + w, LONG), (m - w, LONG)]
            if base < 0:
                line = clip(line, 0, -1, base)
            line = clip(line, 0, 1, top - base)
            line = cut_line(line, [(a, b, c - b * base) for a, b, c in limits])
            if len(line) < 3 or max(p[0] for p in line) - min(p[0] for p in line) < .006 or max(p[1] for p in line) - min(p[1] for p in line) < .006:
                continue
            shell("slate", line, THICK - .0008, at((0, base, TAIL + dice().uniform(0, .0012)), turned(-math.asin(TILT), dice().uniform(-.004, .004))) @ slip, grain=1)


def rafter(x, a, b, tail=False, wide=.060):
    """From a to b up the slope, its foot cut in a curve when it hangs over."""
    if tail:
        foot = [(.020, HIGH), (.020, HIGH - .030), (.032, HIGH - .034)]
        foot += [(.032 + .075 * math.sin(t), HIGH - .034 - (RAFTER - .034) * (1 - math.cos(t))) for t in (pi / 2 * i / 4 for i in range(1, 5))]
    else:
        foot = [(a[1], HIGH), (a[0], LOW)]
    plate("oak", foot + [(b[0], LOW), (b[1], HIGH)], wide, (x, 0, 0), YZ, edge=0, grain=0)


def capping(a, b, n1, n2, each=.24, wing=.080):
    """Hip or ridge pieces from a (low) to b: bent over the edge, a roll on top, each one lapping over the one below."""
    a, b, n1, n2 = V(a), V(b), V(n1), V(n2)
    long, t = (b - a).length, (b - a).normalized()
    w1, w2 = t.cross(n1).normalized(), t.cross(n2).normalized()
    w1, w2 = w1 * (1 if w1.dot(n2) < 0 else -1), w2 * (1 if w2.dot(n1) < 0 else -1)
    out = (n1 + n2).normalized()
    k = 1 / out.dot(n1)
    side = t.cross(out)
    side = side if side.dot(w2) > 0 else -side

    def ring(s, h, thick, wing_, roll):
        p = a + t * s
        q = [p + w1 * wing_ + n1 * (h + thick), p + out * k * (h + thick) + w1 * roll * 1.1]
        q += [p + out * (k * (h + thick) + roll * .55) + (side * -math.cos(v) + out * math.sin(v)) * roll for v in (pi * i / 4 for i in range(5))]
        q += [p + out * k * (h + thick) + w2 * roll * 1.1, p + w2 * wing_ + n2 * (h + thick), p + w2 * wing_ + n2 * h, p + out * k * h, p + w1 * wing_ + n1 * h]
        return q
    n = max(1, round(long / each))
    each = long / n
    for i in range(n):
        s, e = i * each, min(long, (i + 1) * each + .030)
        loft(LEAD, [ring(s, .008, .010, wing * 1.05, .022), ring(s + .024, .008, .0095, wing * 1.05, .021), ring(s + .026, .008, .0055, wing, .0175), ring(e, .001, .0055, wing * .96, .0155)], edge=0, grain=2)
        bolt(a + t * (s + .012) + out * (k * .018 + .022 * 1.5), towards(out), .018)


def normal(k):
    """Outer normal of a face looking south, east, north or west."""
    return turned(0, 0, k * pi / 2).to_3x3() @ V((0, -S, C))


def roof():
    top = up(MAIN, TOPD, .02)
    hip = lambda s: (s, C, far(MAIN, 0, OVER) - .004)
    gap = .034                      # half of the open lead in a valley
    for k in range(4):
        with face(MAIN, k):
            end = lambda x: (up(MAIN, max(.500, abs(x) + .055), LOW), up(MAIN, max(.500, abs(x) + .055), HIGH))
            if k:
                for x in (0, .37, -.37, .74, -.74, 1.10, -1.10):
                    rafter(x, None, end(x), True)
                slating(MAIN, top, [hip(1), hip(-1)], -MAIN, MAIN, {2: {(2, -2): "slipped"}, 3: {(5, 1): "chipped"}}.get(k, ()))
            else:
                for s in (-1, 1):
                    rafter(s * 1.10, None, end(1.10), True)
                    for x in (.34, .74):
                        d = APEX + x + (-.045 if x < .7 else -.06)
                        rafter(s * x, (up(MAIN, d, LOW), up(MAIN, d, HIGH)), end(x))
                    # as far as the gable's ridge the face is parted by the valleys
                    split = up(MAIN, APEX, OVER)
                    valley = (-s, -C, APEX - gap - far(MAIN, 0, OVER))
                    slating(MAIN, split + .02, [hip(s), valley, (-s, 0, .0)], 0 if s > 0 else -MAIN, MAIN if s > 0 else 0)
                courses(MAIN, split, top, [hip(1), hip(-1)])
        # lead round the top
        with face(MAIN, k):
            y0, y1 = up(MAIN, .625, OVER), up(MAIN, TOPD, OVER)
            a, b = .627, TOPD + .002
            slab(LEAD, [(-a, y0), (a, y0), (b, y1), (-b, y1)], .003, at((0, 0, OVER + .005)), edge=0, grain=0)
        # hip rafter and hip pieces
        with placed((0, AX, 0), turned(0, 0, k * pi / 2)):
            n = -BATTEN - .022
            spot = lambda d, n: V((d, -d, level(MAIN, d, n)))
            deep = .105
            down = V((0, 0, -deep / 2 / math.cos(math.atan(math.tan(SLOPE) / math.sqrt(2)))))
            timber("oak", spot(1.405, n) + down, spot(.515, n) + down, .064, deep, ((.10, 1.5),), .010)
        turn = turned(0, 0, k * pi / 2).to_3x3()
        o = V((0, AX, 0))
        capping(o + turn @ spot(MAIN + .010, OVER), o + turn @ spot(.60, OVER), normal(k), normal(k + 1))
        # curb on which the rafters lean round the stack
        with placed((0, AX, 0), turned(0, 0, k * pi / 2)):
            mid = level(MAIN, .483, (LOW + HIGH) / 2) - .005
            box("iron_forged", (.966, .016, .110), (0, -.478, mid), edge=.004)
            for x in (-.37, 0, .37):
                bolt((x, -.470, mid), towards((0, 1, 0)), .024)
    gable(gap)
    collar()


def courses(eave, start, top, limits):
    """The upper courses of the south face, above the gable's ridge, in one piece."""
    first = int(start / GAUGE)
    for i in range(first, int(top / GAUGE) + 1):
        base = i * GAUGE
        for j in range(-8, 9):
            m, w = (j + .5 * (i % 2)) * WIDE, WIDE / 2 - .0012
            line = [(m - w, 0), (m + w, 0), (m + w, LONG), (m - w, LONG)]
            line = clip(line, 0, 1, top - base)
            line = cut_line(line, [(a, b, c - b * base) for a, b, c in limits])
            if len(line) > 2 and max(p[0] for p in line) - min(p[0] for p in line) > .03:
                shell("slate", line, THICK - .0008, at((0, base, TAIL + dice().uniform(0, .0012)), turned(-math.asin(TILT))), grain=1)
    y = start + .02
    while y < top - .02:
        w = min(.163, top - y)
        slab("oak", cut_line([(-2, y), (2, y), (2, y + w - .003), (-2, y + w - .003)], [(a, b, c - .008) for a, b, c in limits]), BATTEN - .0015, at((0, 0, -BATTEN)), edge=0, grain=0)
        y += w


def gable(gap):
    """The hoist gable over the head of the bucket lift."""
    apex = AX - APEX                # its ridge ends here on the roof, a valley runs from there to each eave
    top = up(GABLE, .012, .02)
    for s in (-1, 1):
        with face(GABLE, s, 0):     # x runs north in the east and south in the west
            c0 = far(GABLE, 0, OVER)
            limits = [(s, -C, apex - c0 - gap), (-s, 0, -VERGE)]
            slating(GABLE, top, limits, VERGE if s > 0 else -apex, apex if s > 0 else -VERGE, () if s > 0 else {(2, 9): "slipped", (6, 10): "chipped"})
            for y, wide in ((-2.045, .075), (-1.74, .060), (-1.42, .060), (-1.10, .060)):
                d = apex - y - .045     # where the valley is
                end = (up(GABLE, .002, LOW), up(GABLE, .002, HIGH))
                if d > .74:
                    rafter(s * y, None, end, True, wide)
                else:
                    rafter(s * y, (up(GABLE, d, LOW), up(GABLE, d, HIGH)), end)
            # barge board: a row of pointed cusps cut into its lower edge
            y1 = up(GABLE, .0, -.004)
            low = [(.0, -.004), (-.012, -.052), (.010, -.100), (.045, -.125), (.075, -.150), (.100, -.152)]
            n, a, b = 5, .100, up(GABLE, .0, -.150)
            for i in range(n):
                p, q = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                w = q - p
                low += [(p + w * .06, -.152)] + [(p + w * (.06 + .88 * (.5 - .5 * math.cos(pi * t))), -.152 + .040 * math.sin(pi * t) ** .8 + (.018 * (1 - abs(2 * t - 1)) ** 3)) for t in (j / 8 for j in range(1, 8))] + [(p + w * .94, -.152)]
            low += [(b, -.150), (y1, -.004)]
            plate("oak", low[::-1], .028, (s * (VERGE + .030), 0, 0), YZ, edge=.003, grain=0)
            for y in (.10, .42, .75, 1.08):
                for q in (-.035, -.085):
                    bolt((s * (VERGE + .016), y, q), towards((-s, 0, 0)), .016)
            # lead in the valley: this half on the gable, the other on the roof
        p = lambda d, n: V((s * (d - APEX), AX - d, level(MAIN, d, n)))
        a, b = p(MAIN + .01, OVER * .55), p(APEX - .02, OVER * .55)
        d = (b - a).normalized()
        for n in (normal(0), normal(s % 4)):
            w = d.cross(n).normalized()
            other = normal(s % 4) if n == normal(0) else normal(0)
            w = w * (1 if w.dot(other) > 0 else -1)
            loft(LEAD, [[q, q + w * .115, q + w * .115 + n * .003, q + n * .003] for q in (a, b)], edge=0, grain=2)
        deep = .10
        n = -BATTEN - .03
        down = V((0, 0, -deep / 2 / math.cos(math.atan(math.tan(SLOPE) / math.sqrt(2)))))
        timber("oak", p(1.335, n) + down, p(APEX + .05, n) + down, .064, deep, ((.10, 1.0),), .010)
    z = level(GABLE, 0, OVER)
    capping((0, VERGE - .012, z), (0, apex + .03, z), normal(1), normal(3), .235)
    # collar tie of the front pair with a pegged half lap, the guild's gear in the field above it
    y = -2.045
    zc = 5.135
    half = GABLE - (zc - EZ - OVER * 0 + .10) / 1.407
    timber("oak", (-half, y - .004, zc), (half, y - .004, zc), .055, .10, ((.09, 2 * half - .09),), .012)
    for s in (-1, 1):
        for q in (-.02, .02):
            peg((s * (half - .045) + q, y - .0375, zc + q), (0, -1, 0), .010)
        # small half arches under the tie
        n = 9
        x0, x1, z0 = .600, .185, 4.76
        # from the plate's head up to the tie
        line = [(x1 + (x0 - x1) * math.cos(t) ** 1.0, z0 + (zc - .05 - z0) * math.sin(t)) for t in (pi / 2 * i / n for i in range(n + 1))]
        rings = []
        for i, (px, pz) in enumerate(line):
            a, b = line[max(i - 1, 0)], line[min(i + 1, n)]
            t = V((b[0] - a[0], b[1] - a[1])).normalized()
            m = V((-t.y, t.x))
            if i == 0:
                m = V((1, 0))
            if i == n:
                m = V((0, 1))
            rings.append([V((s * (px + m.x * u), y + v, pz + m.y * u)) for u, v in ((-.0, -.024), (.055, -.024), (.055, .024), (-.0, .024))])
        loft("oak", rings, edge=.005, grain=2)
    emblem = 5.315
    with placed((0, y - .010, emblem), X90):
        gear("iron_forged", 12, .0105, .012, spokes=4, bore=.010, hub=.020)
    box("iron_forged", (.020, .010, .27), (0, y + .002, 5.32), edge=.002)
    # ridge beam: runs out over the edge of the platform and carries the hoist
    zr = level(GABLE, 0, LOW) + .012 - .075
    carved((0, -3.02, zr), (0, apex + .02, zr), .085, .15, (True, False))
    hoist(zr - .075)
    # finial on the front end of the ridge
    f = (0, VERGE + .035, z + .055)
    with placed(f):
        lathe("iron_forged", [(0, -.03), (.022, -.03), (.024, -.012), (.013, .004), (.010, .05), (.018, .060), (.018, .070), (.010, .080), (.008, .15), (.017, .185), (.013, .215), (.004, .265), (0, .27)], (0, 0, 0), sides=8)
        for s in (-1, 1):
            line = [(0, .055), (s * .012, .085)] + curl((s * .012, .085), math.radians(90 - s * 25), .040, 1.2, -s, 18)
            forged([(x, 0, h) for x, h in line], (0, 1, 0), .012, thin_end(.006))


def hoist(under):
    """Pulley block, rope and hook under the ridge beam's end; the rope is made fast on the tie beam."""
    y = -2.885
    # an iron arch from the tie beam carries the end that stands out
    foot, head = V((0, -2.080, 5.120)), V((0, -2.735, under - .005))
    bow = [foot + V((0, (head.y - foot.y) * (1 - math.cos(t)), (head.z - foot.z) * math.sin(t))) for t in (pi / 2 * i / 12 for i in range(13))]
    forged([foot + V((0, 0, -.045))] + bow + [head + V((0, -.050, 0))], (1, 0, 0), drawn(.034, 1.35, .10), .012)
    bolt(foot + V((0, -.006, -.030)), towards((0, -1, 0)), .018)
    bolt(head + V((0, -.025, -.006)), towards((0, 0, -1)), .018)
    # strap over the beam
    forged([(.048, y, under + .02), (.048, y, under + .154), (.044, y, under + .1565), (-.044, y, under + .1565), (-.048, y, under + .154), (-.048, y, under + .02)], (0, 1, 0), .030, .006)
    for s in (-1, 1):
        forged([(s * .048, y, under + .03), (s * .048, y, under - .010), (s * .036, y, under - .030), (s * .010, y, under - .042)], (0, 1, 0), .030, .006)
        bolt((s * .051, y, under + .075), towards((s, 0, 0)), .020)
    ring = [(0, .021 * math.cos(t), .021 * math.sin(t)) for t in (2 * pi * i / 14 for i in range(14))]
    sweep("iron_forged", ring, .005, (0, y, under - .055), closed=True, round_=0)
    z = under - .165
    for s in (-1, 1):               # two cheeks of oak, an iron wheel between them
        cheek = [(-.030, .070), (-.044, .040), (-.050, 0), (-.042, -.045), (-.022, -.072), (.022, -.072), (.042, -.045), (.050, 0), (.044, .040), (.030, .070)]
        plate("oak_dark", cheek[::-1], .013, (0, y + s * .0205, z), X90, edge=.004, grain=1)
        bolt((0, y + s * .027, z), towards((0, s, 0)), .022)
    lathe("iron_forged", [(.008, -.012), (.041, -.012), (.041, -.010), (.034, -.003), (.034, .003), (.041, .010), (.041, .012), (.008, .012), (.008, -.012)], (0, y, z), X90, sides=24)
    forged([(.030, y, z + .055), (.022, y, z + .082), (0, y, z + .094), (-.022, y, z + .082), (-.030, y, z + .055)], (0, 1, 0), .022, .005)
    r, q = .0085, .0415
    end = V((-.27, -2.085, 5.130))
    fall = [(x, y, zz) for x, zz in ((q, z - .24), (q, z - .1), (q, z))] + [(q * math.cos(t), y, z + q * math.sin(t)) for t in (pi * i / 8 for i in range(1, 8))]
    fall += [(-q, y, z), (-q * 1.06, y + .003, z - .02)]
    a = V(fall[-1])
    fall += [a.lerp(end + V((0, -.030, .02)), t) - V((0, 0, .05 * math.sin(pi * t))) for t in (i / 8 for i in range(1, 9))]
    sweep("rope", fall, r, round_=0)
    # hook with an eye
    with placed((q, y, z - .24)):
        lathe("rope", [(0, -.052), (.014, -.050), (.016, -.03), (.014, -.004), (.0085, .004), (0, .004)], sides=10)
        sweep("iron_forged", [(.017 * math.sin(t), 0, -.062 + .017 * math.cos(t)) for t in (2 * pi * i / 14 for i in range(14))], .005, closed=True, round_=0)
        line = [(0, -.082), (0, -.125), (.004, -.140)] + [(-.008 + .036 * math.cos(t), -.172 + .036 * math.sin(t)) for t in (math.radians(66 - 250 * i / 14) for i in range(15))] + [(-.056, -.142)]
        sweep("iron_forged", [(x, 0, zz) for x, zz in line], .0075, round_=0)
    # cleat on the tie beam with the rope wound round it, and a hank that hangs from it
    x, yy, zz = end.x, -2.076, end.z
    box("oak_dark", (.050, .030, .060), (x, yy - .015, zz), edge=.005)
    forged([(x - .10, yy - .050, zz + .012), (x - .05, yy - .040, zz), (x, yy - .037, zz), (x + .05, yy - .040, zz), (x + .10, yy - .050, zz + .012)], (0, 0, 1), lambda t: .034 - .018 * abs(2 * t - 1), .016, "oak_dark", edge=.004)
    for f in (0, 1, 2):
        line = [(x + .062 * math.sin(t) * (1 - .1 * f), yy - .042 - .012 * math.cos(2 * t) - f * .002, zz + .030 * math.sin(2 * t) + f * .004) for t in (2 * pi * i / 16 for i in range(16))]
        sweep("rope", line, r * .9, closed=True, round_=-1)
    for f in range(4):
        w, h = .055 + .006 * f, .20 + .022 * f
        line = [(x + w * math.sin(t) * (1.1 - .35 * math.cos(t)), yy - .048 - .012 * f % .03, zz - .01 - h / 2 + h / 2 * math.cos(t)) for t in (2 * pi * i / 16 for i in range(16))]
        sweep("rope", line, r * .9, closed=True, round_=-1)


def collar():
    """Lead from the square of the roof up to the round stack, held by a band with a wedge."""
    n = 48

    def square(h, z):
        return [(h / max(abs(math.cos(t)), abs(math.sin(t))) * math.cos(t), h / max(abs(math.cos(t)), abs(math.sin(t))) * math.sin(t), z) for t in (2 * pi * i / n for i in range(n))]

    def ring(r, z):
        return [(r * math.cos(t), r * math.sin(t), z) for t in (2 * pi * i / n for i in range(n))]

    def between(a, b, q, z):
        return [(p[0] + (o[0] - p[0]) * q, p[1] + (o[1] - p[1]) * q, z) for p, o in zip(a, b)]
    lev = lambda d, n: level(MAIN, d, n)
    outer = [(.565, .012), (.530, .013)]
    foot = [square(d, lev(d, OVER + e)) for d, e in outer]
    z0, z1 = foot[1][0][2], 6.172
    r1 = stack(z1) + .016
    a, b = square(.530, 0), ring(r1, 0)
    rise = [between(a, b, math.sin(q * pi / 2), z0 + (z1 - z0) * q ** 1.6) for q in (i / 7 for i in range(1, 8))]
    e = z1 + .080
    rings = foot + rise + [ring(stack(e) + .016, e), ring(stack(e + .006) + .008, e + .006), ring(stack(6.2) + .008, 6.18), square(.485, lev(.485, OVER + .008))]
    with placed((0, AX, 0)):
        loft(LEAD, rings, closed=True, edge=0, grain=2)
        r = lambda z: stack(z) + .016
        m = z1 + .040
        lathe("iron_forged", [(r(m - .02), m - .02), (r(m - .02) + .006, m - .02), (r(m + .02) + .006, m + .02), (r(m + .02), m + .02)], sides=48, edge=.001)
        x = r(m)
        for s in (-1, 1):           # the band's ends are bent out and slotted, a wedge draws them together
            box("iron_forged", (.009, .036, .036), (s * .013, -x - .020, m), edge=.002)
        key((0, -x - .024, m), (1, 0, 0), (0, 1, 0), .075, .016, .007)


# ------------------------------------------------------------------------------------------------ tools and slag

def rack():
    x, y0, y1 = NX, .34, .97
    top = 1.98
    # upper rail: oak, a tenon in the post and in the iron standard's fork
    box("oak", (.05, y1 - y0 - .045, .085), (x, (y0 + y1) / 2 + .0225, top), edge=.008)
    for q in (-.018, .018):
        for s in (-1, 1):
            peg((x + s * .080, y1 + .075, top + q), (s, 0, 0), .009)
    # small scroll bracket from the post under it
    line = [(y1 - .004, top - .30), (y1 - .004, top - .18), (y1 - .025, top - .10), (y1 - .075, top - .057), (y1 - .15, top - .046)]
    forged([(x, p, q) for p, q in line], (1, 0, 0), drawn(.026, 1.35, .15), .007)
    forged([(x, p, q) for p, q in [(y1 - .062, top - .070)] + curl((y1 - .062, top - .070), math.radians(-65), .034, 1.3, -1, 20)], (1, 0, 0), .018, thin_end(.006))
    for q in (-.275, -.205):
        bolt((x, y1 - .0075, top + q), towards((0, -1, 0)), .018)
    # the standard: a square bar on three bent feet, twisted above the lower iron
    ys, b = y0 + .035, .024
    for q in range(3):
        a = 2 * pi * q / 3 + pi / 6
        u = V((math.cos(a), math.sin(a), 0))
        path = [V((x, ys, 0)) + u * p + UP * h for p, h in [(.013, .24), (.016, .17), (.034, .10), (.072, .05), (.110, .015)] + curl((.110, .015), math.radians(-18), .019, .85, 1, 12)]
        forged(path, UP.cross(u), .020, .008)
    band((x, ys, .205), UP, (1, 0, 0), .044, .044, .022, .003)
    loft("iron_forged", [[(p, q, z) for p, q in rect(b, b)] for z in (.06, .80)], place=at((x, ys, 0)), edge=.002, grain=2)
    twisted("iron_forged", (x, ys, .80), (x, ys, 1.55), b, 1.5)
    loft("iron_forged", [[(p, q, z) for p, q in rect(w, w)] for z, w in ((1.55, b), (1.90, b), (1.935, b))], place=at((x, ys, 0)), edge=.002, grain=2)
    for z in (.80, 1.55):
        band((x, ys, z), UP, (1, 0, 0), b, b, .018, .004)
    for s in (-1, 1):               # fork
        box("iron_forged", (.007, .034, .125), (x + s * .0285, ys, 1.982), edge=.002)
        bolt((x + s * .032, ys, top), towards((s, 0, 0)), .018)
    box("iron_forged", (.064, .034, .010), (x, ys, 1.929), edge=.002)
    lathe("iron_forged", [(0, 0), (.020, 0), (.022, .008), (.010, .018), (.009, .035), (.018, .055), (.012, .085), (0, .125)], (x, ys, top + .0425), sides=8)
    # lower iron with a notch for each
    z, places = .62, [.52, .67, .82]
    front = x + .105
    line = [(x - .008, y0 + .055), (front, y0 + .055)]
    line = [(x - .015, y0 + .018), (front - .01, y0 + .018), (front, y0 + .030)]
    for p in places:
        line += [(front, p - .020), (front - .020, p - .012), (front - .040, p - .012), (front - .052, p), (front - .040, p + .012), (front - .020, p + .012), (front, p + .020)]
    line += [(front, y1 - .05), (x + .06, y1), (x - .015, y1)]
    plate("iron_forged", line, .010, (0, 0, z), edge=.002)
    band((x, ys, z), UP, (1, 0, 0), b, b, .030, .004)
    box("iron_forged", (.06, .008, .06), (x + .022, y1 - .004, z - .034), edge=.002)
    for s in (.004, .040):
        bolt((x + s, y1 - .008, z - .036), towards((0, -1, 0)), .017)
    # hooks and irons
    for i, p in enumerate(places):
        hook = [(x + .025, p, top + .012), (x + .045, p, top + .012), (x + .058, p, top + .006), (x + .066, p, top - .008), (x + .074, p, top - .010), (x + .082, p, top + .002), (x + .084, p, top + .018)]
        sweep("iron_forged", hook, .005, round_=0)
        plate("iron_forged", rect(.026, .036), .004, (x + .027, p, top + .012), Y90, edge=.001)
        eye = V((x + .070, p, top - .036))
        with placed(eye):
            ring = [(0, .026 * math.sin(t), .026 * math.cos(t)) for t in (2 * pi * q / 20 for q in range(20))]
            sweep("iron_forged", ring, .0055, closed=True, round_=0)
            lathe("iron_forged", [(0, 0), (.008, .002), (.0125, .010), (.0125, .016), (.008, .022), (.008, .04)], (0, 0, -.063), sides=8)
            lathe("oak_dark", [(0, 0), (.012, 0), (.0165, .015), (.0150, .06), (.0165, .14), (.0145, .20), (.0115, .215), (0, .215)], (0, 0, -.278), sides=8, edge=.0015)
            for q in (-.284, -.069):
                lathe("iron_forged", [(0, 0), (.0135, 0), (.0135, .007), (0, .007)], (0, 0, q), sides=14, edge=.001)
            twisted("iron_forged", (0, 0, -.44), (0, 0, -.284), .013, 1.5)
            loft("iron_forged", [[(a, c, h) for a, c in eight(.014, .014, .003)] for h in (-1.33, -.44)], edge=0, grain=2)
            band((0, 0, -.444), UP, (1, 0, 0), .014, .014, .014, .003)
            if i == 0:      # poker with a side hook
                lathe("iron_forged", [(0, 0), (.002, .01), (.0085, .10), (.0080, .13)], (0, 0, -1.46), sides=8)
                sweep("iron_forged", [(0, 0, -1.30), (.010, 0, -1.325), (.03, 0, -1.342), (.046, 0, -1.330), (.052, 0, -1.305)], .006, round_=0)
            elif i == 1:    # rake
                plate("iron_forged", [(-.070, -.045), (.070, -.045), (.062, .030), (.030, .045), (-.030, .045), (-.062, .030)], .008, (.034, 0, -1.335), QUARTER @ QUARTER, edge=.002)
                lathe("iron_forged", [(.0075, 0), (.014, 0), (.014, .012), (.0075, .03)], (0, 0, -1.331), sides=8, edge=.001)
            else:           # skimmer, a dished plate with holes
                holes = [circle(.0045, 8, (.028 * math.cos(q), .028 * math.sin(q))) for q in (2 * pi * h / 6 for h in range(6))] + [circle(.0045, 8)]
                plate("iron_forged", circle(.056, 32), .006, (.007, 0, -1.385), Y90, holes=holes, edge=.0015)
                box("iron_forged", (.006, .018, .07), (.0008, 0, -1.33), edge=.001)
                for q in (-1.345, -1.365):
                    rivet((-.002, 0, q + .02), towards((-1, 0, 0)), .005)


def slag_cart():
    yc, gauge = AX, .30
    x0, x1 = 1.275, 2.535
    for i in range(5):
        x = x0 + .09 + i * (x1 - x0 - .18) / 4
        box("oak_dark", (.10, .50, .050), (x, yc, .025), edge=.006)
        for s in (-1, 1):
            for q in (-.030, .030):
                bolt((x, yc + s * gauge / 2 + q, .056), size=.011, washer=False)
                box("iron_forged", (.022, .020, .006), (x, yc + s * gauge / 2 + q, .053), edge=.001)
    rail = [(-.022, 0), (.022, 0), (.022, .005), (.005, .009), (.005, .026), (.011, .030), (.011, .040), (-.011, .040), (-.011, .030), (-.005, .026), (-.005, .009), (-.022, .005)]
    for s in (-1, 1):
        y = yc + s * gauge / 2
        plate("steel", rail, x1 - x0, ((x0 + x1) / 2, y, .050), YZ, edge=.0015, grain=2)
        for x, q in ((x0 + .02, 1), (x1 - .02, -1)):       # stops
            plate("iron_forged", [(0, 0), (.045 * q, 0), (.012 * q, .075), (0, .075)][::q], .022, (x - q * .012, y, .090), X90, edge=.003)
    r, wheel_x = .070, .150
    deck = .090 + r
    with moving("slag_cart", (1.575, yc, 0), slide="x", amount=.55):
        for a in (-1, 1):
            rod("steel", (a * wheel_x, -gauge / 2 - .045, deck), (a * wheel_x, gauge / 2 + .045, deck), .011, sides=16)
            for s in (-1, 1):
                with placed((a * wheel_x, s * gauge / 2, deck), turned(-s * pi / 2)):   # z looks outwards
                    lathe("iron_forged", [(.011, -.024), (.024, -.024), (.024, -.012), (.052, -.006), (.058, -.0205), (.081, -.0205), (.083, -.0165), (.081, -.013), (r + .001, -.0125), (r, .014), (.058, .014), (.054, .004), (.024, .004), (.024, .020), (.011, .020), (.011, -.024)], sides=28)
                    lathe("iron_forged", [(0, .020), (.011, .020), (.011, .050), (.007, .053), (0, .053)], sides=8)
                    key((0, 0, .031), (0, 1, 0), (0, 0, 1), .050, .010, .005)
                # axle box in a horn plate that hangs from the side beam
                y = s * (gauge / 2 + .032)
                plate("iron_forged", [(-.045, .075), (-.020, .020), (-.022, -.020), (.022, -.020), (.020, .020), (.045, .075)], .010, (a * wheel_x, y, deck), X90, edge=.002)
                for q in (-.028, .028):
                    bolt((a * wheel_x + q, y + s * .005, deck + .063), towards((0, s, 0)), .011)
        for s in (-1, 1):
            box("iron_forged", (.48, .012, .038), (0, s * (gauge / 2 + .021), deck + .062), edge=.002)
        for a in (-1, 1):
            box("iron_forged", (.012, gauge + .030, .038), (a * .234, 0, deck + .062), edge=.002)
            hook = [(a * (.236 + p), 0, deck + .062 + q) for p, q in ((0, 0), (.022, 0), (.040, -.004), (.052, -.016), (.050, -.032), (.038, -.040), (.027, -.034))]
            forged(hook, (0, 1, 0), lambda t: .020 - .008 * t, .009)
            plate("iron_forged", rect(.052, .070), .006, (a * .241, 0, deck + .062), Y90, edge=.0015)
            for q in (-.024, .024):
                bolt((a * .244, q, deck + .062), towards((a, 0, 0)), .013)
        # the tub: four riveted plates that lean out, a rolled rim, straps on the corners
        base, top = deck + .083, deck + .375
        lx, ly, ux, uy = .185, .140, .275, .200
        ring = lambda x, y, z: [(x, y, z), (-x, y, z), (-x, -y, z), (x, -y, z)]
        t = .007
        loft("iron_forged", [ring(lx, ly, base), ring(ux, uy, top), ring(ux - t, uy - t, top), ring(lx - t, ly - t, base + t)], edge=.002)
        for s in (-1, 1):
            box("iron_forged", (.40, .030, .012), (0, s * .125, base - .004), edge=.002)
        rim = []
        for cx, cy, q in ((ux, uy, 0), (-ux, uy, 1), (-ux, -uy, 2), (ux, -uy, 3)):
            rim += [(cx - math.copysign(.02, cx) + .022 * math.cos(q * pi / 2 + v), cy - math.copysign(.02, cy) + .022 * math.sin(q * pi / 2 + v), top) for v in (pi / 2 * h / 5 for h in range(6))]
        sweep("iron_forged", rim, .0085, closed=True, round_=2)
        for sx in (-1, 1):
            for sy in (-1, 1):
                a, b = V((sx * lx, sy * ly, base + .005)), V((sx * ux, sy * uy, top - .012))
                w = .034
                for along, out in ((V((-sx, 0, 0)), V((0, sy, 0))), (V((0, -sy, 0)), V((sx, 0, 0)))):
                    slope = (b - a).normalized()
                    n = along.cross(slope).normalized()
                    n = n if n.dot(out) > 0 else -n
                    loft("iron_forged", [[p, p + along * w, p + along * w + n * .005, p + n * .005] for p in (a, b)], edge=.0012, grain=2)
                    for q in (.08, .30, .52, .74, .93):
                        rivet(a + (b - a) * q + along * .019 + n * .005, towards(n), .0065)
        # slag: still red under a broken crust
        fill = top - .055
        fx, fy = ux - .026, uy - .022
        box("hot_red", (2 * fx, 2 * fy, .02), (0, 0, fill - .016), edge=.004)
        crust(fx, fy, fill - .006)
        # handle to the east
        for s in (-1, 1):
            sweep("iron_forged", [(ux - .045, s * .12, top - .15), (ux + .03, s * .12, top - .135), (ux + .10, s * .12, top - .05), (ux + .135, s * .12, top + .03)], .009, round_=2)
            plate("iron_forged", circle(.024, 20), .006, (ux - .044, s * .12, top - .150), towards((1, 0, -.3)), edge=.0015)
        rod("oak_dark", (ux + .135, -.105, top + .03), (ux + .135, .105, top + .03), .0155, sides=20, edge=.003)
        rod("iron_forged", (ux + .135, -.145, top + .03), (ux + .135, .145, top + .03), .0095, sides=16)
        for s in (-1, 1):
            lathe("iron_forged", [(.0095, 0), (.016, .002), (.013, .009), (0, .012)], (ux + .135, s * .136, top + .03), towards((0, s, 0)), sides=16)


def crust(fx, fy, z):
    """Cooled skin in pieces: a grid with moved corners, each piece pulled in a little, so that the glow shows between."""
    nx, ny = 6, 4
    spots = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            mx = 0 if i in (0, nx) else dice().uniform(-.036, .036)
            my = 0 if j in (0, ny) else dice().uniform(-.036, .036)
            spots[i, j] = V((-fx + 2 * fx * i / nx + mx, -fy + 2 * fy * j / ny + my))
    for i in range(nx):
        for j in range(ny):
            ring = [spots[i, j], spots[i + 1, j], spots[i + 1, j + 1], spots[i, j + 1]]
            mid = sum(ring, V((0, 0))) / 4
            wide = []
            for a, b in zip(ring, ring[1:] + ring[:1]):     # broken edges
                wide += [a, (a + b) / 2 + V((dice().uniform(-.011, .011), dice().uniform(-.011, .011)))]
            pull = dice().uniform(.84, .93)
            slab("slate", [tuple(mid + (p - mid) * pull) for p in wide], dice().uniform(.014, .024), at((0, 0, z - .004), turned(dice().uniform(-.05, .05), dice().uniform(-.05, .05))), edge=.004, rounds=1)


# ------------------------------------------------------------------------------------------------ the key part

KEY = (1.05, -2.05, 1.65)


def key_cage():
    with placed(KEY):
        n, h = 8, .205
        # a dish below and a small forged roof above, both hammered in eight faces over a round flange
        eighth = turned(0, 0, pi / 8)
        lathe("iron_forged", [(0, -.226), (.150, -.222), (.159, -.216), (.159, -.204), (.150, -.200), (.112, -.200), (.104, -.206), (0, -.206)], sides=32)
        lathe("iron_forged", [(0, -.335), (.006, -.325), (.017, -.300), (.010, -.284), (.022, -.276), (.022, -.268), (.030, -.262), (.075, -.246), (.112, -.222), (0, -.222)], turn=eighth, sides=8, edge=.0012)
        lathe("iron_forged", [(0, .206), (.104, .206), (.112, .200), (.150, .200), (.159, .204), (.159, .216), (.150, .222), (0, .224)], sides=40)
        lathe("iron_forged", [(.148, .220), (.140, .232), (.092, .262), (.056, .300), (.034, .350), (.024, .358), (.024, .366), (.014, .374), (.010, .395), (.019, .410), (.010, .432), (0, .452)], turn=eighth, sides=8, edge=.0012)
        for z in (-.198, .198):
            tube("bronze", (0, 0, z - .004), (0, 0, z + .004), .156, .118, sides=32)
        line = [(.139 + .036 * math.sin(pi * i / 14), -h + 2 * h * i / 14) for i in range(0, 15, 2)]
        for i in range(n):
            a = 2 * pi * (i + .5) / n
            u = V((math.cos(a), math.sin(a), 0))
            forged([u * r + UP * z for r, z in line], UP.cross(u), drawn(.0110, 1.5, .10), .0080, edge=.0012)
        for z in (-.112, .112):     # two hoops, clear of the wheels behind them
            r = .139 + .036 * math.sin(pi * (z + h) / 2 / h) + .004
            tube("iron_forged", (0, 0, z - .0055), (0, 0, z + .0055), r + .0045, r - .0005, sides=32)
            for i in range(n):
                a = 2 * pi * (i + .5) / n
                rivet(((r + .0045) * math.cos(a), (r + .0045) * math.sin(a), z), towards((math.cos(a), math.sin(a), 0)), .0045)
        # a long strap on the post; arms grow out of it, a scroll under each carries the cage
        face_ = V((1.37 - KEY[0], PS - KEY[1], 0))
        leaf = [(-.022, -.33), (0, -.375), (.022, -.33), (.026, -.27), (.026, .27), (.022, .33), (0, .375), (-.022, .33), (-.026, .27), (-.026, -.27)]
        plate("iron_forged", leaf, .009, face_ + V((-.0045, 0, 0)), YZ, edge=.002)
        for z in (-.315, -.02, .315):
            bolt(face_ + V((-.009, 0, z)), towards((-1, 0, 0)), .024)
        d = V((face_.x, face_.y, 0)).normalized()
        flat_ = UP.cross(d)
        for s in (-1, 1):
            start = d * .150 + UP * s * .2105
            end = V((face_.x - .012, 0, 0)) + V((0, face_.y * .96, 0)) + UP * s * .2105
            forged([start, start.lerp(end, .5), end, end + UP * -.012 + d * .003, end + UP * -.055 + d * .004], flat_, drawn(.026, 1.25), .008)
            bolt(end + UP * -.036 - d * .001, towards(-d), .016)
            # the scroll: from the strap out under the arm, rolling up at its outer end
            foot = end + d * .002 + UP * -.155
            local = [(0, 0), (.002, .045), (.018, .090), (.052, .125), (.075, .138)]
            local += curl(local[-1], math.radians(15), .021, 1.2, -1, 18)
            forged([foot - d * p + UP * q for p, q in local], flat_, .018, thin_end(.0065))
            bolt(foot + UP * .012 - d * .003, towards(-d), .014)
        mark("light_1", (0, 0, 0))


def wheel(surface, teeth, m, thick, place=(0, 0, 0), turn=None, spokes=0, hub=.008, rim=.006, phase=0, edge=0):
    """A small clock wheel: pointed teeth and openings like church windows between thin spokes."""
    r = teeth * m / 2
    line = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth)
            for f, q in ((-.60, r - 1.2 * m), (-.46, r - .1 * m), (-.17, r + .92 * m), (.17, r + .92 * m), (.46, r - .1 * m), (.60, r - 1.2 * m))
            for a in (2 * pi * i / teeth + phase + pi / teeth * f,)]
    holes, inner = [], r - 1.2 * m - rim
    for i in range(spokes):
        a, half = 2 * pi * (i + .5) / spokes, pi / spokes
        g = .0022
        hole = [(inner * math.cos(a + q), inner * math.sin(a + q)) for q in ((half - g / inner) * (k / 3 - 1) for k in range(7))]
        for q, f in ((half - g / (hub * 2.2), 2.2), (0, 1.35), (-half + g / (hub * 2.2), 2.2)):
            hole.append((hub * f * math.cos(a + q), hub * f * math.sin(a + q)))
        holes.append(hole)
    with placed(place, turn):
        plate(surface, line, thick, holes=holes, edge=edge, rounds=1)
        h = thick / 2
        lathe(surface, [(0, -h - .003), (hub * .8, -h - .003), (hub, -h - .0015), (hub, h + .0015), (hub * .8, h + .003), (0, h + .003)], sides=12)


def key_clock():
    """The heart itself: a glowing core between two skeleton plates, a wheel before and one behind it, four small
    wheels round them, a balance above."""
    m = .0035
    big, small = 48, 12
    gap = (big + small) * m / 2
    front, face = .058, .078
    # where the small wheels stand, seen from the south
    seats = [(gap * math.cos(a), gap * math.sin(a)) for a in map(math.radians, (58, 122, 238, 302))]
    with placed(KEY):
        base = -.206
        lathe("bronze", [(0, base), (.112, base), (.112, base + .006), (.104, base + .010), (.098, base + .018), (0, base + .018)], sides=48)
        lift = base + .018
        spring = .215
        half = .096
        for s in (-1, 1):       # skeleton plates like church windows
            pointed_frame("bronze", 2 * half, spring, .008, .004, (0, s * face, lift), X90, sharp=.92, steps=12, edge=.0008)
            with placed((0, s * face, 0)):
                bar = [(-half - .001, -.003), (-.014, -.0035)] + [(.011 * math.cos(t), .011 * math.sin(t)) for t in (pi + .4 + (pi - .8) * q / 8 for q in range(9))]
                bar += [(.014, -.0035), (half + .001, -.003), (half + .001, .003), (.014, .0035)] + [(.011 * math.cos(t), .011 * math.sin(t)) for t in (.4 + (pi - .8) * q / 8 for q in range(9))] + [(-.014, .0035), (-half - .001, .003)]
                plate("bronze", bar, .0035, turn=X90, edge=.0006)
                lathe("brass", [(0, 0), (.0085, 0), (.0085, .003), (.006, .005), (0, .005)], (0, s * .0017, 0), towards((0, s, 0)), sides=20)
                for x in (-half - .004, half + .004):
                    for z in (-.15, .012):
                        rivet((x, s * .002, z), towards((0, s, 0)), .0032, "steel")
                # arms that hold the small wheels, from the plate's edge
                for x, z in seats:
                    e = math.copysign(half + .001, x)
                    if z > 0:
                        r = 2 * half * .92
                        e = math.copysign(math.sqrt(r * r - (z - lift - spring) ** 2) - (r - half) + .001, x)
                    tab = V((x, 0, z))
                    box("bronze", (abs(e - x), .003, .006), ((e + x) / 2, 0, z), edge=.0006)
                    rod("bronze", (x, -.0025, z), (x, .0025, z), .0075, sides=18, edge=.0005)
                    lathe("brass", [(0, 0), (.0045, 0), (.0045, .002), (0, .003)], (x, s * .0025, z), towards((0, s, 0)), sides=12)
        for x in (-half - .004, half + .004):   # pillars between the plates
            for z in (-.15, .012):
                lathe("bronze", [(0, -.076), (.004, -.076), (.004, -.064), (.007, -.060), (.004, -.055), (.0032, 0), (.004, .055), (.007, .060), (.004, .064), (.004, .076), (0, .076)], (x, 0, z), X90, sides=12)
        # bridge from tip to tip that holds the balance
        peak = lift + tip(2 * half, spring, .92)
        box("bronze", (.012, 2 * face + .004, .004), (0, 0, peak + .010), edge=.0008)
        rod("bronze", (0, 0, peak + .005), (0, 0, peak + .012), .006, sides=16, edge=.0005)
    # the core: a ribbed drop on the arbor of the two great wheels
    with moving("heart_core", KEY, spin="y", ratio=1):
        for s, turn in ((-1, X90), (1, turned(-pi / 2))):
            lathe("heart", [(.0335, 0), (.032, .010), (.025, .021), (.014, .029), (.005, .0315), (.005, .040)], (0, 0, 0), turn, sides=20)
            rod("iron_forged", (0, s * .036, 0), (0, s * (face + .003), 0), .003, sides=12, edge=0)
            wheel("brass", big, m, .005, (0, s * front, 0), X90, spokes=6, hub=.010, rim=.006)
            lathe("bronze", [(.003, 0), (.010, 0), (.012, .003), (.006, .012), (.003, .013)], (0, s * .034, 0), towards((0, s, 0)), sides=16)
        for q in range(8):     # ribs like the lines of a dome
            a = 2 * pi * q / 8
            sweep("bronze", [(.0365 * math.cos(t) * math.cos(a), .0375 * math.sin(t), .0365 * math.cos(t) * math.sin(a)) for t in (-1.3 + 2.6 * k / 10 for k in range(11))], .0021, round_=-1)
        tube("bronze", (0, -.003, 0), (0, .003, 0), .0405, .0345, sides=28, edge=.0008)
    for i, (x, z) in enumerate(seats):
        with moving(f"heart_wheel_{i + 1}", (KEY[0] + x, KEY[1], KEY[2] + z), spin="y", ratio=-big / small):
            rod("steel", (0, -face, 0), (0, face, 0), .0026, sides=10, edge=0)
            way = math.atan2(-z, -x)
            tooth = (math.atan2(z, x) * big / (2 * pi)) % 1     # where the great wheel's teeth stand on this line
            for s in (-1, 1):   # a tooth of the small wheel looks into a gap of the great one
                wheel("steel", small, m, .007, (0, s * front, 0), X90, hub=.007, phase=way + (tooth - .5) * 2 * pi / small)
            wheel("bronze", 30, .0022, .004, (0, .040 if i % 2 else -.040, 0), X90, spokes=5, hub=.006, rim=.004, edge=0)
    # the balance hangs under the bridge
    with moving("heart_balance", (KEY[0], KEY[1], KEY[2] + peak - .012), swing="z", amount=1.2):
        tube("brass", (0, 0, -.003), (0, 0, .003), .036, .031, sides=28, edge=.0006)
        for a in (0, pi / 2):
            box("brass", (.063, .004, .003), (0, 0, 0), turned(0, 0, a), edge=.0005)
        rod("steel", (0, 0, -.018), (0, 0, .018), .002, sides=10, edge=0)
        for a in range(8):
            q = 2 * pi * a / 8 + pi / 8
            rivet((.036 * math.cos(q), .036 * math.sin(q), 0), towards((math.cos(q), math.sin(q), 0)), .003, "steel")


def make():
    posts()
    beams()
    roof_timbers()
    floor()
    railing()
    ladder()
    roof()
    rack()
    slag_cart()
    key_cage()
    key_clock()
