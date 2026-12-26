"""The better belts, lifts, shafts, gearboxes, pipes and pump, with their ends, corners, feet, heads and joints: the first one's game files in the materials of its tier
(iron, bronze, brass, steel, blue enamel and gold). Same shape, same movement, so it fits everywhere the first one does.

    python tiers.py SET TO          SET holds the first ones' game files; TO gets the new ones and their lines of layers.json
"""
import json
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image

# {tier: ({surface of the first: surface of this tier}, what the far picture is multiplied by)}
TIERS = {
    2: ({"oak": "oak_dark", "bronze": "iron_cast", "copper_old": "iron_cast"}, (.72, .72, .76)),
    3: ({"oak": "oak_dark", "iron_forged": "bronze", "copper_old": "bronze"}, (1.15, .95, .72)),
    4: ({"oak": "oak_dark", "iron_forged": "brass", "steel": "brass", "bronze": "gold", "copper_old": "brass"}, (1.35, 1.12, .62)),
    5: ({"oak": "oak_green", "oak_dark": "oak_green", "iron_forged": "steel", "bronze": "brass"}, (.85, 1.12, .98)),
    6: ({"oak": "enamel_blue", "oak_dark": "enamel_blue", "iron_forged": "gold", "steel": "gold", "bronze": "gold"}, (.65, .78, 1.45)),
}
BETTER = {"belt_1": range(2, 7), "lift_1": range(2, 7), "shaft_1": (2, 3), "gearbox_1": (2, 3), "pipe_1": (2,), "pump_1": (2,),
          "belt_end": range(2, 7), "belt_start": range(2, 7), "belt_corner_left": range(2, 7), "belt_corner_right": range(2, 7),
          "lift_1_foot": range(2, 7), "lift_1_head": range(2, 7), "pipe_1_joint": (2,)}


def named(first, tier):
    """`lift_1_foot` becomes `lift_2_foot`, and `belt_end`, which has no number, `belt_2_end`."""
    if "_1" in first:
        return first.replace("_1", f"_{tier}", 1)
    kind, what = first.split("_", 1)
    return f"{kind}_{tier}_{what}"


def derive(source, to, first, tier):
    swap, tint = TIERS[tier]
    name = named(first, tier)
    data = (source / f"{first}.glb").read_bytes()
    long = struct.unpack_from("<I", data, 12)[0]
    head, rest = json.loads(data[20:20 + long]), data[20 + long:]
    for node in head["nodes"] + head.get("meshes", []):
        if node.get("name", "").startswith(first + "_"):
            node["name"] = name + node["name"][len(first):]
    for material in head["materials"]:
        old = material["name"]
        material["name"] = f"{name}_far" if old == f"{first}_far" else swap.get(old, old)
    text = json.dumps(head, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    (to / f"{name}.glb").write_bytes(struct.pack("<4sII", b"glTF", 2, 20 + len(text) + len(rest)) + struct.pack("<I4s", len(text), b"JSON") + text + rest)
    for file in source.glob(f"{first}_moves.*"):
        shutil.copyfile(file, to / (name + file.name[len(first):]))
    for file in source.glob(f"{first}_far_*.png"):
        picture = Image.open(file)
        if file.stem.endswith("_colour"):
            bands = picture.convert("RGB").split()
            picture = Image.merge("RGB", [band.point(lambda v, k=k: min(255, round(v * k))) for band, k in zip(bands, tint)])
        picture.save(to / (name + file.name[len(first):]))
    return name


def main(source, to):
    to.mkdir(parents=True, exist_ok=True)
    known = json.loads((source / "layers.json").read_text("utf-8"))
    layers = {}
    for first, tiers in BETTER.items():
        for tier in tiers:
            name = derive(source, to, first, tier)
            if f"{first}_far" in known:
                layers[f"{name}_far"] = known[f"{first}_far"]
            print(name)
    (to / "layers.json").write_text(json.dumps(layers, indent=1), "utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
