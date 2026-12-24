"""The figure of the weapons and looks pages, in layers: the worker, what is dyed of it, the cap, and each piece of armour.

    python figure_pictures.py OUT

FF_PEOPLE is the pack of people (worker.glb, armour_*.glb). The menus lay the layers over each other: `whole` first, `skin` and
`cloth` over it in the chosen colours, then `cap` or the armour. A layer leaves out what the body hides of it. Put what comes out
into crates/menus/art/figure.
"""
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from PIL import Image

PACK = Path(os.environ.get("FF_PEOPLE", "people"))
WIDE, TALL = 460, 860
# As unreal/Make/people.py paints them: colour, metal, roughness.
PLAIN = {"linen": ((.36, .30, .21), 0, .9), "quilt": ((.30, .23, .14), 0, .9), "trouser": ((.10, .08, .06), 0, .9),
         "leather": ((.11, .055, .025), 0, .6), "hide": ((.16, .09, .045), 0, .7), "hide_dark": ((.07, .04, .022), 0, .7),
         "steel": ((.45, .45, .46), 1, .42), "mail": ((.22, .22, .23), 1, .55), "plate": ((.30, .30, .32), 1, .4),
         "black": ((.035, .035, .04), 1, .35), "brass": ((.65, .45, .17), 1, .35),
         "iron_cast": ((.07, .07, .075), 1, .6), "wood": ((.22, .12, .05), 0, .7), "void": ((.002, .002, .002), 0, 1)}
OF = {"skin": ("head", "hand"), "cloth": ("cloth",)}


def fetch(name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(PACK / f"{name}.glb"))
    new = [t for t in bpy.data.objects if t not in before]
    for thing in [t for t in new if t.name.startswith("Icosphere")]:
        new.remove(thing)
        bpy.data.objects.remove(thing)
    for thing in new:
        if thing.type == "ARMATURE":
            stand(thing)
    return [t for t in new if t.type == "MESH"]


def stand(armature):
    """Arms down and a little weight on one leg; the files stand with the arms held out."""
    def turn(bone, axis, degrees):
        pose = armature.pose.bones[bone]
        middle = armature.matrix_world @ pose.head
        here = Matrix.Translation(middle) @ Matrix.Rotation(math.radians(degrees), 4, axis) @ Matrix.Translation(-middle)
        pose.matrix = armature.matrix_world.inverted() @ here @ armature.matrix_world @ pose.matrix
        bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = armature
    for side, way in (("l", 1), ("r", -1)):
        turn(f"upperarm_{side}", "Y", 27 * way)
        turn(f"lowerarm_{side}", "X", -12)
    turn("head", "Z", 9)


