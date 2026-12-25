"""What the building tool draws with: thin glowing lines, one instance for each, in the colour it is told, and the
see-through light that a machine is made of while it only hovers where it would stand."""
import unreal

import common
from graph import Graph

FOLDER = "/Game/Made/Player"

# Brighter where the look only grazes a rod, so that it reads as a line of light and not as a stick.
LINE = """
float Rim = 1.0 - saturate(abs(dot(normalize(N), normalize(View))));
return Colour * lerp(1.0, 1.8, Rim * Rim);
"""

# Lit a little from above, so that its form can be read, and brighter and denser where the look grazes it.
GHOST = """
float3 Out = normalize(N);
float Rim = 1.0 - saturate(abs(dot(Out, normalize(View))));
Cover = lerp(0.28, 0.75, Rim * Rim);
return Colour * (0.22 + 0.30 * saturate(Out.z * 0.5 + 0.5) + 1.1 * Rim * Rim);
"""

# Models hold every look of a thing at once, such as an open and a shut flap. Only the first one shows, as in
# factory_parts/motion.hlsl, which also says what B and A are: here everything else shrinks to a point. Pieces of a
# belt are cut slanted where it bends.
FIRST_LOOK = """
if (S0 != 0.0 || S1 != 0.0)
{
    return float3(P.y * lerp(S0, S1, saturate(P.x * 0.01)), 0.0, 0.0);
}
int Among = ((int)floor(B.y + 0.0005) >> 5) & 255;
return Among != 0 && (Among & 1) == 0 ? float3(A.x, A.y, B.x) * 100.0 - P : float3(0, 0, 0);
"""


def make():
    make_line()
    make_ghost()
    common.save()


def make_ghost():
    g = Graph("M_Ghost", FOLDER)
    g.owner.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    g.owner.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    g.owner.set_editor_property("used_with_instanced_static_meshes", True)
    seen = g.code(GHOST, {"Colour": g.vector("Colour", (0.25, 0.75, 1.6)), "N": g.node("PixelNormalWS"),
                          "View": g.node("CameraVectorWS")}, ("Cover",), "ghost")
    g.end(seen, "EMISSIVE_COLOR")
    g.end((seen, "Cover"), "OPACITY")
    place = g.node("LocalPosition", included_offsets=unreal.PositionIncludedOffsets.EXCLUDE_OFFSETS,
                   local_origin=unreal.LocalPositionOrigin.INSTANCE)
    only = g.code(FIRST_LOOK, {"P": place, "A": g.coordinate(3), "B": g.coordinate(4),
                               **{f"S{i}": g.node("PerInstanceCustomData", data_index=i) for i in range(2)}}, (), "first look")
    g.end(g.of("Transform", only, transform_source_type=unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_INSTANCE,
               transform_type=unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD), "WORLD_POSITION_OFFSET")
    g.done()


def make_line():
    g = Graph("M_Line", FOLDER)
    g.owner.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    g.owner.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    g.owner.set_editor_property("used_with_instanced_static_meshes", True)
    # Red, green, blue and how much it covers.
    own = [g.of("VertexInterpolator", g.node("PerInstanceCustomData", data_index=i, const_default_value=1.0)) for i in range(4)]
    colour = g.of("AppendVector", g.of("AppendVector", own[0], own[1]), own[2])
    g.end(g.code(LINE, {"Colour": colour, "N": g.node("PixelNormalWS"), "View": g.node("CameraVectorWS")}, (), "line"),
          "EMISSIVE_COLOR")
    g.end(own[3], "OPACITY")
    g.done()
