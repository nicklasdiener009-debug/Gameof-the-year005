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
    lathe("oak_dark", [(radius, -.02), (radius, out * .5), (radius * .7, out), (0, out)], place, towards(direction, dice().random()), sides=8, edge=.001)


def bevel_wheel(surface, teeth, radius, face, place, turn, hub=.4):
    """One wheel of a mitre pair. Its big end lies at z 0, the point of its cone at z = radius."""
    m = 2 * radius / teeth
    flank = ((-.80, -1.0), (-.52, -.3), (-.36, .45), (-.2, .9), (.2, .9), (.36, .45), (.52, -.3), (.80, -1.0))
    ring = [((radius + q * m) * math.cos(a), (radius + q * m) * math.sin(a)) for i in range(teeth) for f, q in flank for a in (2 * pi * i / teeth + pi / teeth * f,)]
    k, n = 1 - face / radius, len(ring)
    points = [(x, y, 0) for x, y in ring] + [(x * k, y * k, face) for x, y in ring] + [(0, 0, 0), (0, 0, face)]
    faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [((i + 1) % n, i, 2 * n) for i in range(n)] + [(i + n, (i + 1) % n + n, 2 * n + 1) for i in range(n)]
    finish(raw(points, faces), surface, at(place, turn), 0)
    lathe(surface, [(0, -radius * .45), (radius * hub * .9, -radius * .45), (radius * hub, -radius * .38), (radius * hub, -radius * .2), (radius * .86, -radius * .1), (radius * .90, 0), (0, 0)], place, turn, sides=24, edge=.001)


def turned_post(surface, high, radius, place=(0, 0, 0), turn=None, sides=20, foot=2.4, middle=True):
    """Turned iron post: moulded foot, ring in the middle, neck and collar at the top."""
    r, h = radius, high
    line = [(0, 0), (r * foot, 0), (r * foot, r * .5), (r * foot * .86, r * .75), (r * 1.5, r * 1.1), (r * 1.35, r * 1.6), (r * 1.6, r * 2.0), (r * 1.6, r * 2.4), (r * 1.05, r * 2.8), (r, r * 3.6)]
    if middle:
        line += [(r, h * .5 - r * 2.2), (r * 1.25, h * .5 - r * 1.9), (r * 1.25, h * .5 - r * 1.5), (r * 1.05, h * .5 - r * 1.3), (r * 1.6, h * .5 - r * .6), (r * 1.75, h * .5),
                 (r * 1.6, h * .5 + r * .6), (r * 1.05, h * .5 + r * 1.3), (r * 1.25, h * .5 + r * 1.5), (r * 1.25, h * .5 + r * 1.9), (r, h * .5 + r * 2.2)]
    line += [(r * .9, h - r * 3), (r * 1.4, h - r * 2.6), (r * 1.4, h - r * 2.1), (r, h - r * 1.7), (r * 1.5, h - r * .5), (r * 1.5, h), (0, h)]
    lathe(surface, line, place, turn, sides=sides)
