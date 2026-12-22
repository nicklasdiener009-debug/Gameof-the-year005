"""The piece of land by the brook, across from the forge yard: the first one at the level of a
finished game. Its files come from world/unreal/brook_files.py. The level is /Game/Made/Brook/L_Brook.

Only this piece, without the landscape of the whole map, so it is quick to build and to look at:
FF_AREAS=brook unreal/make.py assets, then unreal/make.py land --out=FOLDER for the pictures.
"""
import json
import os

import unreal

from common import ASSETS, PROJECT, bring, create, fail, fresh, picture, save, variant
from graph import Graph

TO = "/Game/Made/Brook"
FROM = os.path.join(PROJECT, "Data/Made/brook")
LEVEL = TO + "/L_Brook"
KINDS = unreal.MaterialSamplerType
SHARED = unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS
# Metres that a picture of each layer covers, its tint, and its turn, as in world/unreal/preview.py.
SOIL = [(2.0, (.55, .58, .38), 0.0), (3.0, (.33, .32, .27), .7), (2.3, (.80, .74, .68), 1.4), (2.2, (.40, .39, .36), 2.1)]
TINT = {"grass_medium_01": (.95, 1.0, .58), "grass_medium_02": (.90, .88, .52), "fern_02": (.75, .85, .50), "rock_moss_set_02": (.62, .62, .60),
        "dead_tree_trunk_02": (.60, .55, .50), "tree_stump_01": (.60, .56, .50), "nettle_plant": (.60, .66, .45), "celandine_01": (.65, .70, .50)}
# Up to how many metres small growth is drawn.
REACH = {"grass_medium_01": 60, "grass_medium_02": 110, "fern_02": 90, "celandine_01": 30, "nettle_plant": 40, "fallen_leaf": 25, "bark_debris_01": 40}
# The shapes of these follow every blade: the picture leaves out only a fifth of them, which nobody misses.
FILLED = ("grass", "celandine", "nettle")
SHADOWLESS = ("grass", "celandine", "fallen_leaf", "bark_debris")
# What stands for each sort of thing in the map, wherever the game draws its own land: shapes, the size
# for a thing of size 1, and how many cm are in the ground. The boxes that stop a body are in world/pack.py.
ROCKS = [f"rock_moss_set_02_rock{k:02}" for k in range(7, 14)]
LAND = {"oak": (["oak_2", "oak_3"], .66, 15), "birch": (["oak_3"], .75, 15), "pine": (["fir_1", "fir_2", "fir_3"], .8, 15), "dead_tree": (["dead_oak"], .6, 15),
        "boulder": (ROCKS, 1.45, 14), "stone": (ROCKS, .68, 14)}

# Which layer shows: the higher one wins, so that stones stand out of mud instead of fading.
BLEND = """
float4 high = float4(H0, H1, H2, H3);
float3 mask = Mask.rgb;
float now = high.x;
float4 share = float4(1, 0, 0, 0);
for (int i = 0; i < 3; i++)
{
	float m = mask[i];
	float s = saturate((m + (high[i + 1] - now) * .45 - .38) * 4.5 + (m - .5));
	share *= 1 - s;
	share[i + 1] = s;
	now = lerp(now, high[i + 1], s);
}
Rough = dot(share, float4(R0.g, R1.g, R2.g, R3.g));
Open = dot(share, float4(R0.r, R1.r, R2.r, R3.r));
Side = dot(share.xyzw, float4(N0.x, N1.x, N2.x, N3.x));
Up = dot(share.xyzw, float4(N0.y, N1.y, N2.y, N3.y));
float damp = Mask.a;
Rough = saturate(Rough - damp * .42);
float3 c = C0 * share.x + C1 * share.y + C2 * share.z + C3 * share.w;
// Broad patches, so that the pictures don't repeat before the eye.
float2 q = P.xy / 100;
float wide = .5 + .25 * sin(q.x * .37 + 2 * sin(q.y * .23)) + .25 * sin(q.y * .41 + 1.7 * sin(q.x * .19));
c *= lerp(float3(.74, .76, .72), float3(1.18, 1.13, 1.04), wide);
return c * lerp(float3(1, 1, 1), float3(.42, .40, .38), damp);
"""

