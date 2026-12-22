"""The fighters in Unreal: two suits of armour on their skeletons, the sword, and what they are made of.

Runs in the editor. The files come from fighter_files.py; the module FFCombat draws with the result.
"""
import os

import unreal

from common import ASSETS, MODELS, bring, fail, fresh, picture, save, variant
from graph import Graph

FOLDER = "/Game/Made/Fighters"
FROM = os.path.join(MODELS, "fighters")
SUITS = ("plate", "leather")

# Traces of use. Vertex colour: red a rubbed edge, green soot and shade, blue differs from piece to piece. Texture places are metres.
WORN = """
float stroke = (W.b - 0.45) * 0.5 + (W.g - 0.5) * 0.5;
float e = smoothstep(0.56, 0.66, V.r * Edge + stroke * 0.55);
float band = smoothstep(0.20, 0.62, V.r * Edge + stroke * 0.45);
float s = W.r * Scratch * smoothstep(0.35, 0.6, W2.g + V.r * 0.4);
float c = saturate(smoothstep(0.16, 0.80, V.g * 1.35 + stroke * 0.55 + (W2.g - 0.5) * 0.35) * Dirt);
float3 t = lerp(float3(1.0, 1.0, 1.0), A / float3(0.32, 0.27, 0.24), TexMix);
float g = lerp(1.0, M, Gaps);
float3 col = Base * t * (1.0 + stroke * 0.5) * (0.75 + 0.5 * W2.g) * (0.88 + 0.24 * V.b);
col = lerp(col, lerp(col * 1.9, WornColour, 0.30), band * 0.45);
col = lerp(col, WornColour * (0.45 + 0.75 * W.b + 0.25 * W.g), saturate(e + s * 0.7));
float r = smoothstep(0.70, 0.92, W2.g * 0.75 + W.g * 0.35 + V.g * 0.30) * Rust * (1.0 - e);
col = lerp(col, float3(0.115, 0.055, 0.030) * (0.7 + 0.7 * W.g), r * 0.8);
col = lerp(col, float3(0.05, 0.04, 0.035) * (0.7 + 0.8 * W.b), c * 0.88);
col *= lerp(1.0, 0.10 + 1.05 * g, Gaps);
Metal = lerp(Metallic, WornMetal, saturate(e + s * 0.5)) * (1.0 - c * 0.75) * (1.0 - r * 0.8) * lerp(1.0, step(0.12, g), Gaps);
Rough = clamp(Roughness + stroke * 0.35 + c * 0.45 + r * 0.4 - e * 0.08, 0.2, 1.0);
Shade = 1.0 - V.g * 0.55;
return col;
"""
# Cloth: weave, faded folds, a dirty hem that is torn away in places.
CLOTH = """
float st = (W.g - 0.5) * 0.5 + (W.b - 0.45) * 0.5;
float3 col = lerp(Base, C, CrestOn) * (0.82 + 0.32 * A.r) * (1.0 + st * 0.7);
float grey = dot(col, float3(0.33, 0.33, 0.33));
col = lerp(col, grey * float3(1.25, 1.12, 0.95), 0.06 + 0.16 * W2.g);
float hem = smoothstep(0.45, 1.0, V.r);
float d = saturate(V.g * 0.55 + hem * (0.45 + 0.6 * W.g) + smoothstep(0.55, 1.0, W2.g) * 0.08);
Whole = 1.0 - step(0.80 + 0.17 * W.b, V.r) * step(0.42, W.g) * Fray;
return lerp(col, float3(0.045, 0.034, 0.026) * (0.7 + 0.8 * W.b), d * 0.85);
"""
NUMBERS = {"Metallic": 1.0, "WornMetal": 1.0, "Roughness": 0.4, "Edge": 1.0, "Dirt": 1.0, "Scratch": 1.0, "TexMix": 0.0,
           "Gaps": 0.0, "Rust": 0.0, "Tile": 3.0}
