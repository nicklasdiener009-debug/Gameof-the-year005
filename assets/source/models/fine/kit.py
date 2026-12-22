"""Precise parts for machines and buildings, made in Blender (bpy 5.3).

Directions: x east, y north, z up, metres. A part is built at its true size with its true joints and small round
edges; its surface is a tiling scan at real size, the grain along v. Every part is its own piece of wood, stone or
metal, so it gets its own random place in the scan and its own `piece` number.

    from kit import *

    def make():
        box("oak", (.16, .16, 4.6), (1.45, -1.95, 2.6))          # size, then its middle
        rod("steel", (0, 0, 0), (0, 0, 1), .045)                  # from, to, radius
        with moving("wheel", (0, 1.62, 1.62), spin="x", ratio=1/12):
            gear("bronze", 24, .02, .04, turn=Y90)                # places inside are seen from the moving point

`moving` parts become nodes of their own, with what they do written beside them.
"""
import math
import random
from contextlib import contextmanager

import bpy
import bmesh  # only there once bpy is
from mathutils import Euler, Matrix, Vector

pi = math.pi
V = Vector
parts = []      # (object, name of the moving node or "")
nodes = {}      # name: (place as a matrix, what it does)
marks = []      # (name, place, extras): fire, smoke, light, way
_shapes = {}    # bolts and rivets are built once
_state = {"place": Matrix(), "node": "", "dice": random.Random(7)}


def turned(x=0, y=0, z=0):
    return Euler((x, y, z), "XYZ").to_matrix().to_4x4()


X90, Y90 = turned(pi / 2), turned(0, pi / 2)


def dice():
    return _state["dice"]


def clear(seed=7):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for store in (parts, nodes, marks, _shapes):
        store.clear()
    _state.update(place=Matrix(), node="", dice=random.Random(seed))


def at(place=(0, 0, 0), turn=None):
    return Matrix.Translation(V(place)) @ (turn if turn is not None else Matrix())


@contextmanager
def placed(place=(0, 0, 0), turn=None):
    """Everything inside stands at this place, turned like this."""
    before = _state["place"]
    _state["place"] = before @ at(place, turn)
    try:
        yield
    finally:
        _state["place"] = before


@contextmanager
def moving(name, place=(0, 0, 0), turn=None, **does):
    """Everything inside belongs to one moving node, with its middle here. `does` is written into the file.
    Moving things don't hang in each other: write inner ones beside the outer one."""
    assert not _state["node"], "a moving part inside a moving part"
    assert name not in nodes, name
    with placed(place, turn):
        nodes[name] = (_state["place"].copy(), does)
        _state["node"] = name
        try:
            yield
        finally:
            _state["node"] = ""


def mark(name, place, **extras):
    """An empty point: fire_1, smoke_1, light_1, way_in_1_1 ..."""
    marks.append((name, (_state["place"] @ V(place))[:], extras))


# ------------------------------------------------------------------------------------------------ one part

def raw(points, faces):
    mesh = bpy.data.meshes.new("part")
    mesh.from_pydata([tuple(p) for p in points], [], faces)
    mesh.update()
    return mesh


def _box_uv(mesh, grain):
    """Seen from the six sides, in metres. The grain (longest side unless told) runs along v."""
    layer = mesh.uv_layers.active or mesh.uv_layers.new(name="UVMap")
    points = [v.co[:] for v in mesh.vertices]
    if grain is None:
        size = [max(p[i] for p in points) - min(p[i] for p in points) for i in range(3)]
        grain = size.index(max(size))
    du, dv = dice().random() * 7, dice().random() * 7
    for face in mesh.polygons:
        n = [abs(c) for c in face.normal]
        across = [i for i in range(3) if i != n.index(max(n))]
        if grain in across:
            u, v = [i for i in across if i != grain][0], grain
        else:
            u, v = across
        for loop in face.loop_indices:
            p = points[mesh.loops[loop].vertex_index]
            layer.data[loop].uv = (p[u] + du, p[v] + dv)


