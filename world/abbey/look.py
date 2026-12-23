"""Pictures of the abbey's pieces and buildings in Blender, and their triangle counts.

    python look.py pieces OUT.jpg wall_bay other_piece            pieces side by side (level 0)
    python look.py place OUT.jpg mill --eye 20 -30 1.7 --on 0 0 3 [--lens 24] [--level 1] [--grey]
    python look.py place OUT.jpg abbey_church cloister ...        buildings where they stand on the map; eye and on count from the first
    python look.py count [building ...]                           triangles of every piece in use, against its limits

FF_SURFACES is the folder with the pictures. Built pieces are kept in FF_KEPT (/tmp/abbey) until their file changes.
"""
import argparse
import hashlib
import json
import math
import os
import re
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

import stage
import kit
import make

KEPT = Path(os.environ.get("FF_KEPT", "/tmp/abbey"))
GLOW = {"amber": ((1.0, .48, .14), 9.0), "pale_glow": ((.16, .75, .58), 1.3), "fire": ((1.0, .30, .05), 14)}
METAL = {"iron_forged", "iron_cast", "steel", "bronze", "brass", "copper"}


def thinned(thing, most):
    """A far level that came out above its limit loses triangles until it fits. Level 0 is never touched."""
    have = sum(len(f.vertices) - 2 for f in thing.data.polygons)
    ratio = most / max(have, 1)
    for _ in range(4):
        if ratio >= 1:
            return
        cut = thing.modifiers.new("thin", "DECIMATE")
        cut.ratio = ratio * .95
        bpy.context.view_layer.objects.active = thing
        bpy.ops.object.modifier_apply(modifier=cut.name)
        have = sum(len(f.vertices) - 2 for f in thing.data.polygons)
        ratio = most / max(have, 1)


def built(name, numbers, level):
    """The mesh of a piece, from the store or made now."""
    make_ = stage.PIECES[name]
    source = (stage.HERE / f"{make_.module}.py").read_bytes() + (stage.HERE / "shared.py").read_bytes() if (stage.HERE / "shared.py").exists() else b""
    mark = f"{stage.key(name, numbers)}-{level}-{hashlib.sha1(source).hexdigest()[:10]}"
    if mark in bpy.data.meshes:
        return bpy.data.meshes[mark]
    file = KEPT / f"{mark}.blend"
    if not file.exists():
        KEPT.mkdir(parents=True, exist_ok=True)
        for store in (kit.parts, kit.nodes, kit.marks, kit._shapes):
            store.clear()
        kit._state.update(place=Matrix(), node="", dice=__import__("random").Random(sum(map(ord, mark.split("-")[0]))))
        make_(level, **numbers)
        bpy.context.view_layer.update()
        grid, make.GRID = make.GRID, 1e9            # no points in between: the shade is worked out for the game's files only
        thing = make.joined("", [t for t, _ in kit.parts])
        make.GRID = grid
        if level:
            thinned(thing, stage.PIECES[name].tris[level])
        for t, _ in kit.parts:
            bpy.data.objects.remove(t)
        mesh = thing.data
        mesh.name = mark
        bpy.data.objects.remove(thing)
        points = np.empty(len(mesh.vertices) * 3, "f4")
        mesh.vertices.foreach_get("co", points)
        corner = np.empty(len(mesh.loops), "i4")
        mesh.loops.foreach_get("vertex_index", corner)
        points = points.reshape(-1, 3)
        worn = make.convex(mesh) * np.clip((make.noise(points, .07) * .6 + make.noise(points, .31, 1) * .4 - .25) * 2.4, .1, 1)
        wear = mesh.color_attributes.new("masks", "FLOAT_COLOR", "CORNER")
        out = np.zeros((len(mesh.loops), 4), "f4")
        out[:, 0], out[:, 1], out[:, 3] = worn[corner], 1, 1
        wear.data.foreach_set("color", out.ravel())
        mesh["marks"] = json.dumps(kit.marks)
        half = KEPT / f"{mark}.{os.getpid()}.blend"
        bpy.data.libraries.write(str(half), {mesh}, compress=False)
        half.rename(file)
        return mesh
    with bpy.data.libraries.load(str(file)) as (source, into):
        into.meshes = source.meshes
    return into.meshes[0]


