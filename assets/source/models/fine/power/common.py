"""What several of the power and liquid machines have alike: the ends that meet the game's shafts, pipes and belts,
bearings, roof coverings and round masonry openings.

Directions as in kit.py. Openings lie exactly on the edge of a machine's footprint: shafts at height 1.5, pipes at 2.5,
belts at 1.0.
"""
from hearth import drive
from parts import belt_end, belt_trestle
from parts.pipe_1 import R as PIPE_R
from parts.shared import *


def claws(place, out, half_gap=True):
    """Half a claw coupling, its line at `place`, `out` the way it looks (in x, y). It belongs to the turning shaft, so
    call it inside the moving node, with places seen from there. The oak shaft of the game meets it."""
    turn = math.atan2(out[1], out[0])
    with placed(place, turned(0, 0, turn)):
        with placed((-3, 0, 0)):
            drive.coupling(1)


def pipe_end(place, out, back=.16):
    """The collar a pipe of the game (parts/pipe_1) is wedged to, its face at `place`, looking along `out`, with a stub of
    copper that reaches `back` into the machine. `out` may be level or upright."""
    r = PIPE_R
    with placed(place, towards(out)):
        lathe("copper_old", [(r - .010, -back), (r, -back), (r, -.0035), (r - .010, -.0035), (r - .010, -back)], sides=48)
        lathe("iron_forged", [(r, -.045), (r + .024, -.045), (r + .028, -.040), (r + .028, -.008), (r + .024, -.0035), (r, -.0035)], sides=40)
        lathe("leather", [(r - .010, -.0035), (r + .021, -.0035), (r + .021, 0), (r - .010, 0), (r - .010, -.0035)], sides=40)


def pipe(path, radius=PIPE_R, bend=.32, surface="copper_old", rings=(), sides=40):
    """A copper pipe along corner points with round bends. rings: [(place, direction)] of drawn bronze rings."""
    line = drive.bent([V(p) for p in path], bend, 9)
    sweep(surface, line, circle(radius, sides))
    for place, way in rings:
        k = radius
        lathe("bronze", [(k - .002, -.020), (k + .008, -.018), (k + .012, -.007), (k + .012, .007), (k + .008, .018), (k - .002, .020)], place, towards(way), sides=40)


def belt_in(edge, long, name="belt_in", surface="oak", trestle=True):
    """The last piece of the arriving belt, from the south edge of the footprint (y = -edge) `long` metres inwards.
    long is .45 + n * .10; its nose reaches .155 further."""
    with placed((0, -edge, 0)):
        belt_end.make(name, surface, long)
    if trestle:
        with placed((0, -edge + .15, 0)):
            belt_trestle.make()


def belt_out(edge, long, name="belt_out", surface="iron_forged", trestle=True):
    """The first piece of a belt that leaves over the north edge (y = edge)."""
    with placed((0, edge, 0), turned(0, 0, pi)):
        belt_end.make(name, surface, long, start=True)
    if trestle:
        with placed((0, edge - .15, 0)):
            belt_trestle.make()


def axle_turn(way):
    """A turn whose z runs along a level axle: way "x" or "y"."""
    return Y90 if way == "x" else towards((0, 1, 0))


def bearing(place, way, bore, wide=None, foot=None):
    """An open plummer block: cast body with sloped shoulders, a bronze shell, a forged cap with two bolts, a tallow cup.
    `place` is the middle of the axle, `bore` the radius of the shaft, `foot` how far below the axle it stands."""
    b, wide, foot = bore, wide or bore * 2.2, foot or bore * 2.1
    with placed(place, turned(0, 0, pi / 2) if way == "x" else None):
        arc = lambda r, a0, a1, n=16: [(r * math.cos(a), r * math.sin(a)) for a in (a0 + (a1 - a0) * i / n for i in range(n + 1))]
        body = [(-b * 2.7, -foot), (b * 2.7, -foot), (b * 2.7, -foot + b * .42), (b * 1.95, -b * .62), (b * 1.95, 0)] + arc(b * 1.22, 0, -pi)[0:] + [(-b * 1.95, 0), (-b * 1.95, -b * .62), (-b * 2.7, -foot + b * .42)]
        plate("iron_cast", flat(body), wide, (0, 0, 0), FRONT, edge=min(.006, b * .08))
        cap = [(b * 1.95, .002), (b * 1.95, b * .30)] + arc(b * 1.62, .20, pi - .20) + [(-b * 1.95, b * .30), (-b * 1.95, .002)] + arc(b * 1.22, pi, 0)
        plate("iron_forged", flat(cap), wide * .86, (0, 0, 0), FRONT, edge=min(.004, b * .06))
        tube("bronze", (0, -wide * .60, 0), (0, wide * .60, 0), b * 1.22, b * 1.005, 40, .002)
        for s in (-1, 1):
            for q in (-1, 1):
                tube("bronze", (0, s * wide * .60 - .004 * q, 0), (0, s * wide * .60 + .004 * q, 0), b * 1.38, b * 1.005, 40, .001) if q > 0 else None
            nut((s * b * 1.80, 0, b * .30), None, max(.018, b * .42))
            for q in (-1, 1):
                bolt((s * b * 2.42, q * wide * .28, -foot + b * .42), None, max(.016, b * .36))
        drive.oil_cup((0, 0, b * 1.60), max(.8, b / .045))