STEEL, BRASS = (0.74, 0.72, 0.67), (0.95, 0.74, 0.40)
SKIN = {"Metallic": 0.0, "WornMetal": 0.0, "Scratch": 0.0, "Edge": 0.0, "Dirt": 0.2}
# material in the model: (numbers, base, worn colour, pictures that differ)
KINDS = {
    "plate": ({"Metallic": 0.95, "Roughness": 0.38, "Tile": 2.2, "Rust": 0.5}, (0.36, 0.37, 0.39), STEEL, {}),
    "trim": ({"Metallic": 0.9, "Roughness": 0.34, "Edge": 0.8, "Dirt": 0.8, "Scratch": 0.7}, (0.52, 0.33, 0.12), BRASS, {}),
    "gear": ({"Roughness": 0.36, "Edge": 0.8}, (0.46, 0.30, 0.12), BRASS, {}),
    "stud": ({"Roughness": 0.42}, (0.34, 0.33, 0.32), STEEL, {}),
    "mail": ({"Roughness": 0.42, "Gaps": 1.0, "Tile": 28.0, "Edge": 0.3, "Dirt": 0.75, "Scratch": 0.0, "Rust": 0.4}, (0.46, 0.46, 0.47),
             (0.7, 0.7, 0.7), {"Relief": "mail_n", "Holes": "mail_m"}),
    "hide": ({"Metallic": 0.0, "WornMetal": 0.0, "Roughness": 0.56, "TexMix": 0.55, "Tile": 4.5, "Scratch": 0.5, "Edge": 0.9}, (0.17, 0.080, 0.036),
             (0.42, 0.25, 0.13), {"Relief": "hide_n", "Colour": "hide_a"}),
    "strap": ({"Metallic": 0.0, "WornMetal": 0.0, "Roughness": 0.55, "TexMix": 0.4, "Tile": 7.0, "Scratch": 0.4, "Edge": 0.8}, (0.085, 0.040, 0.020),
              (0.30, 0.17, 0.09), {"Relief": "hide_n", "Colour": "hide_a"}),
    "glove": ({"Metallic": 0.0, "WornMetal": 0.0, "Roughness": 0.7, "Tile": 8.0, "Scratch": 0.3, "Edge": 0.5}, (0.080, 0.042, 0.024),
              (0.22, 0.13, 0.07), {"Relief": "hide_n"}),
    "skin": ({**SKIN, "Roughness": 0.55}, (0.42, 0.25, 0.17), (0.5, 0.3, 0.2), {"Relief": "flat"}),
    "eye": ({**SKIN, "Roughness": 0.25}, (0.10, 0.08, 0.06), (0.1, 0.1, 0.1), {"Relief": "flat"}),
    "void": ({**SKIN, "Roughness": 1.0}, (0.004, 0.004, 0.005), (0.0, 0.0, 0.0), {"Relief": "flat"}),
    # the sword
    "steel": ({"Roughness": 0.28, "Edge": 0.0, "Scratch": 0.3, "Dirt": 0.2}, (0.56, 0.57, 0.58), STEEL, {}),
    "edge": ({"Roughness": 0.20, "Edge": 0.0, "Scratch": 0.2, "Dirt": 0.0}, (0.70, 0.71, 0.72), STEEL, {}),
    "fitting": ({"Roughness": 0.36, "Edge": 0.0, "Dirt": 0.4}, (0.40, 0.27, 0.12), BRASS, {}),
    "grip": ({"Metallic": 0.0, "WornMetal": 0.0, "Roughness": 0.65, "Edge": 0.0, "Scratch": 0.0}, (0.060, 0.030, 0.018), (0.2, 0.1, 0.06), {"Relief": "hide_n"}),
    "wire": ({"Roughness": 0.35, "Edge": 0.0, "Scratch": 0.0}, (0.45, 0.36, 0.20), BRASS, {}),
}
# cloth: colour, how much of the crest is seen, torn hem
CLOTHS = {"cloth": ((1.0, 1.0, 1.0), 1.0, 1.0), "cloak": ((0.05, 0.085, 0.13), 0.0, 1.0), "linen": ((0.20, 0.155, 0.10), 0.0, 0.0),
          "padding": ((0.075, 0.064, 0.054), 0.0, 0.0), "scarf": ((0.13, 0.045, 0.035), 0.0, 0.0)}