def number(text):
    try:
        return json.loads(re.sub(r"^\.", "0.", text))
    except ValueError:
        return text


def triangles(mesh):
    return sum(len(p.vertices) - 2 for p in mesh.polygons)


def surface(material, name, known, grey):
    """Scan, difference from piece to piece and copy to copy, worn edges, dirt in corners, damp near the ground."""
    material.use_nodes = True
    tree = material.node_tree
    b = tree.nodes["Principled BSDF"]
    if name in GLOW:
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*GLOW[name][0], 1), GLOW[name][1]
        return
    if grey:
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.36, .35, .34, 1), .7
        return
    if not (make.SURFACES / f"{name}_colour.png").exists():
        raise SystemExit(f"no surface {name} in {make.SURFACES}; there are {sorted(known)}")

    def node(kind, *inputs, **sets):
        new = tree.nodes.new("ShaderNode" + kind)
        for k, v in sets.items():
            setattr(new, k, v)
        for slot, v in enumerate(inputs):
            if v is None:
                continue
            if hasattr(v, "is_output"):
                tree.links.new(v, new.inputs[slot])
            else:
                new.inputs[slot].default_value = v
        return new

    def sum_(kind, a, c=0.0, tight=False):
        return node("Math", a, c, operation=kind, use_clamp=tight).outputs[0]

    def mix(share, a, c, kind="MIX"):
        new = node("Mix", data_type="RGBA", blend_type=kind)
        for slot, v in ((0, share), (6, a), (7, c)):
            if hasattr(v, "is_output"):
                tree.links.new(v, new.inputs[slot])
            else:
                new.inputs[slot].default_value = v
        return new.outputs[2]
    size = known.get(name, {}).get("metres", 1.0)
    place = node("Mapping", node("UVMap", uv_map="UVMap").outputs[0])
    place.inputs["Scale"].default_value = (1 / size, 1 / size, 1)
    scan, normal, orm = (node("TexImage", place.outputs[0], image=make.picture(name, end)) for end in ("colour", "normal", "orm"))
    three = node("SeparateColor", orm.outputs[0])
    worn = node("SeparateColor", node("Attribute", attribute_name="masks").outputs["Color"]).outputs[0]
    number = node("SeparateXYZ", node("UVMap", uv_map="piece").outputs[0]).outputs[0]
    own = node("ObjectInfo").outputs["Random"]
    differs = sum_("ADD", .84, sum_("ADD", sum_("MULTIPLY", number, .24), sum_("MULTIPLY", own, .08)))
    colour = node("HueSaturation", None, None, differs, None, scan.outputs[0]).outputs[0]
    pale = (.55, .47, .33, 1) if name in METAL else mix(1.0, colour, (1.6, 1.55, 1.45, 1), "MULTIPLY")
    colour = mix(sum_("MULTIPLY", worn, .7), colour, pale)
    shade = node("AmbientOcclusion", samples=4)
    shade.inputs["Distance"].default_value = .3
    big = node("TexNoise", node("NewGeometry").outputs["Position"], None, .9).outputs[0]
    shut = sum_("MULTIPLY", sum_("SUBTRACT", 1.0, shade.outputs["AO"]), sum_("ADD", big, .35), True)
    colour = mix(sum_("MULTIPLY", shut, .8), colour, mix(1.0, colour, (.22, .20, .16, 1), "MULTIPLY"))
    tree.links.new(colour, b.inputs["Base Color"])
    tree.links.new(sum_("ADD", three.outputs[1], sum_("MULTIPLY", shut, .2), True), b.inputs["Roughness"])
    tree.links.new(three.outputs[2], b.inputs["Metallic"])
    tree.links.new(node("NormalMap", None, normal.outputs[0]).outputs[0], b.inputs["Normal"])


def turned(at, turn, stretch):
    return Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Diagonal((*stretch, 1))


