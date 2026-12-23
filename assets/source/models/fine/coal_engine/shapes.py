"""Shapes that several areas of the Coal Fire Engine share: dressed walls with pointed openings, links, forged bars."""
from hearth import drive
from hearth.drive import bent, hull, stack
from parts.shared import *

UP = V((0, 0, 1))


def fit(x, y=0.0, z=0.0):
    """A turn from three columns: where x, y and z of a part look."""
    return Matrix((V(x), V(y), V(z))).transposed().to_4x4()


def half_arch(wide, spring, band, z, sharp=1.0):
    """How far from the middle the outer side of a pointed ring lies at height z; 0 above its tip."""
    r = wide * sharp
    c = r - wide / 2
    if z <= spring:
        return wide / 2
    reach = (r + band) ** 2 - (z - spring) ** 2
    return max(0.0, math.sqrt(reach) - c) if reach > 0 else 0.0


def pierced_wall(surface, thick, course, low, high, wide, spring, band, outer, place=(0, 0, 0), turn=None, sharp=1.0, long=.8, stones=9, edge=.008, joint=.005, ring=None):
    """An upright wall of single stones round one pointed opening, standing in x, z of `turn`, its thickness along y.
    outer(z): half its width at height z. The ring of wedge stones stands out a little."""
    rows = max(1, round((high - low) / course))
    row = (high - low) / rows
    with placed(place, turn):
        for k in range(rows):
            z0, z1 = low + k * row + joint / 2, low + (k + 1) * row - joint / 2
            steps = [z0 + (z1 - z0) * i / 4 for i in range(5)]
            near = [half_arch(wide, spring, band + joint if z > spring else 0, z, sharp) for z in steps]
            far = [outer(z) for z in steps]
            closed = max(near) < .05
            for s in (-1, 1):
                a = [0 if closed else p for p in near]
                parts_ = max(1, round((min(far) - min(a)) / long + (.0 if k % 2 else .30)))
                cuts = [min(a) + (min(far) - min(a)) * i / parts_ for i in range(1, parts_)]
                if k % 2 and parts_ > 1:
                    cuts = [c + .12 for c in cuts]
                edges = [a] + [[c] * 5 for c in cuts] + [far]
                for p, q in zip(edges, edges[1:]):
                    gap = joint / 2
                    left = [(x + (gap if p is not a or closed else 0), z) for x, z in zip(p, steps)]
                    right = [(x - (gap if q is not far else 0), z) for x, z in zip(q, steps)]
                    left = [(x, z) for x, z in left]
                    keep = [i for i in range(5) if right[i][0] - left[i][0] > .012]
                    if len(keep) < 2:
                        continue
                    left, right = [left[i] for i in keep], [right[i] for i in keep]
                    shape = straight(left[::-1], right)
                    plate(surface, [(s * x, z) for x, z in shape][::s], thick + dice().uniform(-.004, .004), (0, 0, 0), FRONT, edge=edge, rounds=1, grain=0)
        if ring is not False:               # lime behind the wedge stones, so that no light comes through their joints
            a, b = ([(x, z) for x, z in outward(pointed(wide, spring, 8, sharp), q)] for q in (.03, band - .02))
            plate("lime", flat(b + a[::-1]), thick - .06, turn=FRONT, edge=0)
            pointed_stones(surface, wide, spring, band, thick + .05, sharp=sharp, stones=stones, joint=joint, edge=edge)


def straight(left, right):
    """An outline without the points that lie on a straight side."""
    line, out = flat(left + right), []
    for i, p in enumerate(line):
        a, b = V(line[i - 1]), V(line[(i + 1) % len(line)])
        if abs((V(p) - a).x * (b - a).y - (V(p) - a).y * (b - a).x) > 1e-5:
            out.append(p)
    return out


def arched_block(surface, wide, high, thick, clear, spring, place=(0, 0, 0), turn=None, low=0.0, sharp=1.0, edge=.010):
    """A small pier of two carved stones that lean together over a pointed opening; x, z of `turn`."""
    line = pointed(clear, spring, 8, sharp)
    half = [(-clear / 2, low)] + [p for p in line[:9]]
    half[-1] = (-.003, half[-1][1])
    shape = [(-wide / 2, low)] + half + [(-.003, high), (-wide / 2, high)]
    with placed(place, turn):
        for s in (-1, 1):
            plate(surface, [(-s * x, z) for x, z in shape][::s], thick, turn=FRONT, edge=edge, rounds=1, grain=2)