CRESTS = {"plate": "crest1", "leather": "crest0"}


def pictures():
    kinds = {"wear": "data", "mail_m": "data", "weave_a": "data", "block_r": "data", "cobble_r": "data", "block_n": "normal", "cobble_n": "normal", "dent_n": "normal", "hide_n": "normal", "mail_n": "normal", "weave_n": "normal"}
    names = [os.path.splitext(f)[0] for f in sorted(os.listdir(FROM)) if f.endswith((".png", ".jpg"))]
    return {name: picture(os.path.join(FROM, name + (".png" if os.path.exists(os.path.join(FROM, name + ".png")) else ".jpg")), FOLDER + "/Pictures", kinds.get(name, "colour")) for name in names}


def scan(g, slot, texture, kind, at):
    made = g.node("TextureSampleParameter2D", parameter_name=slot, texture=texture,
                  sampler_type=getattr(unreal.MaterialSamplerType, "SAMPLERTYPE_" + kind))
    g.link(at, made, "UVs")
    return made


def surface(name, tex, cloth):
    g = Graph(name, FOLDER)
    g.owner.set_editor_property("used_with_skeletal_mesh", True)
    g.owner.set_editor_property("used_with_nanite", not cloth)
    g.owner.set_editor_property("two_sided", True)
    place, marks = g.coordinate(0), g.node("VertexColor")
    metres = g.of("Multiply", place, g.node("Constant2Vector", r=0.32, g=0.87)) if cloth else place
    metres = g.of("LinearInterpolate", place, metres, g.scalar("CrestOn", 0.0)) if cloth else place
    fine = g.of("Multiply", metres, g.scalar("Tile", 4.6 if cloth else 3.0))
    near = scan(g, "Wear", tex["wear"], "MASKS", g.of("Multiply", metres, g.node("Constant", r=2.3 if cloth else 4.6)))
    far = scan(g, "WearFar", tex["wear"], "MASKS", g.of("Multiply", metres, g.node("Constant", r=0.9 if cloth else 2.1)))
    relief = scan(g, "Relief", tex["weave_n" if cloth else "dent_n"], "NORMAL", fine)
    ins = {"W": (near, "RGB"), "W2": (far, "RGB"), "V": marks, "Base": g.vector("Base", (0.5, 0.5, 0.5))}
    if cloth:
        ins.update(A=(scan(g, "Weave", tex["weave_a"], "MASKS", fine), "RGB"), C=(scan(g, "Crest", tex["crest0"], "COLOR", place), "RGB"),
                   CrestOn=g.scalar("CrestOn", 0.0), Fray=g.scalar("Fray", 0.0))
        g.owner.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        made = g.code(CLOTH, ins, ("Whole",), "Worn cloth")
        g.end((made, "Whole"), "OPACITY_MASK")
        g.end(g.node("Constant", r=0.93), "ROUGHNESS")
        g.end(g.node("Constant", r=0.25), "SPECULAR")
    else:
        ins.update(A=(scan(g, "Colour", tex["hide_a"], "COLOR", fine), "RGB"), M=(scan(g, "Holes", tex["mail_m"], "MASKS", fine), "R"),
                   WornColour=g.vector("WornColour", STEEL), **{k: g.scalar(k, v) for k, v in NUMBERS.items() if k != "Tile"})
        made = g.code(WORN, ins, ("Metal", "Rough", "Shade"), "Worn")
        for pin, end in (("Metal", "METALLIC"), ("Rough", "ROUGHNESS"), ("Shade", "AMBIENT_OCCLUSION")):
            g.end((made, pin), end)
    g.end(made, "BASE_COLOR")
    g.end((relief, "RGB"), "NORMAL")
    return g.done()