def stand(rows, level, origin=(0, 0, 0)):
    """Puts up a layout's rows as objects that share their meshes."""
    out = []
    for name, numbers, at, turn, stretch in rows:
        mesh = built(name, numbers, level)
        thing = bpy.data.objects.new(name, mesh)
        thing.matrix_world = Matrix.Translation(origin) @ turned(at, turn, stretch)
        if thing.matrix_world.determinant() < 0:
            raise SystemExit(f"{name}: a mirrored piece can't be drawn as a copy")
        bpy.context.scene.collection.objects.link(thing)
        out.append(thing)
    return out


def light(crypt, evening):
    scene = bpy.context.scene
    world = scene.world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    tree = world.node_tree
    run, step = tree.nodes.new("ShaderNodeValToRGB"), tree.nodes.new("ShaderNodeSeparateXYZ")
    half = tree.nodes.new("ShaderNodeMath")
    half.operation, half.inputs[1].default_value, half.inputs[2].default_value = "MULTIPLY_ADD", .5, .5
    tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["Generated"], step.inputs[0])
    tree.links.new(step.outputs[2], half.inputs[0])
    tree.links.new(half.outputs[0], run.inputs[0])
    ramp = run.color_ramp.elements
    ramp[0].position, ramp[0].color = .49, (.10, .10, .08, 1)
    ramp[1].position, ramp[1].color = .95, (.26, .36, .50, 1)
    ramp.new(.51).color = (.66, .68, .66, 1)
    tree.links.new(run.outputs[0], tree.nodes["Background"].inputs[0])
    tree.nodes["Background"].inputs[1].default_value = .03 if crypt else .9
    if not crypt:
        sun = bpy.data.lights.new("sun", "SUN")
        sun.energy, sun.color, sun.angle = (1.6, (1, .66, .42), .03) if evening else (3.2, (1, .90, .77), .02)
        thing = bpy.data.objects.new("sun", sun)
        scene.collection.objects.link(thing)
        # From the south-west, as over the land.
        thing.rotation_euler = Vector((-.62, -.55, .28 if evening else .62)).to_track_quat("Z", "Y").to_euler()


def lamp(at, colour, watts, wide=.12):
    one = bpy.data.lights.new("lamp", "POINT")
    one.energy, one.color, one.shadow_soft_size = watts, colour, wide
    thing = bpy.data.objects.new("lamp", one)
    thing.location = at
    bpy.context.scene.collection.objects.link(thing)


def picture(out, eye, on, lens, size, samples):
    scene = bpy.context.scene
    camera = bpy.data.cameras.new("eye")
    camera.lens, camera.clip_start, camera.clip_end = lens, .05, 2000
    holder = bpy.data.objects.new("eye", camera)
    holder.location, holder.rotation_euler = eye, (Vector(on) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(holder)
    scene.camera = holder
    scene.render.engine, scene.cycles.device = "CYCLES", "CPU"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = samples, True, 5
    scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold, scene.cycles.sample_clamp_indirect = True, .05, 4
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.threads_mode, scene.render.threads = "FIXED", int(os.environ.get("FF_THREADS", "4"))
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scene.render.image_settings.file_format, scene.render.image_settings.quality = "JPEG", 92
    scene.render.filepath = str(Path(out).resolve())
    bpy.ops.render.render(write_still=True)


def ground(crypt):
    mesh = bpy.data.meshes.new("ground")
    w = 600
    mesh.from_pydata([(-w, -w, -.01), (w, -w, -.01), (w, w, -.01), (-w, w, -.01)], [], [(0, 1, 2, 3)])
    mesh.uv_layers.new(name="UVMap")
    for loop, uv in zip(mesh.uv_layers[0].data, ((-w, -w), (w, -w), (w, w), (-w, w))):
        loop.uv = uv
    material = bpy.data.materials.new("ground plain")
    material.use_nodes = True
    tree, b = material.node_tree, material.node_tree.nodes["Principled BSDF"]
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value, noise.inputs["Detail"].default_value = .35, 9
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    a, c = ramp.color_ramp.elements
    a.position, a.color, c.position, c.color = .40, ((.10, .095, .085, 1) if crypt else (.050, .062, .022, 1)), .62, ((.17, .16, .145, 1) if crypt else (.135, .115, .07, 1))
    tree.links.new(tree.nodes.new("ShaderNodeNewGeometry").outputs["Position"], noise.inputs[0])
    tree.links.new(noise.outputs[0], ramp.inputs[0])
    tree.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .95
    mesh.materials.append(material)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new("ground", mesh))


