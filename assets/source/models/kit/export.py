"""Turns models into .glb files with Blender (the bpy package), and checks them against the game data."""
import json
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

LIMIT = {0: 12000, 1: 2500, 2: 400, 3: 40}      # triangles of a normal machine


def material(textures):
    old = bpy.data.materials.get("kit")
    if old:
        return old
    mat = bpy.data.materials.new("kit")
    mat.use_nodes = True
    t = mat.node_tree
    bsdf = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")

    def image(name, data):
        n = t.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(textures, name))
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        return n
    colour, normal, orm = image("kit_colour.png", 0), image("kit_normal.png", 1), image("kit_orm.png", 1)
    glow = image("kit_glow.png", 0)
    vc = t.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Color"
    mix = t.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs["Factor"].default_value = 1
    rgba = [s for s in mix.inputs if s.type == "RGBA"]
    t.links.new(colour.outputs["Color"], rgba[0])
    t.links.new(vc.outputs["Color"], rgba[1])
    t.links.new(next(s for s in mix.outputs if s.type == "RGBA"), bsdf.inputs["Base Color"])
    nm = t.nodes.new("ShaderNodeNormalMap")
    t.links.new(normal.outputs["Color"], nm.inputs["Color"])
    t.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    sep = t.nodes.new("ShaderNodeSeparateColor")
    t.links.new(orm.outputs["Color"], sep.inputs["Color"])
    t.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    t.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    t.links.new(glow.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 3
    mat.use_backface_culling = True
    return mat


def shade(model):
    """Bakes soft shadow in corners into the vertex colours."""
    pts, polys = [], []
    for n in model.nodes:
        for f in n.faces:
            polys.append(list(range(len(pts), len(pts) + len(f[0]))))
            pts += [Vector(p + n.origin) for p in f[0]]
    base = len(pts)
    pts += [Vector(p) for p in ((-50, -50, -.001), (50, -50, -.001), (50, 50, -.001), (-50, 50, -.001))]
    tree = BVHTree.FromPolygons(pts, polys + [[base, base + 1, base + 2, base + 3]])
    k = 40
    i = np.arange(k) + .5
    z, a = 1 - i / k, i * math.pi * (1 + 5 ** .5)
    dirs = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], -1)
    seen = {}
    for n in model.nodes:
        for f in n.faces:
            mid = f[0].mean(0)
            for c in range(len(f[0])):
                nn, p = f[2][c], f[0][c] + n.origin
                key = tuple(np.round(np.concatenate([p, nn]), 2))
                if key not in seen:
                    # start a little inside the face, so that a neighbour that touches the corner does not count
                    start = p + (mid - f[0][c]) * min(.3, .04 / (np.linalg.norm(mid - f[0][c]) + 1e-6)) + nn * .012
                    t = np.cross(nn, (0, 0, 1) if abs(nn[2]) < .9 else (1, 0, 0))
                    t /= np.linalg.norm(t)
                    world = dirs @ np.stack([t, np.cross(nn, t), nn])
                    free = 0.
                    for d, w in zip(world, z):
                        hit = tree.ray_cast(Vector(start), Vector(d), 1.6)[3]
                        free += w * (1 if hit is None else min(1, hit / 1.6) ** .7)
                    seen[key] = .26 + .74 * free / z.sum()
                black = 1.
                for at, reach, strength in model.soots:
                    black *= 1 - strength * max(0, 1 - np.linalg.norm(p - at) / reach)
                f[3][c] = f[3][c] ** 2.2 * seen[key] * black


