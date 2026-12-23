"""Checks the built upgrade meshes against their machines.

    python upgrades/check.py OUT mill_4 kiln_star ...

Fails when a vertex lies outside the machine's size (content/data/machines, content z north = model y), when an
add-on reaches into the goods way (over a belt, or at a belt port), into what a turning part sweeps, or floats.
Also lists how many add-on pieces cut into the machine, to look at.
"""
import json
import re
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[5]
BELT = re.compile(r"(roller|_top$|_back$|_turn$|_drum$|belt|slats|^table_)")


def sizes():
    out = {}
    for file in (ROOT / "content/data/machines").glob("*.json"):
        data = json.loads(file.read_text())
        for m in (data if isinstance(data, list) else data["machines"]):
            out[m["id"]] = m
    return out


def load(file):
    with bpy.data.libraries.load(str(file)) as (source, into):
        into.objects = source.objects
    for o in into.objects:
        bpy.context.scene.collection.objects.link(o)
    return into.objects


def points(o):
    return [o.matrix_world @ v.co for v in o.data.vertices]


def tree(verts, faces):
    return BVHTree.FromPolygons(verts, faces)


def box_tree(lo, hi):
    v = [Vector((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return tree(v, f)


def islands(o):
    mesh = bmesh.new()
    mesh.from_mesh(o.data)
    mesh.verts.ensure_lookup_table()
    seen, out = set(), []
    for start in mesh.faces:
        if start in seen:
            continue
        seen.add(start)
        todo, faces = [start], []
        while todo:
            f = todo.pop()
            faces.append(f)
            for v in f.verts:
                for g in v.link_faces:
                    if g not in seen:
                        seen.add(g)
                        todo.append(g)
        index = {}
        verts, polys = [], []
        for f in faces:
            poly = []
            for v in f.verts:
                if v.index not in index:
                    index[v.index] = len(verts)
                    verts.append(o.matrix_world @ v.co)
                poly.append(index[v.index])
            polys.append(poly)
        out.append((verts, polys))
    mesh.free()
    return out


def bounds(verts):
    return [min(v[i] for v in verts) for i in range(3)], [max(v[i] for v in verts) for i in range(3)]


def near(a, b, by):
    return all(a[0][i] - by <= b[1][i] and b[0][i] - by <= a[1][i] for i in range(3))


def check(out, area):
    name = re.sub(r"_(star|\d)$", "", area)
    spec = sizes()[name]
    sx, high, sy = (c / 100 for c in spec["size_cm"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    added = [o for o in load(out / f"upgrades-{area}.blend") if o.type == "MESH"]
    machine = []
    for file in sorted(out.glob(f"{name}-*.blend")):
        machine += [o for o in load(file) if o.type == "MESH"]
    bpy.context.view_layer.update()
    bad = []

    allv = [v for o in added for v in points(o)]
    lo, hi = bounds(allv)
    limit_lo, limit_hi = (-sx / 2, -sy / 2, 0), (sx / 2, sy / 2, high)
    outside = sum(any(v[i] < limit_lo[i] - 1e-4 or v[i] > limit_hi[i] + 1e-4 for i in range(3)) for v in allv)
    if outside:
        bad.append(f"{outside} vertices outside")

    parts = [p for o in added for p in islands(o)]
    part_trees = [tree(*p) for p in parts]
    part_box = [bounds(p[0]) for p in parts]

    # goods way: above each belt, and inside each belt port
    ways = []
    for o in machine:
        if BELT.search(o.name):
            a, b = bounds(points(o))
            ways.append(((a[0], a[1], b[2] + .02), (b[0], b[1], b[2] + .5)))
    for port in spec["ports"]:
        if port["kind"] == "belt":
            x, z, y = (c / 100 for c in port["pos_cm"])
            inward = -1 if y > 0 else 1
            ys = sorted((y, y + inward * 1.0))
            ways.append(((x - .45, ys[0], z - .05), (x + .45, ys[1], z + .6)))
    blocked = set()
    for a, b in ways:
        volume = box_tree(a, b)
        for i, p in enumerate(parts):
            if near(part_box[i], (a, b), 0) and (part_trees[i].overlap(volume) or any(all(a[k] < v[k] < b[k] for k in range(3)) for v in p[0])):
                blocked.add(i)
    if blocked:
        bad.append(f"{len(blocked)} pieces in the goods way, e.g. {[round(c, 2) for c in part_box[min(blocked)][0]]}")

    # turning parts: nothing inside what they sweep
    swept = set()
    for o in machine:
        axis = o.get("spin")
        if not axis:
            continue
        k = "xyz".index(axis)
        way = (o.matrix_world.to_3x3() @ Vector([float(j == k) for j in range(3)])).normalized()
        mid = o.matrix_world.translation
        bins, reach = {}, 0
        for v in points(o):     # how far the part reaches from its axis, slice by slice
            r = v - mid
            t = r.dot(way)
            d = (r - way * t).length
            bins[int(t // .1)] = max(d, bins.get(int(t // .1), 0))
            reach = max(reach, d, abs(t))
        whole = ([mid[i] - reach * 1.5 for i in range(3)], [mid[i] + reach * 1.5 for i in range(3)])
        for i, p in enumerate(parts):
            if not near(part_box[i], whole, 0):
                continue
            for v in p[0]:
                r = v - mid
                t = r.dot(way)
                radius = bins.get(int(t // .1), 0)
                if radius > .15 and .08 < (r - way * t).length < radius - .02:
                    swept.add((i, o.name))
                    break
    if swept:
        i, n = sorted(swept)[0]
        bad.append(f"{len({i for i, _ in swept})} pieces in a turning part's sweep: {sorted({n for _, n in swept})[:5]}, e.g. {[round(c, 2) for c in part_box[i][0]]}")

    # cutting and floating
    solid = [(tree(points(o), [list(p.vertices) for p in o.data.polygons]), bounds(points(o)), o.name) for o in machine]
    held, cut, moving = [False] * len(parts), 0, set()
    for i, p in enumerate(parts):
        if part_box[i][0][2] < .03:
            held[i] = True
        for t, box, n in solid:
            if not near(part_box[i], box, .04):
                continue
            hit = t.overlap(part_trees[i])
            if hit:
                held[i] = True
                if n.startswith("still"):
                    cut += 1
                else:
                    moving.add((i, n))
            elif not held[i] and any(t.find_nearest(v, .04)[0] for v in p[0][::3]):
                held[i] = True
    if moving:
        bad.append(f"{len({i for i, _ in moving})} pieces cut moving parts: {sorted({n for _, n in moving})[:5]}, e.g. {[round(c, 2) for c in part_box[min(moving)[0]][0]]}")
    touch = [[] for _ in parts]
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            if near(part_box[i], part_box[j], .04) and (part_trees[i].overlap(part_trees[j])
                                                        or any(part_trees[j].find_nearest(v, .04)[0] for v in parts[i][0][::2])
                                                        or any(part_trees[i].find_nearest(v, .04)[0] for v in parts[j][0][::2])):
                touch[i].append(j)
                touch[j].append(i)
    todo = [i for i, h in enumerate(held) if h]
    while todo:
        for j in touch[todo.pop()]:
            if not held[j]:
                held[j] = True
                todo.append(j)
    loose = [i for i, h in enumerate(held) if not h]
    if loose:
        bad.append(f"{len(loose)} pieces float, e.g. {[[round(c, 2) for c in part_box[i][0]] for i in loose[:3]]}")
    print(f"{area}: {'FAIL ' + '; '.join(bad) if bad else 'ok'} | from {[round(c, 2) for c in lo]} to {[round(c, 2) for c in hi]} in +-{sx / 2} x +-{sy / 2} x {high} | {cut} touches of still parts")
    return not bad


if __name__ == "__main__":
    out = Path(sys.argv[1])
    results = [check(out, area) for area in sys.argv[2:]]
    sys.exit(0 if all(results) else 1)
