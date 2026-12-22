"""Builds the painted look in Unreal from looks.json and tex/. Run inside the Unreal editor or its command line:

    UnrealEditor-Cmd Project.uproject -run=pythonscript -script="<repository>/assets/style/unreal_style.py"

Makes /Game/Made/Look: the pictures, one material M_Painted, one instance per surface (MI_oak, MI_slate ...),
and M_Sky. `light("dusk")` or `light("greatwood")` sets sun, sky and fog in the level that is open.
Running it again replaces everything it made; nothing here is meant to be edited by hand.
The numbers part (`plan`) runs without Unreal: python3 unreal_style.py --plan
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TO = "/Game/Made/Look"
LOOKS = json.loads((HERE / "looks.json").read_text("utf-8"))
SKY_PARTS = ("horizon", "middle", "top", "glow", "cloud_dark", "cloud_light")

# Unreal measures in centimetres; world height is z. T is the tone picture, C the colour of the piece.
PAINT = """
float3 p = floor(WP / 77.0), f = frac(WP / 77.0); f = f * f * (3.0 - 2.0 * f);
float n = 0.0;
for (int i = 0; i < 8; i++) {
    float3 o = float3(i & 1, (i >> 1) & 1, (i >> 2) & 1);
    float3 q = frac((p + o) * 0.3183 + 0.1) * 17.0;
    float3 w = lerp(1.0 - f, f, o);
    n += frac(q.x * q.y * q.z * (q.x + q.y + q.z)) * w.x * w.y * w.z;
}
float3 c = T * C * Tint;
c *= lerp(float3(0.84, 0.87, 0.97), float3(1.12, 1.07, 0.99), n);
c *= lerp(1.0, lerp(float3(0.60, 0.62, 0.78), float3(1.14, 1.09, 1.0), N.z * 0.5 + 0.5), Shade);
float wet = Damp * smoothstep(0.35 + 0.7 * n, 0.0, (WP.z - Foot.z) * 0.01);
c = lerp(c, c * float3(0.52, 0.58, 0.42), wet);
float d = Edges > 0.5 ? min(min(E1.x, E1.y), min(E2.x, E2.y)) : 9.0;
c *= lerp(0.80, 1.0, smoothstep(EdgeWidth * 0.8, EdgeWidth * 4.5, d));
float worn = smoothstep(EdgeWidth * (0.35 + n), 0.0, d) * (0.55 + 0.45 * n);
return lerp(c, c * (1.0 + 1.5 * Edge) + float3(0.05, 0.042, 0.032) * Edge, worn);
"""
SKY = """
float3 e = normalize(Dir); float y = max(e.z, 0.0);
float3 c = lerp(horizon, middle, smoothstep(0.0, 0.30, y)); c = lerp(c, top, smoothstep(0.25, 0.9, y));
float s = max(dot(e, ToSun), 0.0); c += glow * (pow(s, 8.0) * 0.35 + pow(s, 120.0) * 1.2);
float2 q = e.xy / (y + 0.13) * 1.15 + 3.0; float v = 0.0, a = 0.5;
for (int i = 0; i < 6; i++) {
    float2 k = floor(q), f = frac(q); f = f * f * (3.0 - 2.0 * f);
    #define HA(z) frac(sin(dot(z, float2(127.1, 311.7))) * 43758.5)
    v += a * lerp(lerp(HA(k), HA(k + float2(1, 0)), f.x), lerp(HA(k + float2(0, 1)), HA(k + 1.0), f.x), f.y);
    q = q * 2.03 + 7.0; a *= 0.5;
}
float d = smoothstep(ClearSky, ClearSky + 0.28, v);
c = lerp(c, lerp(cloud_dark, cloud_light, saturate(v - 0.3 + pow(s, 3.0) * 0.5)), d * 0.85 * smoothstep(0.0, 0.12, y));
float2 g = e.xy / (y + 0.3) * 60.0; c += float3(0.8, 0.9, 1.0) * Stars * smoothstep(0.10, 0.02, length(frac(g) - 0.5)) * step(0.985, HA(floor(g))) * (1.0 - d);
return e.z < 0.0 ? horizon * 0.35 : c;
"""


def light_of(name):
    """The light numbers of a time of day or of a region."""
    return LOOKS["times"].get(name) or LOOKS["regions"][name]["light"]


def plan():
    """What will be made, as plain values: checked without Unreal."""
    out = []
    for name, (picture, colour) in LOOKS["colours"].items():
        out.append({"name": "MI_" + name, "pictures": [f"{picture}_{k}" for k in "ano"], "tint": colour,
                    "metal": LOOKS["metal"].get(name, 0.0), "rough": LOOKS["rough"].get(name, 1.0)})
    return out


def sun_turn(t):
    """Pitch and yaw in Unreal for the angles in looks.json, which count for y up and -z ahead."""
    down, turn = (math.radians(v) for v in t["sun_from"])
    x, y, z = -math.sin(turn) * math.cos(down), math.sin(down), -math.cos(turn) * math.cos(down)
    ux, uy, uz = -z, x, y                       # Unreal: x ahead, y right, z up
    return math.degrees(math.asin(uz)), math.degrees(math.atan2(uy, ux)), (-ux, -uy, -uz)


def build():
    import unreal
    lib, tools = unreal.MaterialEditingLibrary, unreal.AssetToolsHelpers.get_asset_tools()
    files = unreal.EditorAssetLibrary
    if files.does_directory_exist(TO):
        files.delete_directory(TO)

    pictures = {}
    for file in sorted((HERE / "tex").glob("*.png")):
        task = unreal.AssetImportTask()
        for key, value in dict(filename=str(file), destination_path=TO + "/tex", destination_name="T_" + file.stem,
                               automated=True, replace_existing=True, save=True).items():
            task.set_editor_property(key, value)
        tools.import_asset_tasks([task])
        picture = files.load_asset(f"{TO}/tex/T_{file.stem}")
        if file.stem.endswith("_n"):
            picture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
            picture.set_editor_property("srgb", False)
            picture.set_editor_property("flip_green_channel", True)     # our pictures have green up
        elif file.stem.endswith("_o"):
            picture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
            picture.set_editor_property("srgb", False)
        files.save_loaded_asset(picture)
        pictures[file.stem] = picture

    def material(name):
        return tools.create_asset(name, TO, unreal.Material, unreal.MaterialFactoryNew())

    def node(owner, kind, x, y, **values):
        made = lib.create_material_expression(owner, getattr(unreal, "MaterialExpression" + kind), x, y)
        for key, value in values.items():
            made.set_editor_property(key, value)
        return made

    def custom(owner, code, inputs, x=-300, y=0):
        made = node(owner, "Custom", x, y, code=code, output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        names = []
        for name in inputs:
            one = unreal.CustomInput()
            one.set_editor_property("input_name", name)
            names.append(one)
        made.set_editor_property("inputs", names)
        for name, (source, pin) in inputs.items():
            if not lib.connect_material_expressions(source, pin, made, name):
                raise RuntimeError(f"could not connect {name}")
        return made

    def number(owner, name, value, y):
        return node(owner, "ScalarParameter", -900, y, parameter_name=name, default_value=value)

    def colour(owner, name, value, y):
        return node(owner, "VectorParameter", -900, y, parameter_name=name, default_value=unreal.LinearColor(*value, 1.0))

    # ---- one material for every surface
    m, s = material("M_Painted"), LOOKS["surface"]
    for use in ("used_with_skeletal_mesh", "used_with_instanced_static_meshes", "used_with_nanite"):
        m.set_editor_property(use, True)
    kinds = unreal.MaterialSamplerType
    tone = node(m, "TextureSampleParameter2D", -900, -700, parameter_name="Tone", texture=pictures["wood_a"], sampler_type=kinds.SAMPLERTYPE_COLOR)
    bump = node(m, "TextureSampleParameter2D", -900, -450, parameter_name="Bump", texture=pictures["wood_n"], sampler_type=kinds.SAMPLERTYPE_NORMAL)
    orm = node(m, "TextureSampleParameter2D", -900, -200, parameter_name="ORM", texture=pictures["wood_o"], sampler_type=kinds.SAMPLERTYPE_MASKS)
    zero = node(m, "Constant3Vector", -1200, 900, constant=unreal.LinearColor(0, 0, 0, 0))
    foot = node(m, "TransformPosition", -900, 900, transform_source_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE,
                transform_type=unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD)
    lib.connect_material_expressions(zero, "", foot, "")
    painted = custom(m, PAINT, {
        "T": (tone, "RGB"), "C": (node(m, "VertexColor", -900, 50), ""), "Tint": (colour(m, "Tint", (1, 1, 1), 200), ""),
        "WP": (node(m, "WorldPosition", -900, 700), ""), "N": (node(m, "VertexNormalWS", -900, 800), ""), "Foot": (foot, ""),
        "E1": (node(m, "TextureCoordinate", -900, 1000, coordinate_index=1), ""), "E2": (node(m, "TextureCoordinate", -900, 1100, coordinate_index=2), ""),
        "Edges": (number(m, "Edges", 0.0, 300), ""), "Edge": (number(m, "Edge", s["edge"], 370), ""),
        "EdgeWidth": (number(m, "EdgeWidth", s["edge_width"], 440), ""), "Shade": (number(m, "Shade", s["shade"], 510), ""), "Damp": (number(m, "Damp", s["damp"], 580), "")})
    rough = node(m, "Multiply", -300, 400)
    lib.connect_material_expressions(orm, "G", rough, "A")
    lib.connect_material_expressions(number(m, "Rough", 1.0, 650), "", rough, "B")
    ends = unreal.MaterialProperty
    for source, pin, end in ((painted, "", ends.MP_BASE_COLOR), (bump, "RGB", ends.MP_NORMAL), (rough, "", ends.MP_ROUGHNESS),
                             (number(m, "Metal", 0.0, 1200), "", ends.MP_METALLIC), (orm, "R", ends.MP_AMBIENT_OCCLUSION)):
        if not lib.connect_material_property(source, pin, end):
            raise RuntimeError(f"could not connect {end}")
    lib.recompile_material(m)
    files.save_loaded_asset(m)
    for want in plan():
        one = tools.create_asset(want["name"], TO, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        lib.set_material_instance_parent(one, m)
        for slot, picture in zip(("Tone", "Bump", "ORM"), want["pictures"]):
            lib.set_material_instance_texture_parameter_value(one, slot, pictures[picture])
        lib.set_material_instance_vector_parameter_value(one, "Tint", unreal.LinearColor(*want["tint"], 1.0))
        lib.set_material_instance_scalar_parameter_value(one, "Metal", want["metal"])
        lib.set_material_instance_scalar_parameter_value(one, "Rough", want["rough"])
        files.save_loaded_asset(one)

    # ---- the sky, for the inside of a large ball
    sky, t = material("M_Sky"), light_of("dusk")
    sky.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    sky.set_editor_property("two_sided", True)
    sky.set_editor_property("is_sky", True)
    inputs = {"Dir": (node(sky, "CameraVectorWS", -900, -200), "")}
    code = SKY.replace("normalize(Dir)", "-normalize(Dir)")             # the camera vector points at the eye
    for i, part in enumerate(SKY_PARTS):
        inputs[part] = (colour(sky, part, t[part], i * 90), "")
    inputs["ToSun"] = (colour(sky, "ToSun", sun_turn(t)[2], 560), "")
    inputs["ClearSky"] = (number(sky, "ClearSky", t["clear_sky"], 650), "")
    inputs["Stars"] = (number(sky, "Stars", t["stars"], 720), "")
    lib.connect_material_property(custom(sky, code, inputs), "", ends.MP_EMISSIVE_COLOR)
    lib.recompile_material(sky)
    files.save_loaded_asset(sky)
    unreal.log("Style: made " + str(len(plan())) + " surfaces and the sky")


def light(name):
    """Sun, sky, fog and picture settings of `name` in the open level. First guess for Unreal: our sun of 1 is pi lux."""
    import unreal
    t, actors, files = light_of(name), unreal.get_editor_subsystem(unreal.EditorActorSubsystem), unreal.EditorAssetLibrary
    for old in actors.get_all_level_actors():
        if old.get_actor_label().startswith("Style "):
            actors.destroy_actor(old)

    def add(kind, label, turn=(0, 0, 0)):
        made = actors.spawn_actor_from_class(kind, unreal.Vector(0, 0, 0), unreal.Rotator(roll=turn[0], pitch=turn[1], yaw=turn[2]))
        made.set_actor_label("Style " + label)
        return made
    pitch, yaw, to_sun = sun_turn(t)
    sun = add(unreal.DirectionalLight, "sun", (0, pitch, yaw)).light_component
    sun.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    sun.set_intensity(t["sun"] * math.pi)
    sun.set_light_color(unreal.LinearColor(*t["sun_colour"], 1.0))
    ball = add(unreal.StaticMeshActor, "sky").static_mesh_component
    ball.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    ball.set_static_mesh(files.load_asset("/Engine/BasicShapes/Sphere"))
    ball.set_world_scale3d(unreal.Vector(20000, 20000, 20000))
    ball.set_cast_shadow(False)
    ball.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    paint = ball.create_dynamic_material_instance(0, files.load_asset(TO + "/M_Sky"))
    for part in SKY_PARTS:
        paint.set_vector_parameter_value(part, unreal.LinearColor(*t[part], 1.0))
    paint.set_vector_parameter_value("ToSun", unreal.LinearColor(*to_sun, 1.0))
    paint.set_scalar_parameter_value("ClearSky", t["clear_sky"])
    paint.set_scalar_parameter_value("Stars", t["stars"])
    glow = add(unreal.SkyLight, "sky light").light_component
    glow.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    glow.set_editor_property("real_time_capture", True)
    glow.set_intensity(t["ambient"])
    fog = add(unreal.ExponentialHeightFog, "fog").component
    fog.set_fog_density(t["fog"] * 2.0)
    fog.set_fog_height_falloff(0.05)
    fog.set_editor_property("fog_inscattering_luminance", unreal.LinearColor(*t["fog_colour"], 1.0))
    picture = add(unreal.PostProcessVolume, "picture")
    picture.set_editor_property("unbound", True)
    s = picture.get_editor_property("settings")
    for key, value in {"auto_exposure_method": unreal.AutoExposureMethod.AEM_MANUAL, "auto_exposure_apply_physical_camera_exposure": False,
                       "auto_exposure_bias": math.log2(t["exposure"]), "bloom_intensity": 0.5,
                       "color_contrast": unreal.Vector4(t["contrast"], t["contrast"], t["contrast"], 1.0),
                       "color_saturation": unreal.Vector4(t["saturation"], t["saturation"], t["saturation"], 1.0)}.items():
        s.set_editor_property("override_" + key, True)
        s.set_editor_property(key, value)
    picture.set_editor_property("settings", s)


if __name__ == "__main__":
    if "--plan" in sys.argv:
        print(json.dumps({"surfaces": plan(), "suns": {k: sun_turn(light_of(k))[:2] for k in [*LOOKS["times"], *LOOKS["regions"]]}}, indent=1))
    else:
        build()