def ground():
    """Trodden earth from the shared look, by its place in the world."""
    g = Graph("M_Ground", FOLDER)
    spot = g.of("Divide", g.mask(g.node("WorldPosition"), "rg"), g.node("Constant", r=300.0))
    kinds = {"a": ("COLOR", "BASE_COLOR"), "n": ("NORMAL", "NORMAL"), "o": ("MASKS", None)}
    for letter, (kind, end) in kinds.items():
        texture = ASSETS.load_asset(f"/Game/Made/Style/tex/T_ground_{letter}") or fail("the look comes first: style")
        made = scan(g, "ground_" + letter, texture, kind, spot)
        if end:
            g.end((made, "RGB"), end)
        else:
            g.end((made, "R"), "AMBIENT_OCCLUSION")
            g.end((made, "G"), "ROUGHNESS")
    return g.done()


# Old stone, dark and damp towards the ground. A large pattern keeps the picture from being seen again and again.
STONE = """
float3 soot = lerp(float3(0.42, 0.40, 0.38), float3(1.0, 0.97, 0.92), smoothstep(0.25, 0.75, W.g * 0.6 + W2.b * 0.55));
float low = saturate(1.0 - Height / 120.0) * Damp;
float3 col = C * soot * Dark * lerp(1.0, 0.55, low);
Rough = clamp(R * lerp(0.95, 0.62, low) + (W.g - 0.5) * 0.15, 0.25, 1.0);
return col;
"""


def stone(tex):
    g = Graph("M_Stone", FOLDER)
    g.owner.set_editor_property("used_with_nanite", True)
    place, world = g.coordinate(0), g.node("WorldPosition")
    far = g.of("Divide", g.of("Add", g.mask(world, "rg"), g.mask(world, "gb")), g.node("Constant", r=430.0))
    near = scan(g, "Wear", tex["wear"], "MASKS", far)
    wide = scan(g, "WearFar", tex["wear"], "MASKS", g.of("Multiply", far, g.node("Constant", r=0.31)))
    made = g.code(STONE, {"C": (scan(g, "Colour", tex["block_d"], "COLOR", place), "RGB"), "R": (scan(g, "Rougher", tex["block_r"], "MASKS", place), "R"),
                          "W": (near, "RGB"), "W2": (wide, "RGB"), "Height": g.mask(world, "b"), "Dark": g.scalar("Dark", 0.5), "Damp": g.scalar("Damp", 1.0)},
                  ("Rough",), "Old stone")
    g.end(made, "BASE_COLOR")
    g.end((made, "Rough"), "ROUGHNESS")
    g.end((scan(g, "Relief", tex["block_n"], "NORMAL", place), "RGB"), "NORMAL")
    return g.done()


def burning(name, colour):
    g = Graph(name, FOLDER)
    g.owner.set_editor_property("used_with_nanite", True)
    g.owner.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    g.end(g.node("Constant3Vector", constant=unreal.LinearColor(*colour, 0.0)), "EMISSIVE_COLOR")
    return g.done()


def court(tex, worn):
    """The place around the duel, if the pack has it."""
    if not os.path.exists(os.path.join(FROM, "court_side.glb")):
        return
    old = stone(tex)
    looks = {"block": variant("MI_block", FOLDER, old, {"Dark": 0.42}),
             "cobble": variant("MI_cobble", FOLDER, old, {"Dark": 0.75, "Damp": 0.0}, None, {"Colour": tex["cobble_d"], "Rougher": tex["cobble_r"], "Relief": tex["cobble_n"]}),
             "iron": variant("MI_iron", FOLDER, worn, {"Roughness": 0.6, "Edge": 0.0, "Rust": 0.6, "Dirt": 0.0}, {"Base": (0.055, 0.052, 0.05, 0.0)}),
             "coal": burning("M_Coal", (1.6, 0.22, 0.03)), "flame": burning("M_Flame", (26.0, 8.5, 1.6))}
    for part in ("court_floor", "court_side"):
        made = still(part)
        fine = made.get_editor_property("nanite_settings")
        fine.set_editor_property("enabled", True)
        made.set_editor_property("nanite_settings", fine)
        for i, slot in enumerate(made.get_editor_property("static_materials")):
            name = str(slot.get_editor_property("material_slot_name"))
            made.set_material(i, looks.get(name) or fail(f"{part}: what is {name}?"))