RIPPLES = """
float2 q = P.xy / 100;
float2 slope = 0;
float2 way = normalize(float2(-1, .35));
for (int i = 0; i < 7; i++)
{
	float a = i * 2.4 + 1;
	float k = 2.1 * pow(1.55, i);
	float2 d = normalize(way + 1.3 * float2(cos(a), sin(a)));
	float bend = sin(dot(q, float2(-d.y, d.x)) * k * .6 + a * 3);
	slope += d * cos(dot(q, d) * k + bend * 1.6 - Time * sqrt(k) * 1.7 + a) * .020;
}
return normalize(float3(-slope * saturate(1.2 - Far / 6000), 1));
"""


def pictures(name, cut=False):
    at, to = os.path.join(FROM, "pictures"), TO + "/Pictures"
    colour = next(os.path.join(at, f"{name}_colour.{end}") for end in ("png", "jpg") if os.path.exists(os.path.join(at, f"{name}_colour.{end}")))
    got = {"colour": picture(colour, to), "normal": picture(os.path.join(at, f"{name}_normal.jpg"), to, "normal"),
           "arm": picture(os.path.join(at, f"{name}_arm.jpg"), to, "data")}
    if cut:
        # Keeps thin leaves from vanishing at a distance.
        got["colour"].set_editor_property("do_scale_mips_for_alpha_coverage", True)
        got["colour"].set_editor_property("alpha_coverage_thresholds", unreal.Vector4(0, 0, 0, .4))
    return got


def sample(g, name, texture, kind, at=None):
    made = g.node("TextureSampleParameter2D", parameter_name=name, texture=texture, sampler_type=kind, sampler_source=SHARED)
    if at:
        g.link(at, made, "UVs")
    return made


def paint(g):
    """The four numbers at a corner of a shape. Unreal's node gives three together and the fourth apart."""
    corner = g.node("VertexColor")
    return g.of("AppendVector", corner, (corner, "A"))


def scan(name, start, plant, cut):
    """Everything scanned: its pictures, a tint, and for plants the light that comes through. `cut` leaves
    out what the picture calls empty, which costs Nanite dearly."""
    g = Graph(name, TO)
    m = g.owner
    m.set_editor_property("used_with_instanced_static_meshes", True)
    m.set_editor_property("used_with_nanite", True)
    colour = sample(g, "colour", start["colour"], KINDS.SAMPLERTYPE_COLOR)
    arm = sample(g, "arm", start["arm"], KINDS.SAMPLERTYPE_MASKS)
    own = g.node("PerInstanceCustomData3Vector", data_index=0, const_default_value=unreal.LinearColor(1, 1, 1, 1))
    c = g.of("Multiply", g.of("Multiply", (colour, "RGB"), g.vector("Tint", (1, 1, 1))), own)
    g.end(c, "BASE_COLOR")
    g.end((sample(g, "normal", start["normal"], KINDS.SAMPLERTYPE_NORMAL), "RGB"), "NORMAL")
    g.end((arm, "G"), "ROUGHNESS")
    g.end((arm, "R"), "AMBIENT_OCCLUSION")
    g.end(g.node("Constant", r=.3), "SPECULAR")
    if cut:
        m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        m.set_editor_property("opacity_mask_clip_value", .4)
        g.end((colour, "A"), "OPACITY_MASK")
    if plant:
        leafy(g, c, .5)
    return g.done()


def leafy(g, colour, much):
    g.owner.set_editor_property("two_sided", True)
    g.owner.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    g.end(g.of("Multiply", colour, g.node("Constant3Vector", constant=unreal.LinearColor(1.6 * much, 1.7 * much, .8 * much, 1))), "SUBSURFACE_COLOR")


