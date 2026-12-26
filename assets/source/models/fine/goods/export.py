"""The goods as files the game draws: item_<content id>.glb with the levels 0 to 3, one surface for all of them.

    python goods/export.py OUT [--menu FOLDER] [--only id,id] [--part 1/4]        (run from fine/)
    python goods/export.py OUT --sheet                                             the pictures, after all parts

Stages 3 to 5 come from goods/stage*.py, which list their goods in the order of content/data/items. Stages 1 and 2 are the
models of the menu pictures: FOLDER holds items0.py and kit3.py from the shared store. What neither has comes from
small_goods.py and armour.py.

All surfaces of all goods stand in one sheet (goods_colour.png, _normal, _orm), so that the whole factory's goods need one
material. A cell of it is a piece of a scan, 56 cm wide, as large as a good may be: so nothing in it repeats, and the
grain runs along each part. What has a colour but no surface of its own takes the relief of what it is made of (BASE).
"""
import argparse
import fcntl
import importlib
import json
import math
import os
import struct
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FINE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(FINE), str(FINE.parent / "kit")]
import make  # noqa: E402
import kit  # noqa: E402
import bpy  # noqa: E402
import bmesh  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from PIL import Image  # noqa: E402
from scipy.sparse import coo_matrix  # noqa: E402
from scipy.sparse.csgraph import connected_components  # noqa: E402

sys.path.append(str(FINE.parents[3] / "unreal/Make"))
import calm  # noqa: E402
import layers as house  # noqa: E402

CONTENT = FINE.parents[3] / "content" / "data" / "items"
TRIANGLES = (2400, 420, 110, 16)        # at most, for the levels 0 to 3; SCREEN_SIZES in unreal/Make/factory.py
WIDE, HIGH = .50, .42                   # a good is never larger on the belt
CELLS, CELL = 16, 256
ACROSS = .56                            # metres of a scan in one cell
# Made of beads too small for many sides: they are shaded round.
ROUND, TODAY = {"blackberries"}, []
# What a coloured part is made of, by the category of its good; else plaster, the calmest.
BASE = {"textile": "linen", "gear": "linen", "ore": "stone_cut", "by_product": "earth", "wood": "oak"}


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
# Names of the first menu models for the same thing, by a word in them.
KNOWN = (("oak_dark", "oak_dark"), ("oak", "oak"), ("wood", "oak"), ("plank", "oak"), ("bark", "bark"), ("rope", "rope"), ("linen", "linen"),
         ("cloth", "linen"), ("canvas", "linen"), ("sack", "linen"), ("leather", "leather"), ("straw", "straw"), ("brass", "brass"),
         ("bronze", "bronze"), ("copper", "copper"), ("cu_bar", "copper"), ("steel", "steel"), ("iron", "iron_forged"), ("lead", "lead"),
         ("tin", "steel"), ("stone", "stone_cut"), ("ore", "stone_cut"), ("rock", "stone_cut"), ("coal", "stone_cut"))


# The menu models call ore after its metal. Surface, rough, metal.
ORES = {"m_iron": ("stone_cut", .85, 0), "m_copper": ("stone_cut", .8, 0), "m_lime": ("stone_cut", .9, 0), "m_coal": ("stone_cut", .5, 0),
        "m_clay": ("earth", .8, 0), "m_sand": ("earth", .95, 0), "m_red": ("linen", .85, 0)}
WOVEN = ("cloth", "canvas", "sail", "silk", "velvet", "padded", "tapestry", "banner", "linen")


def scan_of(name):
    folder = Path(os.environ["FF_SURFACES"])
    if (folder / f"{name}_colour.png").exists():
        return name
    return next((to for word, to in KNOWN if word in name and (folder / f"{to}_colour.png").exists()), None)


def looks(name, material, base):
    """(scan, linear colour or None for the scan's own, rough, metal) of one surface of a source model."""
    name = name.split(".")[0].replace("iron2", "iron_forged")
    if name.startswith("tint_"):                                           # before the words below: there is a "tin" in it
        return base, tuple(linear([int(name[5 + i:7 + i], 16) / 255 for i in (0, 2, 4)])), .8, 0
    rough, metal = next(((r, m) for word, r, m in SHINE if word in name), (.8, 0))
    if any(word in name for word in ("ore", "rock", "stone", "coal", "slag")):
        rough, metal = .85, 0                                              # what an ore is called after isn't metal yet
    scan = scan_of(name)
    if name in ORES:
        scan, rough, metal = ORES[name]
    if scan == name:
        return scan, None, rough, metal
    colour = None
    if material is not None and material.use_nodes:
        nodes = material.node_tree.nodes
        ramp = next((n for n in nodes if n.type == "VALTORGB"), None)
        bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
        if ramp:
            a, b = (np.array(e.color[:3]) for e in list(ramp.color_ramp.elements)[:2])
            colour = tuple(a * .4 + b * .6)
        elif bsdf and name.startswith("m_"):
            colour = tuple(bsdf.inputs["Base Color"].default_value[:3])
    if scan is None and colour is None:
        print("no surface known for", name)
        colour = (.2, .15, .1)
    return scan or base, colour, rough, metal