def finish(a, things, crypt):
    known = json.loads((make.SURFACES / "materials.json").read_text("utf-8"))
    for material in list(bpy.data.materials):
        name = material.name.split(".")[0]
        if name != "ground plain":
            surface(material, name, known, a.grey)
    for thing in things:
        for name, at, extras in json.loads(thing.data.get("marks", "[]")):
            if name.startswith("light"):
                colour = GLOW[extras.get("glow", "amber")][0]
                lamp(thing.matrix_world @ Vector(at), colour, extras.get("watts", 60))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=("pieces", "place", "count"))
    p.add_argument("rest", nargs="*")
    p.add_argument("--eye", type=float, nargs=3)
    p.add_argument("--on", type=float, nargs=3)
    p.add_argument("--lens", type=float, default=24)
    p.add_argument("--level", type=int, default=0)
    p.add_argument("--size", type=int, nargs=2, default=(1120, 630))
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--grey", action="store_true")
    p.add_argument("--evening", action="store_true")
    a = p.parse_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage.load()
    if a.what == "count":
        rows, _ = stage.layout(a.rest)
        used = {}
        for name, mine in rows.items():
            for piece, numbers, *_ in mine:
                used.setdefault((piece, json.dumps(numbers, sort_keys=True)), []).append(name)
        bad, whole = 0, [0] * 4
        for (piece, numbers), where in sorted(used.items()):
            got = [triangles(built(piece, json.loads(numbers), level)) for level in range(4)]
            over = [g > m for g, m in zip(got, stage.PIECES[piece].tris)]
            bad += any(over)
            whole = [w + g * len(where) for w, g in zip(whole, got)]
            print(f"{'TOO MANY' if any(over) else 'ok':9}{stage.key(piece, json.loads(numbers)):60}{len(where):5} x {got} of {stage.PIECES[piece].tris}")
        print(f"{len(used)} different pieces, {sum(map(len, used.values()))} copies, all together {whole} triangles by level")
        raise SystemExit(bad > 0)
    out, names = a.rest[0], a.rest[1:]
    if a.what == "pieces":
        things, x = [], 0.0
        for name in names:
            name, *numbers = name.split(":")                    # wall_bay:high=5
            numbers = {k: number(v) for k, v in (n.split("=") for n in numbers)}
            mesh = built(name, numbers, a.level)
            xs = [v.co.x for v in mesh.vertices]
            things += stand([(name, numbers, (x - min(xs), 0, 0), 0, (1, 1, 1))], a.level)
            for what, at, extra in json.loads(mesh.get("marks", "[]")):
                if what == "light":
                    lamp((at[0] + x - min(xs), at[1], at[2]), GLOW[extra["glow"]][0], extra["watts"])
            x += max(xs) - min(xs) + 1
            print(name, triangles(mesh), "triangles")
        high = max(v.co.z for t in things for v in t.data.vertices)
        eye, on = a.eye or (x * .15, -max(x, high * 1.6) * .95, high * .6), a.on or (x / 2, 0, high * .45)
        crypt = False
    else:
        rows, places = stage.layout(names)
        first = places[names[0]]
        crypt = first.z < -400
        things = [t for name, mine in rows.items() for t in stand(mine, a.level, (places[name].x - first.x, places[name].z - first.z, 0))]
        eye, on = a.eye, a.on
        for name in names:
            for kind, _, _, at in places[name].spots:
                if kind == "lamp":
                    lamp(tuple(v / 1000 - o for v, o in zip((at[0], at[2], at[1]), (first.x, first.z, 0))), GLOW["amber"][0], 90)
    ground(crypt)
    finish(a, things, crypt)
    light(crypt, a.evening)
    picture(out, eye, on, a.lens, a.size, a.samples)


if __name__ == "__main__":
    main()