def finish(mesh, surface, place=None, edge=.004, rounds=2, uv=True, grain=None, sharp=35):
    """Makes the shape a part: surface, round edges, place."""
    if uv:
        _box_uv(mesh, grain)
    mesh.materials.clear()
    mesh.materials.append(bpy.data.materials.get(surface) or bpy.data.materials.new(surface))
    mesh.shade_smooth()
    thing = bpy.data.objects.new(surface, mesh)
    bpy.context.scene.collection.objects.link(thing)
    thing.matrix_world = _state["place"] @ (place if place is not None else Matrix())
    if edge:
        bevel = thing.modifiers.new("edge", "BEVEL")
        bevel.width, bevel.segments, bevel.limit_method = edge, rounds, "ANGLE"
        bevel.angle_limit, bevel.use_clamp_overlap = math.radians(sharp), True
    parts.append((thing, _state["node"]))
    return thing


def _repeat(key, build, place):
    """Small parts that come by the hundred share one shape."""
    if key not in _shapes:
        with_place, _state["place"] = _state["place"], Matrix()
        thing = build()
        _state["place"] = with_place
        parts.pop()
        _shapes[key] = (thing.data, [(m.width, m.segments) for m in thing.modifiers])
        bpy.data.objects.remove(thing)
    mesh, edges = _shapes[key]
    thing = bpy.data.objects.new(mesh.materials[0].name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    thing.matrix_world = _state["place"] @ place
    for width, rounds in edges:
        bevel = thing.modifiers.new("edge", "BEVEL")
        bevel.width, bevel.segments = width, rounds
    parts.append((thing, _state["node"]))
    return thing


def cut(thing, *tools):
    """Takes the tools (parts) out of a thing: pockets, slots, mortises. The cut edges get their round edge too."""
    for tool in tools:
        tool = tool[0] if isinstance(tool, tuple) else tool
        away = thing.modifiers.new("cut", "BOOLEAN")
        away.operation, away.solver, away.object = "DIFFERENCE", "EXACT", tool
        thing.modifiers.move(len(thing.modifiers) - 1, 0)
        tool.modifiers.clear()
        parts[:] = [(t, n) for t, n in parts if t is not tool]
        tool["tool"] = True
    return thing


# ------------------------------------------------------------------------------------------------ shapes

def box(surface, size, middle=(0, 0, 0), turn=None, edge=.004, **more):
    x, y, z = (s / 2 for s in size)
    points = [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)]
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return finish(raw(points, faces), surface, at(middle, turn), min(edge, min(size) * .3), **more)


def _along(a, b, roll=0):
    a, b = V(a), V(b)
    return (b - a).length, (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4() @ turned(0, 0, roll)


def beam(surface, a, b, wide, high=None, edge=.005, roll=0, **more):
    """Square timber or bar from a to b."""
    long, turn = _along(a, b, roll)
    return box(surface, (wide, high or wide, long), (V(a) + V(b)) / 2, turn, edge, grain=2, **more)


def lathe(surface, profile, place=(0, 0, 0), turn=None, sides=48, edge=0, start=0, end=2 * pi, **more):
    """A turned part round z. profile: [(radius, z), ...], from the bottom up it faces outwards."""
    whole = abs(end - start - 2 * pi) < 1e-6
    rings, count = (sides if whole else sides + 1), len(profile)
    points = [(r * math.cos(a), r * math.sin(a), z)
              for a in (start + (end - start) * i / sides for i in range(rings)) for r, z in profile]
    faces = [(i * count + q, (i + 1) % rings * count + q, (i + 1) % rings * count + q + 1, i * count + q + 1)
             for i in range(sides) for q in range(count - 1)]
    mesh = raw(points, faces)
    layer = mesh.uv_layers.new(name="UVMap")
    run = [0]
    for q in range(1, count):
        run.append(run[-1] + math.dist(profile[q], profile[q - 1]))
    wide = max(r for r, _ in profile) * (end - start) / sides
    du, dv, k = dice().random() * 5, dice().random() * 5, 0
    for i in range(sides):
        for q in range(count - 1):
            for u, v in ((i, q), (i + 1, q), (i + 1, q + 1), (i, q + 1)):
                layer.data[k].uv = (u * wide + du, run[v] + dv)
                k += 1
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=1e-6)
    if whole and (profile[0] == profile[-1] or profile[0][0] == 0 == profile[-1][0]):
        bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, at(place, turn), edge, uv=False, **more)


