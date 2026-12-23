"""Our own sky, into /Game/Made/Sky: Unreal's air and sun with two layers of clouds from one picture.

Unreal's clouds with volume cost more than half of the time that a picture may take. These are flat: the first
layer looks a little way towards the sun to see how much cloud lies between, so it has a bright and a dark side.
Sun and colours come from the light in the level, the numbers below from Data/light.json, see FFSky.cpp.
"""
import os

FOLDER = "/Game/Made/Sky"
# Cover, High: share of the sky under low and high clouds. Wind: how fast they drift.
NUMBERS = {"Cover": 0.5, "High": 0.4, "Wind": 1.0}

# View: from the eye outwards. Tex: red large clouds, green their edges, blue high streaks.
# Air: the sky behind. ToSun, SunLux: direction and light of the sun. Around: light from the whole sky.
CODE = """
float3 e = normalize(View);
float up = max(e.z, 0.0), near = pow(max(dot(e, ToSun), 0.0), 5.0);
float2 at = e.xy / (up + 0.16) * 0.16;
float2 low = at + Time * Wind * float2(0.00042, 0.00016), high = at * 0.6 + 0.7 + Time * Wind * float2(0.00012, 0.00009);
float edge = Texture2DSample(Tex, TexSampler, low * 4.3 + 0.3).g * 0.18;
float thin = 1.0 - Cover;
float here = Texture2DSample(Tex, TexSampler, low).r * 0.82 + edge;
float body = smoothstep(thin, thin + 0.18, here);
float2 way = ToSun.xy / max(length(ToSun.xy), 0.01) * 0.022;
// How much cloud lies towards the sun, read from a coarser picture: its small puffs would leave dark spots.
float between = 0.0;
between += 0.5 * max(Texture2DSampleBias(Tex, TexSampler, low + way, 3.0).r * 0.82 + 0.09 - thin, 0.0);
between += 0.3 * max(Texture2DSampleBias(Tex, TexSampler, low + way * 2.2, 3.0).r * 0.82 + 0.09 - thin, 0.0);
between += 0.2 * max(Texture2DSampleBias(Tex, TexSampler, low + way * 4.0, 3.0).r * 0.82 + 0.09 - thin, 0.0);
float thick = max(here - thin, 0.0);
float bright = exp(-7.0 * between) * (0.70 + 0.30 * smoothstep(0.0, 0.45, thin + 0.45 - here));
// Near the sun a cloud glows through where it is thin.
float3 sun = SunLux * 0.26, cloud = Around * (0.95 + 0.35 * (1.0 - body) - 0.25 * smoothstep(0.1, 0.5, thick))
	+ sun * (bright * (0.55 + 0.5 * near) + near * (0.22 + 1.5 * exp(-9.0 * thick)));
// High ice clouds: two readings that cross each other, so that neither one's edge nor its steps can be seen.
float streaks = Texture2DSampleBias(Tex, TexSampler, high * 1.7, 1.0).b * 0.6 + Texture2DSampleBias(Tex, TexSampler, high.yx * 0.55 + 0.21, 2.0).b * 0.4;
float veil = smoothstep(1.0 - High, 1.55 - 0.5 * High, streaks) * (0.35 + 0.65 * Texture2DSampleBias(Tex, TexSampler, high * 5.3 + 0.4, 1.0).g) * 0.8;
float clear = smoothstep(0.0, 0.16, e.z);
float3 c = lerp(Air, Around * 1.15 + sun * (0.16 + 0.55 * near), veil * clear);
return lerp(c, cloud, body * clear);
"""


def make():
    import unreal
    from common import PROJECT, fresh, picture, save
    from graph import Graph
    fresh(FOLDER)
    clouds = picture(os.path.join(PROJECT, "../assets/sky/clouds.png"), FOLDER, "data")
    g = Graph("M_Sky", FOLDER)
    g.owner.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    g.owner.set_editor_property("two_sided", True)
    g.owner.set_editor_property("is_sky", True)
    away = g.of("Multiply", g.node("CameraVectorWS"), g.node("Constant", r=-1.0))
    air = g.of("Add", g.node("SkyAtmosphereViewLuminance"), g.node("SkyAtmosphereLightDiskLuminance"))
    sources = {"View": away, "Tex": g.node("TextureObject", texture=clouds, sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS),
               "Air": air, "ToSun": g.node("SkyAtmosphereLightDirection"),
               "SunLux": g.vector("SunLux", (18.0, 14.4, 10.4)), "Around": g.node("SkyAtmosphereDistantLightScatteredLuminance"),
               "Time": g.node("Time"), **{key: g.scalar(key, value) for key, value in NUMBERS.items()}}
    g.end(g.code(CODE, sources, name="Clouds"), "EMISSIVE_COLOR")
    g.done()
    save()
