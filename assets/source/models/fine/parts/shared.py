"""Shapes that several of the belt and building parts share."""
import kit
from kit import *

SIDE = turned(0, 0, pi / 2) @ X90      # stands a plate up: its x runs north, its y up, its thickness east
FRONT = X90                            # the same, its x runs east, its thickness north


def many(build, places):
    """One part repeated as a single piece, every copy with the same grain. For things that must look the same
    after a step (belt band) and for tiny things by the hundred."""
    before, kit._state["place"] = kit._state["place"], Matrix()
    thing = build()
    kit._state["place"] = before
    parts.pop()
    whole = bmesh.new()
    for place in places:
        count = len(whole.verts)
        whole.from_mesh(thing.data)
        whole.verts.ensure_lookup_table()
        turn = place if isinstance(place, Matrix) else at(place)
        for i in range(count, len(whole.verts)):
            whole.verts[i].co = turn @ whole.verts[i].co
    whole.normal_update()
    mesh = bpy.data.meshes.new("many")
    whole.to_mesh(mesh)
    whole.free()
    mesh.materials.append(thing.data.materials[0])
    mesh.shade_smooth()
    new = bpy.data.objects.new(thing.data.materials[0].name, mesh)
    bpy.context.scene.collection.objects.link(new)
    new.matrix_world = before
    for old in thing.modifiers:
        bevel = new.modifiers.new("edge", "BEVEL")
        bevel.width, bevel.segments, bevel.limit_method, bevel.angle_limit, bevel.use_clamp_overlap = old.width, old.segments, "ANGLE", old.angle_limit, True
    bpy.data.objects.remove(thing)
    parts.append((new, kit._state["node"]))
    return new


def flat(line):
    """An outline without points that lie on each other."""
    out = []
    for p in line:
        if not out or math.dist(p, out[-1]) > 1e-4:
            out.append((p[0], p[1]))
    if math.dist(out[0], out[-1]) < 1e-4:
        out.pop()
    return out


def clipped(shape, window):
    """The share of a flat shape that lies inside a convex window (both turning left)."""
    for (ax, ay), (bx, by) in zip(window, window[1:] + window[:1]):
        out = []
        side = [(bx - ax) * (y - ay) - (by - ay) * (x - ax) for x, y in shape]
        for i, p in enumerate(shape):
            q, s, t = shape[(i + 1) % len(shape)], side[i], side[(i + 1) % len(shape)]
            if s >= 0:
                out.append(p)
            if s * t < 0:
                f = s / (s - t)
                out.append((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f))
        shape = out
        if len(shape) < 3:
            return []
    return flat(shape)


def area(shape):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(shape, shape[1:] + shape[:1])) / 2


def arch_outline(wide, low, spring, sharp=1.0, steps=14):
    """Closed outline of a pointed opening from height `low`, turning left."""
    return flat([(-wide / 2, low), (wide / 2, low)] + pointed(wide, spring, steps, sharp)[::-1])


def quarter(reach, drop, steps=14):
    """Half a pointed arch: from (0, -drop) straight up, bending over to (reach, 0)."""
    wide = min(reach, drop * .8)        # a flat one is a stretched steep one
    top = 2 * math.atan(wide / drop)
    r = drop / math.sin(top)
    return [(r * (1 - math.cos(top * i / steps)) * reach / wide, r * math.sin(top * i / steps) - drop) for i in range(steps + 1)], r, top


def finer(thing, times):
    """Closer grain, for slim parts sawn from slow wood."""
    layer = thing.data.uv_layers["UVMap"]
    for loop in layer.data:
        loop.uv = (loop.uv[0] * times, loop.uv[1] * times)
    return thing


def bracket(surface, reach, drop, band, thick, place, turn, bar=None, edge=.002):
    """Pierced bracket: a wall bar, a top bar and half a pointed arch between them. Its corner lies at 0, 0 of its
    plane, x away from the wall, y up."""
    bar = bar or band
    inner = quarter(reach - band, drop - bar)[0]
    inner = [(x + band, y - bar) for x, y in inner]
    outer = outward([(x + band, y - bar) for x, y in quarter(reach - band, drop - bar, 40)[0]], band)
    ring = [(0, 0), (0, -drop)] + inner + [(reach, 0)]
    hole = [(x, y) for x, y in outer if x > bar + .15 * band and y < -bar - .15 * band]
    if len(hole) > 3:
        hole = [(bar, -bar), (bar, hole[0][1]), *hole, (hole[-1][0], -bar)]
    return plate(surface, flat(ring), thick, place, turn, holes=[flat(hole)] if len(hole) > 3 else (), edge=edge)


def peg(place, direction, radius=.012, out=.006):
    """Head of an oak peg that locks a joint: slightly proud, eight-sided as split with a knife."""
    kit._repeat(("peg", radius, out), lambda: lathe("oak_dark", [(radius, -.002), (radius, out * .5), (radius * .7, out), (0, out)], sides=8),
                at(place, towards(direction, dice().random())))


