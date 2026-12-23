"""Concept only: finds for every part that power/grow.py adds a place where it stays inside the machine's space and
touches neither the machine nor its moving parts, and writes it to power/fit.json (a part with no such place is left
out, as null). Run from fine/ with the built machine in OUT: python3 power/fit.py OUT machine."""
import json
import math
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import kit
import make
import moves

# x, height, depth in metres: content/data/machines, and for the four new ones the size they were drawn at
SPACE = {"horse_mill": (10, 5, 10), "windmill": (12, 26, 12), "water_intake": (10, 8, 10), "coal_engine": (10, 18, 24),
         "cistern": (6, 6, 6), "great_cistern": (14, 12, 14), "weight_tower": (6, 24, 6), "oil_well": (10, 20, 12),
         "oil_engine": (18, 20, 18), "great_engine": (30, 40, 42), "ore_washer": (6, 6, 12), "rendering_vat": (6, 8, 6),
         "millpond_wheel": (12, 9, 15), "deep_shaft": (9, 18, 9)}
# part: where x and y stand in its values, and which values are sizes
SHAPE = {"wheel": ((0, 1), (3,)), "tank": ((0, 1), (3, 4)), "boiler": ((0, 1), (3, 4)), "stack": ((0, 1), (2, 3)),
         "gallery": ((2, 3), (1,)), "lantern": ((0, 1), (3, 4)), "rose": ((0, 1), (3,)), "spire": ((0, 1), (3,)),
         "crest": (None, (3,)), "planets": ((0, 1), (3,)), "arm": (None, ()), "dome": ((0, 1), (3,)),
         "ribs": (None, (2,)), "belfry": ((0, 1), (3,)), "jib": ((0, 1), (2, 3))}
SPOTS = (0, .3, -.3, .5, -.5, .65, -.65, .75, -.75, .85, -.85)


def triangles(things, above=None):
    seen = bpy.context.evaluated_depsgraph_get()
    points, faces = [], []
    for thing in things:
        found = thing.evaluated_get(seen)
        mesh = found.to_mesh()
        mesh.calc_loop_triangles()
        world = thing.matrix_world
        start = len(points)
        points += [world @ v.co for v in mesh.vertices]
        for t in mesh.loop_triangles:
            face = [start + i for i in t.vertices]
            if above is None or max(points[i].z for i in face) > above:
                faces.append(face)
        found.to_mesh_clear()
    return points, faces


def variants(part, how):
    """The part as designed first, then moved and made smaller, nearest to the design first."""
    how = list(how)
    if part == "stack" or part == "jib":
        how += [] if len(how) >= (4 if part == "stack" else 5) else [1]
    place, sizes = SHAPE[part]
    found = []
    for scale in (1, .85, .7, .55, .42):
        base = list(how)
        for i in sizes:
            base[i] = how[i] * scale
        if part == "arm":
            for k in (1, .9, .8, .65):
                q = list(how)
                for i in (0, 1, 3, 4):
                    q[i] = how[i] * k
                found.append((0, q))
            return [q for _, q in found]
        if place is None:
            found.append(((1 - scale) * 3, base))
            continue
        if part == "gallery":
            base += [0, 0][len(base) - 2:]
        x, y = base[place[0]], base[place[1]]
        for a in (x, *SPOTS):
            for b in (y, *SPOTS):
                q = list(base)
                q[place[0]], q[place[1]] = a, b
                found.append((math.hypot(a - x, b - y) + (1 - scale) * 2, q))
    found.sort(key=lambda f: f[0])
    return [q for _, q in found]


def main():
    out, machine = Path(sys.argv[1]), sys.argv[2]
    skip = {"__init__", "moves", "sizes", "horse", "cover", "far_shapes", "shapes", "parts"}
    areas = [f"{machine}/{p.stem}" for p in sorted(Path(machine).glob("*.py")) if p.stem not in skip]
    things = [t for t in make.fetch(out, areas) if t.type == "MESH"]
    points = [t.matrix_world @ Vector(c) for t in things for c in t.bound_box]
    low = [min(p[i] for p in points) for i in range(3)]
    high = [max(p[i] for p in points) for i in range(3)]
    wide, tall, deep = SPACE[machine]
    over = [round(v, 2) for v in (-wide / 2 - low[0], -deep / 2 - low[1], high[0] - wide / 2, high[1] - deep / 2, high[2] - tall)]
    if max(over) > .05:
        print("PLAIN MACHINE sticks out (west, south, east, north, up):", over)
    running = moves.Moves(machine, things)
    rest = {t: t.matrix_world.copy() for t in things}
    moved, sweep_points, sweep_faces = set(), [], []
    for step in range(8):
        running.show(step * .37)
        bpy.context.view_layer.update()
        now = [t for t in things if any(abs(a - b) > 1e-4 for r, s in zip(t.matrix_world, rest[t]) for a, b in zip(r, s))]
        moved |= set(now)
        p, f = triangles(now)
        sweep_faces += [[i + len(sweep_points) for i in face] for face in f]
        sweep_points += p
    running.show(0)
    bpy.context.view_layer.update()
    trees = [BVHTree.FromPolygons(*triangles([t for t in things if t not in moved]))]
    if sweep_faces:
        trees.append(BVHTree.FromPolygons(sweep_points, sweep_faces))
    os.environ["BOX"] = f"{low[0]} {low[1]} {high[0]} {high[1]} {high[2]}"
    os.environ["MACHINE"], os.environ["TIER"] = machine, "5"
    from power import grow
    result, known = [], set(bpy.data.objects)
    for level in grow.GROW[machine]:
        result.append([])
        for part, *how in level:
            name = part.__name__
            chosen = None
            for n, q in enumerate(variants(name, how)):
                kit.nodes.clear()
                kit.marks.clear()
                part(*q)
                bpy.context.view_layer.update()
                new = [t for t in bpy.data.objects if t not in known and t.type == "MESH"]
                c = [t.matrix_world @ Vector(p) for t in new for p in t.bound_box]
                inside = all(-wide / 2 - .02 <= p.x <= wide / 2 + .02 and -deep / 2 - .02 <= p.y <= deep / 2 + .02 and p.z <= tall + .02 for p in c)
                clear = False
                if inside:
                    mine = BVHTree.FromPolygons(*triangles(new, above=.45))      # feet may stand in the paving
                    clear = not any(mine.overlap(tree) for tree in trees)
                if clear:
                    chosen = q
                    known |= set(new)          # later parts must miss this one too
                    trees.append(mine)
                    break
                for t in set(bpy.data.objects) - known:
                    bpy.data.objects.remove(t)
            state = "as designed" if chosen and n == 0 else "moved or smaller" if chosen else "LEFT OUT"
            print("FIT", name, how, "->", state, flush=True)
            result[-1].append(None if chosen is None else [name, *chosen])
    path = Path(__file__).with_name("fit.json")
    whole = json.loads(path.read_text("utf-8")) if path.exists() else {}
    whole[machine] = result
    path.write_text("{\n" + ",\n".join(f' "{k}": {json.dumps(v)}' for k, v in sorted(whole.items())) + "\n}\n", "utf-8")


main()
