"""What the building tool draws with: thin glowing lines, one instance for each, in the colour it is told."""
import unreal

import common
from graph import Graph

FOLDER = "/Game/Made/Player"

# Brighter where the look only grazes a rod, so that it reads as a line of light and not as a stick.
LINE = """
float Rim = 1.0 - saturate(abs(dot(normalize(N), normalize(View))));
return Colour * lerp(1.0, 1.8, Rim * Rim);
"""


def make():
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
    common.save()
