"""The text of the land's materials: bodies from unreal/Shaders/World, colours from regions.json.

Runs without Unreal, so that world/unreal/check_shaders.py can compile the same text.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEXTS = ROOT / "unreal/Shaders/World"
KINDS = ["grass", "forest", "heath", "rock", "sand", "road", "bed", "marsh", "flowers", "pale_rock", "red_rock", "snow"]
BRUSHES = ["soft", "blades", "slabs"]


def linear(colour):
    """'#6E4B33' as light adds up."""
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in parts]


def of(kind, name, rows):
    """A list of numbers as HLSL."""
    wide = {"float": 1, "float2": 2, "float3": 3}[kind]
    cells = [", ".join(f"{v:.5f}" for v in (row if wide > 1 else [row])) for row in rows]
    cells = [f"{kind}({c})" if wide > 1 else c for c in cells]
    return f"static const {kind} {name}[{len(rows)}] = {{{', '.join(cells)}}};\n"


def colours(order):
    """What stands in front of every body. `order` is the order of the regions in the map pack."""
    data = json.loads((ROOT / "world/unreal/regions.json").read_text("utf-8"))
    regions = [data["regions"][name] for name in order]
    tone = lambda region, kind, which: linear({**data["ground"][kind], **region["ground"].get(kind, {})}[which])
    cliff = lambda region, which: linear({**data["cliff"], **region.get("cliff", {})}[which])
    out = of("float3", "DARK", [tone(r, k, "dark") for r in regions for k in KINDS])
    out += of("float3", "LIGHT", [tone(r, k, "light") for r in regions for k in KINDS])
    out += of("float3", "CLIFF_DARK", [cliff(r, "dark") for r in regions])
    out += of("float3", "CLIFF_LIGHT", [cliff(r, "light") for r in regions])
    out += of("float2", "MARKS", [(BRUSHES.index(data["ground"][k]["marks"]), data["ground"][k]["size"]) for k in KINDS])
    for name in ("leaf", "fir", "grass"):
        out += of("float3", name.upper(), [r[name] for r in regions])
    for name in ("snow", "tar"):
        out += of("float", name.upper(), [r[name] for r in regions])
    for name in ("bare", "mown"):
        out += f"static const float4 {name.upper()} = float4({', '.join(map(str, data['yard'][name]))});\n"
    return out


def read(name, order):
    """The code of one Custom node, its inputs and its extra outputs, as (type, name)."""
    text = (TEXTS / f"{name}.hlsl").read_text("utf-8")
    head = re.match(r"//! in: (.*?); out:(.*)\n", text)
    pairs = lambda part: [tuple(p.split()) for p in part.split(",") if p.strip()]
    code = colours(order) + (TEXTS / "common.hlsl").read_text("utf-8") + text[head.end():]
    return code, pairs(head[1]), pairs(head[2])


def result(name):
    """What a body gives back."""
    return "float" if name == "growth" else "float3"
