"""The forge yard's models and materials, and the level it stands in. Runs inside Unreal's editor."""
import json
import os

import unreal

import style
from common import ASSETS, MODELS, PROJECT, fail, fresh, models, picture, save, variant
from graph import Graph

FOLDER = "/Game/Made/Yard"
HERE = os.path.dirname(os.path.abspath(__file__))
# Painted surfaces: the picture they start from, and the entry in looks.json that gives colour and metal.
# The models carry their own colours at half strength, because those run to twice full.
PAINTED = {"wood": ("wood", None), "stone": ("stone", None), "plaster": ("plaster", None), "cloth": ("cloth", None),
           "leather": ("leather", None), "iron": ("iron", "iron"), "steel": ("iron", "steel"), "brass": ("iron", "brass")}
BANNERS = ("ban0", "ban1", "ban2")

NOISE = """
#define FF_HASH(q) frac(sin(dot(q, float2(127.1, 311.7))) * 43758.5453)
#define FF_NOISE(q) lerp(lerp(FF_HASH(floor(q)), FF_HASH(floor(q) + float2(1, 0)), smoothstep(0, 1, frac(q).x)), lerp(FF_HASH(floor(q) + float2(0, 1)), FF_HASH(floor(q) + 1.0), smoothstep(0, 1, frac(q).x)), smoothstep(0, 1, frac(q).y))
"""
# Long soft streaks that run with the water. Along and Across are directions in the world.
WATER = NOISE + """
float2 P = float2(dot(WP, Across.xyz) * 0.022, dot(WP, Along.xyz) * 0.0045 - Time * Speed);
float2 Q = P * float2(2.3, 1.9) + 7.0;
float A = 0.65 * FF_NOISE(P) + 0.35 * FF_NOISE(Q);
float2 PX = P + float2(0.12, 0.0), QX = PX * float2(2.3, 1.9) + 7.0;
float2 PY = P + float2(0.0, 0.12), QY = PY * float2(2.3, 1.9) + 7.0;
float AX = 0.65 * FF_NOISE(PX) + 0.35 * FF_NOISE(QX), AY = 0.65 * FF_NOISE(PY) + 0.35 * FF_NOISE(QY);
Turned = normalize(N + (Across.xyz * (A - AX) + Along.xyz * (A - AY)) * 0.9);
float Streak = smoothstep(0.52, 0.80, A) * Foamy;
Rough = lerp(0.08, 0.55, Streak);
return lerp(float3(0.010, 0.030, 0.034), float3(0.42, 0.50, 0.52), Streak);
"""
# Hot iron and embers: brighter where it is hottest, and never quite still.
GLOW = NOISE + """
float2 P = float2(WP.x + WP.z * 0.7, WP.y - WP.z * 0.7) * 0.09;
float A = 0.6 * FF_NOISE(P + Time * 0.13) + 0.4 * FF_NOISE(P * 2.7 - Time * 0.21);
return lerp(float3(1.5, 0.13, 0.01), float3(7.0, 2.3, 0.45), smoothstep(0.15, 0.85, A));
"""


def painted():
    parent = ASSETS.load_asset(style.TO + "/M_Painted") or fail("the painted look has to be made first")
    looks = style.unreal_style.LOOKS
    made = {}
    for name, (tone, look) in PAINTED.items():
        tint = looks["colours"][look][1] if look in ("steel", "brass") else (1.0, 1.0, 1.0)
        pictures = {slot: ASSETS.load_asset(f"{style.TO}/tex/T_{tone}_{end}") for slot, end in (("Tone", "a"), ("Bump", "n"), ("ORM", "o"))}
        numbers = {"Edges": 1.0, "Metal": looks["metal"].get(look, 0.0), "Rough": looks["rough"].get(look, 1.0)}
        made[name] = variant("MI_" + name, FOLDER, parent, numbers, {"Tint": (*(2.0 * v for v in tint), 1.0)}, pictures)
    return made


def water():
    g = Graph("M_Water", FOLDER)
    g.owner.set_editor_property("tangent_space_normal", False)
    g.owner.set_editor_property("two_sided", True)
    # Graph gives further outputs of one number only, so the normal gets a node of its own.
    ins = {"WP": g.node("WorldPosition"), "N": g.node("VertexNormalWS"), "Time": g.node("Time"),
           "Along": g.vector("Along", (-1.0, 0.0, 0.0)), "Across": g.vector("Across", (0.0, 1.0, 0.0)),
           "Speed": g.scalar("Speed", 0.6), "Foamy": g.scalar("Foamy", 0.45)}
    colour = g.code(WATER.replace("Turned = ", "float3 Turned = "), ins, ("Rough",), "water")
    g.end(colour, "BASE_COLOR")
    g.end((colour, "Rough"), "ROUGHNESS")
    g.end(g.code(WATER.replace("Turned = ", "return ").replace("Rough = ", "float Rough = "), ins, (), "ripples"), "NORMAL")
    parent = g.done()
    return {"water": variant("MI_water", FOLDER, parent),
            "fall": variant("MI_fall", FOLDER, parent, {"Speed": 1.6, "Foamy": 1.0}, {"Along": (0.0, 0.0, -1.0, 0.0)})}