def timber(surface, a, b, wide, high, chamfer=.012, stop=.12, edge=.0025, times=1.0, turn=None, **more):
    """Sawn timber or forged bar from a to b whose long edges are chamfered, the chamfers stopping short of both ends.
    `wide` lies across, `high` upright (for an upright one: along y)."""
    a, b = V(a), V(b)
    long, w, h = (b - a).length, wide / 2, high / 2

    def ring(z, c):
        return [(x, y, z) for x, y in ((c - w, -h), (w - c, -h), (w, c - h), (w, h - c), (w - c, h), (c - w, h), (-w, h - c), (-w, c - h))]
    e, run = edge, chamfer * 1.6
    rows = [(0, e), (stop, e), (stop + run, chamfer), (long - stop - run, chamfer), (long - stop, e), (long, e)] if chamfer > e else [(0, e), (long, e)]
    points = [p for z, c in rows for p in ring(z, c)]
    n = len(rows)
    faces = [tuple(range(7, -1, -1)), tuple(range(8 * n - 8, 8 * n))]
    faces += [(i * 8 + q, i * 8 + (q + 1) % 8, i * 8 + 8 + (q + 1) % 8, i * 8 + 8 + q) for i in range(n - 1) for q in range(8)]
    way = (b - a).normalized()
    if turn is None:
        up = V((0, 1, 0)) if abs(way.z) > .9 else V((0, 0, 1))
        side = up.cross(way).normalized()
        turn = Matrix((side, way.cross(side), way)).transposed().to_4x4()
    thing = finish(raw(points, faces), surface, at(a, turn), 0, grain=2, **more)
    return finer(thing, times) if times != 1 else thing


def nail(place, direction, size=.012, surface="iron_forged"):
    """Square forged nail with a rose head of four facets."""
    h = size / 2
    kit._repeat(("nail", size, surface), lambda: finish(raw([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0), (-h, -h, h * .3), (h, -h, h * .3), (h, h, h * .3), (-h, h, h * .3), (0, 0, h * .8)],
                                                            [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 8), (5, 6, 8), (6, 7, 8), (7, 4, 8)]), surface, None, 0),
                at(place, towards(direction, dice().uniform(-.25, .25))))


def drawn(surface, path, section, scale, twist=None, **more):
    """A sweep whose section shrinks along the path as a smith draws it out: scale(0..1) gives its size, twist(0..1)
    how far it is turned about the path."""
    thing = sweep(surface, path, section, **more)
    n, last = len(section), len(path) - 1
    for i, p in enumerate(path):
        for q in range(n):
            v = thing.data.vertices[i * n + q]
            off = (v.co - V(p)) * scale(i / last)
            if twist:
                way = V(path[min(i + 1, last)]) - V(path[max(i - 1, 0)])
                off = Matrix.Rotation(twist(i / last), 3, way.normalized()) @ off
            v.co = V(p) + off
    return thing


def scroll(start, out, up, radius, turns=1.2, steps=16, shrink=.35):
    """Points of a scroll that leaves `start` along `out` and rolls towards `up` (both of length 1)."""
    start, out, up = V(start), V(out), V(up)
    points, middle = [], start + up * radius
    for i in range(steps + 1):
        t = turns * 2 * pi * i / steps
        r = radius * (1 - (1 - shrink) * i / steps)
        points.append(middle + (out * math.sin(t) - up * math.cos(t)) * r)
    return points


def cramp(x, y, z, turn=None, big=1.0):
    """Iron cramp across a joint, set in lead: two dovetails, its middle on the joint."""
    turn = turn or Matrix()
    shape = [(-.080 * big, -.024), (0, -.010), (.080 * big, -.024), (.080 * big, .024), (0, .010), (-.080 * big, .024)]
    plate("iron_forged", shape, .010, (x, y, z - .0038), turn, edge=.0015, rounds=1)


def mitred(surface, profile, a, b, left=True, right=True, place=(0, 0, 0), turn=None, edge=.004, **more):
    """A moulded length along x from a to b. profile: [(out, z)], out to -y. At a mitred end every point goes as far
    as it stands out, so that the next side of a square closes the corner."""
    points = [(a - (o if left else 0), -o, z) for o, z in profile] + [(b + (o if right else 0), -o, z) for o, z in profile]
    n = len(profile)
    mesh = raw(points, [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(q, q + n, (q + 1) % n + n, (q + 1) % n) for q in range(n)])
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, at(place, turn), edge, rounds=1, grain=0, **more)


def shoe(x, y, wide, deep, z, high=.15, thick=.007, faces=(0, 1, 2, 3)):
    """Forged shoe round the foot of a post: on every side a plate that ends in a point, nailed."""
    for i in faces:
        w, off = (wide, deep / 2) if i % 2 == 0 else (deep, wide / 2)
        way = ((0, -1), (1, 0), (0, 1), (-1, 0))[i]
        h = w / 2 + (thick if i % 2 == 0 and len(faces) == 4 else -.001)
        shape = [(-h, 0), (h, 0), (h, high * .55), (h * .42, high * .64), (0, high * 1.3), (-h * .42, high * .64), (-h, high * .55)]
        plate("iron_forged", shape, thick, (x + way[0] * (off + thick / 2), y + way[1] * (off + thick / 2), z), FRONT if i % 2 == 0 else SIDE, edge=.0015, rounds=1)
        for p, q in ((-h * .62, high * .3), (h * .62, high * .3), (0, high * .95)):
            spot = (x + way[0] * (off + thick) + (p if i % 2 == 0 else 0), y + way[1] * (off + thick) + (p if i % 2 else 0), z + q)
            nail(spot, (*way, 0), .015)