def rod(surface, a, b, radius, sides=24, edge=.002, **more):
    long, turn = _along(a, b)
    return lathe(surface, [(0, 0), (radius, 0), (radius, long), (0, long)], a, turn, sides, edge, **more)


def tube(surface, a, b, outer, inner, sides=32, edge=.002, **more):
    long, turn = _along(a, b)
    return lathe(surface, [(inner, 0), (outer, 0), (outer, long), (inner, long), (inner, 0)], a, turn, sides, edge, **more)


def plate(surface, outline, thick, place=(0, 0, 0), turn=None, holes=(), edge=.003, **more):
    """A flat piece with this outline in x, y and with holes, `thick` along z, its middle at z 0."""
    curve = bpy.data.curves.new("outline", "CURVE")
    curve.dimensions, curve.fill_mode, curve.extrude = "2D", "BOTH", thick / 2
    for ring in (outline, *holes):
        line = curve.splines.new("POLY")
        line.points.add(len(ring) - 1)
        line.use_cyclic_u = True
        for point, c in zip(line.points, ring):
            point.co = (c[0], c[1], 0, 1)
    thing = bpy.data.objects.new("outline", curve)
    bpy.context.scene.collection.objects.link(thing)
    mesh = bpy.data.meshes.new_from_object(thing)
    bpy.data.objects.remove(thing)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=1e-5)
    bmesh.ops.dissolve_limit(shape, angle_limit=.01, verts=shape.verts, edges=shape.edges)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, at(place, turn), min(edge, thick * .3), **more)


def sweep(surface, path, section, place=(0, 0, 0), turn=None, closed=False, edge=0, round_=6, **more):
    """A radius, or an outline [(x, y)], carried along a path. Its grain runs along the path."""
    path = [V(p) for p in path]
    outline = section if isinstance(section, list) else circle(section, 8 + 2 * round_)
    count, long = len(outline), len(path)
    steps = [(path[(i + 1) % long if closed else min(i + 1, long - 1)] - path[(i - 1) % long if closed else max(i - 1, 0)]).normalized()
             for i in range(long)]
    up = V((0, 0, 1)) if abs(steps[0].z) < .9 else V((0, 1, 0))
    side = steps[0].cross(up).normalized()
    points, sides_ = [], []
    for i, (p, d) in enumerate(zip(path, steps)):
        if i:
            side = steps[i - 1].rotation_difference(d) @ side
        side = (side - d * side.dot(d)).normalized()
        sides_.append(side.copy())
    if closed:  # share out what the frame is turned by after one round
        back = steps[-1].rotation_difference(steps[0]) @ sides_[-1]
        off = math.atan2(sides_[0].cross(back).dot(steps[0]), sides_[0].dot(back))
        sides_ = [Matrix.Rotation(-off * i / long, 3, steps[i]) @ s for i, s in enumerate(sides_)]
    for i, (p, d, s) in enumerate(zip(path, steps, sides_)):
        other = s.cross(d)
        if closed or 0 < i < long - 1:  # keep the thickness in a bend
            bend = max(.5, math.cos((path[i] - path[i - 1]).angle(path[(i + 1) % long] - path[i], 0) / 2))
        else:
            bend = 1
        points += [p + (s * x + other * y) / (bend if len(outline) < 8 else 1) for x, y in outline]
    last = long if closed else long - 1
    faces = [(i * count + q, i * count + (q + 1) % count, (i + 1) % long * count + (q + 1) % count, (i + 1) % long * count + q)
             for i in range(last) for q in range(count)]
    if not closed:
        faces += [tuple(range(count - 1, -1, -1)), tuple(range((long - 1) * count, long * count))]
    mesh = raw(points, faces)
    layer = mesh.uv_layers.new(name="UVMap")
    round_run, run = [0], [0]
    for q in range(count):
        round_run.append(round_run[-1] + math.dist(outline[q], outline[(q + 1) % count]))
    for i in range(last):
        run.append(run[-1] + (path[(i + 1) % long] - path[i]).length)
    du, dv, k = dice().random() * 5, dice().random() * 5, 0
    for i in range(last):
        for q in range(count):
            for u, v in ((q, i), (q + 1, i), (q + 1, i + 1), (q, i + 1)):
                layer.data[k].uv = (round_run[u] + du, run[v] + dv)
                k += 1
    if not closed:
        for c in outline[::-1] + outline:
            layer.data[k].uv = (c[0] + du, c[1] + dv)
            k += 1
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(shape, faces=shape.faces)
    shape.to_mesh(mesh)
    shape.free()
    return finish(mesh, surface, at(place, turn), edge, uv=False, **more)