def glow():
    g = Graph("M_Glow", FOLDER)
    g.owner.set_editor_property("used_with_instanced_static_meshes", True)
    g.end(g.code(GLOW, {"WP": g.node("WorldPosition"), "Time": g.node("Time")}, (), "glow"), "EMISSIVE_COLOR")
    g.end(g.node("Constant3Vector", constant=unreal.LinearColor(0.02, 0.01, 0.01)), "BASE_COLOR")
    g.end(g.node("Constant", r=0.9), "ROUGHNESS")
    return g.done()


def void():
    g = Graph("M_Void", FOLDER)
    g.end(g.node("Constant3Vector", constant=unreal.LinearColor(0.004, 0.004, 0.005)), "BASE_COLOR")
    g.end(g.node("Constant", r=1.0), "ROUGHNESS")
    return g.done()


def banners():
    g = Graph("M_Banner", FOLDER)
    g.owner.set_editor_property("two_sided", True)
    pictures = {b: picture(f"{MODELS}/yard/{b}.png", FOLDER + "/Pictures") for b in BANNERS}
    g.end((g.node("TextureSampleParameter2D", parameter_name="Colour", texture=pictures["ban0"]), "RGB"), "BASE_COLOR")
    g.end(g.node("Constant", r=0.95), "ROUGHNESS")
    parent = g.done()
    return {b: variant("MI_" + b, FOLDER, parent, pictures={"Colour": pictures[b]}) for b in BANNERS}


def puffs(name, flame):
    """Fire and smoke with the shader code of the factory. How large is told by each one in the yard."""
    code = {}
    for part in ("puffs", "puff_colour"):
        with open(f"{HERE}/factory_parts/{part}.hlsl", encoding="utf-8") as file:
            code[part] = file.read()
    g = Graph(name, FOLDER)
    g.owner.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    g.owner.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    g.owner.set_editor_property("two_sided", True)
    on = g.node("Constant", r=1.0 if flame else 0.0)
    corner = g.mask(g.code("return float3(UV * 2.0 - 1.0, 0.0);", {"UV": g.coordinate(0)}, (), "corner"), "rg")
    own = g.mask(g.coordinate(1), "r")
    rise = g.code(code["puffs"], {"Corner": corner, "Own": own, "Time": g.node("Time"), "Flame": on,
                                  "I": g.node("Constant4Vector", constant=unreal.LinearColor(0, 0, 0, -1))},
                  ("Old", "Fade", "Spark"), "puffs")
    size = g.scalar("Size", 1.0, use_custom_primitive_data=True, primitive_data_index=0)
    here = g.node("LocalPosition", included_offsets=unreal.PositionIncludedOffsets.EXCLUDE_OFFSETS,
                  local_origin=unreal.LocalPositionOrigin.INSTANCE)
    g.end(g.of("Subtract", g.of("Multiply", rise, size), here), "WORLD_POSITION_OFFSET")
    colour = g.code(code["puff_colour"], {"Corner": corner, "Own": own, "Flame": on, **{
        pin: g.of("VertexInterpolator", (rise, pin)) for pin in ("Old", "Fade", "Spark")}}, ("Cover",), "puff colour")
    g.end(colour, "EMISSIVE_COLOR")
    g.end((colour, "Cover"), "OPACITY")
    return g.done()


def level():
    """Empty: the game itself puts the yard, sky and player there (Config/DefaultGame.ini)."""
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ASSETS.make_directory("/Game/Made/Maps")
    if not ASSETS.does_asset_exist("/Game/Made/Maps/Yard"):
        levels.new_level("/Game/Made/Maps/Yard") or fail("the level can't be made")
        levels.save_current_level()


def settle(name, mesh):
    """The second and third coordinates hold distances to edges: Unreal must leave them as they are."""
    meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    settings = meshes.get_lod_build_settings(mesh, 0)
    settings.set_editor_property("generate_lightmap_u_vs", False)
    settings.set_editor_property("recompute_normals", False)
    meshes.set_lod_build_settings(mesh, 0, settings)
    # The import turns Nanite on, which can't draw anything see-through.
    nanite = mesh.get_editor_property("nanite_settings")
    nanite.set_editor_property("enabled", not name.startswith("fx_"))
    meshes.set_nanite_settings(mesh, nanite, True)
    if meshes.get_num_uv_channels(mesh, 0) != 3:
        fail(f"{name}: {meshes.get_num_uv_channels(mesh, 0)} sets of coordinates instead of 3")


def make():
    fresh(FOLDER)
    looks = {**painted(), **water(), **banners(), "glow": glow(), "void": void(),
             "fire": puffs("M_Fire", True), "smoke": puffs("M_Smoke", False)}
    found = models(os.path.join(MODELS, "yard.glb"), FOLDER)
    for name, mesh in found.items():
        settle(name, mesh)
        for i, slot in enumerate(mesh.get_editor_property("static_materials")):
            wanted = str(slot.get_editor_property("material_slot_name"))
            mesh.set_material(i, looks.get(wanted) or fail(f"{name}: no material called {wanted}"))
    with open(os.path.join(PROJECT, "Data/Made/yard.json"), encoding="utf-8") as file:
        missing = {part["name"] for part in json.load(file)["parts"]} - found.keys()
    if missing:
        fail(f"models that did not arrive: {sorted(missing)}")
    level()
    save()
