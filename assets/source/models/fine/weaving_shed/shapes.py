"""Shapes that several areas of the Weaving Shed use."""
import kit
from kit import *
from mathutils import Matrix


def uncut(thing):
    """make.py cuts whatever is longer than 18 cm into short lengths, for its shade. Thin threads, laths and shingles don't
    need that: they are kept a hundred times smaller with a place that is a hundred times larger."""
    thing.data.transform(Matrix.Scale(.01, 4))
    thing.matrix_world = thing.matrix_world @ Matrix.Scale(100, 4)
    for change in thing.modifiers:
        if change.type == "BEVEL":
            change.width *= .01
        elif change.type == "SOLIDIFY":
            change.thickness *= .01
    return thing


def pieces(surface, solids, grain=None):
    """Many plain solids as one mesh: [(points, faces)]. Every solid gets its own place in the scan."""
    points, faces, own = [], [], []
    for i, (p, f) in enumerate(solids):
        n = len(points)
        points += p
        faces += [tuple(q + n for q in face) for face in f]
        own += [i] * len(f)
    mesh = raw(points, faces)
    thing = finish(mesh, surface, None, 0, grain=grain)
    layer = mesh.uv_layers.active
    shift = [(dice().random() * 5, dice().random() * 5) for _ in solids]
    for face in mesh.polygons:
        du, dv = shift[own[face.index]]
        for loop in face.loop_indices:
            u, v = layer.data[loop].uv
            layer.data[loop].uv = (u + du, v + dv)
    mesh.shade_flat()
    return uncut(thing)


BOX = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def solid(size, middle, turn=None, wear=.0):
    """A plain block for `pieces`."""
    x, y, z = (s / 2 for s in size)
    m = at(middle, turn)
    return [m @ V((a, b, c)) for a in (-x, x) for b in (-y, y) for c in (-z, z)], BOX


def threads(surface, lines, radius=.0021, sides=3):
    """Thin round threads along lines of points, one mesh. Tight, so corners are plain."""
    solids = []
    for line in lines:
        line = [V(p) for p in line]
        ring, points = [], []
        for i, p in enumerate(line):
            d = (line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)]).normalized()
            up = V((1, 0, 0)) if abs(d.x) < .8 else V((0, 0, 1))
            a = d.cross(up).normalized()
            b = d.cross(a)
            points += [p + (a * math.cos(t) + b * math.sin(t)) * radius for t in (2 * pi * q / sides for q in range(sides))]
        faces = [(i * sides + q, i * sides + (q + 1) % sides, (i + 1) * sides + (q + 1) % sides, (i + 1) * sides + q) for i in range(len(line) - 1) for q in range(sides)]
        solids.append((points, faces))
    thing = pieces(surface, solids)
    thing.data.shade_smooth()
    return thing


def closed_band(surface, inner, outer, thick, place, turn, **more):
    """A flat ring between two closed lines with the same count of points."""
    return plate(surface, outer, thick, place, turn, holes=[inner], **more)


def spare(surfaces=("iron_forged", "steel", "brass", "bronze", "iron_cast", "oak_dark", "rope"), wide=.16):
    """Leaves out make.py's cuts in all slim parts of these surfaces made so far: metal shows no shade along a bar."""
    bpy.context.view_layer.update()
    for thing, _ in parts:
        size = sorted(thing.dimensions)
        edge = thing.modifiers.get("edge")
        if edge and thing.data.users == 1 and thing.matrix_world.to_scale().x < 2 and edge.width <= .0031 and len(thing.modifiers) == 1:
            if size[2] < .13 or size[1] < .022:             # nobody sees a round edge on wedges, pins and thin bars
                thing.modifiers.remove(edge)
            else:
                edge.segments = 1
        if thing.name.split(".")[0] in surfaces and thing.data.users == 1 and size[2] > .18 and size[1] < wide and thing.matrix_world.to_scale().x < 2 \
                and all(m.type in ("BEVEL", "SOLIDIFY") for m in thing.modifiers):
            uncut(thing)


def lean():
    """No round edge where nobody sees it (3 mm and less), and one cut for the small ones: a fifth of the triangles."""
    for thing, _ in parts:
        edge = thing.modifiers.get("edge")
        if edge:
            wide = edge.width * thing.matrix_world.to_scale().x
            if wide <= .0031:
                thing.modifiers.remove(edge)
            elif wide <= .0061:
                edge.segments = 1
