"""Brings the models of Make/stage.py into Unreal, only to look at them. See `look` in unreal/make.py."""
import glob
import json
import os

import unreal

import layers
import style
from common import ASSETS, PROJECT, fail, fresh, models, picture, save, variant
from graph import Graph

FOLDER = "/Game/Made/Look"
FROM = os.path.join(PROJECT, "Data/Made/stage")
KINDS = {"colour": "colour", "normal": "normal", "orm": "data", "glow": "colour"}


def anything():
    """Any picture of the right kind: every variant sets its own."""
    start = {k: ASSETS.load_asset(f"{style.TO}/tex/T_plaster_{e}") for k, e in (("colour", "a"), ("normal", "n"), ("orm", "o"))}
    return {**start, "glow": start["colour"]}


def pictured():
    """For models that come with their own pictures: colour times vertex colour, relief, and glow."""
    g = Graph("M_Pictured", FOLDER)
    g.owner.set_editor_property("used_with_nanite", True)
    kinds = unreal.MaterialSamplerType
    start = anything()
    colour = g.node("TextureSampleParameter2D", parameter_name="colour", texture=start["colour"], sampler_type=kinds.SAMPLERTYPE_COLOR)
    relief = g.node("TextureSampleParameter2D", parameter_name="normal", texture=start["normal"], sampler_type=kinds.SAMPLERTYPE_NORMAL)
    orm = g.node("TextureSampleParameter2D", parameter_name="orm", texture=start["orm"], sampler_type=kinds.SAMPLERTYPE_MASKS)
    shine = g.node("TextureSampleParameter2D", parameter_name="glow", texture=start["glow"], sampler_type=kinds.SAMPLERTYPE_COLOR)
    g.end(g.of("Multiply", (colour, "RGB"), g.node("VertexColor")), "BASE_COLOR")
    g.end((relief, "RGB"), "NORMAL")
    for pin, end in (("R", "AMBIENT_OCCLUSION"), ("G", "ROUGHNESS"), ("B", "METALLIC")):
        g.end((orm, pin), end)
    g.end(g.of("Multiply", (shine, "RGB"), g.scalar("Glow", 0.0)), "EMISSIVE_COLOR")
    return g.done()


def surfaces(wanted):
    """{name: material} for the names that we know; the others keep what came with the model."""
    made, parent = {}, None
    with open(FROM + "/stage.json", encoding="utf-8") as file:
        shine = json.load(file)["glow"]
    nothing = {"colour": ASSETS.load_asset("/Engine/EngineResources/Black"), "normal": ASSETS.load_asset("/Engine/EngineMaterials/DefaultNormal")}
    # With `layers` in the job, the vertex colours are traces of use and not a tint: see layers.py.
    file = FROM + "/layers.json"
    used = json.load(open(file, encoding="utf-8")) if os.path.exists(file) else None
    for name in sorted(wanted):
        files = {kind: f"{FROM}/{name}_{kind}.png" for kind in KINDS}
        files = {kind: file for kind, file in files.items() if os.path.exists(file)}
        if files:
            parent = parent or (pictured() if used is None else layers.build("M_Layers", FOLDER, anything()))
            got = {**nothing, **{kind: picture(file, FOLDER + "/Pictures", KINDS[kind]) for kind, file in files.items()}}
            numbers, colours = layers.values((used or {}).get(name, {}))
            glow = shine.get(name, 3.0) if "glow" in files else 0.0
            made[name] = variant("MI_" + name, FOLDER, parent, {"Glow": glow, **numbers}, colours, got)
        elif ASSETS.does_asset_exist(f"{style.TO}/MI_{name}"):
            made[name] = ASSETS.load_asset(f"{style.TO}/MI_{name}")
    return made


def make():
    fresh(FOLDER)
    meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    found = {}
    for file in sorted(glob.glob(FROM + "/*.glb")):
        for name, mesh in models(file, FOLDER, keep=True).items():
            found[name] = mesh
    slots = {name: [str(s.get_editor_property("material_slot_name")) for s in mesh.get_editor_property("static_materials")]
             for name, mesh in found.items()}
    looks = surfaces({slot for own in slots.values() for slot in own})
    worn = {}
    for name, mesh in found.items():
        settings = meshes.get_lod_build_settings(mesh, 0)
        settings.set_editor_property("generate_lightmap_u_vs", False)
        settings.set_editor_property("recompute_normals", False)
        meshes.set_lod_build_settings(mesh, 0, settings)
        # Every triangle as it is in the file. The import turns Nanite on by itself, and with it the pictures of the
        # hearth showed plates without corners and gaps that the model does not have. The factory goes without it too.
        nanite = mesh.get_editor_property("nanite_settings")
        nanite.set_editor_property("enabled", False)
        meshes.set_nanite_settings(mesh, nanite, True)
        # The second and third coordinates hold distances to edges, where a model has them.
        edges = meshes.get_num_uv_channels(mesh, 0) == 3
        for i, slot in enumerate(slots[name]):
            look = looks.get(slot)
            if look and edges and look.get_path_name().startswith(style.TO):
                look = worn.setdefault(slot, None) or variant("MI_worn_" + slot, FOLDER, look, {"Edges": 1.0})
                worn[slot] = look
            if look:
                mesh.set_material(i, look)
        unreal.log(f"Look: {name}, {mesh.get_num_triangles(0)} triangles, edges {edges}, "
                   + ", ".join(f"{s}: {'ours' if s in looks else 'its own'}" for s in slots[name]))
    if not found:
        fail("nothing to look at")
    save()