def tones(name, stops, leaf=None, much=.45):
    """Leaves: each has a tone of its own between the colours in `stops` (place, colour)."""
    g = Graph(name, TO)
    g.owner.set_editor_property("used_with_instanced_static_meshes", True)
    g.owner.set_editor_property("used_with_nanite", True)
    text = f"float3 c = float3{stops[0][1]};\n"
    for (a, _), (b, colour) in zip(stops, stops[1:]):
        text += f"c = lerp(c, float3{colour}, smoothstep({a}, {b}, Paint.r));\n"
    sources = {"Paint": paint(g)}
    if leaf:
        sources["Leaf"] = (sample(g, "leaf", leaf, KINDS.SAMPLERTYPE_COLOR), "RGB")
        text += "c *= Leaf + .35;\n"
    c = g.code(text + "return c * (.75 + .25 * Paint.g);", sources, name=name)
    g.end(c, "BASE_COLOR")
    g.end(g.node("Constant", r=.55), "ROUGHNESS")
    g.end(g.node("Constant", r=.25), "SPECULAR")
    leafy(g, c, much)
    return g.done()


def stone(got, high):
    """The guild's stones: the scan where they are bare, moss where the corners say so."""
    g = Graph("M_Guild", TO)
    for use in ("used_with_instanced_static_meshes", "used_with_nanite"):
        g.owner.set_editor_property(use, True)
    colour, arm = sample(g, "colour", got["colour"], KINDS.SAMPLERTYPE_COLOR), sample(g, "arm", got["arm"], KINDS.SAMPLERTYPE_MASKS)
    look = g.code("""float much = saturate((Paint.r + High * .5 - .62) * 3);
Rough = lerp(Arm.g, .95, much);
float3 grey = lerp(dot(Scan, float3(.3, .6, .1)), Scan, .5);
return lerp(grey * float3(.38, .39, .39), lerp(float3(.016, .025, .008), float3(.055, .075, .022), High), much) * lerp(1, Arm.r, .8);""",
                  {"Paint": paint(g), "Scan": (colour, "RGB"), "Arm": (arm, "RGB"),
                   "High": (sample(g, "height", high, KINDS.SAMPLERTYPE_MASKS), "R")}, outs=("Rough",), name="guild stone")
    g.end(look, "BASE_COLOR")
    g.end((look, "Rough"), "ROUGHNESS")
    g.end((sample(g, "normal", got["normal"], KINDS.SAMPLERTYPE_NORMAL), "RGB"), "NORMAL")
    g.end(g.node("Constant", r=.3), "SPECULAR")
    return g.done()


def soil(names):
    g = Graph("M_Soil", TO)
    g.owner.set_editor_property("used_with_nanite", True)
    place = g.node("WorldPosition")
    sources = {"P": place, "Mask": paint(g)}
    for k, (name, (size, tint, turn)) in enumerate(zip(names, SOIL)):
        got = pictures(name)
        high = picture(os.path.join(FROM, f"pictures/{name}_height.png"), TO + "/Pictures", "data")
        # Laid flat from above, each layer turned another way. The relief turns back with it.
        at = g.code(f"float2 q = P.xy / {size * 100}; float s, c; sincos({turn}, s, c); return float3(c * q.x - s * q.y, s * q.x + c * q.y, 0);", {"P": place}, name="place")
        at = g.mask(at, "rg")
        colour = sample(g, f"colour{k}", got["colour"], KINDS.SAMPLERTYPE_COLOR, at)
        sources[f"C{k}"] = g.of("Multiply", (colour, "RGB"), g.node("Constant3Vector", constant=unreal.LinearColor(*tint, 1)))
        relief = sample(g, f"normal{k}", got["normal"], KINDS.SAMPLERTYPE_NORMAL, at)
        sources[f"N{k}"] = g.code(f"float s, c; sincos({turn}, s, c); return float3(c * N.x + s * N.y, -s * N.x + c * N.y, N.z);", {"N": (relief, "RGB")}, name="relief")
        sources[f"R{k}"] = (sample(g, f"arm{k}", got["arm"], KINDS.SAMPLERTYPE_MASKS, at), "RGB")
        sources[f"H{k}"] = (sample(g, f"height{k}", high, KINDS.SAMPLERTYPE_MASKS, at), "R")
    look = g.code(BLEND, sources, outs=("Rough", "Open", "Side", "Up"), name="soil")
    g.end(look, "BASE_COLOR")
    g.end((look, "Rough"), "ROUGHNESS")
    g.end((look, "Open"), "AMBIENT_OCCLUSION")
    g.end(g.node("Constant", r=.3), "SPECULAR")
    g.owner.set_editor_property("tangent_space_normal", False)
    g.end(g.code("return normalize(N + float3(S, U, 0) * 1.2);", {"N": g.node("VertexNormalWS"), "S": (look, "Side"), "U": (look, "Up")}, name="relief on the slope"), "NORMAL")
    return g.done()