def spark():
    g = Graph("M_Spark", FOLDER)
    g.owner.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    g.owner.set_editor_property("used_with_instanced_static_meshes", True)
    g.end(g.node("Constant3Vector", constant=unreal.LinearColor(60.0, 22.0, 5.0, 0.0)), "EMISSIVE_COLOR")
    return g.done()


def body(suit):
    """The suit on its skeleton, called SK_SUIT, whatever the import calls it."""
    inside = f"{FOLDER}/{suit}"
    bring(os.path.join(FROM, suit + ".glb"), inside)
    for path in ASSETS.list_assets(inside, recursive=True):
        thing = ASSETS.load_asset(path)
        if isinstance(thing, unreal.SkeletalMesh):
            if not ASSETS.rename_asset(thing.get_path_name(), f"{FOLDER}/SK_{suit}"):
                fail(f"{path} can't be moved")
            return ASSETS.load_asset(f"{FOLDER}/SK_{suit}")
    return fail(f"no body in {suit}.glb")


def still(name):
    """A mesh that doesn't bend, under its own name, whatever the import calls it."""
    bring(os.path.join(FROM, name + ".glb"), f"{FOLDER}/_{name}")
    for path in ASSETS.list_assets(f"{FOLDER}/_{name}", recursive=True):
        thing = ASSETS.load_asset(path)
        if isinstance(thing, unreal.StaticMesh):
            if not ASSETS.rename_asset(thing.get_path_name(), f"{FOLDER}/{name}"):
                fail(f"{path} can't be moved")
            return ASSETS.load_asset(f"{FOLDER}/{name}")
    return fail(f"nothing in {name}.glb")


def sword():
    made = still("longsword")
    meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    meshes.remove_collisions(made)
    meshes.add_simple_collisions(made, unreal.ScriptCollisionShapeType.BOX)
    return made


def make():
    if not os.path.isdir(FROM):
        unreal.log_warning(f"no fighters: nothing in {FROM}")
        return
    fresh(FOLDER)
    tex = pictures()
    tex["flat"] = ASSETS.load_asset("/Engine/EngineMaterials/DefaultNormal")
    worn, cloth = surface("M_Worn", tex, False), surface("M_Cloth", tex, True)
    ground()
    spark()
    court(tex, worn)
    looks = {}
    for name, (numbers, base, bare, own) in KINDS.items():
        looks[name] = variant("MI_" + name, FOLDER, worn, numbers, {"Base": (*base, 0.0), "WornColour": (*bare, 0.0)}, {k: tex[v] for k, v in own.items()})
    for name, (colour, crest, fray) in CLOTHS.items():
        for suit in SUITS if crest else ("",):
            looks[name + suit] = variant(f"MI_{name}{suit}", FOLDER, cloth, {"CrestOn": crest, "Fray": fray}, {"Base": (*colour, 0.0)},
                                         {"Crest": tex[CRESTS[suit]]} if crest else {})
    for suit in SUITS:
        mesh = body(suit)
        slots = list(mesh.get_editor_property("materials"))
        for slot in slots:
            name = str(slot.get_editor_property("material_slot_name"))
            slot.set_editor_property("material_interface", looks.get(name + suit) or looks.get(name) or fail(f"{suit}: what is {name}?"))
        mesh.set_editor_property("materials", slots)
        unreal.log(f"Fighters: {suit}, {len(slots)} materials")
    blade = sword()
    for i, slot in enumerate(blade.get_editor_property("static_materials")):
        name = str(slot.get_editor_property("material_slot_name"))
        blade.set_material(i, looks.get(name) or fail(f"sword: what is {name}?"))
    save()