def build(model, textures, parent_name=None):
    """Makes Blender objects for one level of detail. Returns the root object."""
    mat = material(textures)
    root = bpy.data.objects.new(parent_name or f"{model.id}_lod{model.lod}", None)
    bpy.context.collection.objects.link(root)
    for n in model.nodes:
        if not n.faces:
            continue
        verts, polys, uvs, cols, norms, index = [], [], [], [], [], {}
        for p, uv, nn, col in n.faces:
            poly = []
            for k in range(len(p)):
                key = tuple(np.round(np.concatenate([p[k], uv[k], nn[k], col[k]]), 4))
                if key not in index:
                    index[key] = len(verts)
                    verts.append(p[k])
                poly.append(index[key])
            for k in range(1, len(p) - 1):          # triangles, which the tangents need
                if len({poly[0], poly[k], poly[k + 1]}) == 3:
                    polys.append((poly[0], poly[k], poly[k + 1]))
                    for q in (0, k, k + 1):
                        uvs.append(uv[q])
                        cols.append(col[q])
                        norms.append(nn[q])
        me = bpy.data.meshes.new(f"{model.id}_lod{model.lod}_{n.name}")
        me.from_pydata([tuple(v) for v in verts], [], polys)
        assert len(me.loops) == len(uvs), f"{model.id}: broken face in {n.name}"
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uvs, np.float32).ravel())
        rgba = np.ones((len(cols), 4), np.float32)
        rgba[:, :3] = np.asarray(cols)           # linear, as glTF wants
        me.color_attributes.new("Color", "BYTE_COLOR", "CORNER").data.foreach_set("color", rgba.ravel())
        me.materials.append(mat)
        me.polygons.foreach_set("use_smooth", [True] * len(polys))
        me.normals_split_custom_set([tuple(v) for v in norms])
        ob = bpy.data.objects.new(n.name if model.lod == 0 else f"{n.name}_lod{model.lod}", me)
        ob.location = tuple(n.origin)
        for k, v in (n.motion or {}).items():
            if k == "axis":     # as a direction in the axes of the glTF file
                x, y, z = (float(v == a) for a in "xyz")
                v = [x, z, -y]
            ob[k] = v
        bpy.context.collection.objects.link(ob)
        ob.parent = root
    return root


def empties(model):
    for name, (pos, facing, extras) in model.points.items():
        ob = bpy.data.objects.new(name, None)
        ob.location = tuple(pos)
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = Vector(facing).to_track_quat("Y", "Z")     # -Z of the glTF node looks outwards
        for k, v in extras.items():
            ob[k] = v
        bpy.context.collection.objects.link(ob)


def clear():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)


def write(path):
    """Without the pictures: every model uses the same three, which lie next to the models."""
    bpy.ops.export_scene.gltf(
        filepath=path, export_format="GLB", export_yup=True, export_extras=True, export_materials="EXPORT",
        export_image_format="NONE", export_animations=False, export_vertex_color="ACTIVE",
        export_normals=True, export_tangents=True, export_apply=False)


def check(model, entry, triangles, slack=.02):
    """Problems of one level: outside its size, no room at a port, too many triangles."""
    out = []
    if entry.get("size_cm"):
        pts = np.concatenate([f[0] + n.origin for n in model.nodes for f in n.faces])
        w, h, d = (v / 100 for v in entry["size_cm"])
        lo, hi = pts.min(0), pts.max(0)
        for k, (a, b) in enumerate(((-w / 2, w / 2), (-d / 2, d / 2), (0, h))):
            if lo[k] < a - slack or hi[k] > b + slack:
                out.append(f"lod{model.lod} leaves its space on {'xyz'[k]}: {lo[k]:.2f}..{hi[k]:.2f}, allowed {a:.2f}..{b:.2f}")
        big = max(1, w * d / 60)
        if triangles > LIMIT[model.lod] * 1.1 * min(big, 2):
            out.append(f"lod{model.lod} has {triangles} triangles, limit {LIMIT[model.lod] * min(big, 2):.0f}")
        if model.lod == 0:
            for p in entry.get("ports", ()):       # something of the model must reach the port
                x, y, z = (v / 100 for v in p["pos_cm"])
                near = np.abs(pts - np.array([x, z, y])).max(1).min()
                if near > .55:
                    out.append(f"nothing reaches port {p['id']} at {(x, z, y)}")
    return out


def load_machines(content):
    out = {}
    for kind in ("machines", "transports", "structures"):
        folder = os.path.join(content, kind)
        for f in sorted(os.listdir(folder)):
            for r in json.load(open(os.path.join(folder, f))):
                out[r["id"]] = r
    return out


FACING = {"south": (0, -1, 0), "north": (0, 1, 0), "west": (-1, 0, 0), "east": (1, 0, 0), "up": (0, 0, 1), "down": (0, 0, -1)}


def add_ports(model, entry):
    for p in entry.get("ports", ()):
        x, y, z = (v / 100 for v in p["pos_cm"])
        model.point("port_" + p["id"], (x, z, y), FACING[p["facing"]])