def ring_of(surface, outer, inner, low, high, place=(0, 0, 0), turn=None, sides=48, edge=.003):
    lathe(surface, [(inner, low), (outer, low), (outer, high), (inner, high), (inner, low)], place, turn, sides, edge, rounds=1)


def eyebar(long, eye, slim, thick, x, surface="iron_forged", pin=.0, bush=True, swell=1.25):
    """A forged link that hangs down from 0 to -long in the plane x: a round eye at both ends, drawn slim between, each
    eye with a bronze bush."""
    a, b = eye if isinstance(eye, tuple) else (eye, eye)
    right = [(a * math.cos(t), a * math.sin(t)) for t in (pi / 2 - pi / 2 * i / 5 for i in range(6))]
    right += [(a * .93, -a * .45), (slim * 1.05, -a * 1.35)]
    right += [(slim * (1 + (swell - 1) * math.sin(pi * i / 6)), -a * 1.35 - (long - (a + b) * 1.35) * i / 6) for i in range(1, 6)]
    right += [(slim * 1.05, -long + b * 1.35), (b * .93, -long + b * .45)]
    right += [(b * math.cos(t), -long + b * math.sin(t)) for t in (-pi / 2 * i / 5 for i in range(6))]
    right = [(max(0, p), q) for p, q in right]
    plate(surface, flat(right[::-1] + [(-p, q) for p, q in right]), thick, (x, 0, 0), SIDE, edge=min(.006, thick * .2), rounds=1)
    if bush:
        for z, r in ((0, a), (-long, b)):
            tube("bronze", (x - thick * .5 - .006, 0, z), (x + thick * .5 + .006, 0, z), r * .70, max(pin, r * .42), 20, .0015, rounds=1)


def pin_x(radius, half, y=0.0, z=0.0, head=None, x=0.0, surface="steel", cap=None):
    """A turned pin along x with a riveted disc at both ends."""
    rod(surface, (x - half, y, z), (x + half, y, z), radius, 20, rounds=1)
    head, cap = head or radius * 1.5, cap or radius * .85
    for s in (-1, 1):
        lathe("iron_forged", [(0, 0), (head, 0), (head, cap * .5), (head * .75, cap * .9), (0, cap)], (x + s * half, y, z), towards((s, 0, 0)), 20)


def stud(place, turn=None, r=.016, surface="iron_forged"):
    """A rivet with few faces: there are hundreds."""
    kit._repeat(("stud", r, surface), lambda: lathe(surface, [(r, 0), (r * .8, r * .5), (0, r * .75)], sides=7), at(place, turn))


def chamfered(surface, a, b, w, h, c=.02, stop=.18, **more):
    return timber(surface, a, b, w, h, c, stop, **more)


