"""The pieces of shader code of the factory's materials, with what goes into and comes out of each."""
from pathlib import Path

HERE = Path(__file__).resolve().parent

NODES = {
    "motion": {"file": "motion.hlsl",
               "in": {"P": "float3", "A": "float2", "B": "float2", "C": "float2", "D": "float2", "I": "float4",
                      "Time": "float", "What": "float", "Moves": "Texture2D"},
               "out": {"Turn": "float4", "Slide": "float"}},
    "puffs": {"file": "puffs.hlsl",
              "in": {"Corner": "float2", "Own": "float", "I": "float4", "Time": "float", "Flame": "float"},
              "out": {"Old": "float", "Fade": "float", "Spark": "float"}},
    "puff_colour": {"file": "puff_colour.hlsl",
                    "in": {"Corner": "float2", "Own": "float", "Old": "float", "Fade": "float", "Spark": "float",
                           "Flame": "float"},
                    "out": {"Cover": "float"}},
    # The normal of a part that turned, still in the axes of the model.
    "turned": {"text": "return N + 2.0 * cross(Q.xyz, cross(Q.xyz, N) + Q.w * N);",
               "in": {"N": "float3", "Q": "float4"}, "out": {}},
    # A fire that is not fed only smoulders. A good from the fire is orange, then dark red.
    "glow": {"text": """
if (What > 2.5)
{
    return float3(0.0, 0.0, 0.0);
}
if (What > 1.5)
{
    return lerp(float3(0.6, 0.02, 0.0), float3(1.15, 0.26, 0.01), I.x) * I.x * I.x * 3.0;
}
return Sheet * (What > 0.5 ? 0.0 : 3.0) * (I.z > 0.5 ? 0.12 : 1.0) * (0.85 + 0.15 * sin(Time * 9.0 + I.x * 50.0));
""", "in": {"Sheet": "float3", "I": "float4", "Time": "float", "What": "float"}, "out": {}},
}


def code(node):
    return node["text"].strip() if "text" in node else (HERE / node["file"]).read_text("utf-8")
