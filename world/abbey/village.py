"""The timber-framed places: the village, the mill, the farm, the hunter's lodge and the charcoal camp.

A house is a rubble foot, a dark oak frame with lime between, and a high roof. Its walls come in bays of 2 m with
different frames; roofs in bays of 3 m along the ridge with ends of three kinds. STYLES says how each house of the plan
is put together, so that few pieces make a street of different houses.
"""
from kit import *
from kit import raw
from shared import block, face, lantern, masonry, opening, pierced, reveal, spread, stairheads, strip, wall_parts
from stage import dresses, piece

WALL, OUTER, INNER = .2, .19, .185      # half a wall's box; where the plaster lies on both sides
FOOT, LEAN = .55, .12                   # height of the rubble foot; how far an upper floor leans out
DARK, PALE, LIME = "oak_dark", "oak", "lime"


# ------------------------------------------------------------------------------------------------ helpers

def bar(surface, path, profile, out, closed=True, caps=True, sizes=None, uv=None):
    """An outline (across, out) carried along a line of points; at bends its sides stay parallel. Few triangles: no
    round edges but those of the outline. closed=False leaves out the side from the last to the first point."""
    path, out = [V(p) for p in path], V(out).normalized()
    last, n = len(path) - 1, len(profile)
    points = []
    for i, p in enumerate(path):
        d0 = (path[max(i, 1)] - path[max(i, 1) - 1]).normalized()
        d1 = (path[min(i, last - 1) + 1] - path[min(i, last - 1)]).normalized()
        across = out.cross((d0 + d1).normalized()).normalized() / max(.5, math.cos(d0.angle(d1, 0) / 2))
        k = sizes[i] if sizes else 1
        points += [p + across * (a * k) + out * (b * k) for a, b in profile]
    area = sum(profile[i - 1][0] * profile[i][1] - profile[i][0] * profile[i - 1][1] for i in range(n))
    faces, where = [], []
    run, along = [0], [0]
    for q in range(n):
        run.append(run[-1] + math.dist(profile[q], profile[(q + 1) % n]))
    for a, b in zip(path, path[1:]):
        along.append(along[-1] + (b - a).length)
    du, dv = dice().random() * 5, dice().random() * 5
    for i in range(last):
        for q in range(n if closed else n - 1):
            r = (q + 1) % n
            f = [(i * n + q, run[q], along[i]), (i * n + r, run[q + 1], along[i]), ((i + 1) * n + r, run[q + 1], along[i + 1]), ((i + 1) * n + q, run[q], along[i + 1])]
            f = f if area < 0 else f[::-1]
            faces.append([c[0] for c in f]), where.append([(c[1] + du, c[2] + dv) for c in f])
    if caps:
        for i, back in ((0, area < 0), (last, area > 0)):
            f = list(range(n))[::-1 if back else 1]
            faces.append([i * n + q for q in f]), where.append([(profile[q][0] + du, profile[q][1] + dv) for q in f])
    return sheet(surface, points, faces, where)


def sheet(surface, points, faces, where):
    """One part from points, faces and the place of every corner in the picture."""
    mesh = raw(points, faces)
    layer = mesh.uv_layers.new(name="UVMap")
    k = 0
    for f in where:
        for uv in f:
            layer.data[k].uv = uv
            k += 1
    return finish(mesh, surface, edge=0, uv=False)


def outline(wide, deep, c):
    """A squared timber seen from its end, its front at 0: chamfered if c."""
    w = wide / 2
    if c:
        return [(-w, -deep), (-w, -c), (-w + c, 0), (w - c, 0), (w, -c), (w, -deep)]
    return [(-w, -deep), (-w, 0), (w, 0), (w, -deep)]


def timber(path, wide, y, level, side=-1, deep=None, surface=DARK, caps=False, c=.014):
    """A timber of the frame that lies in a wall, along points x, z; its front lies at y and looks to -y (side -1) or +y."""
    path = [(x, y, z) for x, z in path]
    if level >= 2:
        return bar(surface, path[:1] + path[-1:], [(-wide / 2, 0), (wide / 2, 0)], (0, side, 0), closed=False, caps=False)
    return bar(surface, path, outline(wide, deep or .07, c if level == 0 else 0), (0, side, 0), closed=False, caps=caps)


def spar(surface, a, b, wide, high, level, c=.016, out=(0, 0, 1), caps=True, path=None):
    """A free timber seen from all sides; its top looks to `out`."""
    w, h = wide / 2, high / 2
    if level == 0 and c:
        ring = [(-w, -h + c), (-w, h - c), (-w + c, h), (w - c, h), (w, h - c), (w, -h + c), (w - c, -h), (-w + c, -h)]
    else:
        ring = [(-w, -h), (-w, h), (w, h), (w, -h)]
    return bar(surface, path or [a, b], ring, out, caps=caps)


def round_(surface, a, b, radius, sides=8, caps=True, r1=None, path=None):
    """A pole or log."""
    ring = [(radius * math.cos(2 * pi * i / sides), radius * math.sin(2 * pi * i / sides)) for i in range(sides)]
    line = path or [a, b]
    d = (V(line[-1]) - V(line[0])).normalized()
    out = V((0, 0, 1)) if abs(d.z) < .8 else V((0, 1, 0))
    return bar(surface, line, ring, (out - d * out.dot(d)), caps=caps, sizes=[1 + ((r1 or radius) / radius - 1) * i / (len(line) - 1) for i in range(len(line))])


def peg(x, z, y, level, side=-1):
    if level == 0:
        r = .017
        with placed((x, y, z), turned(0, 0, 0 if side < 0 else pi)):
            bar(PALE, [(0, .01, 0), (0, -.014, 0)], [(r * math.cos(a), r * math.sin(a)) for a in (pi / 4, 3 * pi / 4, 5 * pi / 4, 7 * pi / 4)], (0, 0, 1))


def board(surface, x0, x1, z0, z1, y, thick, level, side=-1, c=.006, caps=True):
    """An upright board with its front at y."""
    x = (x0 + x1) / 2
    bar(surface, [(x, y, z0), (x, y, z1)], outline(x1 - x0, thick, c if level == 0 else 0), (0, side, 0), closed=False, caps=caps and level < 2)


def quads(surface, *four):
    for points in four:
        face(surface, *points)


