"""python build.py OUT --content CONTENT [--only id ...] : makes the models, their levels and the texture sheet.

Every file in defs/ lists its models: MODELS = {model id: (function, id in the game data or None)}.
Models without an id there are small pieces that lie in long rows; they keep smaller shapes at a distance.
"""
import argparse
import importlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from kit import export, shapes  # noqa: E402


def all_models():
    out = {}
    for f in sorted(os.listdir(os.path.join(HERE, "defs"))):
        if f.endswith(".py") and f != "__init__.py":
            for id, entry in importlib.import_module("defs." + f[:-3]).MODELS.items():
                assert id not in out, f"{id} is defined twice"
                out[id] = entry
    return out


def levels(id, make, fine):
    for lod in range(4):
        m = shapes.Model(id, lod, fine)
        make(m)
        yield m


def main():
    a = argparse.ArgumentParser()
    a.add_argument("out")
    a.add_argument("--content", required=True, help="folder that holds machines/, transports/ and structures/")
    a.add_argument("--only", nargs="*")
    a = a.parse_args()
    if not os.path.exists(os.path.join(a.out, "kit_glow.png")):
        from kit import textures
        textures.save(a.out)
    data, models, problems = export.load_machines(a.content), all_models(), []
    os.makedirs(os.path.join(a.out, "triangles"), exist_ok=True)
    for id in a.only or models:
        export.clear()
        make, entry = models[id]
        entry = data[entry] if entry else {}
        count = []
        for m in levels(id, make, 1.0 if entry else .12):
            if m.lod == 0:
                export.add_ports(m, entry)
            count.append(sum(n.triangles() for n in m.nodes))
            problems += [f"{id}: {p}" for p in export.check(m, entry, count[-1])]
            export.shade(m)
            export.build(m, a.out)
            if m.lod == 0:
                export.empties(m)
        export.write(os.path.join(a.out, id + ".glb"))
        json.dump(count, open(os.path.join(a.out, "triangles", id + ".json"), "w"))
        print(id, "triangles per level", count, flush=True)
    for p in problems:
        print("PROBLEM", p)
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
