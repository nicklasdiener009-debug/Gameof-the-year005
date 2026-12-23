"""Concept pictures of the better tiers: python3 power/tiers.py OUT PICTURE_FOLDER machine
(OUT holds the built machine). Run from fine/, FF_SURFACES set. New surfaces here are flat colours, for pictures only."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bpy
import make

FLAT = {"enamel": ((.008, .018, .09), .5, .15, 0), "glass_red": ((.45, .02, .015), 0, .1, .45),
        "glass_blue": ((.02, .08, .5), 0, .1, .45), "glass_gold": ((.8, .42, .05), 0, .1, .7)}
SWAP = {2: {"stone_cut": "brick_laid"}, 3: {"iron_forged": "bronze"}, 4: {"iron_forged": "brass"},
        5: {"iron_forged": "brass", "stone_cut": "enamel", "slate": "enamel", "brick_laid": "enamel"}}


def material(name):
    found = bpy.data.materials.get(name)
    if found is None:
        found = bpy.data.materials.new(name)
    if name in FLAT:
        colour, metal, rough, glow = FLAT[name]
        found.use_nodes = True
        shader = found.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*colour, 1)
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = rough
        shader.inputs["Emission Color"].default_value = (*colour, 1)
        shader.inputs["Emission Strength"].default_value = glow
    return found


def main():
    out, pictures, machine = sys.argv[1:4]
    out, pictures = Path(out), Path(pictures)
    skip = {"__init__", "moves", "sizes", "horse", "cover", "far_shapes", "shapes", "parts"}
    areas = [f"{machine}/{p.stem}" for p in sorted(Path(machine).glob("*.py")) if p.stem not in skip]
    things = make.fetch(out, areas)
    points = [t.matrix_world @ make.Vector(c) for t in things if t.type == "MESH" for c in t.bound_box]
    low = [min(p[i] for p in points) for i in range(3)]
    high = [max(p[i] for p in points) for i in range(3)]
    os.environ["BOX"] = f"{low[0]} {low[1]} {high[0]} {high[1]} {high[2]}"
    os.environ["MACHINE"] = machine
    mx, my = (low[0] + high[0]) / 2, (low[1] + high[1]) / 2
    reach = max((high[0] - low[0]) * 1.45, (high[1] - low[1]) * 1.45, high[2] * 2.2)
    on = (mx, my, high[2] * .85)
    eye = (mx - reach * .92, my - reach * 1.02, high[2] * .85 + reach * .55)
    plain_fetch, plain_surface = make.fetch, make.surface
    make.surface = lambda m, name, metres: material(name) if name in FLAT else plain_surface(m, name, metres)
    for tier in (2, 3, 4, 5):
        os.environ["TIER"] = str(tier)
        sys.modules.pop("power.grow", None)
        make.build(out, "power/grow")

        def fetch(where, names, swap=SWAP[tier]):
            found = plain_fetch(where, names)
            for thing in found[:len(things)]:          # the added parts choose their own
                if thing.type != "MESH":
                    continue
                for slot in thing.material_slots:
                    old = slot.material.name.split(".")[0] if slot.material else ""
                    if old in swap:
                        slot.material = material(swap[old])
            for name in FLAT:
                material(name)
            return found
        make.fetch = fetch
        make.look(out, str(pictures / f"{machine}_tier{tier}.jpg"), areas + ["power/grow"],
                  eye, on, 35, (640, 520), False, 12, False, 0, 0)
        make.fetch = plain_fetch


main()