# ------------------------------------------------------------------------------------------------ outlines

def rect(wide, high):
    return [(-wide / 2, -high / 2), (wide / 2, -high / 2), (wide / 2, high / 2), (-wide / 2, high / 2)]


def circle(radius, sides=48, middle=(0, 0), start=0):
    return [(middle[0] + radius * math.cos(start + 2 * pi * i / sides), middle[1] + radius * math.sin(start + 2 * pi * i / sides))
            for i in range(sides)]


def pointed(wide, spring, steps=14, sharp=1.0):
    """The line of a pointed arch: up on the left from height `spring`, over the tip, down on the right.
    `wide` is the clear width, sharp 1 has both middles in the opposite foot, more is steeper."""
    r = wide * sharp
    c = r - wide / 2
    a = math.acos(c / r)
    left = [(c - r * math.cos(a * i / steps), spring + r * math.sin(a * i / steps)) for i in range(steps + 1)]
    return left + [(-x, y) for x, y in reversed(left[:-1])]


def tip(wide, spring, sharp=1.0):
    """Height of the tip of such an arch."""
    r = wide * sharp
    return spring + math.sqrt(r * r - (r - wide / 2) ** 2)


def outward(line, by):
    """An open line moved to its left, which is outwards for `pointed`."""
    out = []
    for i, c in enumerate(line):
        d = (V(line[min(len(line) - 1, i + 1)]) - V(line[max(0, i - 1)])).normalized()
        out.append((c[0] - d.y * by, c[1] + d.x * by))
    return out


def pointed_frame(surface, wide, spring, band, thick, place=(0, 0, 0), turn=None, sharp=1.0, steps=14, **more):
    """A flat frame in the shape of a pointed arch, standing on y = 0 of its own plane. Use turn=X90 to stand it up."""
    inner = [(-wide / 2, 0)] + pointed(wide, spring, steps, sharp) + [(wide / 2, 0)]
    outer = [(-wide / 2 - band, 0)] + outward(pointed(wide, spring, steps, sharp), band) + [(wide / 2 + band, 0)]
    return plate(surface, outer + inner[::-1], thick, place, turn, **more)


# ------------------------------------------------------------------------------------------------ joints and gears

def bolt(place, turn=None, size=.03, surface="iron_forged", washer=True):
    """Square head on a washer. z of `turn` points out of the surface it sits on."""
    here = at(place, turn) @ turned(0, 0, dice().random() * 6)
    if washer:
        _repeat(("washer", size, surface), lambda: lathe(surface, [(0, 0), (size * .95, 0), (size * .95, size * .16), (0, size * .16)], sides=24, edge=.001), here)
    _repeat(("head", size, surface), lambda: box(surface, (size, size, size * .62), (0, 0, size * .45), edge=size * .1), here)