def water():
    g = Graph("M_BrookWater", TO)
    m = g.owner
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_SINGLE_LAYER_WATER)
    m.set_editor_property("tangent_space_normal", False)
    g.end(g.node("Constant3Vector", constant=unreal.LinearColor(0, 0, 0, 1)), "BASE_COLOR")
    g.end(g.node("Constant", r=.06), "ROUGHNESS")
    g.end(g.node("Constant", r=.25), "SPECULAR")
    g.end(g.code(RIPPLES, {"P": g.node("WorldPosition"), "Time": g.node("Time"), "Far": g.node("PixelDepth")}, name="ripples"), "NORMAL")
    inside = g.node("SingleLayerWaterMaterialOutput")
    # Per cm: a clear brook, brown-green from the peat it comes through.
    pins = [str(n) for n in unreal.MaterialEditingLibrary.get_material_expression_input_names(inside)]
    for want, value in (("scatter", (.0011, .0015, .0011)), ("absor", (.0022, .0015, .0034))):
        pin = next((n for n in pins if want in n.lower()), None) or fail(f"water has only {pins}")
        g.link(g.node("Constant3Vector", constant=unreal.LinearColor(*value, 1)), inside, pin)
    return g.done()


def shape(name, fine):
    folder = f"{TO}/Shapes/{name}"
    bring(os.path.join(FROM, f"shapes/{name}.glb"), folder)
    meshes = [m for m in (ASSETS.load_asset(p) for p in ASSETS.list_assets(folder, recursive=True)) if isinstance(m, unreal.StaticMesh)]
    if len(meshes) != 1:
        fail(f"{name}.glb gave {len(meshes)} meshes")
    edit = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    build = edit.get_lod_build_settings(meshes[0], 0)
    build.set_editor_property("generate_lightmap_u_vs", False)
    build.set_editor_property("recompute_normals", False)
    edit.set_lod_build_settings(meshes[0], 0, build)
    nanite = meshes[0].get_editor_property("nanite_settings")
    nanite.set_editor_property("enabled", fine)
    if name.startswith(("oak", "fir", "grass", "fern")):
        # Leaves far away grow a little instead of thinning out.
        nanite.set_editor_property("shape_preservation", unreal.NaniteShapePreservation.PRESERVE_AREA)
    edit.set_nanite_settings(meshes[0], nanite, True)
    return meshes[0]


def steps(mesh, lighter, start):
    """One mesh with lighter versions of itself that stand in from `start` metres on."""
    edit = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    for k, other in enumerate(lighter, 1):
        if edit.set_lod_from_static_mesh(mesh, k, other, 0, True) != k:
            fail(f"{mesh.get_name()} takes no step {k}")
    if not unreal.FFLandBuilder.set_steps(mesh, [100.0 * far for far in start]):
        fail(f"{mesh.get_name()} keeps its own distances")
    if len(mesh.get_editor_property("static_materials")) > 2:
        fail(f"{mesh.get_name()} has a material for each step")


def land_looks(shapes, ground, water_):
    """What FFWorld's land takes its shapes and materials from: /Game/Made/Brook/Looks."""
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", unreal.FFLandLooks)
    looks = create("Looks", TO, unreal.FFLandLooks, factory)
    things = {}
    for sort, (names, size, sunk) in LAND.items():
        one = things[sort] = unreal.FFLandLook()
        for key, value in {"shapes": [shapes[name] for name in names], "size": size, "sunk": sunk}.items():
            one.set_editor_property(key, value)
    for key, value in {"ground": ground, "water": water_, "things": things}.items():
        looks.set_editor_property(key, value)