def painted(name):
    if name in PLAIN:
        shade = next(n for n in bpy.data.materials[name].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        colour, metal, rough = PLAIN[name]
        shade.inputs["Base Color"].default_value = (*colour, 1)
        shade.inputs["Metallic"].default_value, shade.inputs["Roughness"].default_value = metal, rough


def nothing():
    material = bpy.data.materials.new("nothing")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    tree.links.new(tree.nodes.new("ShaderNodeHoldout").outputs[0], tree.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    return material


def studio():
    scene = bpy.context.scene
    camera = bpy.data.cameras.new("eye")
    camera.lens, camera.sensor_fit = 85, "VERTICAL"
    eye = bpy.data.objects.new("eye", camera)
    eye.location = Vector((-1.35, -6.1, 1.25))
    eye.rotation_euler = (Vector((.0, 0, .925)) - eye.location).to_track_quat("-Z", "Y").to_euler()
    camera.lens = 24 * math.dist(eye.location, (0, 0, .925)) / 1.98
    scene.collection.objects.link(eye)
    scene.camera = eye

    def lamp(power, colour, place, size):
        light = bpy.data.lights.new("lamp", "AREA")
        light.energy, light.color, light.size = power, colour, size
        thing = bpy.data.objects.new("lamp", light)
        thing.location = place
        thing.rotation_euler = (Vector((0, 0, 1.05)) - Vector(place)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(thing)
    # From the upper left as the menus are lit, and a cool edge from behind.
    lamp(420, (1, .90, .78), (-2.6, -3.0, 3.1), 1.6)
    lamp(300, (.62, .78, 1), (2.6, 1.9, 2.2), 1.4)
    lamp(110, (1, .82, .6), (2.4, -3.2, 1.0), 2.5)
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.30, .30, .34, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .8
    scene.world = world
    scene.render.engine, scene.cycles.device = "CYCLES", "CPU"
    scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces = 64, True, 4
    scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold = True, .03
    scene.render.film_transparent = True
    scene.render.resolution_x, scene.render.resolution_y = WIDE, TALL
    scene.render.threads_mode, scene.render.threads = "FIXED", 2
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scene.view_settings.exposure = .05
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGBA"


def layer(out, name, things, seen):
    """A picture of the things whose material is seen; the others only hide."""
    scene = bpy.context.scene
    away = bpy.data.materials["nothing"]
    kept = []
    for thing in things:
        for slot in thing.material_slots:
            kept.append((slot, slot.material))
            if not seen(thing, slot.material.name.split(".")[0]):
                slot.material = away
    shown = {t: t.hide_render for t in bpy.data.objects if t.type == "MESH"}
    for thing in shown:
        thing.hide_render = thing not in things
    file = out / f"{name}.png"
    scene.render.filepath = str(file)
    bpy.ops.render.render(write_still=True)
    for thing, was in shown.items():
        thing.hide_render = was
    for slot, material in kept:
        slot.material = material
    picture = Image.open(file).convert("RGBA")
    if name == "cap":           # tools and straps are made of the same stuff
        keep = Image.new("RGBA", picture.size)
        keep.paste(picture.crop((0, 0, WIDE, int(TALL * .135))))
        picture = keep
    tone = None
    if name in OF:
        # As light as it goes, so that a lighter colour than the painted one can be laid over it, too.
        bands, tone = list(picture.split()), []
        for i in range(3):
            count, seen = bands[i].histogram(bands[3].point(lambda a: 255 if a > 250 else 0)), 0
            for top in range(255, 0, -1):
                seen += count[top]
                if seen > sum(count) * .004:
                    break
            tone.append(round(top / 255, 3))
            bands[i] = bands[i].point([min(255, round(v * 255 / top)) for v in range(256)])
        picture = Image.merge("RGBA", bands)
    box = picture.getchannel("A").point(lambda a: 255 if a > 2 else 0).getbbox()
    picture.crop(box).save(file)
    print("done", name, box, flush=True)
    return {"at": [box[0], box[1]], "size": [box[2] - box[0], box[3] - box[1]], **({"tone": tone} if tone else {})}


def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bare, capped = fetch("worker_bare"), fetch("worker")
    pieces = {f"{make}_{part}": fetch(f"armour_{make}_{part}") for make in ("padded", "riveted", "plate") for part in ("head", "body", "limbs")}
    nothing()
    for name in [m.name for m in bpy.data.materials]:
        painted(name)
    for thing in [t for t in bpy.data.objects if t.type == "MESH"]:
        for slot in thing.material_slots:
            first = slot.material.name.split(".")[0]
            if first in PLAIN:
                slot.material = bpy.data.materials[first]
    studio()
    places = {"whole": layer(out, "whole", bare, lambda t, m: True)}
    for name, of in OF.items():
        places[name] = layer(out, name, bare, lambda t, m, of=of: m in of)
    places["cap"] = layer(out, "cap", capped, lambda t, m: m == "kit")
    for name, things in pieces.items():
        places[name] = layer(out, name, bare + things, lambda t, m, things=things: t in things)
    (out / "figure.json").write_text(json.dumps({"size": [WIDE, TALL], "layers": places}) + "\n", "utf-8")


if __name__ == "__main__":
    main()
