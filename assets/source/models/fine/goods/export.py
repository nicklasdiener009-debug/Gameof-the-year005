"""The goods as files the game draws: item_<content id>.glb with the levels 0 to 3, one surface for all of them.

    python goods/export.py OUT [--menu FOLDER] [--only id,id]        (run from fine/)

Stages 3 to 5 come from goods/stage*.py, which list their goods in the order of content/data/items. Stages 1 and 2 are the
models of the menu pictures: FOLDER holds items0.py and kit3.py from the shared store. All colours of all goods stand in
one small picture, goods_colour.png, so that the whole factory's goods need one material.
"""
import argparse
import importlib
import json
import math
import os
import struct
import sys
from pathlib import Path

FINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(FINE), str(FINE.parent / "kit")]
import make  # noqa: E402
import kit  # noqa: E402
import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image  # noqa: E402

CONTENT = FINE.parents[3] / "content" / "data" / "items"
TRIANGLES = (420, 140, 48, 16)          # at most, for the levels 0 to 3
WIDE, HIGH = .50, .42                   # a good is never larger on the belt
CELLS, CELL = 16, 32


def linear(c):
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


# rough, metal by a word in the surface's name
SHINE = (("brass", .35, 1), ("bronze", .35, 1), ("copper", .45, 1), ("steel", .3, 1), ("iron_new", .38, 1), ("cu_bar", .34, 1),
         ("foil", .3, 1), ("tin", .35, 1), ("iron", .55, .8), ("lead", .5, .8), ("pig", .6, .8), ("glass", .1, 0), ("water", .08, 0),
         ("tar", .15, 0))
_library = {}


def looks(name, material):
    """(linear colour, rough, metal) of one surface of a source model."""
    name = name.split(".")[0].replace("iron2", "iron_forged")
    rough, metal = next(((r, m) for word, r, m in SHINE if word in name), (.8, 0))
    if name.startswith("tint_"):
        return tuple(linear([int(name[5 + i:7 + i], 16) / 255 for i in (0, 2, 4)])), rough, metal
    if material is not None and material.use_nodes:
        nodes = material.node_tree.nodes
        ramp = next((n for n in nodes if n.type == "VALTORGB"), None)
        if ramp:
            a, b = (np.array(e.color[:3]) for e in list(ramp.color_ramp.elements)[:2])
            return tuple(a * .4 + b * .6), rough, metal
        bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf and name.startswith("m_"):
            return tuple(bsdf.inputs["Base Color"].default_value[:3]), rough, metal
    if name not in _library:
        picture = Path(os.environ["FF_SURFACES"]) / f"{name}_colour.png"
        if picture.exists():
            _library[name] = tuple(linear(np.asarray(Image.open(picture).convert("RGB").resize((64, 64))) / 255).mean((0, 1)))
        else:
            print("no colour known for", name)
            _library[name] = (.2, .15, .1)
    return _library[name], rough, metal


def triangles_of_scene():
    """Every face of every part now in the scene as triangles, with the look of its surface."""
    deps = bpy.context.evaluated_depsgraph_get()
    points, faces, seen = [], [], []
    for thing in bpy.context.scene.objects:
        if thing.type not in ("MESH", "CURVE"):
            continue
        ready = thing.evaluated_get(deps)
        mesh = ready.to_mesh()
        mesh.calc_loop_triangles()
        here, first = thing.matrix_world, len(points)
        points += [here @ v.co for v in mesh.vertices]
        slots = [looks(m.name, m) if m else ((.2, .15, .1), .8, 0) for m in mesh.materials] or [((.2, .15, .1), .8, 0)]
        for t in mesh.loop_triangles:
            faces.append([first + i for i in t.vertices])
            seen.append(slots[min(t.material_index, len(slots) - 1)])
        ready.to_mesh_clear()
    return points, faces, seen


def fitted(points):
    p = np.array([v[:] for v in points])
    low, high = p.min(0), p.max(0)
    size = high - low
    by = min(1.0, WIDE / max(size[0], size[1], 1e-6), HIGH / max(size[2], 1e-6))
    middle = np.array([(low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2]])
    return [Vector((q - middle) * by) for q in p]


