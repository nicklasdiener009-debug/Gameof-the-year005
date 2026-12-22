"""The forge yard's models and materials, and the level it stands in. Runs inside Unreal's editor."""
import json
import os

import unreal

from common import ASSETS, MATERIALS, MODELS, PROJECT, ends, fail, fresh, link, material, models, node, picture, save, variant

FOLDER = "/Game/Made/Yard"
WORN = ("wood", "stone", "iron", "plaster", "leather")
# Colour, roughness and how metallic, for what has no picture of its own.
PLAIN = {
    "steel": ((0.62, 0.63, 0.66), 0.42, 1.0),
    "brass": ((0.68, 0.40, 0.15), 0.50, 1.0),
    "void": ((0.004, 0.004, 0.005), 1.0, 0.0),
    "cloth": ((0.22, 0.02, 0.02), 0.95, 0.0),
    "water": ((0.02, 0.05, 0.06), 0.06, 0.0),
    "fall": ((0.45, 0.55, 0.60), 0.25, 0.0),
}


def worn(pictures):
    """Painted surface with wear in the colours of the model, which run to twice full."""
    made = material("M_Worn", FOLDER)
    colour = node(made, "TextureSampleParameter2D", -900, -300, parameter_name="Colour", texture=pictures["stone_a"])
    relief = node(made, "TextureSampleParameter2D", -900, 0, parameter_name="Relief", texture=pictures["stone_n"],
                  sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    rest = node(made, "TextureSampleParameter2D", -900, 300, parameter_name="Rest", texture=pictures["stone_o"],
                sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS)
    wear = node(made, "VertexColor", -900, -550)
    twice = node(made, "Multiply", -650, -500, const_b=2.0)
    both = node(made, "Multiply", -400, -400)
    link(wear, "", twice, "A")
    link(colour, "RGB", both, "A")
    link(twice, "", both, "B")
    ends(both, "", "BASE_COLOR")
    ends(relief, "RGB", "NORMAL")
    ends(rest, "R", "AMBIENT_OCCLUSION")
    ends(rest, "G", "ROUGHNESS")
    ends(rest, "B", "METALLIC")
    MATERIALS.recompile_material(made)
    return made


def plain():
    made = material("M_Plain", FOLDER)
    ends(node(made, "VectorParameter", -400, -200, parameter_name="Colour"), "", "BASE_COLOR")
    ends(node(made, "ScalarParameter", -400, 50, parameter_name="Roughness", default_value=0.5), "", "ROUGHNESS")
    ends(node(made, "ScalarParameter", -400, 200, parameter_name="Metallic"), "", "METALLIC")
    MATERIALS.recompile_material(made)
    return made


def banner(pictures):
    made = material("M_Banner", FOLDER)
    made.set_editor_property("two_sided", True)
    ends(node(made, "TextureSampleParameter2D", -400, -200, parameter_name="Colour", texture=pictures["ban0"]), "RGB", "BASE_COLOR")
    ends(node(made, "Constant", -400, 100, r=0.95), "", "ROUGHNESS")
    MATERIALS.recompile_material(made)
    return made


def glow():
    made = material("M_Glow", FOLDER)
    ends(node(made, "Constant3Vector", -400, 0, constant=unreal.LinearColor(9.0, 2.6, 0.5)), "", "EMISSIVE_COLOR")
    ends(node(made, "Constant3Vector", -400, 200, constant=unreal.LinearColor(0.02, 0.01, 0.01)), "", "BASE_COLOR")
    MATERIALS.recompile_material(made)
    return made


def materials():
    folder = os.path.join(MODELS, "yard")
    kinds = {"a": "colour", "n": "normal", "o": "data"}
    pictures = {f"{m}_{k}": picture(f"{folder}/{m}_{k}.png", FOLDER + "/Pictures", kind) for m in WORN for k, kind in kinds.items()}
    pictures.update({b: picture(f"{folder}/{b}.png", FOLDER + "/Pictures") for b in ("ban0", "ban1", "ban2")})
    parent = worn(pictures)
    made = {m: variant("MI_" + m, FOLDER, parent, pictures={"Colour": pictures[m + "_a"], "Relief": pictures[m + "_n"], "Rest": pictures[m + "_o"]}) for m in WORN}
    parent = plain()
    for name, (colour, rough, metal) in PLAIN.items():
        made[name] = variant("MI_" + name, FOLDER, parent, {"Roughness": rough, "Metallic": metal}, {"Colour": (*colour, 1.0)})
    parent = banner(pictures)
    made.update({b: variant("MI_" + b, FOLDER, parent, pictures={"Colour": pictures[b]}) for b in ("ban0", "ban1", "ban2")})
    made["glow"] = glow()
    return made


def level():
    """Empty: the game itself puts the yard, sky and player there (Config/DefaultGame.ini)."""
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ASSETS.make_directory("/Game/Made/Maps")
    if not ASSETS.does_asset_exist("/Game/Made/Maps/Yard"):
        levels.new_level("/Game/Made/Maps/Yard") or fail("the level can't be made")
        levels.save_current_level()


def make():
    fresh(FOLDER)
    looks = materials()
    found = models(os.path.join(MODELS, "yard.glb"), FOLDER)
    for name, mesh in found.items():
        for i, slot in enumerate(mesh.get_editor_property("static_materials")):
            wanted = str(slot.get_editor_property("material_slot_name"))
            mesh.set_material(i, looks.get(wanted) or fail(f"{name}: no material called {wanted}"))
    with open(os.path.join(PROJECT, "Data/Made/yard.json"), encoding="utf-8") as file:
        missing = {part["name"] for part in json.load(file)["parts"]} - found.keys()
    if missing:
        fail(f"models that did not arrive: {sorted(missing)}")
    level()
    save()