def lean(gap=.016, least=.0035):
    """Call it last: takes away the faces that nobody can see because another part, or the ground, lies right against
    them. Half the stones of a wall is joints."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    seen, points, faces, whose, big = bpy.context.evaluated_depsgraph_get(), [], [], [], []
    for k, (thing, node) in enumerate(parts):
        if node:
            continue
        mesh = thing.evaluated_get(seen).data
        first, m = len(points), thing.matrix_world
        points += [m @ v.co for v in mesh.vertices]
        faces += [[first + i for i in f.vertices] for f in mesh.polygons]
        whose += [k] * len(mesh.polygons)
        if thing.data.users == 1:
            big.append(k)
    tree = BVHTree.FromPolygons(points, faces)
    start = {}
    for i, k in enumerate(whose):
        start.setdefault(k, i)

    def covered(i):
        f = [points[j] for j in faces[i]]
        middle = sum(f, V((0, 0, 0))) / len(f)
        n = sum(((f[j] - middle).cross(f[(j + 1) % len(f)] - middle) for j in range(len(f))), V((0, 0, 0)))
        if n.length < 2 * least:
            return False
        n.normalize()
        if n.z < -.9 and max(p.z for p in f) < .004:
            return True
        spots = [middle] + [middle.lerp(p, .94) for p in f] + [middle.lerp((p + q) / 2, .94) for p, q in zip(f, f[1:] + f[:1])] + [middle.lerp(p, .5) for p in f]
        bare = 0
        for p in spots:
            hit = tree.ray_cast(p + n * 1e-4, n, gap)
            bare += hit[0] is None or whose[hit[2]] == whose[i]
        return bare <= .17 * len(spots)             # a joint of the next course may lie across it

    for k in big:
        thing = parts[k][0]
        a = start.get(k)
        if a is None:
            continue
        mesh = thing.evaluated_get(seen).data
        away = {i for i in range(len(mesh.polygons)) if covered(a + i)}
        if not away:
            continue
        new = bpy.data.meshes.new_from_object(thing.evaluated_get(seen))
        shape = bmesh.new()
        shape.from_mesh(new)
        shape.faces.ensure_lookup_table()
        bmesh.ops.delete(shape, geom=[shape.faces[i] for i in away], context="FACES")
        shape.to_mesh(new)
        shape.free()
        thing.modifiers.clear()
        thing.data = new


def flags(x0, x1, y0, y1, free=lambda x, y: True, each=1.05, high=.055):
    """A floor of large flat stones, laid in rows across; free(x, y) False leaves one out."""
    rows = max(1, round((y1 - y0) / each))
    deep, d = (y1 - y0) / rows, dice()
    for k in range(rows):
        count = max(1, round((x1 - x0) / (each * 1.15)))
        cuts = [x0] + sorted(x0 + (x1 - x0) * (i + (.28 if k % 2 else -.10) + d.uniform(-.06, .06)) / count for i in range(1, count)) + [x1]
        for a, b in zip(cuts, cuts[1:]):
            y = y0 + deep * k
            if not all(free(p, q) for p in (a + .02, (a + b) / 2, b - .02) for q in (y + .02, y + deep / 2, y + deep - .02)):
                continue
            h = high + d.uniform(-.003, .003)
            c = [(a + .004, y + .004), (b - .004, y + .004), (b - .004, y + deep - .004), (a + .004, y + deep - .004)]
            e = [(a + .016, y + .016), (b - .016, y + .016), (b - .016, y + deep - .016), (a + .016, y + deep - .016)]
            points = [(p, q, 0) for p, q in c] + [(p, q, h - .010) for p, q in c] + [(p, q, h) for p, q in e]
            finish(raw(points, [(8, 9, 10, 11)] + [(i * 4 + j, i * 4 + (j + 1) % 4, i * 4 + 4 + (j + 1) % 4, i * 4 + 4 + j) for i in range(2) for j in range(4)]), "stone_cut", edge=0, sharp=20)


def bearing(place, way, bore, wide=None, foot=None):
    """An open plummer block like power.common's, with a fifth of its faces: cast body, bronze shell, forged cap, cup."""
    b, wide, foot = bore, wide or bore * 2.2, foot or bore * 2.1
    arc = lambda r, a0, a1, n=9: [(r * math.cos(a), r * math.sin(a)) for a in (a0 + (a1 - a0) * i / n for i in range(n + 1))]
    with placed(place, turned(0, 0, pi / 2) if way == "x" else None):
        body = [(-b * 2.7, -foot), (b * 2.7, -foot), (b * 2.7, -foot + b * .42), (b * 1.95, -b * .62), (b * 1.95, 0)] + arc(b * 1.22, 0, -pi) + [(-b * 1.95, 0), (-b * 1.95, -b * .62), (-b * 2.7, -foot + b * .42)]
        plate("iron_cast", flat(body), wide, turn=FRONT, edge=min(.006, b * .08), rounds=1)
        cap = [(b * 1.95, .002), (b * 1.95, b * .30)] + arc(b * 1.62, .20, pi - .20) + [(-b * 1.95, b * .30), (-b * 1.95, .002)] + arc(b * 1.22, pi, 0)
        plate("iron_forged", flat(cap), wide * .86, turn=FRONT, edge=min(.004, b * .06), rounds=1)
        for q in (-1, 1):
            ring_of("bronze", b * 1.40, b * 1.01, 0, .010 + b * .1, (0, q * wide / 2, 0), towards((0, q, 0)), 24, edge=0)
            drive.nut((q * b * 1.80, 0, b * .30), None, max(.018, b * .42))
            for t in (-1, 1):
                drive.bolt((q * b * 2.42, t * wide * .28, -foot + b * .42), None, max(.016, b * .36))
        drive.oil_cup((0, 0, b * 1.60), max(.8, b / .045))
