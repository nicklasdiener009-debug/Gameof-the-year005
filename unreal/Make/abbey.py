"""The models of the Sunken Abbey: /Game/Made/Abbey. FFBlocks draws them where abbey.ffmodels beside the map says.

The files are not in git. world/abbey/gamemodels.py makes them; they go into unreal/Data/Made/abbey/
(abbey.ffmodels and meshes/*.glb). Without them nothing is made and the abbey stands in plain boxes.
Runs after brook, whose scans of stone and timber the models wear.
"""
import json
import os
import re

import unreal

import brook
import land_numbers as numbers
from common import ASSETS, PROJECT, bring, fail, fresh, save
from graph import Graph

TO = "/Game/Made/Abbey"
FROM = os.path.join(PROJECT, "Data/Made/abbey")


def plain(name, kind, colour):
    """A metal, or something that glows: one colour all over."""
    g = Graph(name, TO)
    for use in ("used_with_instanced_static_meshes", "used_with_nanite"):
        g.owner.set_editor_property(use, True)
    flat = g.node("Constant3Vector", constant=unreal.LinearColor(*colour, 1))
    if kind == "metal":
        g.end(flat, "BASE_COLOR")
        g.end(g.node("Constant", r=1), "METALLIC")
        g.end(g.node("Constant", r=.45), "ROUGHNESS")
    else:
        g.end(flat, "EMISSIVE_COLOR")
    return g.done()


def make():
    if not os.path.exists(FROM + "/abbey.ffmodels"):
        unreal.log("Abbey: no models in Data/Made/abbey, so it stays in plain boxes")
        return
    with open(FROM + "/abbey.ffmodels", encoding="utf-8") as file:
        names = json.load(file)["meshes"]
    with open(brook.FROM + "/brook.json", encoding="utf-8") as file:
        about = json.load(file)
    fresh(TO)
    scans = {"stone": brook.pictures(about["stone"]), "timber": brook.pictures(about["bark"]["Bark"])}
    metres = {"stone": 2.4, "timber": 1.6}
    looks = {}

    def look(slot):
        # Blender numbers copies of a material (oak.001), and the import may write the point as _.
        name = re.sub(r"[._]\d+$", "", str(slot))
        if name not in looks:
            kind, colour = numbers.ABBEY.get(name) or fail(f"the abbey has a material without a look: {slot}")
            looks[name] = (brook.box_look("M_" + name, scans[kind], metres[kind], colour, TO) if kind in scans
                           else plain("M_" + name, kind, colour))
        return looks[name]

    for name in names:
        inside = f"{TO}/_in/{name}"
        bring(f"{FROM}/meshes/{name}.glb", inside)
        meshes = [path for path in ASSETS.list_assets(inside, recursive=True)
                  if isinstance(ASSETS.load_asset(path), unreal.StaticMesh)]
        if len(meshes) != 1:
            fail(f"{name}.glb gave {len(meshes)} meshes")
        ASSETS.rename_asset(meshes[0].split(".")[0], f"{TO}/Meshes/{name}") or fail(f"{name} can't be moved")
        mesh = ASSETS.load_asset(f"{TO}/Meshes/{name}")
        for i, slot in enumerate(mesh.get_editor_property("static_materials")):
            mesh.set_material(i, look(slot.get_editor_property("imported_material_slot_name")))
        nanite = mesh.get_editor_property("nanite_settings")
        nanite.set_editor_property("enabled", True)
        unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem).set_nanite_settings(mesh, nanite, True)
    # What came with the files is not used.
    ASSETS.delete_directory(TO + "/_in")
    save()
    unreal.log(f"Abbey: {len(names)} shapes, {len(looks)} materials")