def mesh_thing(name, points, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    shape = bmesh.new()
    shape.from_mesh(mesh)
    bmesh.ops.remove_doubles(shape, verts=shape.verts, dist=1e-4)
    shape.to_mesh(mesh)
    shape.free()
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(thing)
    return thing


def count(mesh):
    return sum(len(p.vertices) - 2 for p in mesh.polygons)


def changed(thing, kind, **values):
    """The mesh of the thing with one modifier applied, as a new thing."""
    mod = thing.modifiers.new(kind, kind)
    for key, value in values.items():
        setattr(mod, key, value)
    mesh = bpy.data.meshes.new_from_object(thing.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    thing.modifiers.remove(mod)
    new = bpy.data.objects.new(thing.name, mesh)
    bpy.context.scene.collection.objects.link(new)
    return new


def simpler(full, solid, most):
    """At most so many triangles. `solid` is the same shape closed into one skin, which simplifies evenly."""
    if count(full.data) <= most:
        return full
    source = solid
    ratio = most / max(count(source.data), 1)
    for _ in range(8):
        new = changed(source, "DECIMATE", ratio=min(1.0, ratio), use_collapse_triangulate=True)
        if count(new.data) <= most:
            return new
        ratio *= .8
    # what is made of many tiny pieces doesn't thin out: from the middle distance its outline is enough
    if most >= TRIANGLES[0]:
        return new
    shape = bmesh.new()
    for v in full.data.vertices:
        shape.verts.new(v.co)
    bmesh.ops.convex_hull(shape, input=list(shape.verts))
    bmesh.ops.delete(shape, geom=[v for v in shape.verts if not v.link_faces], context="VERTS")
    bmesh.ops.recalc_face_normals(shape, faces=list(shape.faces))
    mesh = bpy.data.meshes.new(full.name)
    shape.to_mesh(mesh)
    shape.free()
    skin = bpy.data.objects.new(full.name, mesh)
    bpy.context.scene.collection.objects.link(skin)
    return skin if count(mesh) <= most else simpler(skin, skin, most)


def level_of(thing, tree, seen, colour_of):
    """Corners of one level: position, normal, uv. y is up, as in every .glb."""
    mesh = thing.data
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(42))
    mesh.calc_loop_triangles()
    normals = [c.vector.copy() for c in mesh.corner_normals]
    at, normal, uv, index, found = [], [], [], [], {}
    for t in mesh.loop_triangles:
        middle = sum((mesh.vertices[i].co for i in t.vertices), Vector()) / 3
        where = tree.find_nearest(middle)[2]
        cell = colour_of(seen[where])
        u = ((cell % CELLS) + .5) / CELLS, ((cell // CELLS) + .5) / CELLS
        for vertex, loop in zip(t.vertices, t.loops):
            p, n = mesh.vertices[vertex].co, normals[loop]
            key = (vertex, cell, tuple(round(c, 2) for c in n))
            if key not in found:
                found[key] = len(at)
                at.append((p.x, p.z, -p.y))
                normal.append((n.x, n.z, -n.y))
                uv.append(u)
            index.append(found[key])
    return at, normal, uv, index


def write(path, name, levels):
    data = bytearray()
    views, accessors, meshes, nodes, roots = [], [], [], [], []

    def add(rows, kind, width, code="f", target=34962, limits=False):
        flat = np.asarray(rows, "f4" if code == "f" else "u4").reshape(-1)
        views.append({"buffer": 0, "byteOffset": len(data), "byteLength": flat.nbytes, "target": target})
        data.extend(flat.tobytes())
        a = {"bufferView": len(views) - 1, "componentType": 5126 if code == "f" else 5125, "count": len(flat) // width, "type": kind}
        if limits:
            r = flat.reshape(-1, width)
            a["min"], a["max"] = r.min(0).tolist(), r.max(0).tolist()
        accessors.append(a)
        return len(accessors) - 1

    for number, (at, normal, uv, index) in enumerate(levels):
        attributes = {"POSITION": add(at, "VEC3", 3, limits=True), "NORMAL": add(normal, "VEC3", 3), "TEXCOORD_0": add(uv, "VEC2", 2),
                      "COLOR_0": add([(0, 1, 0, .5)] * len(at), "VEC4", 4)}      # no worn edge, open, no soot
        meshes.append({"name": f"body_lod{number}", "primitives": [{"attributes": attributes, "indices": add(index, "SCALAR", 1, "u", 34963), "material": 0}]})
        nodes.append({"name": "body", "mesh": number})
        nodes.append({"name": f"{name}_lod{number}", "children": [len(nodes) - 1]})
        roots.append(len(nodes) - 1)
    text = json.dumps({"asset": {"version": "2.0", "generator": "fine/goods/export.py"}, "scene": 0, "scenes": [{"nodes": roots}],
                       "nodes": nodes, "meshes": meshes, "materials": [{"name": "goods"}], "accessors": accessors,
                       "bufferViews": views, "buffers": [{"byteLength": len(data)}]}, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(data)) + struct.pack("<I4s", len(text), b"JSON") + text
                     + struct.pack("<I4s", len(data), b"BIN\0") + data)


class Palette:
    """One cell of the picture for each look; near colours share a cell."""

    def __init__(self):
        self.cells = []

    def __call__(self, look):
        colour, rough, metal = look
        key = np.array([*srgb(colour), rough, metal])
        if self.cells:
            gaps = np.abs(np.array(self.cells) - key).max(1)
            nearest = int(gaps.argmin())
            if gaps[nearest] < .035 or len(self.cells) == CELLS * CELLS:
                return nearest
        self.cells.append(key)
        return len(self.cells) - 1

    def save(self, out):
        colour = np.zeros((CELLS * CELL, CELLS * CELL, 3), np.uint8)
        orm = colour.copy()
        for i, c in enumerate(self.cells):
            y, x = (i // CELLS) * CELL, (i % CELLS) * CELL
            colour[y:y + CELL, x:x + CELL] = np.round(c[:3] * 255)
            orm[y:y + CELL, x:x + CELL] = (255, round(c[3] * 255), round(c[4] * 255))
        Image.fromarray(colour).save(out / "goods_colour.png")
        Image.fromarray(orm).save(out / "goods_orm.png")


def from_menu(folder):
    """id -> a function that fills the empty scene with that good."""
    argv, sys.argv = sys.argv, ["items0", "/tmp/unused", "64", "none"]
    sys.path.insert(0, str(folder))
    import kit3
    items = importlib.import_module("items0")
    sys.argv = argv

    class Any(dict):
        def __missing__(self, name):
            self[name] = bpy.data.materials.new(name)
            return self[name]

    def builder(one):
        def build():
            bpy.ops.wm.read_factory_settings(use_empty=True)
            kit3.PARTS.clear()
            kit3.TEX.clear()
            kit3.MATS = Any()
            kit3.Frame.now = items.Matrix() if hasattr(items, "Matrix") else kit3.Matrix()
            kit3.RND.seed(sum(map(ord, one)))
            items.mats()
            items.I(one)
        return build
    return builder


def from_fine(stage, ids):
    module = importlib.import_module(f"goods.stage{stage}")
    if len(module.GOODS) != len(ids):
        raise ValueError(f"stage {stage}: {len(module.GOODS)} models for {len(ids)} goods")

    def builder(build):
        def run():
            kit.clear(100 + stage)
            build(0.0, 0.0)
        return run
    return {one: builder(build) for one, (_, build) in zip(ids, module.GOODS)}


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("out", type=Path)
    ask.add_argument("--menu", type=Path)
    ask.add_argument("--only")
    a = ask.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    jobs = {}
    for stage in (1, 2, 3, 4, 5):
        rows = json.loads((CONTENT / f"stage_{stage}.json").read_text("utf-8"))
        rows = rows.get("items", rows) if isinstance(rows, dict) else rows
        ids = [x["id"] for x in (rows if isinstance(rows, list) else rows.values())]
        if stage >= 3:
            jobs.update(from_fine(stage, ids))
        elif a.menu:
            builder = from_menu(a.menu)
            jobs.update({one: builder(one) for one in ids})
    if a.only:
        jobs = {one: jobs[one] for one in a.only.split(",")}
    palette, bad = Palette(), []
    for one, build in jobs.items():
        try:
            build()
            bpy.context.view_layer.update()
            points, faces, seen = triangles_of_scene()
            points = fitted(points)
            for thing in list(bpy.data.objects):
                bpy.data.objects.remove(thing)
            tree = BVHTree.FromPolygons(points, faces)
            full = mesh_thing(one, points, faces)
            solid = full
            if len(faces) > TRIANGLES[0]:
                # heaps and rolls are open sheets: give them a thickness first, or closing them loses them
                solid = changed(changed(full, "SOLIDIFY", thickness=.01, offset=0), "REMESH", mode="VOXEL", voxel_size=.008)
            levels, last = [], full
            for most in TRIANGLES:
                levels.append(level_of(simpler(full, solid, most), tree, seen, palette))
            write(a.out / f"item_{one}.glb", f"item_{one}", levels)
            print("done", one, [len(x[3]) // 3 for x in levels], flush=True)
        except Exception:
            import traceback
            bad.append(one)
            print("BAD", one, traceback.format_exc()[-600:], flush=True)
    palette.save(a.out)
    (a.out / "layers.json").write_text(json.dumps({"goods": {}}), "utf-8")
    print(len(jobs) - len(bad), "written,", len(palette.cells), "colours; failed:", bad)


if __name__ == "__main__":
    main()