def nut(place, turn=None, size=.03, surface="iron_forged"):
    """Six-sided nut on a washer with the end of its bolt showing."""
    here = at(place, turn) @ turned(0, 0, dice().random() * 6)
    _repeat(("washer", size, surface), lambda: lathe(surface, [(0, 0), (size * .95, 0), (size * .95, size * .16), (0, size * .16)], sides=24, edge=.001), here)
    _repeat(("nut", size, surface), lambda: plate(surface, circle(size * .62, 6), size * .6, (0, 0, size * .46), edge=size * .07), here)
    _repeat(("end", size, surface), lambda: lathe(surface, [(0, 0), (size * .3, 0), (size * .3, size * .98), (size * .24, size * 1.06), (0, size * 1.06)], sides=16), here)


def rivet(place, turn=None, radius=.014, surface="iron_forged"):
    _repeat(("rivet", radius, surface),
            lambda: lathe(surface, [(radius, 0), (radius * .95, radius * .3), (radius * .72, radius * .62), (radius * .38, radius * .8), (0, radius * .86)], sides=16),
            at(place, turn))


def towards(direction, roll=0):
    """A turn whose z looks this way: for bolts and rivets on a surface."""
    return V(direction).to_track_quat("Z", "Y").to_matrix().to_4x4() @ turned(0, 0, roll)


def gear(surface, teeth, module, thick, place=(0, 0, 0), turn=None, spokes=6, hub=None, bore=.03, rim=None, phase=0, hub_surface=None, **more):
    """Spur gear round z. Its pitch radius is teeth * module / 2, so two gears mesh when they share the module and
    stand the sum of their pitch radii apart; turn one by half a tooth (phase = pi / teeth)."""
    r = teeth * module / 2
    top, root = r + module, r - 1.25 * module
    flank = ((-.62, root), (-.50, r - .3 * module), (-.36, r + .45 * module), (-.22, top),
             (.22, top), (.36, r + .45 * module), (.50, r - .3 * module), (.62, root))
    outline = [(q * math.cos(a), q * math.sin(a)) for i in range(teeth) for f, q in flank
               for a in (2 * pi * i / teeth + phase + pi / teeth * f,)]
    hub, rim = hub or max(r * .22, bore * 1.6), rim or module * 2.2
    inner, holes = root - rim, []
    if spokes and inner - hub > .04:
        low, wide = hub * 1.15, max(.012, r * .075)
        d1, d0 = math.asin(wide / 2 / inner), math.asin(min(.9, wide / 2 / low))
        for i in range(spokes):
            a, b = 2 * pi * i / spokes, 2 * pi * (i + 1) / spokes
            hole = [(inner * math.cos(q), inner * math.sin(q)) for j in range(11) for q in (a + d1 + (b - a - 2 * d1) * j / 10,)]
            for q, s in ((b - d0 * 1.1, 1.25), ((a + b) / 2, 1.05), (a + d0 * 1.1, 1.25)):
                hole.append((low * s * math.cos(q), low * s * math.sin(q)))
            holes.append(hole)
    with placed(place, turn):
        half = thick / 2
        wheel = plate(surface, outline, thick, holes=holes or [circle(bore, 32)], edge=min(.003, module * .12), **more)
        lathe(hub_surface or surface, [(bore, -half * 1.7), (hub * .85, -half * 1.7), (hub, -half * 1.35), (hub, half * 1.35), (hub * .85, half * 1.7), (bore, half * 1.7), (bore, -half * 1.7)], sides=40, edge=.002)
        if holes:
            for s in (-1, 1):
                tube(surface, (0, 0, s * half - .003), (0, 0, s * half + .003), inner + rim * .6, inner + rim * .08, sides=96, edge=.0015)
    return wheel


def chain(surface, a, b, link=.05, wire=.006):
    """A straight chain of oval links."""
    long, turn = _along(a, b)
    count = max(1, round(long / (link * .74)))
    w, h = link * .27, link * .23
    oval = [(w * math.cos(t), 0, h + w * math.sin(t)) for t in (pi * i / 8 for i in range(9))]
    oval += [(-x, 0, -z) for x, _, z in oval]
    for i in range(count):
        _repeat(("link", link, wire, surface), lambda: sweep(surface, oval, wire, closed=True, round_=1),
                at(V(a) + (V(b) - V(a)) * (i + .5) / count, turn @ turned(0, 0, pi / 2 * (i % 2))))