def tiles(surface, outline, wide=.26, show=.20, long=.40, thick=.011, place=(0, 0, 0), turn=None, tail="point", loose=.004):
    """Covers one flat face of a roof with single slates or shingles. The face lies in x (along the eaves) and y (up the
    slope), z looks out; `outline` is convex and turns left. Each piece lies on the one below, its foot stands off.
    tail: "point" cuts the lower corners, "round" bows them, "flat" leaves them square."""
    low, high = min(y for _, y in outline), max(y for _, y in outline)
    left, right = min(x for x, _ in outline), max(x for x, _ in outline)
    d, tilt = dice(), math.asin(min(.5, thick * 1.9 / show))
    with placed(place, turn):
        for k in range(math.ceil((high - low) / show) + 1):
            y0 = low + k * show - .03
            x = left - wide * (.5 if k % 2 else 0)
            while x < right:
                g, w = .003, wide * d.uniform(.94, 1.0)
                a, b, off = x + g, x + wide - g - (wide - w) * .3, d.uniform(-loose, loose)
                x += wide
                e = y0 + off
                if tail == "point":
                    foot = [(a, e + wide * .20), (a + wide * .30, e), (b - wide * .30, e), (b, e + wide * .20)]
                elif tail == "round":
                    foot = [((a + b) / 2 - (b - a) / 2 * math.cos(pi * i / 6), e + wide * .28 * (1 - math.sin(pi * i / 6))) for i in range(7)]
                else:
                    foot = [(a, e), (b, e)]
                shape = clipped(flat(foot + [(b, y0 + long), (a, y0 + long)]), [(p, q - (.03 if q < low + .001 else 0)) for p, q in outline])
                if len(shape) < 3 or area(shape) < wide * show * .06:
                    continue
                up = lambda q: (y0 + long - q) * math.tan(tilt)
                n, t = len(shape), thick * d.uniform(.85, 1.1)
                points = [(p, q, up(q)) for p, q in shape] + [(p, q, up(q) + t) for p, q in shape]
                faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
                finish(raw(points, faces), surface, None, 0, grain=1)


def ridge(a, b, normal_1, normal_2, surface="iron_forged", wing=.11, each=.42, thick=.005):
    """Lead or iron bent over a hip or ridge from a (low) to b, in lengths that lap, with a roll on top. The normals are
    those of the two faces it covers."""
    a, b, n1, n2 = V(a), V(b), V(normal_1).normalized(), V(normal_2).normalized()
    way = (b - a).normalized()
    count = max(1, round((b - a).length / each))
    out = (n1 + n2).normalized()
    s1, s2 = way.cross(n1), way.cross(n2)
    s1 = s1 if s1.dot(n2) < 0 else -s1
    s2 = s2 if s2.dot(n1) < 0 else -s2
    line = lambda lift: [s1 * wing + n1 * lift, n1 * lift + s1 * .012, out * (lift + .010), n2 * lift + s2 * .012, s2 * wing + n2 * lift]
    for i in range(count):
        p, q = a + (b - a) * i / count, a + (b - a) * min(1, (i + 1.09) / count)
        ends = []
        for spot, more in ((p, .020), (q, .012)):
            low, top = line(more), line(more + thick)
            ends.append([spot + c for c in low] + [spot + c for c in reversed(top)])
        n = len(ends[0])
        mesh = raw(ends[0] + ends[1], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(k, k + n, (k + 1) % n + n, (k + 1) % n) for k in range(n)])
        shape = bmesh.new()
        shape.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
        shape.to_mesh(mesh)
        shape.free()
        finish(mesh, surface, edge=.0015, rounds=1)
    rod(surface, a + out * .034, b + out * .034, .020, 12, edge=.003)