def make():
    if not os.path.exists(FROM + "/brook.json"):
        print("no brook: world/unreal/brook_files.py makes its files")
        return
    with open(FROM + "/brook.json", encoding="utf-8") as file:
        about = json.load(file)
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if ASSETS.does_asset_exist(LEVEL):
        levels.load_level("/Engine/Maps/Entry")          # an open level can't be deleted
    fresh(TO)

    parents, looks = {}, {}
    for name in sorted(set(about["scans"].values())):
        plant = name in about["cut"]
        kind = "M_Scan" if not plant else "M_Blade" if name.startswith(FILLED) else "M_Plant"
        got = pictures(name, plant)
        if kind not in parents:
            parents[kind] = scan(kind, got, plant, kind == "M_Plant")
        looks[name] = variant("MI_" + name, TO, parents[kind], colours={"Tint": (*TINT.get(name, (.8, .8, .8)), 1)}, pictures=got)
    looks["Bark"] = variant("MI_Bark", TO, parents["M_Scan"], colours={"Tint": (.62, .56, .50, 1)}, pictures=pictures(about["bark"]))
    leaf = picture(FROM + "/pictures/leaf.png", TO + "/Pictures")
    looks["Leaf"] = tones("M_OakLeaf", [(0, (.075, .10, .022)), (.72, (.16, .18, .035)), (.93, (.36, .24, .04)), (1, (.40, .16, .03))], leaf)
    looks["Needle"] = tones("M_Needle", [(0, (.012, .028, .014)), (1, (.045, .075, .030))], None, .25)
    looks["Beard"] = tones("M_Beard", [(0, (.07, .085, .06)), (1, (.17, .19, .13))], None, .3)
    looks["Guild"] = stone(pictures(about["stone"]), picture(f"{FROM}/pictures/{about['stone']}_height.png", TO + "/Pictures", "data"))
    looks["Dead"] = tones("M_DeadLeaf", [(0, (.10, .045, .015)), (1, (.34, .17, .05))], leaf, .2)
    looks["Soil"], looks["Water"] = soil(about["soil"]), water()

    shapes = {}
    lighter = [f"{name}_far{k}" for name, many in about["steps"].items() for k in range(1, len(many))]
    for name in [*about["shapes"], *lighter, "ground", "far", "water"]:
        # Loose leaves are what Nanite simplifies worst, so trees with steps of their own go without it.
        mesh = shapes[name] = shape(name, name != "water" and name not in about["steps"] and name not in lighter)
        for i, slot in enumerate(mesh.get_editor_property("static_materials")):
            called = f"{slot.get_editor_property('material_slot_name')} {slot.get_editor_property('imported_material_slot_name')}"
            part = next((p for p in ("Scan", "Bark", "Leaf", "Needle", "Beard", "Guild", "Dead", "Soil", "Water") if p in called), None) or fail(f"{name}: unknown part {called}")
            mesh.set_material(i, looks[about["scans"][name] if part == "Scan" else part])
        unreal.log(f"Brook: {name}, {mesh.get_num_triangles(0)} triangles")
    for name, many in about["steps"].items():
        steps(shapes[name], [shapes[f"{name}_far{k}"] for k in range(1, len(many))], about["from"])
    land_looks(shapes, looks["Soil"], looks["Water"])
    save()

    levels.new_level(LEVEL) or fail(f"{LEVEL} can't be made")
    for name in ("ground", "far", "water"):
        one = actors.spawn_actor_from_object(shapes[name], unreal.Vector(0, 0, 0))
        one.set_actor_label(name)
        one.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        if name == "water":
            one.static_mesh_component.set_cast_shadow(False)
        else:
            low = shapes[name].get_bounding_box().min
            if not (150000 < low.x < 210000 and 140000 < low.y < 180000 and 5000 < low.z < 13000):
                fail(f"{name} starts at {low}. Did the reading of glTF turn the axes?")
    things = actors.spawn_actor_from_class(unreal.FFThings, unreal.Vector(0, 0, 0))
    things.set_actor_label("Things")
    things.set_editor_property("places", "brook/things.bin")
    things.set_editor_property("shapes", {name: shapes[name] for name in about["things"]})
    things.set_editor_property("reach", {name: 100.0 * far for name in about["things"] for start, far in REACH.items() if name.startswith(start)})
    things.set_editor_property("shadowless", [name for name in about["things"] if name.startswith(SHADOWLESS)])
    levels.save_current_level() or fail(f"{LEVEL} can't be saved")
    save()