def triangles_of_scene(base):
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
        slots = [looks(m.name, m, base) if m else (base, (.2, .15, .1), .8, 0) for m in mesh.materials] or [(base, (.2, .15, .1), .8, 0)]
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


class Parts:
    """The pieces a good is put together from: which way each is long, for its grain, and where it lies on its cell."""

    def __init__(self, points, faces, seed):
        p, f = np.array([v[:] for v in points]), np.array(faces)
        links = coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), (len(p), len(p)))
        many, of = connected_components(links, directed=False)
        self.of = of[f[:, 0]]
        rng = np.random.default_rng(seed)
        self.ways, self.middle, self.shift, self.own = [], [], [], rng.random(many)
        order = np.argsort(of, kind="stable")
        for mine in np.split(p[order], np.flatnonzero(np.diff(of[order])) + 1):
            low, high = mine.min(0), mine.max(0)
            middle = (low + high) / 2
            values, ways = np.linalg.eigh(np.cov((mine - middle).T) + np.eye(3) * 1e-12) if len(mine) > 2 else (None, np.eye(3))
            half = np.abs((mine - middle) @ ways).max(0).max()
            room = max(0.0, ACROSS / 2 - .01 - half)
            self.ways.append(ways[:, ::-1].T)                          # longest first
            self.middle.append(middle)
            self.shift.append(rng.uniform(-room, room, 2))

    def lie(self, part, normal):
        """(right, up) of the picture on a face that looks along `normal`."""
        along, *sides = self.ways[part]
        if abs(normal @ along) > .8:
            return sides[0], np.cross(along * np.sign(normal @ along), sides[0])
        flat = max((s * k for s in sides for k in (-1, 1)), key=lambda s: s @ normal)
        return np.cross(along, flat), along


def open_at(tree, p, n, rays):
    """How much of the sky a place sees within 12 cm, 0 to 1: what is under and between other parts is dark."""
    a = Vector((0, 0, 1)) if abs(n.z) < .9 else Vector((1, 0, 0))
    t = n.cross(a).normalized()
    b = n.cross(t)
    start, seen = p + n * .004, 0.0
    for x, y, z in rays:
        way = t * x + b * y + n * z
        if start.z + way.z * .12 < 0 and way.z < -.05:                    # the belt below
            seen += min(1.0, start.z / .06) * .7
            continue
        far = tree.ray_cast(start, way, .12)[3]
        seen += 1.0 if far is None else (far / .12) ** 1.5
    return seen / len(rays)


RAYS = [(math.sqrt(u) * math.cos(k * 2.4), math.sqrt(u) * math.sin(k * 2.4), math.sqrt(1 - u)) for k in range(14) for u in ((k + .5) / 14,)]