# ------------------------------------------------------------------------------------------------ walls of single stones

def round_wall(surface, profile, courses, stones, place=(0, 0, 0), joint=.004, edge=.004, deep=.2, start=0, end=2 * pi, leave=None, bow=4, rough=.002):
    """A round wall of single wedge stones. profile(0..1) gives (outer radius, height). leave(angle, z) True leaves one out."""
    for c in range(courses):
        (r0, z0), (r1, z1) = profile(c / courses), profile((c + 1) / courses)
        for i in range(stones):
            a = start + (end - start) * (i + .5 * (c % 2)) / stones
            b = a + (end - start) / stones
            if leave and leave((a + b) / 2, (z0 + z1) / 2):
                continue
            half, off, points = joint / 2, dice().uniform(-rough, rough), []
            for z, r in ((z0 + half, r0 + off), (z1 - half, r1 + off)):
                g = half / r
                turns = [a + g + (b - a - 2 * g) * q / bow for q in range(bow + 1)]
                points += [(r * math.cos(t), r * math.sin(t), z) for t in turns]
                points += [((r - deep) * math.cos(t), (r - deep) * math.sin(t), z) for t in reversed(turns)]
            k = 2 * (bow + 1)
            mesh = raw(points, [tuple(range(k - 1, -1, -1)), tuple(range(k, 2 * k))] + [(q, (q + 1) % k, (q + 1) % k + k, q + k) for q in range(k)])
            layer, du, dv, mid = mesh.uv_layers.new(name="UVMap"), dice().random() * 5, dice().random() * 5, (a + b) / 2
            for face in mesh.polygons:
                flat = abs(face.normal.z) > .7
                for loop in face.loop_indices:
                    p = mesh.vertices[mesh.loops[loop].vertex_index].co
                    q = math.atan2(p.y * math.cos(mid) - p.x * math.sin(mid), p.x * math.cos(mid) + p.y * math.sin(mid)) * r0
                    layer.data[loop].uv = (q + du, (p.xy.length if flat else p.z + p.xy.length) + dv)
            finish(mesh, surface, at(place), edge, uv=False, sharp=50)


def flat_wall(surface, wide, high, thick, course, long, place=(0, 0, 0), turn=None, joint=.004, edge=.005, keep=None, rough=.002):
    """A straight wall of single stones in x, z; its front looks to -y. keep(x, z) False leaves a stone out."""
    rows = max(1, round(high / course))
    row, each = high / rows, wide / max(1, round(wide / long))
    with placed(place, turn):
        for c in range(rows):
            x = -wide / 2 - (each / 2 if c % 2 else 0)
            while x < wide / 2 - 1e-6:
                a, b = max(x, -wide / 2), min(x + each, wide / 2)
                x += each
                if b - a < .03 or (keep and not keep((a + b) / 2, (c + .5) * row)):
                    continue
                box(surface, (b - a - joint, thick + dice().uniform(-rough, rough) * 2, row - joint), ((a + b) / 2, 0, (c + .5) * row), edge=edge, grain=0)


def pointed_stones(surface, wide, spring, band, thick, place=(0, 0, 0), turn=None, sharp=1.0, stones=9, joint=.004, edge=.005):
    """A pointed arch of single wedge stones above its springing line, standing in x, z."""
    r = wide * sharp
    c = r - wide / 2
    a = math.acos(c / r)
    with placed(place, (turn or Matrix()) @ X90):
        for side in (-1, 1):
            for i in range(stones):
                t0, t1 = a * i / stones + joint / 2 / r, a * (i + 1) / stones - joint / 2 / r
                ring = [(c - q * math.cos(t), spring + q * math.sin(t)) for q, turns in ((r, (t0, (t0 + t1) / 2, t1)), (r + band, (t1, (t0 + t1) / 2, t0))) for t in turns]
                if i == stones - 1:
                    ring = [(min(x, -joint / 2), y) for x, y in ring]
                plate(surface, [(side * x, y) for x, y in ring][::-side], thick, edge=edge)