def blob(surface, size, middle=(0, 0, 0), turn=None, level=0, square=.55, rough=.0, sides=None, grain=2):
    """A stuffed or heaped thing: a round-cornered body. square 1 is a ball, small values are nearly boxes."""
    n, m = sides or ((14, 7), (9, 4), (6, 3), (4, 2))[level]
    pw = lambda v, e: math.copysign(abs(v) ** e, v)
    points, faces, where = [], [], []
    shake = [[dice().uniform(1 - rough, 1 + rough) for _ in range(n)] for _ in range(m + 1)]
    for j in range(m + 1):
        t = -pi / 2 + pi * j / m
        for i in range(n):
            a = 2 * pi * (i + .5) / n
            k = shake[j][i]
            points.append((size[0] / 2 * pw(math.cos(t), square) * pw(math.cos(a), square) * k, size[1] / 2 * pw(math.cos(t), square) * pw(math.sin(a), square) * k,
                           size[2] / 2 * pw(math.sin(t), square) * (k if 0 < j < m else 1)))
    for j in range(m):
        for i in range(n):
            f = (j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i)
            if j == 0:
                f = (0, f[2], f[3])
            elif j == m - 1:
                f = (f[0], f[1], (j + 1) * n)
            faces.append(f)
    mesh = raw(points, faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.delete(shape, geom=[v for v in shape.verts if not v.link_faces], context="VERTS")
    shape.to_mesh(mesh)
    shape.free()
    thing = finish(mesh, surface, at(middle, turn), edge=0, grain=grain)
    for one in mesh.uv_layers[0].data if surface == "thatch" else ():       # loose hay is finer than a roof's coats
        one.uv = (one.uv[0] * 2.3, one.uv[1] * 1.3)
    return thing


def arc(x0, z0, x1, z1, bow, steps):
    """A line from one point to the other that bends to its left."""
    a, b = V((x0, z0)), V((x1, z1))
    side = V((a.y - b.y, b.x - a.x)).normalized() * bow
    return [tuple(a + (b - a) * t + side * 4 * t * (1 - t)) for t in (i / steps for i in range(steps + 1))]


def dial(surface, r, thick, place, turn, level):
    """The guild's sign: a wheel of twelve teeth and six spokes."""
    if level:
        return plate(surface, circle(r, 12), thick, place, turn, edge=0)
    ring = [(q * math.cos(a), q * math.sin(a)) for i in range(12) for f, q in ((-.30, r * .86), (-.20, r), (.20, r), (.30, r * .86)) for a in (2 * pi * (i + f) / 12,)]
    holes = [[(q * math.cos(a), q * math.sin(a)) for a, q in ((b + .10, r * .68), (b + pi / 6, r * .70), (b + pi / 3 - .10, r * .68), (b + pi / 3 - .30, r * .26), (b + .30, r * .26))] for b in (pi / 3 * i for i in range(6))]
    plate(surface, ring, thick, place, turn, holes=holes, edge=0)
    lathe(surface, [(r * .14, -thick), (r * .14, thick), (0, thick)], place, turn, sides=8)


# ------------------------------------------------------------------------------------------------ house walls

def foot(x0, x1, level, pad=None):
    """The rubble foot with its sloping top; a pad of cut stone lies in it under each post."""
    if level == 3:
        return
    y = -OUTER
    face("rubble", (x0, y - .06, 0), (x1, y - .06, 0), (x1, y - .06, FOOT - .06), (x0, y - .06, FOOT - .06))
    face("stone_cut", (x0, y - .06, FOOT - .06), (x1, y - .06, FOOT - .06), (x1, y, FOOT), (x0, y, FOOT))
    if pad is not None and level < 2:
        box("stone_cut", (.34, .10, FOOT - .02), (pad, y - .03, (FOOT - .02) / 2), edge=.014 if level == 0 else 0, rounds=1)


def lining(x0, x1, high, level, posts=()):
    """The inner side of a wall: lime, a skirting board, thin posts and the plate under the ceiling."""
    face(LIME, (x1, INNER, 0), (x0, INNER, 0), (x0, INNER, high), (x1, INNER, high))
    if level > 1:
        return
    x = (x0 + x1) / 2
    bar(DARK, [(x0, INNER, .10), (x1, INNER, .10)], outline(.20, .03, .008 if level == 0 else 0), (0, 1, 0), closed=False, caps=False) if level == 0 else None
    for p in posts:
        timber([(p, .2 if level == 0 else 0), (p, high - .2)], .17, INNER + .03, level, 1, .04)
    del x


def weave(x, z, wide, high, y, level):
    """Bare wattle: upright stakes with withies woven round them, before the dark straw of the daub."""
    quads("thatch", [(x - wide / 2, y + .035, z - high / 2), (x + wide / 2, y + .035, z - high / 2), (x + wide / 2, y + .035, z + high / 2), (x - wide / 2, y + .035, z + high / 2)])
    if level:
        return
    n, rows = 4, int(high / .062)
    for i in range(n):
        s = x - wide / 2 + wide * (i + .5) / n
        bar(PALE, [(s, y + .012, z - high / 2), (s, y + .012, z + high / 2)], [(-.02, -.01), (0, .008), (.02, -.01)], (0, -1, 0), closed=False, caps=False)
    for r in range(rows):
        h = z - high / 2 + high * (r + .5) / rows
        line = [(x - wide / 2 + wide * i / n, y + .022 * (-1) ** (i + r) * (0 < i < n), h) for i in range(n + 1)]
        bar(PALE, line, [(-.027, .0), (0, .018), (.027, .0)], (0, -1, 0), closed=False, caps=False)


def broken(x0, x1, z0, z1, at_, size, y, level):
    """Plaster with a piece fallen out: an uneven hole whose rim shows how thick it is, and the wattle in it."""
    (cx, cz), (a, b) = at_, size
    angles = sorted([2 * pi * i / 15 for i in range(15)] + [math.atan2(q - cz, p - cx) % (2 * pi) for p in (x0, x1) for q in (z0, z1)])
    rim, edge = [], []
    for t in angles:
        c, s, k = math.cos(t), math.sin(t), .80 + .17 * math.sin(2 * t + 1.1) + .13 * math.sin(3 * t + .4) + dice().uniform(-.05, .05)
        rim.append((cx + a * c * k, cz + b * s * k))
        far = min(((x1 if c > 0 else x0) - cx) / c if abs(c) > 1e-9 else 9e9, ((z1 if s > 0 else z0) - cz) / s if abs(s) > 1e-9 else 9e9)
        edge.append((cx + c * far, cz + s * far))
    points = [(p, y, q) for p, q in edge] + [(p, y, q) for p, q in rim] + [(cx + (p - cx) * .97, y + .035, cz + (q - cz) * .97) for p, q in rim]
    n, faces = len(angles), []
    for i in range(n):
        j = (i + 1) % n
        faces += [(i, j, n + j, n + i), (n + i, n + j, 2 * n + j, 2 * n + i)]
    sheet(LIME, points, faces, [[(points[k][0], points[k][2]) for k in f] for f in faces])
    weave(cx, cz, a * 2.2, b * 2.2, y + .02, level)


def frame(kind, w, low, high, y, level, upper=False):
    """What stands between the sill and the plate of a bay from -w to w; its left post belongs to it, the next bay brings the right one."""
    m = low + (high - low) * .52                    # the rail
    post, thin = .20, .14
    T = lambda path, wide=thin, out=0: timber(path, wide, y - .045 - out, level)
    steps = (6, 2, 1, 1)[level]
    left = -w + post / 2
    if kind == "studs":
        for k in range(1, 4):
            T([(-w + 2 * w * k / 4 + .03, low), (-w + 2 * w * k / 4 + .03, high)])
        if level < 2:
            T([(-w, m), (w, m)], .12, .004)
    elif kind == "arch":                            # two bent braces that meet in a point below the plate
        for s in (-1, 1):
            T(arc(s * (w - .12), low, s * .04, high - .01, s * (w * .17), steps), .17, -.004)
        T([(0, low), (0, high)], .13, -.008)
        if level < 2:
            T([(-w, m - .25), (w, m - .25)], .13, -.012)
    elif kind == "cross":                           # a cross of bent timbers under the rail, a stud above it
        for s in (-1, 1):
            T(arc(-s * (w - .16), low, s * (w - .10), m - .06, s * .07, steps), .14, -.004 * (s > 0))
        T([(-w, m), (w, m)], .15, .004)
        T([(.03, m), (.03, high)])
    elif kind == "point":                           # chevrons: rising to the middle below, and again above
        T([(-w, m), (w, m)], .14, .004)
        for a, b in ((low, m), (m, high)):
            for s in (-1, 1):
                if level < 2 or a == low:
                    T([(s * (w - .1), a + .03), (s * .03, b - .02)], .13, -.004 * (s > 0))
    elif kind == "brace":                           # one long brace, and a panel that has lost its plaster
        T([(-w, m), (w, m)], .15, .004)
        T([(.06, low), (.06, high)], thin)
        T(arc(-w + .2, m + .05, .0, high, -.05, steps), .14, -.004)
    if level < 2:
        T([(left, low), (left, high)], post, .01)
        for z in (low + .10, high - .10) + ((m,) if kind != "arch" else (m - .25,)):
            peg(left - .04, z, y - .055, level), peg(left + .04, z, y - .055, level)
        if kind == "arch":
            peg(0, high - .22, y - .04, level), peg(0, high - .34, y - .04, level)


def plaster(w, low, high, y, level, hole=False):
    if hole and level < 2:
        m = low + (high - low) * .52
        broken(.06, w, low, m, (.06 + (w - .06) * .52, low + (m - low) * .52), ((w - .06) * .42, (m - low) * .44), y, level)
        face(LIME, (-w, y, low), (.06, y, low), (.06, y, m), (-w, y, m))
        low = m
    face(LIME, (-w, y, low), (w, y, low), (w, y, high), (-w, y, high))


def holed(surface, w, high, h, sill, tall, y, low=0.0, inner=INNER):
    """Both sides of a wall with an opening, as plain as can be."""
    for a, b, c, d in ((-w, -h, low, high), (h, w, low, high), (-h, h, tall, high)) + (((-h, h, low, sill),) if sill else ()):
        quads(surface, [(a, y, c), (b, y, c), (b, y, d), (a, y, d)], [(b, inner, c), (a, inner, c), (a, inner, d), (b, inner, d)])


def jetty(x0, x1, level):
    """The foot of an upper floor: the ends of its beams under a moulded sill. z 0 is the upper floor."""
    y = -OUTER - LEAN
    if level > 1:
        face(DARK, (x0, y, -.3), (x1, y, -.3), (x1, y, .1), (x0, y, .1))
        return
    n = max(1, round((x1 - x0) / .5))
    for k in range(n):
        x = x0 + (x1 - x0) * (k + .5) / n
        spar(DARK, (x, -.05, -.20), (x, y - .03, -.20), .13, .19, level, .012, caps=True)
    face(DARK, (x0, -.16, -.32), (x1, -.16, -.32), (x1, -.16, -.10), (x0, -.16, -.10))
    c = .025
    bar(DARK, [(x0, y, 0), (x1, y, 0)], [(-.11, -.2), (-.11, .02), (-.07, .05), (.07, .05), (.11, .01), (.11, -.2)] if level == 0 else outline(.22, .1, 0), (0, -1, 0), closed=False, caps=False)
    del c


@piece(tris=(800, 190, 26, 8))
def ground_bay(level, frame_="arch", high=3.2):
    """2 m of a ground floor's wall."""
    w, y = 1.0, -OUTER
    if level == 3:
        return quads(LIME, [(-w, y, 0), (w, y, 0), (w, y, high), (-w, y, high)], [(w, INNER, 0), (-w, INNER, 0), (-w, INNER, high), (w, INNER, high)])
    foot(-w, w, level, -w + .1)
    plaster(w, FOOT, high, y, level, frame_ == "brace")
    timber([(-w, FOOT + .08), (w, FOOT + .08)], .18, y - .05, level)
    timber([(-w, high - .11), (w, high - .11)], .22, y - .05, level)
    frame(frame_, w, FOOT + .15, high - .2, y, level)
    lining(-w, w, high, level, (-w + .1,))


@piece(tris=(800, 190, 26, 8))
def upper_bay(level, frame_="arch", high=2.7):
    """2 m of an upper floor's wall that leans out; z 0 is its floor, the ends of the beams hang below."""
    w, y = 1.0, -OUTER - LEAN
    if level == 3:
        return quads(LIME, [(-w, y, -.3), (w, y, -.3), (w, y, high), (-w, y, high)], [(w, INNER, 0), (-w, INNER, 0), (-w, INNER, high), (w, INNER, high)])
    jetty(-w, w, level)
    plaster(w, 0, high, y, level, frame_ == "brace")
    timber([(-w, high - .10), (w, high - .10)], .20, y - .05, level)
    frame(frame_, w, .10, high - .18, y, level)
    lining(-w, w, high, level, (-w + .1,))


def hour(x, z, y, level, tall=.11):
    """The hour stroke of the guild, cut into a lintel: a narrow notch under a small round."""
    if level == 0:
        for a in (-.05, 0, .05):
            quads("stone_cut", [(x + a - .008, y - .003, z - tall / 2), (x + a, y - .003, z - tall / 2 - .02), (x + a + .008, y - .003, z - tall / 2), (x + a + .008, y - .003, z + tall / 2), (x + a - .008, y - .003, z + tall / 2)])


@piece(tris=(1000, 200, 40, 12))
def door_bay(level, wide=1.6, tall=2.3, high=3.2):
    """A way in or out, with half a metre of wall on both sides."""
    w, h, y = wide / 2 + .5, wide / 2, -OUTER
    hole = [(-h, 0), (-h, tall), (0, tall), (h, tall), (h, 0)]
    if level == 3:
        return holed(LIME, w, high, h, 0, tall, y)
    pierced(LIME, -w, w, 0, high, hole, y, -1)
    pierced(LIME, -w, w, 0, high, hole, INNER, 1)
    if level == 2:
        reveal(DARK, hole, y, INNER)
    for s in (-1, 1):
        a, b = sorted((s * (h + .16), s * w))
        foot(a, b, level)
        timber([(s * (h + .09), 0), (s * (h + .09), high - .2)], .18, y - .06, level, deep=.42)
        if level < 2:
            timber([(a, FOOT + .08), (b, FOOT + .08)], .18, y - .05, level)
            peg(s * (h + .09), tall + .07, y - .06, level), peg(s * (h + .09), tall + .19, y - .06, level)
            timber([(s * .28, tall + .2), (s * .28, high - .2)], .12, y - .045, level)
    timber([(-w, high - .11), (w, high - .11)], .22, y - .05, level)
    # The lintel rises to a low point in its middle.
    if level < 2:
        plate(DARK, [(-h - .24, tall), (h + .24, tall), (h + .24, tall + .22), (0, tall + .32), (-h - .24, tall + .22)], .43, (0, y - .085 + .215, 0), X90, edge=.012 if level == 0 else 0, rounds=1)
        hour(0, tall + .15, y - .085, level)
        block("stone_cut", (-h, y - .08, -.05), (h, INNER + .04, .045), leave="dew")
        # The way out is pale on its inner side, with the lamp above it.
        for s in (-1, 1):
            n = 5 if level == 0 else 1
            for k in range(n):
                d = .24 if k % 2 == 0 else .18
                box("stone_cut", (d, .05, tall / n - .005), (s * (h + d / 2), INNER + .015, tall * (k + .5) / n), edge=.008 if level == 0 else 0, rounds=1)
        plate("stone_cut", [(-h - .24, tall), (h + .24, tall), (h + .24, tall + .18), (0, tall + .28), (-h - .24, tall + .18)], .05, (0, INNER + .015, 0), X90, edge=.008 if level == 0 else 0, rounds=1)
        lantern((0, INNER + .30, 2.74), level, watts=170)
    else:
        timber([(-h - .24, tall + .12), (h + .24, tall + .12)], .24, y - .06, level)


def planks(x0, x1, z0, z1, y, thick, level, n, surface=PALE, side=-1):
    for k in range(n):
        g = .004 if level == 0 else 0
        board(surface, x0 + (x1 - x0) * k / n + g, x0 + (x1 - x0) * (k + 1) / n - g, z0, z1, y - side * dice().uniform(0, .004) * (level == 0), thick, level, side)


@piece(tris=(900, 200, 20, 8))
def door_leaves(level, wide=1.6, tall=2.2):
    """Both leaves of a plank door, open and flat against the wall: its box ends at y -0.2."""
    b = wide / 2 - .02
    for s in (-1, 1):
        x0, x1 = sorted((s * (wide / 2 + .06), s * (wide / 2 + .06 + b)))
        y = -.325
        if level == 3:
            block(PALE, (x0, y, .06), (x1, -.27, tall), leave="nduew")
            continue
        # Open, a leaf shows the side with its ledges.
        planks(x0, x1, .06, tall, y + .014, .05, min(level, 1 if level else 0), 4 if level < 2 else 1)
        if level < 2:
            for z in (.32, tall - .28):
                bar(DARK, [(x0 + .03, y, z), (x1 - .03, y, z)], outline(.13, .03, .008 if level == 0 else 0), (0, -1, 0), closed=False)
            bar(DARK, [(x0 + .1, y + .002, .40), (x1 - .1, y + .002, tall - .36)] if s > 0 else [(x1 - .1, y + .002, .40), (x0 + .1, y + .002, tall - .36)], outline(.11, .03, .008 if level == 0 else 0), (0, -1, 0), closed=False)
        if level == 0:
            for z in (.32, tall - .28):
                a = s * (wide / 2 + .03)
                bar("iron_forged", [(a, y - .006, z), (a + s * .52, y - .006, z), (a + s * .60, y - .006, z)], [(-.02, -.004), (-.02, .004), (.02, .004), (.02, -.004)], (0, -1, 0), sizes=[1, .8, .1])
                rod("iron_forged", (a, y + .01, z - .05), (a, y + .01, z + .05), .016, sides=6, edge=0)
            tube("iron_forged", (s * (wide / 2 + b - .02), y - .004, 1.12), (s * (wide / 2 + b - .02), y - .016, 1.12), .055, .040, sides=10, edge=0)


@piece(tris=(1300, 350, 44, 16))
def window_bay(level, upper=False, wide=1.2, sill=.9, tall=2.1):
    """An opening to climb through, its shutters open and flat against the wall."""
    high, y = (2.7, -OUTER - LEAN) if upper else (3.2, -OUTER)
    w, h, low = wide / 2 + .5, wide / 2, .0
    hole = [(-h, sill), (-h, tall), (0, tall), (h, tall), (h, sill)]
    if level == 3:
        return holed(LIME, w, high, h, sill, tall, y, -.3 if upper else 0)
    pierced(LIME, -w, w, low, high, hole, y, -1)
    pierced(LIME, -w, w, 0, high, hole, INNER, 1)
    if level == 2:
        reveal(DARK, hole, y, INNER), quads(DARK, [(-h, y, sill), (h, y, sill), (h, INNER, sill), (-h, INNER, sill)])
    if upper:
        jetty(-w, w, level)
    else:
        foot(-w, w, level)
    base = .1 if upper else FOOT + .08
    timber([(-w, high - .11), (w, high - .11)], .20, y - .05, level)
    if level < 2:
        if not upper:
            timber([(-w, base), (w, base)], .18, y - .05, level)
        for s in (-1, 1):
            timber([(s * (h + .07), base), (s * (h + .07), high - .2)], .14, y - .055, level, deep=.36 - y - OUTER)
            timber([(s * (w - .10), base), (s * (w - .10), high - .2)], .20, y - .05, level)
            peg(s * (h + .07), sill - .07, y - .055, level), peg(s * (h + .07), tall + .08, y - .055, level)
        spar(DARK, (-h - .22, (y + INNER) / 2 - .03, sill - .05), (h + .22, (y + INNER) / 2 - .03, sill - .05), INNER - y + .17, .13, level, .015)
        spar(DARK, (-h - .22, (y + INNER) / 2 - .02, tall + .07), (h + .22, (y + INNER) / 2 - .02, tall + .07), INNER - y + .09, .14, level, .012)
        # Pointed brackets under the sill.
        for s in (-1, 1):
            timber(arc(s * (w - .2), base, s * .05, sill - .1, s * .06, (4, 1)[level]), .12, y - .042, level)
        for s in (-1, 1):                               # pale inside, as every way out
            box("stone_cut", (.12, .03, tall - sill), (s * (h + .06), INNER + .012, (tall + sill) / 2), edge=.006 if level == 0 else 0, rounds=1)
        box("stone_cut", (wide + .24, .03, .12), (0, INNER + .012, tall + .06), edge=.006 if level == 0 else 0, rounds=1)
        box("stone_cut", (wide + .3, .10, .06), (0, INNER + .03, sill - .02), edge=.006 if level == 0 else 0, rounds=1)
        lantern((0, INNER + .28, 2.42), level, watts=90)
    # Shutters: planks, two ledges, straps.
    for s in (-1, 1):
        x0, x1 = sorted((s * (h + .03), s * (h + .60)))
        front = y - .098
        if level == 2:
            face(PALE, (x0, front, sill), (x1, front, sill), (x1, front, tall), (x0, front, tall))
            continue
        planks(x0, x1, sill + .02, tall - .02, front + .012, .035, level, 3)
        for z in (sill + .22, tall - .22):
            bar(DARK, [(x0 + .02, front, z), (x1 - .02, front, z)], outline(.09, .02, .006 if level == 0 else 0), (0, -1, 0), closed=False)
            if level == 0:
                bar("iron_forged", [(s * h, front - .005, z), (s * (h + .36), front - .005, z), (s * (h + .42), front - .005, z)], [(-.014, -.004), (-.014, .003), (.014, .003), (.014, -.004)], (0, -1, 0), sizes=[1, .8, .1])
        if level == 0:                                  # a pointed hole to look out by
            plate("iron_forged", [(-.03, -.05), (.03, -.05), (.03, .02), (0, .07), (-.03, .02)], .002, (s * (h + .31), front + .008, (sill + tall) / 2), X90, edge=0)


@piece(tris=(700, 130, 24, 12))
def house_corner(level, upper=False):
    """The post at a corner, its outer edge at 0, 0; the walls run to +x and +y."""
    out = LEAN if upper else 0
    low, high = (-.3, 2.7) if upper else (0, 3.2)
    p = .2 - OUTER - out - .003                                 # the plaster's plane, a hair before that of the bays
    reach = .41
    for turn in (0, 1):
        # Side 0 looks to -y, side 1 to -x.
        q = (lambda a, b, c: (a, b, c)) if turn == 0 else (lambda a, b, c: (b, a, c))
        base = FOOT if not upper else low
        pts = [q(p, p, base), q(reach, p, base), q(reach, p, high), q(p, p, high)]
        face(LIME, *(pts if turn == 0 else pts[::-1]))
    if level == 3:
        return
    e = p - .062
    size = .30
    if upper:
        spar(DARK, (e + size / 2, e + size / 2, low + .02), (e + size / 2, e + size / 2, high), size, size, level, .022, out=(0, 1, 0), caps=level < 2)
        if level < 2:                                           # a pointed foot hangs below the post
            lathe(DARK, [(0, low - .16), (.06, low - .10), (.17, low + .03)], (e + size / 2, e + size / 2, 0), turned(0, 0, pi / 4), sides=4)
            spar(DARK, (.42, .42, low + .08), (e + .1, e + .1, low + .08), .16, .2, level, .014)
    else:
        spar(DARK, (e + size / 2, e + size / 2, FOOT - .02), (e + size / 2, e + size / 2, high), size, size, level, .022, out=(0, 1, 0), caps=False)
        n = 3 if level == 0 else 1
        for k in range(n):
            a, b = (.46, .36) if k % 2 == 0 else (.36, .46)
            block_ = (a, b, (FOOT + .02) / n - .005)
            box("stone_cut", block_, (a / 2 - .075, b / 2 - .075, (FOOT + .02) * (k + .5) / n), edge=.014 if level == 0 else 0, rounds=1)
    if level == 0:
        for z in (low + .5, high - .12, high - .24):
            peg(e + size / 2, z, e, 0)
            with placed((0, 0, 0), turned(0, 0, -pi / 2)):
                peg(-e - size / 2, z, e, 0)


@piece(tris=(1800, 250, 40, 8))
def hearth_bay(level, high=3.2):
    """2 m of rubble in a framed wall, with the fireplace on its inner side: in the wall's own thickness, its hood above heads."""
    w, y = 1.0, -OUTER
    if level == 3:
        return quads("rubble", [(-w, y, 0), (w, y, 0), (w, y, high), (-w, y, high)], [(w, INNER, 0), (-w, INNER, 0), (-w, INNER, high), (w, INNER, high)])
    face("rubble", (-w, y - .04, 0), (w, y - .04, 0), (w, y - .04, high), (-w, y - .04, high))
    timber([(-w + .1, 0), (-w + .1, high - .2)], .2, y - .055, level)
    timber([(-w, high - .11), (w, high - .11)], .22, y - .055, level)
    wide, spring = 1.24, .62
    over = pointed(wide, spring, (6, 3, 1, 1)[level], .72)
    hole = [(-wide / 2, 0), *over, (wide / 2, 0)]
    pierced("rubble", -w, w, 0, high, hole, INNER, 1)
    reveal("stone_cut", hole, -.10, INNER)
    face("rubble", (wide / 2, -.10, 0), (-wide / 2, -.10, 0), (-wide / 2, -.10, 1.7), (wide / 2, -.10, 1.7))
    if level == 2:
        return
    pointed_stones("stone_cut", wide, spring, .22, .12, (0, INNER + .05, 0), sharp=.72, stones=(4, 2)[level], edge=.01 if level == 0 else 0, joint=.006)
    for s in (-1, 1):
        box("stone_cut", (.22, .12, spring - .004), (s * (wide / 2 + .11), INNER + .05, spring / 2), edge=.01 if level == 0 else 0, rounds=1)
        plate("stone_cut", [(INNER, 1.72), (INNER + .14, 1.94), (INNER + .46, 1.94), (INNER + .46, 2.05), (INNER, 2.05)], .16, (s * .78, 0, 0), turned(0, 0, pi / 2) @ X90, edge=.01 if level == 0 else 0, rounds=1)
    spar(DARK, (-.98, INNER + .28, 2.12), (.98, INNER + .28, 2.12), .44, .16, level)
    a, b, z0, z1 = .92, .45, 2.2, high                          # the hood
    p0, p1 = [(-a, INNER, z0), (-a, INNER + .46, z0), (a, INNER + .46, z0), (a, INNER, z0)], [(-b, INNER, z1), (-b, INNER + .24, z1), (b, INNER + .24, z1), (b, INNER, z1)]
    for i in range(3):
        face(LIME, p0[i + 1], p0[i], p1[i], p1[i + 1])
    if level == 0:                                              # cold ash and two iron dogs
        for s in (-1, 1):
            beam("iron_forged", (s * .3, .02, 0), (s * .3, .02, .34), .03, edge=0), beam("iron_forged", (s * .3, -.08, .1), (s * .3, INNER, .1), .025, edge=0)
        for k, (x, z, r) in enumerate(((-.05, .16, .055), (.04, .27, .05), (.0, .07, .06))):
            round_(DARK, (x - .4, .03, z), (x + .4, .05, z + .02), r, 7)


# ------------------------------------------------------------------------------------------------ floors, stairs, beams

@piece(tris=(700, 90, 8, 4))
def house_deck(level):
    """3 x 3 m of an upper floor, 0.3 thick: boards along y above, under it boards and beams along x that hang below."""
    w = 1.5
    if level > 1:
        quads(PALE, [(-w, -w, .3), (w, -w, .3), (w, w, .3), (-w, w, .3)], [(-w, w, 0), (w, w, 0), (w, -w, 0), (-w, -w, 0)])
        return
    n = 12 if level == 0 else 1
    if level == 0:
        face(DARK, (-w, -w, .285), (w, -w, .285), (w, w, .285), (-w, w, .285))
    for k in range(n):
        x = -w + 2 * w * (k + .5) / n
        ends = (-w, dice().uniform(-1, 1), w) if k % 3 == 1 and level == 0 else (-w, w)
        for a, b in zip(ends, ends[1:]):
            g = .003 if level == 0 else 0
            bar(PALE, [(x, a + g, .3), (x, b - g, .3)], outline(2 * w / n - .006 * (level == 0), .02, .005 if level == 0 else 0), (0, 0, 1), closed=False, caps=False)
    m = 8 if level == 0 else 1
    for k in range(m):                                          # the ceiling's boards lie across the beams
        x = -w + 2 * w * (k + .5) / m
        bar(PALE, [(x, -w, 0), (x, w, 0)], outline(2 * w / m - .004 * (level == 0), .02, .006 if level == 0 else 0), (0, 0, -1), closed=False, caps=False)
    for y in (-1, 0, 1):
        bar(DARK, [(-w, y, -.13), (w, y, -.13)], outline(.16, .13, .016 if level == 0 else 0), (0, 0, -1), closed=False, caps=False)


@piece(tris=(700, 160, 24, 8))
def house_girder(level):
    """The great beam under a ceiling, 8 m along y, with bent braces from the walls that begin above heads. z 0 is the ceiling."""
    h, z = 4.0, -.13
    if level > 1:
        block(DARK, (-.13, -h, z - .28), (.13, h, z), leave="uns" if level == 2 else "un")
        return
    spar(DARK, (0, -h, z - .15), (0, h, z - .15), .27, .30, level, .035, caps=False)
    for s in (-1, 1):
        path = arc(s * (h - .06), z - .59, s * (h - 1.0), z - .27, -s * .07, (6, 2)[level])
        spar(DARK, 0, 0, .15, .19, level, .016, out=(1, 0, 0), path=[(0, a, b) for a, b in path])
        if level == 0:                                          # a carved pad on the wall
            plate(DARK, [(-.11, -.98), (0, -1.12), (.11, -.98), (.11, -.0), (-.11, -.0)], .07, (0, s * (h - .02), z), X90, edge=.012, rounds=1)


@piece(tris=(1500, 320, 60, 8))
def house_stair(level, many=12, high=3.5, wide=1.6):
    """Steps between two strings, the room below them closed with boards. The foot of the first step at 0, 0, going up along +y."""
    rise, run, w = high / many, .5, wide / 2
    end = many * run
    if level == 3:
        quads(PALE, [(-w, 0, 0), (w, 0, 0), (w, end, high), (-w, end, high)], [(w, 0, 0), (w, end, 0), (w, end, high)], [(w, end, 0), (-w, end, 0), (-w, end, high), (w, end, high)])
        return
    for k in range(many):
        y, z = k * run, (k + 1) * rise
        if level == 2:
            quads(PALE, [(-w, y, z - rise), (w, y, z - rise), (w, y, z), (-w, y, z)], [(-w, y, z), (w, y, z), (w, y + run, z), (-w, y + run, z)])
            continue
        bar(PALE, [(-w, y + run / 2 - .015, z), (w, y + run / 2 - .015, z)], outline(run + .05, .05, .012 if level == 0 else 0), (0, 0, 1), closed=False, caps=False)
        face(DARK, (-w, y + .02, z - rise), (w, y + .02, z - rise), (w, y + .02, z - .03), (-w, y + .02, z - .03))
    slope = rise / run
    for s in (-1, 1):
        x = s * (w + .0)
        line = [(-.06, -.0), (.55, -.0), (end + .02, slope * end - .42), (end + .02, high), (end - run + .1, high + .09 - slope * .4), (-.06, rise + .09)]
        line = [(-.06, 0), (.62, 0), (end + .02, slope * (end - .62)), (end + .02, high + .02), (end - .30, high + .02), (-.06, rise + .08)]
        if level < 2:
            plate(DARK, line, .07, (x, 0, 0), turned(0, 0, pi / 2) @ X90, edge=.012 if level == 0 else 0, rounds=1)
            # Boards from the string to the floor, a little behind it.
            n = 10 if level == 0 else 1
            for k in range(n):
                a, b = .70 + (end - .70) * k / n, .70 + (end - .70) * (k + 1) / n
                za, zb = slope * (a - .62) + .05, slope * (b - .62) + .05
                g = .004 if level == 0 else 0
                pts = [(x, a + g, 0), (x, b - g, 0), (x, b - g, zb), (x, a + g, za)]
                face(PALE, *(pts if s > 0 else pts[::-1]))
            for y in (.36 * end, .68 * end, end - .07):
                spar(DARK, (x, y, 0), (x, y, slope * (y - .62) + .05), .13, .09, level, .012, out=(1, 0, 0), caps=False)
        else:
            pts = [(x, 0, 0), (x, end, 0), (x, end, high), (x, 0, rise)]
            face(DARK, *(pts if s > 0 else pts[::-1]))
    # The back: a boarded wall with a low closed door to the room under the stairs.
    if level == 2:
        face(PALE, (w, end, 0), (-w, end, 0), (-w, end, high), (w, end, high))
        return
    planks(-w, w, .0, high - .3, end + .01, .03, level, 8 if level == 0 else 1, side=1)
    for a, b in (((-w, .1), (w, .1)), ((-w, 1.86), (w, 1.86)), ((-w, high - .34), (w, high - .34))):
        timber([a, b], .16, end + .05, level, 1, .05)
    for x in (-w + .06, -.36, .46, w - .06):
        timber([(x, 0), (x, 1.8 if abs(x) < .5 else high - .3)], .12, end + .055, level, 1, .05)
    # Trimmers round the hole in the floor above.
    for x in (-w - .0, w + .0):
        spar(DARK, (x, .0, high - .14), (x, end, high - .14), .06, .33, level, .01)
    spar(DARK, (-w, 0, high - .14), (w, 0, high - .14), .06, .33, level, .01)


# ------------------------------------------------------------------------------------------------ roofs

def roof_lines(span, over, slope, thick):
    """Half width and height of the eave and height of the ridge of the outer plane; z 0 is the top of the wall."""
    wall, lift = span / 2 + .15, thick * math.sqrt(1 + slope * slope)
    return wall + over, .02 - over * slope + lift, .02 + wall * slope + lift, lift


def coats(span, over, slope, thick, level, many):
    """The outline of a coated roof from below its eave to the ridge: [(how far up 0..1, out of the plane, down, run)]."""
    lip = .055 if level < 2 else 0
    out = [(0, -.02, -thick * .95), (0, lip, -thick * .55)] if level < 2 else [(0, 0, -thick)]
    n = many if level < 2 else 1
    for k in range(n):
        out += [(k / n, lip if k or level < 2 else 0, 0), ((k + 1) / n, 0, 0)]
    return out


def thatch_point(t, off, down, lines, slope):
    half, z0, z1, _ = lines
    k = math.sqrt(1 + slope * slope)
    return half * (1 - t) + off * slope / k - (down * .3 if down else 0) * 0, z0 + (z1 - z0) * t + off / k + down


RUN = lambda lines: math.hypot(lines[0], lines[2] - lines[1])


def cap_line(x0, x1, step):
    n = max(1, round((x1 - x0) / step))
    return [x0 + (x1 - x0) * i / (2 * n) for i in range(2 * n + 1)]


@piece(tris=(1400, 320, 30, 8))
def thatch_bay(level, span=10.0, over=.55, slope=1.2, many=5, open_=False, long=3.0):
    """3 m of a thatched roof along its ridge (x). open_: seen from below too, with its rafters."""
    w, thick = long / 2, .36
    lines = roof_lines(span, over, slope, thick)
    run = RUN(lines)
    for s in (-1, 1):
        rows, v = [], 0
        for t, off, down in coats(span, over, slope, thick, level, many):
            y, z = thatch_point(t, off, down, lines, slope)
            rows.append((y, z, t * run + down))
        points = [(x, s * y, z) for y, z, _ in rows for x in (-w, w)]
        faces, where = [], []
        for i in range(len(rows) - 1):
            f = [2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2]
            uv = [(-w, rows[i][2]), (w, rows[i][2]), (w, rows[i + 1][2]), (-w, rows[i + 1][2])]
            faces.append(f if s < 0 else f[::-1]), where.append(uv if s < 0 else uv[::-1])
        sheet("thatch", points, faces, where)
        if level == 3:
            continue
        # Below the eave, to the wall; or all the way up when the roof is open.
        y0, z0 = rows[0][0], rows[0][1]
        wall = span / 2 - .1
        y1, z1 = (0, .02 + (span / 2 + .15) * slope) if open_ else (wall, .02 + .25 * slope)
        pts = [(-w, s * y0, z0), (-w, s * y1, z1), (w, s * y1, z1), (w, s * y0, z0)]
        face("thatch", *(pts if s < 0 else pts[::-1]))
        if level < 2:
            n = (5, 3)[level]
            for k in range(n):
                x = -w + long * (k + .5) / n
                a, b = (x, s * (y0 - .16), z0 + .16 * slope - .06), (x, s * (y1 if open_ else wall), z1 - .06)
                spar(DARK, a, b, .11, .12, level, .01, out=(0, s * slope, 1), caps=not open_)
            if open_ and level == 0:
                for k in range(3):
                    t = (k + .6) / 3.3
                    spar(DARK, (-w, s * (span / 2) * (1 - t), .02 + (span / 2 * t + .15) * slope - .20), (w, s * (span / 2) * (1 - t), .02 + (span / 2 * t + .15) * slope - .20), .16, .20, level, .014, out=(0, s * slope, 1), caps=False)
        # The ridge's own coat, cut to points, held down by hazel rods.
        if level < 2:
            line = cap_line(-w, w, .5 if level == 0 else 3)
            low = [(x, 1 - (1.02 if i % 2 else .74) / run) for i, x in enumerate(line)] if level == 0 else [(x, 1 - .9 / run) for x in line]
            ridge_cap([(x, s, t) for x, t in low], lines, slope, run, level)
            if level == 0:
                for up in (.30, .62):
                    y, z = thatch_point(1 - up / run, .10, 0, lines, slope)
                    bar(PALE, [(-w, s * y, z), (w, s * y, z)], [(-.017, 0), (0, .016), (.017, 0)], (0, s * slope, 1), closed=False, caps=False)
                m = 6
                for k in range(m):
                    a, b = -w + long * k / m, -w + long * (k + 1) / m
                    for c, d in ((.30, .62), (.62, .30)):
                        p, q = thatch_point(1 - c / run, .108, 0, lines, slope), thatch_point(1 - d / run, .108, 0, lines, slope)
                        bar(PALE, [(a, s * p[0], p[1]), (b, s * q[0], q[1])], [(-.011, 0), (0, .012), (.011, 0)], (0, s * slope, 1), closed=False, caps=False)
    if level == 0:
        round_("thatch", (-w, 0, lines[2] + .07), (w, 0, lines[2] + .07), .13, 8, caps=False)


def ridge_cap(low, lines, slope, run, level, thick=.085):
    """The coat over the ridge from its lower edge [(x, side, how far up)] to the ridge."""
    points, faces, where = [], [], []
    for x, s, t in low:
        (y0, z0), (y1, z1) = thatch_point(t, 0, 0, lines, slope), thatch_point(t, thick, 0, lines, slope)
        points += [(x, s * y0, z0), (x, s * y1, z1), (x, 0, lines[2] + thick * 1.3)]
    s = low[0][1]
    for i in range(len(low) - 1):
        a, b = 3 * i, 3 * i + 3
        for f, uv in (([a, b, b + 1, a + 1], [(low[i][0], 0), (low[i + 1][0], 0), (low[i + 1][0], .08), (low[i][0], .08)]),
                      ([a + 1, b + 1, b + 2, a + 2], [(low[i][0], low[i][2] * run + .3), (low[i + 1][0], low[i + 1][2] * run + .3), (low[i + 1][0], run + .3), (low[i][0], run + .3)])):
            faces.append(f if s < 0 else f[::-1]), where.append(uv if s < 0 else uv[::-1])
    sheet("thatch", points, faces, where)


@piece(tris=(2600, 600, 60, 16))
def thatch_hip(level, span=10.0, over=.55, slope=1.2, many=5, deep=3.2, open_=False):
    """The end of a thatched roof that slopes on three sides, its corners rounded. The house ends at x 0, the ridge at -deep."""
    thick = .36
    lines = roof_lines(span, over, slope, thick)
    run = RUN(lines)
    lean = (.15 + deep) / (lines[2] - lines[3] - .02)               # how far the end falls back per metre of height
    x_eave = .15 + (.02 - (lines[1] - lines[3])) * lean + .10
    arcs = (4, 2, 1, 0)[level]
    steepness = 1 / lean

    def ring(t, off, down):
        y, z = thatch_point(t, off, down, lines, slope)
        x = x_eave + (-deep - x_eave) * t + off * steepness / math.hypot(1, steepness)
        c = min(1.1 * (1 - t) + .02, y * .9)
        line = [(-deep, -y), (x - c, -y)]
        line += [(x - c + c * math.sin(pi / 2 * i / arcs), -y + c - c * math.cos(pi / 2 * i / arcs)) for i in range(1, arcs + 1)] if arcs else [(x, -y)]
        if t >= 1:
            line = [(-deep, 0)] * len(line)
        return [(a, b, z) for a, b in line] + [(a, -b, z) for a, b in line[::-1]]
    rows = [(ring(*c), c[0] * run + c[2]) for c in coats(span, over, slope, thick, level, many)]
    n = len(rows[0][0])
    points, faces, where = [p for r, _ in rows for p in r], [], []
    for i in range(len(rows) - 1):
        for q in range(n - 1):
            f = [i * n + q, i * n + q + 1, (i + 1) * n + q + 1, (i + 1) * n + q]
            if rows[i + 1][0][0][1] == 0 and i == len(rows) - 2:
                f = f[:3]
            a, b = V(points[f[0]]), V(points[f[1]])
            if (a - b).length < 1e-6:
                continue
            k = 0 if abs(b.x - a.x) > abs(b.y - a.y) else 1
            sign = 1 if (b - a)[k] > 0 else -1
            faces.append(f), where.append([(points[j][k] * sign, rows[j // n][1]) for j in f])
    sheet("thatch", points, faces, where)
    if level == 3:
        return
    # Below the eave.
    low = rows[0][0]
    wall, up = span / 2 - .1, .02 + .25 * slope
    if open_:
        top = .02 + (span / 2 + .15) * slope
        inner = [(-deep, -1e-3, top)] * n
        inner = [(-deep, 0, top) for _ in low]
    else:
        inner = [(min(x, .05 - .0), max(-wall, min(wall, y)), up) for x, y, _ in low]
    for q in range(n - 1):
        pts = [low[q + 1], low[q], inner[q], inner[q + 1]]
        clean = [p for i, p in enumerate(pts) if math.dist(p, pts[i - 1]) > 1e-3]
        if len(clean) > 2:
            face("thatch", *clean)
    if open_ and level < 2:
        k = (7, 3)[level]
        top = .02 + (span / 2 + .15) * slope
        for i in range(k):
            y = -span / 2 + span * (i + .5) / k
            t = abs(y) / (span / 2)
            spar(DARK, (-.05, y, .10), (-deep + .02 + 0 * t, y * .06, top - .22), .12, .14, level, .01, out=(steepness, 0, 1), caps=False)
        for s in (-1, 1):
            spar(DARK, (-.15, s * (span / 2 - .15), .05), (-deep, s * .03, top - .16), .16, .2, level, .014, out=(1, s, 1), caps=False)
            for i in range((3, 1)[level]):
                f = (i + .8) / 3.6
                spar(DARK, (-deep, s * (span / 2 + .1) * (1 - f), .0 + (span / 2 * f) * slope), (-deep * f - .1, s * (span / 2 + .1) * (1 - f), .0 + (span / 2 * f) * slope), .10, .12, level, .01, out=(0, s * slope, 1), caps=False)
    # The cap of the ridge comes to an end round the tip.
    if level < 2:
        thick_ = .085
        line = []
        t0, t1 = 1 - .74 / run, 1 - 1.02 / run
        pick = lambda t: ring(t, 0, 0)
        for t in ((t0, t1, t0) if level == 0 else (t0, t0)):
            line.append(t)
        tip_ = (-deep, 0, lines[2] + thick_ * 1.3)
        path = []
        if level == 0:
            a, b = pick(t0), pick(t1)
            m = n // 2
            mids = [0, 1, m // 2 + 1, m - 1]
            for j, q in enumerate(range(n)):
                path.append((a if j % 2 == 0 else b)[q] if q not in (0, n - 1) else a[q])
        else:
            path = pick(t0)
        up_ = [(V(p) + (V((max(p[0] + deep, 0) * .6, p[1], 0)).normalized() * .6 + V((0, 0, .8))) * thick_) for p in path]
        for q in range(n - 1):
            quads("thatch", [path[q], path[q + 1], up_[q + 1], up_[q]], [up_[q], up_[q + 1], tip_])
        round_("thatch", (-deep - .001, 0, lines[2] + .07), (-deep + .22, 0, lines[2] - .02), .13, 8 if level == 0 else 5)


def shingles(x0, x1, span, over, slope, thick, level, butt=False):
    """Courses of split shingles on both slopes. Up close, groups of one to three lie at their own height."""
    lines = roof_lines(span, over, slope, thick)
    run = RUN(lines)
    each, col = .25, 2 / 14
    rows = round(run / each)
    k = math.sqrt(1 + slope * slope)
    for s in (-1, 1):
        P = lambda x, v, off: (x, s * (lines[0] * (1 - v / run) + off * slope / k), lines[1] + (lines[2] - lines[1]) * v / run + off / k)
        points, faces, where = [], [], []

        def quad(four, uv):
            n = len(points)
            points.extend(four)
            f = [n, n + 1, n + 2, n + 3]
            faces.append(f if s < 0 else f[::-1]), where.append(uv if s < 0 else uv[::-1])
        if level >= 2:
            quad([P(x0, 0, 0), P(x1, 0, 0), P(x1, run, 0), P(x0, run, 0)], [(x0, 0), (x1, 0), (x1, run), (x0, run)])
        else:
            for r in range(rows):
                v0, v1 = run * r / rows, run * (r + 1) / rows
                if level == 1:
                    if r % 2 == 0:
                        v1 = min(run, run * (r + 2) / rows)
                        quad([P(x0, v0, -.02), P(x1, v0, -.02), P(x1, v0, .03), P(x0, v0, .03)], [(x0, v0), (x1, v0), (x1, v0 + .03), (x0, v0 + .03)])
                        quad([P(x0, v0, .03), P(x1, v0, .03), P(x1, v1, -.005), P(x0, v1, -.005)], [(x0, r * each), (x1, r * each), (x1, (r + 2) * each), (x0, (r + 2) * each)])
                    continue
                x, last = x0, None
                while x < x1 - 1e-6:
                    go = col * dice().choice((2, 2, 3, 4, 5)) - (col / 2 if x == x0 and r % 2 else 0)
                    e = min(x1, x + go)
                    if x1 - e < col * .8:
                        e = x1
                    lift, short = dice().uniform(.018, .040), dice().uniform(-.012, .02)
                    a, b = v0 + short, v1 + .02
                    quad([P(x, a, -.01), P(e, a, -.01), P(e, a, lift), P(x, a, lift)], [(x, a), (e, a), (e, a + .03), (x, a + .03)])
                    quad([P(x, a, lift), P(e, a, lift), P(e, min(b, run), .0), P(x, min(b, run), .0)], [(x, r * each + .012), (e, r * each + .012), (e, (r + 1) * each), (x, (r + 1) * each)])
                    if last is not None:
                        lo, hi = sorted((last, lift))
                        n = len(points)
                        points.extend([P(x, a, lo), P(x, a, hi), P(x, min(b, run), 0)])
                        f = [n, n + 1, n + 2] if (lift > last) == (s < 0) else [n + 2, n + 1, n]
                        faces.append(f[::-1]), where.append([(x, a), (x + .02, a), (x, b)])
                    last, x = lift, e
        sheet("shingle_old", points, faces, where)
    return lines, run


@piece(tris=(4700, 600, 60, 8))
def shingle_bay(level, span=10.0, over=.5, slope=1.2):
    """3 m of a roof of old shingles along its ridge (x)."""
    thick, w = .12, 21 * 2 / 14 / 2
    lines, run = shingles(-w, w, span, over, slope, thick, level)
    if level == 3:
        return
    wall = span / 2 - .1
    y0, z0 = lines[0] - .01, lines[1] - lines[3]
    for s in (-1, 1):
        pts = [(-w, s * y0, z0), (-w, s * wall, .02 + .25 * slope), (w, s * wall, .02 + .25 * slope), (w, s * y0, z0)]
        face(DARK, *(pts if s < 0 else pts[::-1]))
        front = [(-w, s * lines[0], z0 - .02), (w, s * lines[0], z0 - .02), (w, s * lines[0], lines[1]), (-w, s * lines[0], lines[1])]
        face(DARK, *(front if s < 0 else front[::-1]))
        if level < 2:
            n = (5, 3)[level]
            for k in range(n):                                  # rafter ends
                x = -w + 2 * w * (k + .5) / n
                spar(DARK, (x, s * (y0 - .06), z0 + .06 * slope - .055), (x, s * wall, .02 + .25 * slope - .055), .10, .12, level, .01, out=(0, s * slope, 1))
            k = math.sqrt(1 + slope * slope)                    # ridge boards
            a = (0, s * .13, lines[2] - .13 * slope + .05)
            bar(DARK, [(-w, *a[1:]), (w, *a[1:])], outline(.34, .04, .01 if level == 0 else 0), (0, s * slope, 1), closed=False, caps=False)
    if level == 0:
        round_(DARK, (-w, 0, lines[2] + .07), (w, 0, lines[2] + .07), .055, 6, caps=False)


def gable_wall(x, span, slope, level, kind):
    """The framed triangle under a roof's end, its outer side looking to +x."""
    half, top = span / 2 + .13, (span / 2 + .13) * slope
    with placed((x, 0, 0), turned(0, 0, pi / 2)):                   # now it runs along x and looks to -y
        face(LIME, (-half, 0, 0), (half, 0, 0), (0, 0, top))
        if level > 1:
            timber([(-half, .12), (half, .12)], .3, -.05, level), timber([(0, 0), (0, top - .1)], .22, -.04, level)
            for z in (.38, .66):
                timber([(-half * (1 - z), top * z), (half * (1 - z), top * z)], .2, -.045, level)
            return
        n = max(4, round(span / .8))
        if level == 0:
            for k in range(n):
                p = -half + .3 + (2 * half - .6) * k / (n - 1)
                spar(DARK, (p, .10, -.10), (p, -.06, -.10), .13, .18, level, .012)
        bar(DARK, [(-half, 0, .10), (half, 0, .10)], [(-.12, -.05), (-.12, .03), (-.08, .06), (.08, .06), (.12, .02), (.12, -.05)] if level == 0 else outline(.24, .1, 0), (0, -1, 0), closed=False, caps=False)
        C1, C2 = .36, .64
        edge = lambda z: half * (1 - z / top)
        for f in (C1, C2):
            timber([(-edge(top * f), top * f), (edge(top * f), top * f)], .20, -.05, level)
        for s in (-1, 1):                                           # the rafters at the wall
            timber([(s * half, -.10), (0, top - .12)], .24, -.035, level)
        W, z0, z1 = .46, top * C1 + .10, top * C2 - .10             # a closed hatch of the loft
        if kind == "arch":
            for s in (-1, 1):
                timber(arc(s * edge(.2) * .80, .2, s * .10, top * C1 - .06, s * .32, (6, 2)[level]), .19, -.04, level)
                timber([(s * edge(0) * .44, .2), (s * edge(0) * .44, top * C1)], .16, -.045, level)
                timber(arc(s * edge(top * C1) * .86, top * C1 + .08, s * .16, top * .90, s * .16, (6, 2)[level]), .16, -.038, level)
            timber([(0, .2), (0, top * C1)], .18, -.043, level)
        else:
            m = 5
            for k in range(-m, m + 1):
                p = k * half / (m + 1.4)
                timber([(p, .2), (p, min(top * C1, (half - abs(p)) * slope - .1))], .15, -.045, level)
            for s in (-1, 1):
                timber([(s * edge(top * C1) * .70, top * C1 + .05), (s * .52, top * C2 - .06)], .16, -.04, level)
        timber([(0, top * C2), (0, top - .1)], .17, -.045, level)
        for s in (-1, 1):
            timber([(s * (W + .07), z0), (s * (W + .07), z1)], .14, -.055, level)
        planks(-W, W, z0, z1, -.035, .03, level, 5 if level == 0 else 1)
        if level == 0:
            for z in (z0 + .22, z1 - .22):
                bar("iron_forged", [(-W - .02, -.042, z), (W * .5, -.042, z), (W * .62, -.042, z)], [(-.022, -.004), (-.022, .004), (.022, .004), (.022, -.004)], (0, -1, 0), sizes=[1, .8, .1])
            with placed((0, -.05, top * C2 + .02)):
                hour(0, 0, -.003, 0, .10)
            for s in (-1, 1):
                for f in (C1, C2):
                    peg(s * (edge(top * f) - .28), top * f, -.05, 0), peg(s * .06, top * f + .05, -.05, 0)


@piece(tris=(4200, 800, 80, 12))
def house_gable(level, cover="shingle", span=10.0, slope=1.2, reach=.55):
    """The end of a roof with an upright wall under it: barge boards, the ends of the purlins, a framed triangle with the loft's
    hatch. The house ends at x 0."""
    old = cover == "shingle"
    thick, over = (.12, .5) if old else (.36, .55)
    lines = roof_lines(span, over, slope, thick)
    run = RUN(lines)
    k = math.sqrt(1 + slope * slope)
    if level == 3:
        for s in (-1, 1):
            pts = [(0, s * lines[0], lines[1]), (reach, s * lines[0], lines[1]), (reach, 0, lines[2]), (0, 0, lines[2])]
            face("shingle_old" if old else "thatch", *(pts if s < 0 else pts[::-1]))
        half = span / 2
        return face("shingle_old" if old else "thatch", (LEAN, -half, 0), (LEAN, half, 0), (LEAN, 0, half * slope + .3))
    if old:
        shingles(0, reach, span, over, slope, thick, level)
        verge = [(lines[0], lines[1] - lines[3] - .02), (lines[0], lines[1]), (0, lines[2])]
    else:
        rows = [thatch_point(t, off, down, lines, slope) for t, off, down in coats(span, over, slope, thick, level, 5)]
        runs = [t * run + down for t, _, down in coats(span, over, slope, thick, level, 5)]
        for s in (-1, 1):
            points = [(x, s * y, z) for y, z in rows for x in (0, reach - (.10 if level == 0 else 0), reach)]
            if level == 0:                                          # its edge is rounded off
                for i in range(len(rows)):
                    p = points[3 * i + 2]
                    points[3 * i + 2] = (p[0], p[1] - s * .09 * slope / k * (i > 1), p[2] - .09 / k * (i > 1))
            faces, where = [], []
            for i in range(len(rows) - 1):
                for q in (0, 1):
                    f = [3 * i + q, 3 * i + q + 1, 3 * i + q + 4, 3 * i + q + 3]
                    uv = [(points[j][0], runs[j // 3]) for j in f]
                    faces.append(f if s < 0 else f[::-1]), where.append(uv if s < 0 else uv[::-1])
            sheet("thatch", points, faces, where)
            for x in ((reach),):
                out = [(p, q) for p, q in rows[1:]]
                inner = [(0, lines[2] - lines[3]), (rows[0][0], rows[0][1])]
                pts = [(x, s * lines[0], lines[1] - lines[3] + .02), (x, s * (lines[0] - .06), lines[1] - .03), (x, 0, lines[2] - .10), (x, 0, lines[2] - lines[3])]
                face("thatch", *(pts if s > 0 else pts[::-1]))
        if level < 2:
            for s in (-1, 1):
                line = cap_line(0, reach, .5 if level == 0 else 3)
                ridge_cap([(x, s, 1 - (1.02 if i % 2 else .74) / run) for i, x in enumerate(line)], lines, slope, run, level)
                if level == 0:
                    (y0, z0), (y1, z1) = thatch_point(1 - .74 / run, 0, 0, lines, slope), thatch_point(1 - .74 / run, .085, 0, lines, slope)
                    pts = [(reach, s * y0, z0 - .1), (reach, s * y1, z1), (reach, 0, lines[2] + .11), (reach, 0, lines[2] - .12)]
                    face("thatch", *(pts if s > 0 else pts[::-1]))
            round_("thatch", (0, 0, lines[2] + .07), (reach + .02, 0, lines[2] + .07), .13, 8 if level == 0 else 5)
    # Under the overhang.
    y0, z0 = lines[0] - .01, lines[1] - lines[3]
    top = .02 + (span / 2 + .15) * slope
    for s in (-1, 1):
        pts = [(0, s * y0, z0), (0, 0, top), (reach, 0, top), (reach, s * y0, z0)]
        face(DARK if old else "thatch", *(pts if s < 0 else pts[::-1]))
        # The barge board follows the slope, its foot cut to a point.
        a, b = (reach - .02, s * (lines[0] + .03), z0 - .03 * slope), (reach - .02, 0, top)
        drop = -.10 if old else -.20
        n = V((0, s * slope, 1)).normalized()
        a, b = V(a) + n * (.0 if old else -.14), V(b) + n * (.0 if old else -.14)
        b = V((b.x, 0, b.z + abs(b.y) * slope * (1 if b.y * s > 0 else -1)))
        wide = .34 if old else .26
        bar(DARK, [a, b], [(-wide / 2, -.03), (-wide / 2, .03), (wide / 2, .03), (wide / 2, -.03)] if level else [(-wide / 2, -.03), (-wide / 2, .018), (-wide / 2 + .014, .03), (wide / 2 - .014, .03), (wide / 2, .018), (wide / 2, -.03)], (1, 0, 0))
        del drop
        if level == 0 and old:                                      # a thin upper moulding
            m = n * (wide / 2 - .03)
            bar(DARK, [a + m, b + V((0, 0, m.length * k))], [(-.045, -.02), (-.045, .055), (.045, .055), (.045, -.02)], (1, 0, 0))
        if level < 2:                                               # purlins
            for f in (.02, .36, .66):
                y, z = (span / 2 + .1) * (1 - f), .02 + ((span / 2 + .15) - (span / 2 + .1) * (1 - f)) * slope - .14
                spar(DARK, (0, s * y, z), (reach - .05, s * y, z), .16, .18, level, .012)
    if level < 2:                                                   # the post at the tip, with a small wheel of the guild
        x, z = reach + .02, top + lines[3]
        spar(DARK, (x, 0, z - 1.05), (x, 0, z + .42), .13, .13, level, .012, out=(1, 0, 0))
        lathe(DARK, [(.10, z + .42), (.10, z + .46), (0, z + .66)], (x, 0, 0), turned(0, 0, pi / 4), sides=4)
        if level == 0:
            dial("iron_forged", .24, .03, (x + .085, 0, z - .30), Y90, 0)
        lathe(DARK, [(0, z - 1.25), (.09, z - 1.05)], (x, 0, 0), turned(0, 0, pi / 4), sides=4)
    gable_wall(LEAN, span, slope, level, "studs" if old else "arch")


@piece(tris=(2200, 420, 50, 14))
def house_dormer(level, span=10.0, slope=1.2):
    """A small gabled window in a shingled slope that falls to -y; the house's wall line at y 0, the top of its wall at z 0."""
    thick = .12
    wall = span / 2 + .15
    lift = thick * math.sqrt(1 + slope * slope)
    back = lambda z: (z - .02 - lift) / slope - .15                 # y on the roof's outer plane at a height
    y, low, high, w, peak = .80, back(0) * 0 + 1.05, 2.45, .72, 1.05
    face(LIME, (-w, y, low), (w, y, low), (w, y, high), (-w, y, high))
    face(LIME, (-w, y, high), (w, y, high), (0, y, high + peak - .05))
    for s in (-1, 1):
        pts = [(s * w, y, low), (s * w, back(low) + .1, low), (s * w, back(high) + .1, high), (s * w, y, high)]
        face(LIME if level < 3 else "shingle_old", *(pts if s > 0 else pts[::-1]))
        o, front, rise = .30, y - .34, peak / w
        zl = high - o * rise + .10
        n = 5 if level == 0 else 1
        for q in range(n):
            f0, f1 = q / n, (q + 1) / n
            pt = lambda f, d: (s * (w + o) * (1 - f), zl + (peak + o * rise) * f + d)
            (xa, za), (xb, zb) = pt(f0, .035 if level < 2 else 0), pt(f1, 0)
            pts = [(xa, front, za), (xa, back(za) + .15, za), (xb, back(zb) + .15, zb), (xb, front, zb)]
            v = [f0 * 1.3, f0 * 1.3, f1 * 1.3, f1 * 1.3]
            uv = [(p[1] * s, c) for p, c in zip(pts, v)]
            sheet("shingle_old", pts, [(0, 1, 2, 3) if s > 0 else (3, 2, 1, 0)], [uv if s > 0 else uv[::-1]])
            if level == 0:
                lip = [(xa, front, za - .05), (xa, back(za) + .15, za - .05), (xa, back(za) + .15, za), (xa, front, za)]
                face("shingle_old", *(lip if s > 0 else lip[::-1]))
        if level < 3:
            bar(DARK, [(s * (w + o + .01), front, zl - .10), (0, front, zl + peak + o * rise - .10)], [(-.10, -.03), (-.10, .02), (.10, .02), (.10, -.03)], (0, -1, 0))
            under = [(s * (w + o), front, zl - .06), (0, front, zl + peak + o * rise - .06), (0, y + .05, zl + peak + o * rise - .06), (s * (w + o), y + .3, zl - .06)]
            face(DARK, *(under if s > 0 else under[::-1]))
    if level > 1:
        face(DARK, (-.4, y - .02, low + .3), (.4, y - .02, low + .3), (.4, y - .02, high - .05), (-.4, y - .02, high - .05))
        return
    for s in (-1, 1):
        timber([(s * (w - .06), low), (s * (w - .06), high)], .16, y - .05, level, deep=.1)
        with placed((s * w, 0, 0), turned(0, 0, s * pi / 2)):
            timber([(s * (y + .06), low - .2), (s * (y + .06), high)], .14, -.03, level)
    timber([(-w, high), (w, high)], .16, y - .06, level, caps=True)
    timber([(-w - .05, low + .28), (w + .05, low + .28)], .14, y - .09, level, deep=.14, caps=True)
    timber([(0, high), (0, high + peak - .1)], .12, y - .045, level)
    planks(-w + .14, w - .14, low + .35, high - .08, y - .03, .03, level, 6 if level == 0 else 2)
    if level == 0:
        for s in (-1, 1):
            for z in (low + .55, high - .28):
                bar("iron_forged", [(s * (w - .1), y - .038, z), (s * .22, y - .038, z), (s * .14, y - .038, z)], [(-.018, -.004), (-.018, .004), (.018, .004), (.018, -.004)], (0, -1, 0), sizes=[1, .8, .1])
        board(DARK, -.03, .03, low + .35, high - .08, y - .042, .015, 0)
        dial("iron_forged", .15, .02, (0, front - .04, high + peak - .02), X90, 0)


@piece(tris=(1300, 280, 40, 14))
def house_chimney(level, high=6.6):
    """A rubble stack outside a wall, on corbels above heads (z 0 is 2.1 m over the ground), its back at the wall; or out of a roof."""
    x, y0, y1 = .52, -.24, -.94
    if level == 3:
        return block("rubble", (-x, y1, 0), (x, y0, high), leave="d")
    if level < 2:
        for s in (-1, 0, 1):                                    # three corbels
            plate("stone_cut", [(.10, .0), (-.30, .0), (-.42, .22), (-.66, .30), (-.70, .52), (.10, .52)], .24, (s * .40, y0, -.02), turned(0, 0, pi / 2) @ X90, edge=.014 if level == 0 else 0, rounds=1)
        box("stone_cut", (2 * x + .12, y0 - y1 + .06, .12), (0, (y0 + y1) / 2 - .03, .56), edge=.014 if level == 0 else 0, rounds=1)
    shoulder = 2.2
    base = .5
    wide = x + .16
    block("rubble", (-wide, y1, base), (wide, y0, shoulder), leave="du")
    for s in (-1, 1):                                           # it narrows at its shoulders
        pts = [(s * wide, y1, shoulder), (s * wide, y0, shoulder), (s * x * .86, y0, shoulder + .4), (s * x * .86, y1, shoulder + .4)]
        face("stone_cut", *(pts if s > 0 else pts[::-1]))
    for y, s in ((y1, -1), (y0, 1)):
        pts = [(-wide, y, shoulder), (wide, y, shoulder), (x * .86, y, shoulder + .4), (-x * .86, y, shoulder + .4)]
        face("rubble", *(pts if s < 0 else pts[::-1]))
    a = x * .86
    block("rubble", (-a, y1, shoulder + .4), (a, y0, high - .3), leave="du")
    m = (y0 + y1) / 2
    for d, z, h in ((.07, high - .62, .10), (.05, high - .32, .10), (.12, high - .22, .16)):
        if level < 2 or h == .16:
            box("stone_cut", (2 * (a + d), y0 - y1 + 2 * d, h), (0, m, z + h / 2), edge=.014 if level == 0 else 0, rounds=1)
    if level < 2:                                               # two clay pots
        for s in (-1, 1):
            lathe("brick_fire", [(.12, high - .06), (.14, high), (.10, high + .30), (.13, high + .34), (.13, high + .40), (.09, high + .40), (.08, high + .1)], (s * .2, m, 0), sides=(12, 6)[level])


# ------------------------------------------------------------------------------------------------ how a house is put together

def house(thing, things, put, roof="thatch", end="gable", ridge="x", ground=("arch",), upper=("cross",), steep=1.0, stack=None, dormers=(), stone=False, bare=1, sign=None):
    """All that belongs to one house of the plan. roof thatch | shingle; end gable | hip; stack: (side, inside the roof or at the hearth)."""
    x0, y0, x1, y1, two, high = thing
    mine = [t for t in things if t.get("house") == thing]
    top = high + 3.0 if two else high
    dice_ = random.Random(int(x0 * 31 + y0 * 17))
    fire = None
    for one in mine:
        if one["what"] == "wall":
            up = one["y"] > 0
            parts_ = wall_parts(one, sizes=(3.0,) if stone and not up else (2.0,))
            plain = [i for i, p in enumerate(parts_) if p[0] == "plain"]
            hot = stack and stack[1] == "hearth" and not up and one["side"] == stack[0]
            for i, (part, (x, y), turn, *rest) in enumerate(parts_):
                spot = (x, y, one["y"])
                if stone and not up:
                    if part == "plain":
                        put(masonry, spot, turn, (rest[1], 1, 1), long=3.0, high=high, thick=.4, surface="rubble")
                    else:
                        wide, tall, sill = rest[0]
                        put(opening, spot, turn, wide=wide, tall=tall, sill=sill, high=high, thick=.4, surface="rubble", out=True)
                        if not sill:
                            put(door_leaves, spot, turn)
                elif part == "plain":
                    size, stretch = rest
                    if hot and i == plain[-1]:
                        put(hearth_bay, spot, turn, (stretch, 1, 1)), put(house_chimney, (x, y, 2.1), turn, (1, 1, (top - 2.1 + (6.9 * steep)) / 6.6))
                        continue
                    kinds = upper if up else ground
                    kind = kinds[plain.index(i) % len(kinds)]
                    if bare and dice_.random() < .11 * bare:
                        kind = "brace"
                    put(upper_bay if up else ground_bay, spot, turn, (stretch, 1, 1), frame_=kind)
                elif rest[0][2]:
                    put(window_bay, spot, turn, upper=up)
                else:
                    put(door_bay, spot, turn)
                    put(door_leaves, spot, turn)
                    if sign == one["side"]:
                        put(guild_sign, (*[c + d * 1.12 for c, d in zip(spot[:2], {"S": (1, 0), "N": (-1, 0), "E": (0, 1), "W": (0, -1)}[one["side"]])], 0), turn)
        elif one["what"] == "stairs":
            put(house_stair, (*one["at"], 0), {"N": 0, "W": 90, "S": 180, "E": -90}[one["way"]], many=round(one["high"] / .3), high=one["high"])
    for up in ((False, True) if two else (False,)):
        if stone and not up:
            continue
        for (x, y), turn in (((x0, y0), 0), ((x1, y0), 90), ((x1, y1), 180), ((x0, y1), -90)):
            put(house_corner, (x, y, high + .3 if up else 0), turn, upper=up)

    def tiles(a0, b0, a1, b1, z):
        if a1 - a0 < .02 or b1 - b0 < .02:
            return
        nx, ny = max(1, round((a1 - a0) / 3)), max(1, round((b1 - b0) / 3))
        for i in range(nx):
            for j in range(ny):
                put(house_deck, (a0 + (a1 - a0) * (i + .5) / nx, b0 + (b1 - b0) * (j + .5) / ny, z), 0, ((a1 - a0) / nx / 3, (b1 - b0) / ny / 3, 1))
    a0, b0, a1, b1 = x0 + .4, y0 + .4, x1 - .4, y1 - .4
    tiles(a0, b0, a1, b1, -.27), tiles(a0, b0, a1, b1, top)
    if two:
        h0, k0, h1, k1 = next(t["hole"] for t in mine if t["what"] == "slab")
        tiles(h1, b0, a1, b1, high), tiles(a0, b0, h1, k0, high), tiles(a0, k1, h1, b1, high), tiles(a0, k0, h0, k1, high)
    for z in ((high, top) if two else (high,)):
        for f in (.27, .73) if x1 - x0 < 15 else (.25, .42, .75):
            put(house_girder, (x0 + (x1 - x0) * f, (y0 + y1) / 2, z), 0, (1, (b1 - b0) / 8, 1))
    # The roof.
    along, span = (x1 - x0, y1 - y0) if ridge == "x" else (y1 - y0, x1 - x0)
    mx, my, turn = (x0 + x1) / 2, (y0 + y1) / 2, 0 if ridge == "x" else 90
    wide, tall = span / 10, span / 10 * steep
    deep = 3.2 * wide if end == "hip" else 0
    bay = {"thatch": thatch_bay, "shingle": shingle_bay}[roof]
    spot = lambda s, side=0: (mx + s, my + side) if ridge == "x" else (mx - side, my + s)
    n = max(1, round((along - 2 * deep) / 3))
    for k in range(n):
        put(bay, (*spot(-along / 2 + deep + (along - 2 * deep) * (k + .5) / n), top), turn, ((along - 2 * deep) / n / 3, wide, tall))
    for s in (-1, 1):
        at_ = (*spot(s * along / 2), top)
        if end == "hip":
            put(thatch_hip, at_, turn + (0 if s > 0 else 180), (wide, wide, tall))
        else:
            put(house_gable, at_, turn + (0 if s > 0 else 180), (1, wide, tall), cover=roof)
    for s, side in dormers:
        put(house_dormer, (*spot(s, side * span / 2), top), turn + (0 if side < 0 else 180), (wide, wide, tall))
    if stack and stack[1] != "hearth":
        s, side = stack[1]
        put(house_chimney, (*spot(s, side + .6 * (1 if ridge == "x" else 1)), top + 6.5 * tall + .5 - 6.6), turn)


def put_houses(place, put, styles):
    seen = []
    for t in place.things:
        if "house" in t and t["house"] not in seen:
            seen.append(t["house"])
    for one, style in zip(seen, styles):
        house(one, place.things, put, **style)


def yard(place, put):
    """The low wall round a yard, with a yard_pier at both sides of each way in."""
    for one in place.things:
        if one["what"] == "wall" and one["kind"] == "fence":
            for part, (x, y), turn, *rest in wall_parts(one, margin=0, sizes=(4.0,)):
                if part == "plain":
                    put(yard_wall, (x, y, 0), turn, (rest[1], 1, 1))
            if one["side"] in "NS":
                for x in (one["at"][0] + .25, one["at"][2] - .25):
                    put(yard_pier, (x, one["at"][1], 0), 0 if one["side"] == "S" else 180)
            for where, wide, *_ in one["gaps"]:
                for s in (-1, 1):
                    along = where + s * (wide / 2 + .22)
                    put(yard_pier, (along, one["at"][1], 0) if one["side"] in "NS" else (one["at"][0], along, 0), {"S": 0, "E": 90, "N": 180, "W": -90}[one["side"]])


@piece(tris=(600, 120, 16, 10))
def yard_wall(level):
    """4 m of a wall one jumps over: 1.1 m of rubble under a pale coping."""
    w, t, z = 2.0, .23, .97
    if level > 1:
        block("rubble", (-w, -t, 0), (w, t, z if level == 2 else 1.1), leave="dew" + ("u" if level == 2 else ""))
        if level == 2:
            block("stone_cut", (-w, -.27, z), (w, .27, 1.1), leave="ewd")
        return
    lean = .025
    for s in (-1, 1):
        pts = [(-w, s * (t + lean), 0), (w, s * (t + lean), 0), (w, s * t, z), (-w, s * t, z)]
        face("rubble", *(pts if s < 0 else pts[::-1]))
    face("stone_cut", (-w, -t, z), (w, -t, z), (w, t, z), (-w, t, z))
    x, k = -w, 0
    while x < w - .01:
        long = (.72, .96, .58, .84, .90)[k % 5] if level == 0 else 2.0
        e = min(w, x + long)
        up = (0, .012, -.006, .008, .002)[k % 5] * (level == 0)
        plate("stone_cut", [(-.275, 0), (.275, 0), (.275, .07), (.16, .135 + up), (-.16, .135 + up), (-.275, .07)], e - x - (.007 if level == 0 else 0), ((x + e) / 2, 0, z), turned(0, 0, pi / 2) @ X90, edge=.012 if level == 0 else 0, rounds=1)
        x, k = e, k + 1


@piece(tris=(500, 100, 40, 10))
def yard_pier(level):
    """The end of a yard wall at its way in, with the hour carved in it."""
    if level == 3:
        return block("stone_cut", (-.3, -.31, 0), (.3, .31, 1.2), leave="d")
    n = (3, 2, 1)[level]
    for k in range(n):
        d = .0 if k % 2 else .025
        box("stone_cut", (.58 + d, .60 + d, 1.06 / n - .006), (0, 0, 1.06 * (k + .5) / n), edge=.016 if level == 0 else 0, rounds=1)
    lathe("stone_cut", [(.46, 1.06), (.48, 1.08), (.48, 1.15), (.24, 1.22), (0, 1.23)], (0, 0, 0), turned(0, 0, pi / 4), sides=4)
    if level == 0:
        for a in (-.07, 0, .07):
            face("iron_forged", (a - .012, -.318, .74), (a, -.318, .71), (a + .012, -.318, .74), (a + .012, -.318, .92), (a - .012, -.318, .92))


@piece(tris=(900, 200, 12, 4), levels=4)
def guild_sign(level):
    """A wrought arm with a hanging dial over a door, high above heads. The wall's middle at y 0, its outer side to -y."""
    if level > 1:
        return face("iron_forged", (0, -.55, 2.45), (0, -1.05, 2.45), (0, -1.05, 2.95), (0, -.55, 2.95))
    s = .02
    beam("iron_forged", (0, -.22, 3.05), (0, -1.15, 3.05), .03, edge=0)
    path = [(0, -.23, 2.62), (0, -.42, 2.70), (0, -.62, 2.88), (0, -.72, 3.04)]
    bar("iron_forged", path if level == 0 else [path[0], path[-1]], [(-s / 2, -s / 2), (-s / 2, s / 2), (s / 2, s / 2), (s / 2, -s / 2)], (1, 0, 0))
    box("iron_forged", (.07, .03, .6), (0, -.24, 2.84), edge=0)
    for y in (-.66, -.94):
        beam("iron_forged", (0, y, 2.92), (0, y, 3.04), .012, edge=0)
    dial("bronze", .28, .035, (0, -.80, 2.68), Y90, level)
    if level == 0:
        for x in (-.024, .024):
            for a, r in ((.32, .13), (2.0, .19)):
                bar("iron_forged", [(x, -.80, 2.70), (x, -.80 + r * math.cos(a), 2.70 + r * math.sin(a))], [(-.012, -.004), (-.012, .004), (.012, .004), (.012, -.004)], (1, 0, 0), sizes=[1, .3])


# ------------------------------------------------------------------------------------------------ cover

def ends_of_wood(x, z, r, y0, y1, level, split=False):
    """A piece of firewood along y: round, or split to a wedge, pale where it was cut."""
    a0 = dice().random() * 6
    if split:
        ring = [(0, -.88 * r)] + [(1.02 * r * math.cos(a), 1.25 * r * math.sin(a) - .45 * r) for a in (pi * (.03 + .94 * i / 4) for i in range(5))]
        ring = [(p * math.cos(a0) - q * math.sin(a0), p * math.sin(a0) + q * math.cos(a0)) for p, q in ring]
    else:
        n = (8, 6, 4)[min(level, 2)]
        ring = [(r * math.cos(a0 + 2 * pi * i / n), r * math.sin(a0 + 2 * pi * i / n)) for i in range(n)]
    ring = [(x + p, z + q) for p, q in ring]
    for y, back in ((y0, False), (y1, True)):
        face(PALE, *[(p, y, q) for p, q in (ring[::-1] if back else ring)])
    return ring


@piece(tris=(3200, 700, 80, 16))
def woodpile(level):
    """1.5 m of stacked firewood, 1.2 deep and high; stakes hold it. Longer piles are made of several."""
    w, d = .75, .6
    if level > 1:
        block(PALE if level < 3 else DARK, (-w, -d + .05, 0), (w, d - .05, 1.12), leave="d")
        if level == 2:
            for s in (-1, 1):
                block(DARK, (s * (w - .06) - .05, -d, 0), (s * (w - .06) + .05, -d + .1, 1.35), leave="d")
        return
    rows = 8 if level == 0 else 5
    r = 1.21 / (rows * .88 + .12) / 2
    many = round(2 * (w - .1) / (2 * r))
    step = 2 * (w - .1) / many
    for k in range(rows):
        edge_row = k in (0, rows - 1)
        for i in range(many + k % 2):
            x = -(w - .1) + step * (i + (.5 if k % 2 == 0 else 0))
            if k % 2 and i in (0, many):
                x += .3 * step * (1 if i == 0 else -1)
            z = r + k * r * 1.76
            size = step / 2 * dice().uniform(.96, 1.05)
            if k % 2 and i in (0, many):
                size *= .62
            y0, y1 = -d + dice().uniform(.0, .06), d - dice().uniform(.0, .06)
            split = dice().random() < .55 and not edge_row
            ring = ends_of_wood(x, z, size * (1.12 if split else 1), y0, y1, level, split)
            n = len(ring)
            du = dice().random() * 5
            faces = [(q, (q + 1) % n, (q + 1) % n + n, q + n) for q in range(n)]
            points = [(p, y0, q) for p, q in ring] + [(p, y1, q) for p, q in ring]
            if level:
                faces = faces if k == rows - 1 else []
            else:                                               # only the bark that shows
                faces = [f for f in faces if k > rows - 2 or max(points[f[0]][2], points[f[1]][2]) > z]
            if faces:
                sheet(DARK, points, [f[::-1] for f in faces], [[(c * .08 + du, points[c % (2 * n)][1]) for c in f] for f in faces])
    face(DARK, (-w + .1, -d + .1, .04), (w - .1, -d + .1, .04), (w - .1, -d + .1, 1.05), (-w + .1, -d + .1, 1.05))
    face(DARK, (w - .1, d - .1, .04), (-w + .1, d - .1, .04), (-w + .1, d - .1, 1.05), (w - .1, d - .1, 1.05))
    face(DARK, (-w + .06, -d + .05, 1.09), (w - .06, -d + .05, 1.09), (w - .06, d - .05, 1.09), (-w + .06, d - .05, 1.09))
    for s in (-1, 1):
        for t in (-1, 1):
            round_(DARK, (s * (w - .055), t * (d - .10), 0), (s * (w - .055), t * (d - .12), 1.34 + .05 * s * t), .05, 7, r1=.038)
        face(DARK, *[(s * (w - .09), a, b) for a, b in ((-d + .1, 0), (d - .1, 0), (d - .1, 1.1), (-d + .1, 1.1))][::s])
        round_("rope", (s * (w - .055), -d + .1, 1.06), (s * (w - .055), d - .1, 1.06), .016, 5, caps=False)


def wheel(place, turn, radius, level, spokes=10, wide=.09):
    """A cart's wheel, its axle along z of `turn`."""
    with placed(place, turn):
        n = (24, 12, 8, 6)[level]
        tube(DARK, (0, 0, -wide / 2), (0, 0, wide / 2), radius - .012, radius - .11, sides=n, edge=0)
        if level == 0:
            tube("iron_forged", (0, 0, -wide / 2 + .008), (0, 0, wide / 2 - .008), radius, radius - .014, sides=n, edge=0)
        lathe(DARK, [(0, -.12), (.06, -.12), (.085, -.05), (.085, .05), (.06, .12), (0, .12)], sides=10 if level == 0 else 6)
        if level < 2:
            for k in range(spokes if level == 0 else 6):
                a = 2 * pi * k / (spokes if level == 0 else 6)
                spar(PALE, (.07 * math.cos(a), .07 * math.sin(a), 0), ((radius - .1) * math.cos(a), (radius - .1) * math.sin(a), 0), .05, .035, level, .008, caps=False)


@piece(tris=(4200, 900, 290, 30))
def hay_cart(level):
    """A two-wheeled cart under a load of hay, set down on a stack of logs; 3 x 1.2 m, its shafts taken off."""
    w, d = 1.5, .6
    if level == 3:
        block(PALE, (-w, -d + .1, 0), (w, d - .1, .8), leave="d")
        return blob("thatch", (2.8, 1.1, 1.0), (0, 0, .8), level=3)
    inner = d - .16
    # The logs under it.
    if level < 2:
        for s in (-1, 1):
            for z, r in ((.15, .15), (.38, .10)):
                round_(DARK, (-w + .06, s * (inner - .06 + .12 * (z < .2)), z), (w - .08, s * (inner - .08 + .12 * (z < .2)), z), r, (9, 6)[level])
        for x in (-w + .14, w - .16):
            for y in (-.2, .0, .2):
                round_(DARK, (x, y - .11, .20), (x, y + .11, .20), .16, 7) if level == 0 else None
            box(DARK, (.12, 2 * inner, .42), (x, 0, .21), edge=0)
    else:
        block(DARK, (-w + .06, -inner, 0), (w - .06, inner, .42), leave="ud")
    # Its body: floor, two rails with staves between, boards.
    for s in (-1, 1):
        y = s * inner
        spar(DARK, (-w, y, .47), (w, y, .47), .10, .12, level, .014)
        if level == 2:
            continue
        spar(DARK, (-w + .05, s * (inner + .06), .98), (w - .05, s * (inner + .06), .98), .07, .09, level, .012)
        n = (11, 5)[level]
        for k in range(n):
            x = -w + .1 + (2 * w - .2) * k / (n - 1)
            spar(PALE, (x, y, .52), (x, s * (inner + .06), .96), .045, .045, level, .008, out=(1, 0, 0), caps=False)
    if level < 2:
        for s in (-1, 1):
            planks_x = s * (w - .02)
            for z in ((.62, .78, .94) if level == 0 else (.78,)):
                box(PALE, (.035, 2 * inner + .04, .15 if level == 0 else .46), (planks_x, 0, z), edge=.006 if level == 0 else 0, rounds=1)
        face(PALE, (-w, -inner, .54), (w, -inner, .54), (w, inner, .54), (-w, inner, .54))
        round_("iron_forged", (0, -d - .02, .50), (0, d + .02, .50), .03, 8)
        for s in (-1, 1):                                       # the sockets of its shafts, which are taken off
            spar(DARK, (w - .5, s * .30, .40), (w + .11, s * .30, .40), .09, .09, level, .014)
            tube("iron_forged", (w + .04, s * .30, .40), (w + .09, s * .30, .40), .075, .05, sides=8 if level == 0 else 4, edge=0)
    for s in (-1, 1):
        wheel((0, s * (d - .05), .50), X90, .50, level)
    # The hay: a heap with some tufts, tied with a rope.
    blob("thatch", (2.92, 1.10, 1.04), (0, 0, .80), level=level, square=.40, rough=.035, sides=((22, 9), (12, 5), (8, 3))[level])
    if level == 0:
        for k in range(5):
            x = -1.05 + .52 * k
            blob("thatch", (.72, .82, .34), (x, dice().uniform(-.08, .08), 1.155 + dice().uniform(-.03, .02)), turned(dice().uniform(-.15, .15), dice().uniform(-.15, .15), dice().random()), 1, grain=k % 2, square=.8, rough=.06, sides=(11, 5))
        for x in (-.62, .62):
            round_("rope", 0, 0, .014, 5, path=[(x, -.50, .72), (x, -.50, 1.05), (x, -.40, 1.28), (x, -.14, 1.345), (x, .14, 1.345), (x, .40, 1.28), (x, .50, 1.05), (x, .50, .72)])


def barrel(place, level, r=.49, high=1.17, turn=0.0):
    with placed(place, turned(0, 0, turn)):
        bulge = lambda t: r * (.90 + .10 * math.sin(pi * t) ** .8)
        if level > 1:
            return lathe(PALE, [(r * .86, 0), (r, high / 2), (r * .86, high), (0, high)], sides=8 if level == 2 else 4)
        n, m = (18, 6) if level == 0 else (10, 3)
        for k in range(n):                                      # staves
            a0, a1 = 2 * pi * k / n, 2 * pi * (k + 1) / n
            g = .008 if level == 0 else 0
            points, faces, where = [], [], []
            du = dice().random() * 5
            for i in range(m + 1):
                t = i / m
                q = bulge(t)
                for a, dq in ((a0, -g), (a0 + (g / r if g else 0), 0), (a1 - (g / r if g else 0), 0), (a1, -g)):
                    points.append(((q + dq) * math.cos(a), (q + dq) * math.sin(a), high * t))
            for i in range(m):
                for j in ((0, 1, 2) if level == 0 else (1,)):
                    f = (4 * i + j, 4 * i + j + 1, 4 * i + j + 5, 4 * i + j + 4)
                    faces.append(f), where.append([(c % 4 * .05 + du, points[c][2]) for c in f])
            sheet(PALE if k % 5 else DARK, points, faces, where)
        e = bulge(0)
        lathe(PALE, [(e, high), (e - .035, high), (e - .045, high - .05), (0, high - .05)], sides=n)
        if level == 0:
            for k in range(1, 5):                               # the lid's boards
                x = -e + 2 * e * k / 5
                l = math.sqrt(max(0, (e - .06) ** 2 - x * x))
                face(DARK, (x - .004, -l, high - .048), (x + .004, -l, high - .048), (x + .004, l, high - .048), (x - .004, l, high - .048))
        for t in (.06, .28, .72, .94):
            q0, q1 = bulge(t - .03) + .006, bulge(t + .03) + .006
            lathe("iron_forged", [(q0 - .008, high * (t - .03)), (q0, high * (t - .03)), (q1, high * (t + .03)), (q1 - .008, high * (t + .03))], sides=n)


@piece(tris=(4200, 800, 80, 40))
def great_barrels(level):
    """Two great barrels and what lies on them: 2 x 1.2 m."""
    barrel((-.5, .02, 0), level, turn=.3), barrel((.5, -.02, 0), level, turn=1.2)
    if level < 2:
        round_("rope", 0, 0, .02, 5, path=[(.5 + .2 * math.cos(a), .0 + .2 * math.sin(a), 1.14 + .008 * a) for a in (i * pi / (6 if level == 0 else 2) for i in range(25 if level == 0 else 5))])


@piece(tris=(5200, 1000, 120, 24))
def market_stall(level):
    """A market stall, 3 x 1.2 m: a boarded counter to lean on, four posts and a cloth above heads."""
    w, d, top = 1.5, .6, 1.2
    if level == 3:
        block(PALE, (-w, -d, 0), (w, d, top), leave="d")
        return quads("leather", [(-w - .1, -1.1, 2.3), (w + .1, -1.1, 2.3), (w + .1, .75, 2.95), (-w - .1, .75, 2.95)], [(-w - .1, .75, 2.94), (w + .1, .75, 2.94), (w + .1, -1.1, 2.29), (-w - .1, -1.1, 2.29)])
    # Counter.
    n = (4, 2, 1)[level]
    for k in range(n):
        a, b = -d - .05 + (2 * d + .1) * k / n, -d - .05 + (2 * d + .1) * (k + 1) / n
        spar(PALE, (-w - .06, (a + b) / 2, top - .025), (w + .06, (a + b) / 2, top - .025), b - a - (.006 if level == 0 else 0), .06, level, .01)
    for s in (-1, 1):
        with placed((0, 0, 0), turned(0, 0, 0 if s < 0 else pi)):
            m = (11, 3, 1)[level]
            planks(-w + .06, w - .06, .06, top - .06, -d + .07, .03, min(level, 1), m, PALE if s > 0 else DARK)
            if level < 2:
                for z in (.16, top - .16):
                    timber([(-w + .06, z), (w - .06, z)], .11, -d + .035, level, deep=.05)
        with placed((s * (w - .06), 0, 0), turned(0, 0, s * pi / 2)):
            planks(-d + .06, d - .06, .06, top - .06, -.0, .03, min(level, 1), (4, 1, 1)[level])
    heights = {-1: 2.42, 1: 2.92}
    for sx in (-1, 1):
        for sy in (-1, 1):
            spar(DARK, (sx * (w - .06), sy * (d - .06), 0), (sx * (w - .06), sy * (d - .06), heights[sy]), .10, .10, min(level, 1), .012, out=(0, 1, 0), caps=level < 2)
        if level < 2:
            spar(DARK, (sx * (w - .06), -1.0, 2.31), (sx * (w - .06), .72, 2.93), .08, .09, level, .01)
            spar(DARK, (sx * (w - .06), -d + .08, 1.95), (sx * (w - .06), -.95, 2.28), .05, .05, level, .008)
    for y, z in ((-1.0, 2.36), (.70, 2.97)):
        round_(DARK, (-w - .12, y, z), (w + .12, y, z), .035, (8, 5, 4)[level], caps=level < 2)
    # The cloth sags between its poles, its front edge hangs down in points.
    nx, ny = ((12, 6), (4, 2), (1, 1))[level]
    P = lambda i, j: (-w - .10 + (2 * w + .2) * i / nx, -1.02 + 1.76 * j / ny, 2.40 + .61 * j / ny - .16 * math.sin(pi * j / ny) * (.55 + .45 * math.sin(pi * i / nx)) + .012 * math.sin(i * 2.1))
    points = [P(i, j) for j in range(ny + 1) for i in range(nx + 1)]
    faces = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    under = [(x, y, z - .012) for x, y, z in points]
    for surface, pts, turn in (("leather", points, 1), ("rope", under, -1)):
        sheet(surface, pts, [f[::turn] for f in faces], [[(pts[c][0], pts[c][1]) for c in f[::turn]] for f in faces])
    if level < 2:
        m = 12 if level == 0 else 4
        for k in range(m):
            a, b = -w - .10 + (2 * w + .2) * k / m, -w - .10 + (2 * w + .2) * (k + 1) / m
            for y, back in ((-1.045, False), (-1.035, True)):
                pts = [(a, y, 2.40), (a, y, 2.27), ((a + b) / 2, y, 2.16), (b, y, 2.27), (b, y, 2.40)]
                face("leather" if k % 2 else "rope", *(pts[::-1] if back else pts))
    if level == 0:                                              # what is for sale
        for x, y, r, h in ((-1.1, .1, .17, .30), (-.72, .24, .12, .22), (-.76, -.16, .10, .17)):
            lathe("brick_fire", [(r * .6, top), (r, top + h * .45), (r * .55, top + h * .85), (r * .7, top + h), (r * .55, top + h), (r * .4, top + h * .8)], (x, y, 0), sides=14)
        for x, y in ((-.15, .1), (.42, -.05)):
            lathe(PALE, [(.17, top), (.23, top + .16), (.24, top + .18), (.21, top + .18), (.16, top + .06), (0, top + .06)], (x, y, 0), sides=14)
            for k in range(6):
                a = k * 1.05
                blob("leather", (.12, .10, .10), (x + .11 * math.cos(a) * (k > 0), y + .11 * math.sin(a) * (k > 0), top + .15 + .04 * (k == 0)), None, 2, square=1, sides=(7, 4))
        for k in range(3):
            blob("rope", (.44, .30, .16), (1.08, .0 + .02 * k, top + .08 + .14 * k), turned(0, 0, .2 * k), 1, square=.5)


def sack(size, place, turn, level):
    blob("rope", (size[0] * 1.03, size[1] * 1.05, size[2] * 1.12), place, turn, level, square=.66, rough=.03, sides=((14, 8), (8, 4), (6, 2), (4, 2))[level])


@piece(tris=(3600, 800, 220, 20))
def meal_sacks(level):
    """Sacks of meal in three layers on a low rack: 2 x 0.8 m, 1.2 high."""
    if level == 3:
        return block("rope", (-1, -.4, 0), (1, .4, 1.15), leave="d")
    for y in (-.28, .28):
        spar(DARK, (-1, y, .05), (1, y, .05), .10, .10, level, .012)
    high = .39
    for k in range(3):
        n = 3 if k % 2 == 0 else 2
        for i in range(n):
            for s in (-1, 1):
                wide = 2.0 / 3 if k % 2 == 0 else .94
                x = -1 + wide * (i + .5) + (0 if k % 2 == 0 else .06)
                sack((wide * 1.03, .44, high * 1.06), (x, s * .20, .10 + high * (k + .47)), turned(0, 0, dice().uniform(-.05, .05)), level)
    if level == 0:                                              # tied necks at some ends
        for x, y, z in ((-1.0, .2, .30), (1.0, -.2, .30), (1.01, .2, 1.06), (-1.01, -.2, 1.06)):
            s = 1 if x > 0 else -1
            lathe("rope", [(.09, -.02), (.035, .05), (.035, .07), (.07, .13), (0, .10)], (x - s * .03, y, z), towards((s, 0, .1)), sides=8)


@piece(tris=(4600, 900, 320, 40))
def millstones(level):
    """New millstones waiting in a timber rack, their edges to both sides: 3 x 0.8 m."""
    r, n, z = .52, 9, .14 + .52
    if level == 3:
        return block("stone_cut", (-1.5, -.4, 0), (1.5, .4, 1.15), leave="d")
    for y in (-.30, .30):
        spar(DARK, (-1.5, y, .09), (1.5, y, .09), .14, .18, min(level, 1), .016)
    each = 3.0 / n
    for k in range(n):
        x = -1.5 + each * (k + .5)
        t = each * .74 / 2
        q = r * (1 if k % 4 != 2 else .96)
        c = .02 if level == 0 else 0
        ring = [(.10, -t), (q - c, -t), (q, -t + c), (q, t - c), (q - c, t), (.10, t), (.10, -t)] if level == 0 else [(0, -t), (q, -t), (q, t), (0, t)]
        lathe("stone_cut", ring, (x, 0, z), Y90, sides=(28, 14, 8, 5)[level])
        if level == 0 and k in (0, n - 1):                      # the furrows of the outer faces
            s = 1 if k else -1
            for j in range(12):
                a = 2 * pi * j / 12
                bar("ashlar", [(x + s * (t + .001), .15 * math.cos(a + .5), z + .15 * math.sin(a + .5)), (x + s * (t + .001), (q - .03) * math.cos(a), z + (q - .03) * math.sin(a))], [(-.012, 0), (0, .002), (.012, 0)], (s, 0, 0), closed=False, caps=False)
    if level < 2:
        for s in (-1, 1):                                       # stakes and rails that hold them
            for x in (-1.46, 0, 1.46):
                spar(DARK, (x, s * .36, 0), (x, s * .36, 1.0), .08, .08, level, .012, out=(0, 1, 0))
            spar(DARK, (-1.5, s * .385, .92), (1.5, s * .385, .92), .05, .10, level, .012)


COVERS = {}


def cover(put, what, thing, nominal=(3.0, 1.2), turn=0):
    (x, y), long, deep = thing["at"], thing["long"], thing["deep"]
    put(what, (x, y, 0), (0 if long > 0 else 90) + turn, (abs(long) / nominal[0], deep / nominal[1], thing["high"] / 1.2))


def wood(put, thing):
    (x, y), long, deep = thing["at"], thing["long"], thing["deep"]
    n = max(1, round(abs(long) / 1.5))
    for k in range(n):
        s = -abs(long) / 2 + abs(long) * (k + .5) / n
        put(woodpile, (x + s, y, 0) if long > 0 else (x, y + s, 0), (0 if long > 0 else 90) + 180 * (k % 2), (abs(long) / n / 1.5, deep / 1.2, 1))


def covers(place):
    return [t for t in place.things if t["what"] == "cover"]


# ------------------------------------------------------------------------------------------------ the village

@dresses("village")
def village(place, put):
    put_houses(place, put, (
        dict(roof="shingle", ground=("arch", "studs"), upper=("point", "cross"), dormers=((-2.2, -1), (2.4, -1)), stack=("N", (3.6, 1.4)), sign="S"),
        dict(roof="thatch", ridge="y", ground=("cross",), stack=("W", "hearth")),
        dict(roof="thatch", end="hip", ground=("studs", "arch"), stack=("N", "hearth")),
        dict(roof="thatch", steep=1.05, ground=("cross", "arch"), upper=("arch",), stack=("E", (-4.2, 1.6)), sign="S"),
        dict(roof="shingle", ridge="y", steep=.82, ground=("arch",), stack=("E", "hearth")),
        dict(roof="thatch", end="hip", ridge="x", ground=("cross", "studs"), stack=("S", "hearth")),
        dict(roof="shingle", steep=.95, ground=("studs",), upper=("cross", "arch"), dormers=((0, 1),), stack=("E", (-4.4, -1.6)), sign="N"),
        dict(roof="thatch", ridge="y", steep=.9, ground=("arch", "cross"), stack=("E", "hearth")),
        dict(roof="shingle", steep=1.0, ground=("cross", "studs"), dormers=((0, 1),), stack=("S", "hearth")),
        dict(roof="thatch", end="hip", steep=1.0, ground=("arch", "studs"), upper=("studs", "point"), stack=("W", (3.4, -1.2)), sign="N"),
    ))
    stairheads(place, put)
    for one, what in zip(covers(place), (hay_cart, "wood", market_stall, great_barrels, market_stall, hay_cart, market_stall, "wood")):
        if what == "wood":
            wood(put, one)
        else:
            cover(put, what, one, (2.0, 1.2) if what is great_barrels else (3.0, 1.2), 180 if what is market_stall and one["at"][1] > -2.5 and one["long"] > 0 else 0)


# ------------------------------------------------------------------------------------------------ the mill

@piece(tris=(10000, 1800, 400, 60))
def water_wheel(level):
    """The great wheel by itself, its middle at 0, 0, 0 and its shaft along x, so that it can turn. 48 paddles."""
    r, wide, n = 2.86, 1.5, 48
    half = wide / 2
    if level > 1:
        for s in (-1, 1):
            tube(DARK, (s * half - .04, 0, 0), (s * half + .04, 0, 0), r, r - .62, sides=14, edge=0) if level == 2 else None
        if level == 2:
            for k in range(6):
                a = pi * k / 6
                for s in (-1, 1):
                    spar(DARK, (s * half, -r * .9 * math.cos(a), -r * .9 * math.sin(a)), (s * half, r * .9 * math.cos(a), r * .9 * math.sin(a)), .16, .1, 2, 0, out=(1, 0, 0), caps=False)
        lathe(DARK, [(0, -half), (r, -half), (r, half), (0, half)], (0, 0, 0), Y90, sides=10) if level == 3 else None
        return round_(DARK, (-1.2, 0, 0), (1.55, 0, 0), .26, 4)
    count = (16, 16)[level]
    for s in (-1, 1):                                           # shrouds: rings of bent boards, with a rim of iron
        for ring, (a_, b_) in enumerate(((r - .02, r - .34), (r - .345, r - .62))):
            for k in range(count):
                a0, a1 = 2 * pi * (k + .5 * ring) / count, 2 * pi * (k + 1 + .5 * ring) / count
                g = .0012 if level == 0 else 0
                angles = [a0 + g + (a1 - a0 - 2 * g) * i / (3 if level == 0 else 1) for i in range(4 if level == 0 else 2)]
                out = [(a_ * math.cos(a), a_ * math.sin(a)) for a in angles] + [(b_ * math.cos(a), b_ * math.sin(a)) for a in angles[::-1]]
                with placed((s * (half + (.012 if ring else 0)), 0, 0), Y90):
                    pts = out
                    m = len(pts)
                    points = [(p, q, z) for z in (-.035, .035) for p, q in pts]
                    faces = [tuple(range(m - 1, -1, -1)), tuple(range(m, 2 * m))] + [(q, (q + 1) % m, (q + 1) % m + m, q + m) for q in range(m) if level == 0 or q in (0, 2)]
                    mid = (a0 + a1) / 2
                    du = dice().random() * 5
                    turn = lambda p: (p[0] * math.cos(mid) + p[1] * math.sin(mid) + p[2] + du, -p[0] * math.sin(mid) + p[1] * math.cos(mid))
                    sheet(DARK if (k + ring) % 4 else PALE, points, faces, [[turn(points[c]) for c in f] for f in faces])
        # Six pairs of arms that clasp the shaft.
        for k in range(3):
            for off in (-.30, .30):
                with placed((s * (half - .075 - .004 * k), 0, 0), turned(pi * k / 3, 0, 0)):
                    l = math.sqrt((r - .06) ** 2 - off * off)
                    spar(DARK, (0, -l, off), (0, l, off), .15, .09, level, .014, out=(1, 0, 0))
        if level == 0:
            for k in range(24):
                a = 2 * pi * (k + .5) / 24
                rivet((s * (half + .035), (r - .18) * math.cos(a), (r - .18) * math.sin(a)), towards((s, 0, 0)), .03)
    for k in range(n):                                          # the paddles, set a little back against the stream
        a = 2 * pi * k / n
        with placed((0, 0, 0), turned(a, 0, 0)):
            p0, p1 = (0, r - .58, 0), (0, r + .05, .10)
            bar(PALE if k % 7 else DARK, [p0, p1], [(-half + .03, -.018), (-half + .03, .018), (half - .03, .018), (half - .03, -.018)], (0, 0, 1))
    tube(DARK, (-half, 0, 0), (half, 0, 0), r - .57, r - .60, sides=48 if level == 0 else 16, edge=0)       # the sole behind the paddles
    lathe(DARK, [(0, -1.22), (.10, -1.22), (.10, -1.05), (.27, -1.05), (.27, 1.02), (.24, 1.05), (.24, 1.70), (0, 1.70)], (0, 0, 0), Y90, sides=12)
    for x in (-1.0, -.5, .5, .95):
        tube("iron_forged", (x - .04, 0, 0), (x + .04, 0, 0), .285, .25, sides=16 if level == 0 else 8, edge=0)


@piece(tris=(3000, 700, 130, 46))
def wheel_race(level, wide=2.5, long=7.0):
    """Where the wheel hangs: two stone walls with a pale coping along x -/+, posts and the beams its shaft lies on, a sluice at the
    upper end and a boarded breast at the lower one."""
    x, y, top, axle = wide / 2, long / 2, 1.22, 2.2
    for s in (-1, 1):
        a, b = sorted((s * (x - .34), s * x))
        block("rubble", (a, -y, 0), (b, y, top), leave="du" if level < 3 else "d")
        n = (7, 1, 1, 0)[level]
        for k in range(n):
            c, d = -y + long * k / n, -y + long * (k + 1) / n
            box("stone_cut", (.42, d - c - .008, .12), (s * (x - .17), (c + d) / 2, top + .05), edge=.014 if level == 0 else 0, rounds=1)
        if level < 3:
            for v in (-y + .15, y - .15) + ((-.55, .55) if level < 2 else ()):
                spar(DARK, (s * (x - .16), v, top + .1), (s * (x - .16), v, 1.70 if abs(v) < 1 else 2.35), .26, .26, level, .02, out=(1, 0, 0), caps=level < 2)
            spar(DARK, (s * (x - .16), -y - .05, 1.80), (s * (x - .16), y + .05, 1.80), .24, .28, level, .022)
            if level < 2:                                       # bearing blocks
                plate(DARK, [(-.52, 0), (.52, 0), (.40, .34), (.26, .34)] + [(.25 * math.cos(a), .27 + .25 * math.sin(a) - .0) for a in (0, -pi / 4, -pi / 2, -3 * pi / 4, -pi)] + [(-.26, .34), (-.40, .34)], .24, (s * (x - .16), 0, 1.94), turned(0, 0, pi / 2) @ X90, edge=.014 if level == 0 else 0, rounds=1)
    for s in (-1, 1):
        n = 1 if level > 1 else (9 if level == 0 else 3)
        with placed((0, s * (y - .10), 0), turned(0, 0, 0 if s < 0 else pi)):
            planks(-x + .3, x - .3, 0, 2.05, .0, .06, min(level, 1), n, DARK if s > 0 else PALE)
            face(DARK, (x - .3, .06, 0), (-x + .3, .06, 0), (-x + .3, .06, 2.05), (x - .3, .06, 2.05))
            if level < 2:
                for z in (.4, 1.35, 1.95):
                    timber([(-x + .3, z), (x - .3, z)], .15, -.05, level, deep=.06)
    if level == 3:
        return
    if level < 2:                                               # the sluice: a frame with a board that is pulled up
        for v in (-.55, .55):
            spar(DARK, (v, -y + .06, 0), (v, -y + .06, 3.0), .13, .13, level, .014, out=(1, 0, 0))
        spar(DARK, (-.85, -y + .06, 3.0), (.85, -y + .06, 3.0), .18, .16, level, .016)
        for v in (-.2, .2):
            spar(PALE, (v, -y + .06, 1.6), (v, -y + .06, 3.35), .07, .05, level, .008, out=(1, 0, 0))
        round_(DARK, (-1.0, -y + .06, 2.62), (1.0, -y + .06, 2.62), .06, 8)
        # Water runs in below, so the pit is dark and wet.
    face("rubble", (-x + .34, -y, .012), (x - .34, -y, .012), (x - .34, y, .012), (-x + .34, y, .012))


@dresses("mill")
def mill(place, put):
    put_houses(place, put, (
        dict(roof="shingle", steep=1.0, ground=("cross", "studs"), upper=("arch", "point"), dormers=((-3.2, -1), (3.2, -1)), stack=("N", (3.8, 1.5)), sign="S"),
        dict(roof="thatch", end="hip", ground=("arch", "cross"), stack=("N", "hearth")),
    ))
    yard(place, put)
    for one in place.things:
        if one["what"] == "box" and one["kind"] == "timber":
            a, b, c, d, *_ = one["at"]
            x, y = (a + c) / 2, (b + d) / 2
            put(wheel_race, (x, y, 0)), put(water_wheel, (x, y, 2.2))
    for one, what in zip(covers(place), (meal_sacks, millstones, "wood", millstones, meal_sacks, meal_sacks)):
        if what == "wood":
            wood(put, one)
        else:
            cover(put, what, one, (2.0 if what is meal_sacks else 3.0, .8))


# ------------------------------------------------------------------------------------------------ the farm

def boarding(x0, x1, z0, z1, y, level, side, n):
    """Upright boards with narrow strips over their joints."""
    if level > 1:
        pts = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
        return face(DARK, *(pts if side < 0 else pts[::-1]))
    planks(x0, x1, z0, z1, y, .03, level, n if level == 0 else max(1, n // 4), DARK if side < 0 else PALE, side)
    if level == 0:                                              # nobody looks through the joints
        pts = [(x0, y - side * .02, z0), (x1, y - side * .02, z0), (x1, y - side * .02, z1), (x0, y - side * .02, z1)]
        face(DARK, *(pts if side < 0 else pts[::-1]))


@piece(tris=(1500, 260, 40, 8))
def barn_bay(level, long=4.0, high=5.0):
    """4 m of a boarded wall on a rubble foot, its posts and rails to the inside."""
    w, y, low = long / 2, -.2, .7
    if level == 3:
        return quads(DARK, [(-w, y, 0), (w, y, 0), (w, y, high), (-w, y, high)], [(w, -y, 0), (-w, -y, 0), (-w, -y, high), (w, -y, high)])
    face("rubble", (-w, y - .06, 0), (w, y - .06, 0), (w, y - .06, low - .07), (-w, y - .06, low - .07))
    face("stone_cut", (-w, y - .06, low - .07), (w, y - .06, low - .07), (w, y, low), (-w, y, low))
    face("rubble", (w, .17, 0), (-w, .17, 0), (-w, .17, low), (w, .17, low))
    face("stone_cut", (w, .17, low), (-w, .17, low), (-w, .0, low + .02), (w, .0, low + .02))
    boarding(-w, w, low, high, y + .01, level, -1, 14)
    boarding(-w, w, low, high, .06, level, 1, 14)
    if level < 2:
        for s in (-1, 1):                                       # its ends show in a doorway
            pts = [(s * w, y - .05, 0), (s * w, .17, 0), (s * w, .17, high), (s * w, y - .05, high)]
            face(DARK, *(pts if s > 0 else pts[::-1]))
        for z in (low + .10, 2.45, high - .12):
            timber([(-w, z), (w, z)], .22, .19, level, 1, .14)
        for z in (2.62, high - .12):
            timber([(-w, z), (w, z)], .18, y - .045, level)
        for x in (-w + .13, 0):
            timber([(x, low), (x, high)], .26 if x else .18, .23 if x else .2, level, 1, .18)
        for s in (-1, 1):
            timber(arc(s * (w - .3), low + .2, s * .12, 2.4, s * .12, (5, 1)[level]), .17, .17, level, 1, .11)
        timber([(-w + .13, low), (-w + .13, high)], .24, y - .05, level)


@piece(tris=(2600, 500, 60, 16))
def barn_door(level, wide=1.6, tall=2.3, high=5.0, thick=.4):
    """A door in a boarded wall, with half a metre of it on both sides: the small one, the great one, and those between rooms
    (high 3.6), with their leaves open against the outer side. A pale surround and the lamp inside where it leads out."""
    h, w, y, low = wide / 2, wide / 2 + .5, -.2, .7
    big, out = wide > 3, high > 4
    hole = [(-h, 0), (-h, tall), (0, tall), (h, tall), (h, 0)]
    if level > 1:
        pierced(DARK, -w, w, 0, high, hole, y, -1), pierced(DARK, -w, w, 0, high, hole, -y, 1)
        if level == 2:
            reveal(PALE, hole, y, -y)
        return
    for s in (-1, 1):
        a, b = sorted((s * h, s * w))
        if out:
            block("rubble", (a, y - .06, 0), (b, .2, low), leave="d")
        base = low if out else 0
        boarding(a, b, base, high, y + .01, level, -1, 2), boarding(a, b, base, high, .17, level, 1, 2)
        timber([(s * (h + .12), 0), (s * (h + .12), high)], .24, y - .075, level, deep=.45)
        if not out:
            timber([(s * (h + .12), 0), (s * (h + .12), high)], .24, .23, level, 1)
        if big or out:                                          # bent braces under the lintel, above heads
            path = arc(s * (h - .02), tall - .62, s * (h - .72), tall - .02, -s * .07, (5, 1)[level])
            timber(path, .16, y + .02, level, deep=.18) if big else None
    boarding(-h, h, tall + .1, high, y + .01, level, -1, max(4, round(wide / .28))), boarding(-h, h, tall + .1, high, .17, level, 1, max(4, round(wide / .28)))
    up = .34 if big else .26
    plate(DARK, [(-w + .1, tall), (w - .1, tall), (w - .1, tall + up), (0, tall + up + .12), (-w + .1, tall + up)], .5, (0, 0, 0), X90, edge=.014 if level == 0 else 0, rounds=1)
    hour(0, tall + up * .6, -.25, level, .14)
    if high - tall > 1:
        for y_, s in ((y - .045, -1), (.21, 1)):
            timber([(-w, high - .12), (w, high - .12)], .2, y_, level, s)
    if out:
        block("stone_cut", (-h, y - .06, -.05), (h, .22, .045), leave="dew")
        for s in (-1, 1):
            n = (7 if big else 5) if level == 0 else 1
            for k in range(n):
                d = .26 if k % 2 == 0 else .19
                box("stone_cut", (d, .06, tall / n - .005), (s * (h + d / 2), .225, tall * (k + .5) / n), edge=.008 if level == 0 else 0, rounds=1)
        box("stone_cut", (wide + .52, .06, .24), (0, .265, tall + .12), edge=.01 if level == 0 else 0, rounds=1)
        lantern((0, .60, tall + .55), level, watts=650 if big else 250)
    # The leaves, open.
    b = h - .02
    for s in (-1, 1):
        if not out:
            break
        x0, x1 = sorted((s * (h + .10), s * (h + .10 + b)))
        front = -.335
        planks(x0, x1, .06, tall - .06, front + .014, .05, level, (8 if big else 4) if level == 0 else 1)
        rails = (.35, tall / 2, tall - .35) if big else (.32, tall - .34)
        for z in rails:
            bar(DARK, [(x0 + .03, front, z), (x1 - .03, front, z)], outline(.17, .03, .008 if level == 0 else 0), (0, -1, 0), closed=False)
        for za, zb in zip(rails, rails[1:]):
            line = [(x0 + .1, front + .002, za + .09), (x1 - .1, front + .002, zb - .09)]
            if s < 0:
                line = [(x1 - .1, front + .002, za + .09), (x0 + .1, front + .002, zb - .09)]
            bar(DARK, line, outline(.14, .03, .008 if level == 0 else 0), (0, -1, 0), closed=False)
        if level == 0:
            for z in (rails[0], rails[-1]):
                a = s * (h + .06)
                bar("iron_forged", [(a, front - .006, z), (a + s * b * .7, front - .006, z), (a + s * b * .8, front - .006, z)], [(-.026, -.004), (-.026, .004), (.026, .004), (.026, -.004)], (0, -1, 0), sizes=[1, .8, .1])


@piece(tris=(3000, 600, 90, 20))
def barn_truss(level, span=12.2, slope=1.12):
    """One frame of the barn's open roof across y: wall posts, bent braces that begin above heads, the great tie beam with its top at 5 m,
    two queen posts, a collar and the principal rafters up to the ridge. z 0 is the barn's floor."""
    h, tie = span / 2, 5.0
    top = tie + .02 + 6.65 * slope
    if level == 3:
        return block(DARK, (-.16, -h, tie - .4), (.16, h, tie), leave="ns")
    roof = lambda y: tie + .02 + (6.65 - abs(y)) * slope - .30
    spar(DARK, (0, -h, tie - .21), (0, h, tie - .21), .32, .42, level, .04, caps=False)
    for s in (-1, 1):
        spar(DARK, (0, s * (h + .1), tie), (0, 0, roof(0) - .05), .24, .30, level, .025, out=(0, s * slope, 1), caps=False)
        if level == 2:
            continue
        spar(DARK, (0, s * (h - .0), 0), (0, s * (h - .0), tie - .4), .30, .24, level, .025, out=(0, 1, 0), caps=False)
        path = arc(s * (h - .08), 2.55, s * (h - 2.6), tie - .36, -s * .34, (8, 3)[level])
        spar(DARK, 0, 0, .20, .28, level, .022, out=(1, 0, 0), path=[(0, a, b) for a, b in path])
        q = 2.5
        spar(DARK, (0, s * q, tie), (0, s * q, roof(q) - .1), .24, .24, level, .022, out=(0, 1, 0), caps=False)
        for a, b in ((q + .06, q + 1.5), (q - .06, q - 1.3)):   # braces from the queen posts
            zb = roof(b) - .1 if b > q else roof(q) - .28
            path = arc(s * a, tie + 1.1 if b > q else roof(q) - 1.35, s * b, zb, (s if b < q else -s) * .10, (5, 2)[level])
            spar(DARK, 0, 0, .14, .18, level, .014, out=(1, 0, 0), path=[(0, p, z) for p, z in path])
    if level < 2:
        z = roof(2.5) - .2
        spar(DARK, (0, -2.7, z), (0, 2.7, z), .24, .28, level, .025)
        spar(DARK, (0, 0, z), (0, 0, top - .3), .22, .22, level, .02, out=(0, 1, 0), caps=False)
        if level == 0:
            for s in (-1, 1):
                for a, b in ((2.42, tie - .12), (2.58, tie - .12), (h - .3, tie - .2), (2.42, z), (2.58, z)):
                    for x in (-.165, .165):
                        rod(PALE, (x, s * a, b), (x * 1.12, s * a, b), .022, sides=6, edge=0)


@piece(tris=(3200, 700, 130, 20))
def hay_bay(level):
    """A crib of timbers full of hay: 3 x 1.6 m, 2 m high, heaped above."""
    w, d, high = 1.5, .8, 2.0
    if level == 3:
        return block("thatch", (-w, -d, 0), (w, d, 2.1), leave="d")
    blob("thatch", (2 * w - .05, 2 * d - .06, 2.75), (0, 0, 1.12), level=level, square=.32, rough=.018, sides=((28, 10), (12, 5), (8, 3))[level])
    if level == 0:
        for k in range(7):
            blob("thatch", (1.0, .8, .5), (-1.05 + .35 * k, dice().uniform(-.3, .3), 2.32 + dice().uniform(-.05, .10)), turned(dice().uniform(-.2, .2), dice().uniform(-.2, .2), dice().random() * 3), 1, grain=k % 2, square=.85, rough=.06, sides=(12, 5))
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            spar(DARK, (sx * (w - .07), sy * (d - .02), 0), (sx * (w - .07), sy * (d - .02), high + .22), .14, .14, level, .016, out=(0, 1, 0), caps=level < 2)
    for z in ((.30, .95, 1.62) if level < 2 else (.95,)):
        for s in (-1, 1):
            spar(DARK, (-w - .02, s * (d - .0), z), (w + .02, s * (d - .0), z), .06, .15, level, .012)
            spar(DARK, (s * (w - .0), -d, z + .15), (s * (w - .0), d, z + .15), .06, .14, level, .012)
    if level == 0:                                              # a fork leans in it
        round_(PALE, (.5, -.62, 1.9), (.72, -.86, 3.2), .02, 6)


@dresses("farm")
def farm(place, put):
    put_houses(place, put, (dict(roof="thatch", steep=1.0, ground=("cross", "arch"), upper=("arch", "studs"), stack=("E", (3.6, 1.5)), sign="S"),))
    yard(place, put)
    room = None
    for one in place.things:
        if one["what"] == "wall" and one["kind"] == "timber":
            room = one["room"]
            for part, (x, y), turn, *rest in wall_parts(one, sizes=(4.0,)):
                if part == "plain":
                    put(barn_bay, (x, y, 0), turn, (rest[1], 1, 1))
                else:
                    wide, tall, _ = rest[0]
                    put(barn_door, (x, y, 0), turn, wide=wide, tall=tall)
        elif one["what"] == "cover":
            if one["kind"] == "timber":
                (x, y), long = one["at"], one["long"]
                put(hay_bay, (x, y, 0), 0 if long > 0 else 90)
            elif abs(one["at"][0]) in (8, 22):
                wood(put, one)
            else:
                cover(put, hay_cart, one, turn=180 if one["at"][0] > 5 else 0)
    x0, y0, x1, y1 = room
    for (x, y), turn in (((x0, y0), 0), ((x1, y0), 90), ((x1, y1), 180), ((x0, y1), -90)):
        put(house_corner, (x, y, 0), turn, (1, 1, 5 / 3.2))
    long, deep, my = x1 - x0, 4.4, (y0 + y1) / 2
    shape = dict(span=float(y1 - y0), over=1.55, slope=1.12, many=6, open_=True)
    n = 6
    for k in range(n):
        put(thatch_bay, (x0 + deep + (long - 2 * deep) * (k + .5) / n, my, 5), 0, ((long - 2 * deep) / n / 3, 1, 1), **shape)
    for s, x in ((1, x1), (-1, x0)):
        put(thatch_hip, (x, my, 5), 0 if s > 0 else 180, deep=deep, **shape)
    for k in range(9):                                          # the threshing floor from door to door
        put(house_deck, (x0 + .4 + (long - .8) * (k + .5) / 9, my, -.27), 0, ((long - .8) / 27, 1.24, 1))
    for k in range(5):
        put(barn_truss, (x0 + deep + (long - 2 * deep) * k / 4, my, 0))


# ------------------------------------------------------------------------------------------------ the hunter's lodge

@piece(tris=(1500, 330, 50, 10))
def palisade(level):
    """3 m of split logs, bound to two rails with rope; their points stand above what one can climb."""
    w, high = 1.5, 2.62
    if level > 1:
        for y, s in ((-.17, 1), (.17, -1)):
            pts = [(-w, y, 0), (w, y, 0), (w, y, high), (-w, y, high)]
            face(DARK, *pts[::s])
        if level == 2:
            for k in range(8):
                x = -w + 3 * (k + .5) / 8
                for y, s in ((-.17, 1), (.17, -1)):
                    face(DARK, *[(x - .19, y, high), (x + .19, y, high), (x, 0, high + .3)][::s])
        return
    n = 11
    for k in range(n):
        x = -w + 3 * (k + .5) / n
        r, h = 3 / n / 2 * dice().uniform(1.10, 1.17), high + dice().uniform(-.10, .14)
        sides = (9, 5)[level]
        ring = [(r * math.cos(2 * pi * i / sides + .3 * k), r * .96 * math.sin(2 * pi * i / sides + .3 * k)) for i in range(sides)]
        lean = dice().uniform(-.012, .012)
        bar(DARK if k % 4 else PALE, [(x, 0, 0), (x + lean, 0, h - .34), (x + lean, 0, h)], ring, (0, 1, 0), caps=False, sizes=[1, .96, .06])
    for z in (.62, 1.86):
        for y in ((.16,) if level else (.165,)):
            spar(DARK, (-w, y, z), (w, y, z), .10, .15, level, .014, caps=False)
        if level == 0:
            for k in (1, 4, 7, 10):
                x = -w + 3 * (k + .0) / n
                box("rope", (.05, .40, .19), (x, .02, z), edge=.012, rounds=1)


def antler(level, size=1.0):
    """A pair of antlers on a skull, looking to -y."""
    if level > 1:
        return face(PALE, (-.5 * size, 0, .5 * size), (0, -.05, -.2 * size), (.5 * size, 0, .5 * size), (0, 0, .1))
    lathe("stone_cut", [(0, -.24 * size), (.045 * size, -.22 * size), (.06 * size, -.05 * size), (.10 * size, .06 * size), (.09 * size, .13 * size), (0, .17 * size)], (0, -.07 * size, 0), sides=10 if level == 0 else 6)
    n = 6 if level == 0 else 4
    for s in (-1, 1):
        path = [(s * .05, -.06, .12), (s * .20, -.05, .22), (s * .40, -.08, .38), (s * .50, -.14, .60), (s * .46, -.20, .84), (s * .36, -.24, 1.0)]
        path = [tuple(c * size for c in p) for p in path]
        round_("lime", 0, 0, .030 * size, n, path=path if level == 0 else path[::2] + path[-1:], r1=.010 * size)
        if level == 0:
            for i, (dx, dy, dz) in ((1, (.02, -.20, .16)), (2, (.05, -.16, .24)), (3, (.18, -.06, .24)), (4, (.16, -.04, .20))):
                p = V(path[i])
                q = p + V((s * dx, dy, dz)) * size
                round_("lime", 0, 0, .020 * size, 5, path=[p, p + (q - p) * .55 + V((0, 0, -.03 * size)), q], r1=.006 * size)


@piece(tris=(1500, 420, 30, 4))
def trophy(level):
    """Antlers on a board, high on a wall whose outer side lies at y -0.2."""
    if level < 2:
        plate(DARK, [(-.17, -.32), (0, -.44), (.17, -.32), (.17, .22), (0, .34), (-.17, .22)], .05, (0, -.235, 0), X90, edge=.014 if level == 0 else 0, rounds=1)
    with placed((0, -.27, 0)):
        antler(level, .95)


@piece(tris=(2600, 600, 80, 36))
def lodge_gate(level, wide=4.0):
    """Two tall posts at the ends of the palisade, a beam with a small roof above heads, and antlers."""
    x, high = wide / 2 + .18, 3.55
    for s in (-1, 1):
        round_(DARK, (s * x, 0, 0), (s * x, 0, high), .23, (12, 8, 5, 4)[level], r1=.20)
    spar(DARK, (-x - .5, 0, high), (x + .5, 0, high), .30, .30, level, .03)
    if level == 3:
        return
    for s in (-1, 1):
        pts = [(-x - .6, s * .62, high + .12), (x + .6, s * .62, high + .12), (x + .6, 0, high + .66), (-x - .6, 0, high + .66)]
        rows = 3 if level == 0 else 1
        for k in range(rows):
            f = lambda t, d: [(q, s * (.62 * (1 - t) + d * .6), high + .12 + .54 * t + d) for q in (-x - .6, x + .6)]
            a, b = f(k / rows, .03 if level == 0 else 0), f((k + 1) / rows, 0)
            pts = [a[0], a[1], b[1], b[0]]
            v = [k * .25, k * .25, k * .25 + .25, k * .25 + .25]
            uv = [(p[0], c) for p, c in zip(pts, v)]
            sheet("shingle_old", pts, [(0, 1, 2, 3)[::-s]], [uv[::-s]])
            if level == 0:
                lip = [(a[0][0], a[0][1], a[0][2] - .035), (a[1][0], a[1][1], a[1][2] - .035), a[1], a[0]]
                face("shingle_old", *lip[::-s])
        under = [(-x - .6, s * .60, high + .10), (-x - .6, 0, high + .62), (x + .6, 0, high + .62), (x + .6, s * .60, high + .10)]
        face(DARK, *under[::-s])
        if level < 2:
            for q in (-x - .3, -x / 2, 0, x / 2, x + .3):
                spar(DARK, (q, s * .58, high + .10), (q, 0, high + .58), .08, .09, level, .01, out=(0, s, 1))
            path = arc(s * (x - .1), high - .95, s * (x - .95), high - .12, -s * .10, (6, 2)[level])
            spar(DARK, 0, 0, .15, .17, level, .016, out=(0, 1, 0), path=[(a, 0, b) for a, b in path])
    if level < 2:
        with placed((0, -.16, high - .02)):
            antler(level, .9)
        for s in (-1, 1):
            for z in (.62, 1.86):
                tube("rope", (s * x, 0, z - .07), (s * x, 0, z + .07), .245, .20, sides=12 if level == 0 else 6, edge=0)


HIDE = [(-.10, 1.0), (.10, 1.0), (.16, .82), (.36, .84), (.62, .98), (.70, .86), (.50, .58), (.44, .20), (.46, -.20), (.52, -.50), (.72, -.82), (.60, -.94), (.36, -.78), (.14, -.82), (.05, -1.02),
        (-.05, -1.02), (-.14, -.82), (-.36, -.78), (-.60, -.94), (-.72, -.82), (-.52, -.50), (-.46, -.20), (-.44, .20), (-.50, .58), (-.70, .86), (-.62, .98), (-.36, .84), (-.16, .82)]


@piece(tris=(1700, 450, 70, 8))
def hide_frame(level):
    """A skin laced into a frame of poles that leans flat on a wall whose outer side lies at y -0.2."""
    y = -.285
    if level == 3:
        return face("leather", (-.7, y, .3), (.7, y, .3), (.7, y, 2.0), (-.7, y, 2.0))
    pts = [(x * .78, z * .80) for x, z in HIDE]
    if level > 1:
        pts = pts[::3]
    plate("leather", pts, .012, (0, y, 1.18), X90, edge=0)
    for s in (-1, 1):
        round_(DARK, (s * .80, y + .02, .04), (s * .76, y + .02, 2.28), .035, (8, 5, 3)[level])
        round_(DARK, (-.95, y - .0, 1.18 + s * .98), (.95, y - .0, 1.18 + s * .98), .032, (8, 5, 3)[level])
    if level == 0:
        for i, (a, b) in enumerate(pts):
            if i % 2 == 0 or abs(a) > .5:
                k = min(.78 / max(abs(a), 1e-6), .98 / max(abs(b), 1e-6))
                q = (a * k, b * k)
                round_("rope", (a * .97, y - .008, 1.18 + b * .97), (q[0], y - .01, 1.18 + q[1]), .006, 4, caps=False)
        for sx in (-1, 1):
            for sz in (-1, 1):
                box("rope", (.09, .10, .09), (sx * .78, y + .005, 1.18 + sz * .98), turned(0, pi / 4, 0), edge=.01, rounds=1)


@piece(tris=(3000, 700, 90, 20))
def hide_rack(level):
    """Skins drying over a low rack, 3 x 0.8 m and 1.2 high: they hang to the ground on both sides."""
    w, y, top = 1.5, .32, 1.14
    if level == 3:
        return block("leather", (-w, -.36, 0), (w, .36, 1.18), leave="d")
    if level < 2:
        for s in (-1, 1):
            round_(DARK, (-w, s * y, top - .04), (w, s * y, top - .04), .035, (8, 5)[level])
            for x in (-w + .06, 0, w - .06):
                round_(DARK, (x, s * .36, 0), (x, s * (y - .03), top + .06), .04, (8, 5)[level])
    n = 4
    for k in range(n):
        x0, x1 = -w + 3 * k / n + .02, -w + 3 * (k + 1) / n - .02
        x0, x1 = x0 - .06 * (k % 2), x1 + .06 * (k % 2)
        lift = .012 * (k % 2)
        m, mm = ((10, 6), (6, 2), (3, 1))[level]
        line = [(-.41, .05), (-.40, .4), (-.385, .8), (-.37, 1.07), (-.29, 1.165), (0, 1.13), (.29, 1.165), (.37, 1.07), (.385, .8), (.40, .4), (.41, .05)]
        if level:
            line = [line[0], line[3], line[4], line[6], line[7], line[10]] if level == 1 else [line[0], line[4], line[6], line[10]]
        points, faces = [], []
        for j, (a, z) in enumerate(line):
            narrow = .10 * abs(abs(j / (len(line) - 1) - .5) * 2 - .55) if level == 0 else 0
            for i in range(mm + 1):
                t = i / mm
                wave = .018 * math.sin(t * 9 + k * 2 + j) * (level == 0)
                hem = (.05 + .16 * abs(math.sin(t * pi * 2 + .4 * k)) ** 3) * (j in (0, len(line) - 1)) * (level == 0)
                xx = x0 + (x1 - x0) * t
                xx += (.5 - t) * narrow
                points.append((xx, a + (wave if a < 0 else -wave) + math.copysign(lift, a), z + lift + hem))
        for j in range(len(line) - 1):
            for i in range(mm):
                f = (j * (mm + 1) + i, j * (mm + 1) + i + 1, (j + 1) * (mm + 1) + i + 1, (j + 1) * (mm + 1) + i)
                faces.append(f)
        run = [0]
        for a, b in zip(line, line[1:]):
            run.append(run[-1] + math.dist(a, b))
        sheet("leather", points, faces, [[(points[c][0] + k * .37, run[c // (mm + 1)]) for c in f] for f in faces])
    for s in (-1, 1):                                           # what is behind them is dark
        face(DARK, *[(p, s * .22, z) for p, z in ((-w, 0), (w, 0), (w, 1.05), (-w, 1.05))][::-s])
        face(DARK, *[(s * (w - .10), p, z) for p, z in ((-.375, 0), (.375, 0), (.36, 1.08), (-.36, 1.08))][::s])


@dresses("hunters_lodge")
def hunters_lodge(place, put):
    put_houses(place, put, (dict(roof="shingle", steep=1.16, upper=("point", "studs"), stone=True, dormers=((-4.6, 1), (4.6, 1)), stack=("E", (4.6, -2.2)), bare=0),))
    x0, y0, x1, y1 = -6, -10, 12, 4
    for one in place.things:
        if one["what"] != "wall" or "house" in one:
            if one["what"] == "wall" and one.get("house") and not one["y"]:
                for part, (x, y), turn, *rest in wall_parts(one, sizes=(3.0,)):
                    if part == "gap" and not rest[0][2]:
                        put(trophy, (x, y, 3.05), turn)
                sides = [(p[1], p[2]) for p in wall_parts(one, sizes=(3.0,)) if p[0] == "plain"]
                if one["side"] == "N":
                    put(hide_frame, (*sides[0][0], 0), sides[0][1]), put(hide_frame, (*sides[-1][0], 0), sides[-1][1])
                if one["side"] == "W":
                    put(hide_frame, (*sides[-1][0], 0), sides[-1][1])
            continue
        if one["high"] < 3:                                     # the palisade
            for part, (x, y), turn, *rest in wall_parts(one, margin=0, sizes=(3.0,)):
                if part == "plain":
                    put(palisade, (x, y, 0), turn, (rest[1], 1, 1))
                else:
                    put(lodge_gate, (x, y, 0), turn)
        else:                                                   # the wall between the rooms
            for part, (x, y), turn, *rest in wall_parts(one, sizes=(4.0,)):
                if part == "plain":
                    put(barn_bay, (x, y, 0), turn, (rest[1], 1, one["high"] / 5))
                else:
                    put(barn_door, (x, y, 0), turn, wide=1.6, tall=2.3, high=one["high"])
    for k, one in enumerate(covers(place)):
        if k in (0, 3):
            cover(put, hide_rack, one, (3.0, .8))
        else:
            wood(put, one)


# ------------------------------------------------------------------------------------------------ the charcoal camp

@piece(tris=(12000, 1800, 260, 50))
def kiln(level):
    """A charcoal kiln, 4.4 m wide: a round mound of cut sods on a ring of rubble, smoke from its crown, and the wood for the next
    burning set upright in the four corners round it."""
    r = 2.17
    curve = lambda t: (r * math.cos(t * pi / 2) ** .27 if t < 1 else 0, .5 + 2.9 * math.sin(t * pi / 2) ** 1.05)
    if level == 3:
        lathe("thatch", [(r, 0), (r * .98, 1.8), (r * .7, 3.0), (0, 3.5)], sides=8)
        return
    # The ring.
    n = (22, 11, 10)[level]
    if level < 2:
        round_wall("ashlar", lambda t: (r + .02 - .05 * t, .56 * t), (2, 1)[level], n, joint=.012, edge=.018 if level == 0 else 0, deep=.4, bow=(2, 1)[level], rough=.012)
    else:
        lathe("ashlar", [(r, 0), (r - .03, .56), (r - .3, .56)], sides=n)
    # The sods, each course a little inside the one below.
    rows, around = ((9, 26), (6, 13), (3, 10))[level]
    for k in range(rows):
        (r0, z0), (r1, z1) = curve(k / rows * .94), curve((k + 1) / rows * .94)
        m = max(8, round(around * max(r0, .8) / r)) if level < 2 else around
        for i in range(m if level == 0 else 1):
            a0, a1 = (2 * pi * (i + .5 * (k % 2)) / m, 2 * pi * (i + 1 + .5 * (k % 2)) / m) if level == 0 else (0, 2 * pi)
            step = 2 if level == 0 else m
            lip = dice().uniform(.02, .075) if level == 0 else .04
            points, faces, where = [], [], []
            for j in range(step + 1):
                a = a0 + (a1 - a0) * j / step
                for q, z in ((r0 - .03, z0 - .02), (r0 + lip, z0 + .02), (r1 + lip * .8, z1 - .03), (r1 - .05, z1 + .01)):
                    points.append((q * math.cos(a), q * math.sin(a), z))
            for j in range(step):
                for q in range(3 if level < 2 else 2):
                    q_ = q if level < 2 else q + 1
                    if q_ > 2:
                        continue
                    f = (4 * j + q_, 4 * j + 4 + q_, 4 * j + 5 + q_, 4 * j + 1 + q_)
                    faces.append(f)
            # Turf: the mossy places of the thatch picture, at half its size, so that its straws are blades of grass.
            shift, off = dice().choice(((.02, 1.58), (1.76, 1.52), (.55, .02))), dice().uniform(0, .05)
            sheet("thatch", points, faces, [[((c // 4) / step * (a1 - a0) * r0 * .75 + shift[0], (c % 4) * .13 + shift[1] + off) for c in f] for f in faces] if level < 2 else
                  [[((c // 4) / step * 8, (c % 4) * .13 + 1.45) for c in f] for f in faces])
            if level == 0:                                      # closes the ends between two sods
                e = len(points) - 4
                for f in ((0, 1, 2, 3), (e + 3, e + 2, e + 1, e)):
                    face(DARK, *[points[c] for c in f][::-1])
    q, z = curve(.94)
    lathe(DARK, [(q + .05, z - .06), (.34, z + .10), (.30, z + .16), (.16, z + .12), (0, z - .05)], sides=(14, 8, 6)[level])
    mark("smoke", (0, 0, z + .2))
    if level < 2:                                               # air holes above the ring, with a stone over each
        for i in range(8 if level == 0 else 4):
            a = 2 * pi * (i + .5) / 8
            if level == 0:
                with placed((math.cos(a) * (r - .03), math.sin(a) * (r - .03), .78), turned(0, 0, a - pi / 2 + pi)):
                    box("stone_cut", (.34, .16, .09), (0, -.02, .15), edge=.014, rounds=1)
                    box(DARK, (.2, .12, .2), (0, -.012, .0), edge=0)
    # Wood in the corners, bound with rope: it stands where the mound leaves room.
    for c in range(4):
        with placed((0, 0, 0), turned(0, 0, pi / 2 * c)):
            spots = [(-2.03, -2.03, .15), (-1.74, -2.06, .13), (-2.06, -1.74, .13), (-1.47, -2.07, .125), (-2.07, -1.47, .125), (-1.20, -2.08, .11), (-2.08, -1.20, .11), (-1.72, -1.76, .13), (-1.46, -1.82, .11), (-1.82, -1.46, .11)]
            if level == 2:
                block(DARK, (-2.18, -2.18, 0), (-1.45, -1.45, 2.05), leave="d")
                continue
            for k, (x, y, q) in enumerate(spots if level == 0 else spots[:7]):
                h = 2.12 + dice().uniform(-.10, .16)
                lx, ly = dice().uniform(-.01, .03), dice().uniform(-.01, .03)
                sides = 8 if level == 0 else 5
                round_(DARK, (x, y, 0), (x + lx, y + ly, h), q, sides, caps=False, r1=q * .92)
                ring = [(x + lx + q * .92 * math.cos(2 * pi * i / sides), y + ly + q * .92 * math.sin(2 * pi * i / sides), h) for i in range(sides)]
                face(PALE, *ring)
            if level == 0:
                for z in (.75, 1.65):
                    round_("rope", 0, 0, .022, 5, caps=False, path=[(-1.0, -1.98, z), (-1.15, -2.2, z), (-2.08, -2.2, z + .01), (-2.2, -2.08, z + .01), (-2.2, -1.15, z), (-1.98, -1.0, z)])


@dresses("charcoal_camp")
def charcoal_camp(place, put):
    put_houses(place, put, (dict(roof="shingle", steep=1.0, ground=("cross", "studs"), stack=("N", "hearth"), bare=1.4),))
    k = 0
    for one in place.things:
        if one["what"] == "box" and one["kind"] == "stone":
            a, b, c, d, *_ = one["at"]
            put(kiln, ((a + c) / 2, (b + d) / 2, 0), 90 * k)
            k += 1
    for one in covers(place):
        wood(put, one)