def level_of(thing, tree, seen, parts, colour_of):
    """Corners of one level: position, normal, uv, tangent, traces of use. y is up, as in every .glb."""
    mesh = thing.data
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(80 if ROUND & set(TODAY) else 42))
    mesh.calc_loop_triangles()
    normals = [c.vector.copy() for c in mesh.corner_normals]
    at, normal, uv, tangent, marks, index, found, shade = [], [], [], [], [], [], {}, {}
    for t in mesh.loop_triangles:
        middle = sum((mesh.vertices[i].co for i in t.vertices), Vector()) / 3
        where = tree.find_nearest(middle)[2]
        cell, part = colour_of(seen[where]), parts.of[where]
        right, up = parts.lie(part, np.array(t.normal))
        face = (cell, part, tuple(np.round(right, 1)), tuple(np.round(up, 1)))
        handed = 1.0 if np.cross(right, up) @ np.array(t.normal) > 0 else -1.0
        for vertex, loop in zip(t.vertices, t.loops):
            p, n = mesh.vertices[vertex].co, normals[loop]
            near = (vertex, tuple(round(c, 1) for c in n))
            key = (*near, face)
            if key not in found:
                found[key] = len(at)
                if near not in shade:
                    shade[near] = open_at(tree, p, n, RAYS)
                away = np.array(p) - parts.middle[part]
                x, y = np.clip([away @ right, away @ up] + parts.shift[part], -ACROSS / 2 + .004, ACROSS / 2 - .004) / ACROSS + .5
                at.append((p.x, p.z, -p.y))
                normal.append((n.x, n.z, -n.y))
                uv.append(((cell % CELLS + x) / CELLS, (cell // CELLS + 1 - y) / CELLS))
                side = right - np.array(n) * (right @ np.array(n))
                side = side / (np.linalg.norm(side) or 1.0)
                tangent.append((side[0], side[2], -side[1], handed))
                marks.append((0.0, shade[near], 0.0, parts.own[part]))
            index.append(found[key])
    return at, normal, uv, tangent, marks, index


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

    for number, (at, normal, uv, tangent, marks, index) in enumerate(levels):
        attributes = {"POSITION": add(at, "VEC3", 3, limits=True), "NORMAL": add(normal, "VEC3", 3), "TEXCOORD_0": add(uv, "VEC2", 2),
                      "TANGENT": add(tangent, "VEC4", 4), "COLOR_0": add(marks, "VEC4", 4)}      # no worn edge, how open, no soot, its own number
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


class Sheet:
    """One cell for each look; near colours of the same surface share a cell. Several runs share `file`."""

    def __init__(self, file):
        self.file, self.cells = file, []

    def __call__(self, look):
        scan, colour, rough, metal = look
        cells = self.cells
        for turn in range(2):
            best = (9.0, None)
            for i, (s, c, r, m) in enumerate(cells):
                if s == scan and (c is None) == (colour is None) and m == metal:
                    best = min(best, (0.0 if c is None else max(np.abs(srgb(c) - srgb(colour)).max(), abs(r - rough)), i))
            if best[0] < .03 or (len(cells) >= CELLS * CELLS and best[1] is not None):
                return best[1]
            if turn == 0:
                with open(self.file, "a+") as f:                      # another run may have added it
                    fcntl.flock(f, fcntl.LOCK_EX)
                    f.seek(0)
                    cells[:] = [json.loads(line) for line in f]
                    if not any(s == scan and c == (colour and list(colour)) and r == rough and m == metal for s, c, r, m in cells) and len(cells) < CELLS * CELLS:
                        cells.append([scan, colour and [float(v) for v in colour], rough, metal])
                        f.write(json.dumps(cells[-1]) + "\n")
        return len(cells) - 1

    def save(self, out):
        cells = [json.loads(line) for line in open(self.file)]
        folder = Path(os.environ["FF_SURFACES"])
        about = json.loads((folder / "materials.json").read_text("utf-8"))
        wide = CELLS * CELL
        colour, normal, orm = np.zeros((wide, wide, 3), np.uint8), np.full((wide, wide, 3), (128, 128, 255), np.uint8), np.zeros((wide, wide, 3), np.uint8)
        with tempfile.TemporaryDirectory() as work:
            scans = sorted({c[0] for c in cells})
            with ThreadPoolExecutor(4) as many:
                list(many.map(lambda scan: calm.surface(scan, folder, work), scans))
            for scan in scans:
                metres, ours = about.get(scan, {}).get("metres") or 1.2, house.house(scan)
                made = {}
                for end in ("colour", "normal", "orm"):
                    file = Path(work) / f"{scan}_{end}.png"
                    if file.exists():
                        image = Image.open(file).convert("RGB")
                        part = max(8, round(image.width * ACROSS / metres))
                        if part > image.width:                        # a scan smaller than a cell repeats
                            tiled = Image.new("RGB", (part, part))
                            for x in range(0, part, image.width):
                                for y in range(0, part, image.height):
                                    tiled.paste(image, (x, y))
                            image = tiled
                        made[end] = np.asarray(image.crop((0, 0, part, part)).resize((CELL, CELL), Image.LANCZOS), "f4") / 255
                own = linear(made["colour"])
                grey = own @ [.3, .59, .11]
                for i, (s, c, rough, metal) in enumerate(cells):
                    if s != scan:
                        continue
                    y, x = (i // CELLS) * CELL, (i % CELLS) * CELL
                    here = slice(y, y + CELL), slice(x, x + CELL)
                    if c is None:
                        look = own * ours.get("Light", 1.0)
                    else:                                              # the relief of the scan in this colour
                        c = np.array(c)
                        if not metal:                                  # our dyes are plants and earth: deep, never loud
                            c = c @ [.3, .59, .11] + (c - c @ [.3, .59, .11]) * .68
                            c = c / (1 + .35 * c.max())
                        look = c * (1 + .75 * (grey / grey.mean() - 1))[..., None]
                    colour[here] = np.round(srgb(look) * 255)
                    if "normal" in made:
                        normal[here] = np.round(made["normal"] * 255)
                    if "orm" in made and c is None:
                        o = made["orm"] * [1, 1, ours.get("Shine", 1.0)]
                    else:
                        o = np.dstack([made["orm"][..., 0] if "orm" in made else np.ones_like(grey), np.clip(rough * (1.08 - .16 * grey / grey.mean()), .05, 1), np.full_like(grey, metal)])
                    orm[here] = np.round(np.clip(o, 0, 1) * 255)
        for end, picture in (("colour", colour), ("normal", normal), ("orm", orm)):
            Image.fromarray(picture).save(out / f"goods_{end}.png")
        # What is worn or dirty is said by `Vary` and the shaded gaps; the sheet has wood beside iron, so no bare edges.
        (out / "layers.json").write_text(json.dumps({"goods": {"Vary": .3, "Wear": 0.0, "Dirt": .35}}), "utf-8")
        print(len(cells), "surfaces in the sheet")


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


def from_menus():
    """The goods that have a model for their picture in the menus and nowhere else: food, farm goods, weapons, armour."""
    import armour
    import small_goods

    def builder(build, front):
        def run():
            kit.clear(7)
            build()
            if front:                                                      # made to hang on a wall: on a belt it lies
                bpy.context.view_layer.update()
                for thing in [o for o in bpy.context.scene.objects if o.parent is None]:
                    thing.matrix_world = Matrix.Rotation(-math.pi / 2, 4, "X") @ thing.matrix_world
        return run
    every = {**armour.GOODS, **small_goods.GOODS}
    return {one: builder(build, front) for one, (build, _, front) in every.items()}


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("out", type=Path)
    ask.add_argument("--menu", type=Path)
    ask.add_argument("--only")
    ask.add_argument("--part", default="1/1")
    ask.add_argument("--sheet", action="store_true")
    a = ask.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    sheet = Sheet(a.out / "goods_cells.txt")
    if a.sheet:
        return sheet.save(a.out)
    jobs, category = {}, {}
    small = from_menus()
    for stage in (1, 2, 3, 4, 5):
        rows = [x for x in json.loads((CONTENT / f"stage_{stage}.json").read_text("utf-8"))]
        category.update({x["id"]: x["category"] for x in rows})
        ids = [x["id"] for x in rows]
        jobs.update({one: small[one] for one in ids if one in small})
        if stage >= 3:
            jobs.update(from_fine(stage, [one for one in ids if one not in small]))
        elif a.menu:
            builder = from_menu(a.menu)
            jobs.update({one: builder(one) for one in ids if one not in small})
    if a.only:
        jobs = {one: jobs[one] for one in a.only.split(",")}
    number, many = map(int, a.part.split("/"))
    jobs = dict(list(jobs.items())[number - 1::many])
    bad = []
    for one, build in jobs.items():
        TODAY[:] = [one]
        try:
            build()
            bpy.context.view_layer.update()
            points, faces, seen = triangles_of_scene("linen" if any(word in one for word in WOVEN) else BASE.get(category[one], "lime"))
            if not faces:
                raise ValueError("nothing was built")
            points = fitted(points)
            for thing in list(bpy.data.objects):
                bpy.data.objects.remove(thing)
            tree = BVHTree.FromPolygons(points, faces)
            parts = Parts(points, faces, sum(map(ord, one)))
            full = mesh_thing(one, points, faces)
            solid = full
            if len(faces) > TRIANGLES[1]:
                # heaps and rolls are open sheets: give them a thickness first, or closing them loses them
                solid = changed(changed(full, "SOLIDIFY", thickness=.01, offset=0), "REMESH", mode="VOXEL", voxel_size=.008)
            # Close by the parts themselves with fewer corners, further off one skin around them all.
            levels = [level_of(simpler(full, full if n == 0 else solid, most), tree, seen, parts, sheet) for n, most in enumerate(TRIANGLES)]
            write(a.out / f"item_{one}.glb", f"item_{one}", levels)
            print("done", one, len(faces), [len(x[-1]) // 3 for x in levels], flush=True)
        except Exception:
            import traceback
            bad.append(one)
            print("BAD", one, traceback.format_exc()[-600:], flush=True)
    print(len(jobs) - len(bad), "written; failed:", bad)


if __name__ == "__main__":
    main()
