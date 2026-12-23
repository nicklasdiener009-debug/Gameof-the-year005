#!/usr/bin/env python3
"""The abbey's models for the game: one .glb per different piece, and where every copy stands.

    python gamemodels.py OUTDIR [--level 1]      needs bpy; a few minutes the first time

OUTDIR/meshes/*.glb and OUTDIR/abbey.ffmodels (JSON). Metres in the map's own axes: x east, y up, z north,
`turn` in degrees from east towards north, `scale` along the model's own axes. The models are glTF (y up,
z south). `over` lists the buildings the models cover, as boxes x0, z0, x1, z1: the plain stand-in blocks
inside them need not be drawn (they still stop bodies). Not in git: the files are large.
"""
import hashlib
import json
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import build_abbey  # noqa: E402
import look  # noqa: E402
import stage  # noqa: E402


def floors():
    """{building: the height of its floor in the map}, as build_abbey.py lays them."""
    plan = json.loads((HERE.parents[1] / "docs/plan/world-art/map/expedition.json").read_text("utf-8"))
    heights = build_abbey.build(plan)[1]
    size, cell = build_abbey.SIZE, build_abbey.CELL
    named = lambda p: p["name"].lower().replace("'", "").replace(" ", "_")
    above = {named(p): float(heights[round((p["z"] + size / 2) / cell), round((p["x"] + size / 2) / cell)]) / 100 for p in plan["buildings"]}
    return above | {named(p): build_abbey.CRYPT_FLOOR for p in plan["crypt"]}


def main():
    out = Path(sys.argv[1])
    level = int(sys.argv[sys.argv.index("--level") + 1]) if "--level" in sys.argv else 1
    (out / "meshes").mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage.load()
    rows, places = stage.layout()
    height = floors()
    names, copies, over, tris = {}, [], [], 0
    for building, mine in rows.items():
        place = places[building]
        ground, xs, zs = height[building], [], []
        for piece, numbers, at, turn, stretch in mine:
            key = stage.key(piece, numbers)
            if key not in names:
                file = f"{piece}-{hashlib.sha1(key.encode()).hexdigest()[:8]}"
                mesh = look.built(piece, numbers, level)
                thing = bpy.data.objects.new(file, mesh)
                bpy.context.scene.collection.objects.link(thing)
                thing.select_set(True)
                bpy.ops.export_scene.gltf(filepath=str(out / "meshes" / f"{file}.glb"), export_format="GLB", use_selection=True,
                                          export_yup=True, export_extras=True)
                bpy.data.objects.remove(thing)
                names[key] = (len(names), file, look.triangles(mesh))
            number, _, n = names[key]
            tris += n
            x, z, y = place.x + at[0], place.z + at[1], ground + at[2]
            copies.append([number, round(x, 3), round(y, 3), round(z, 3), round(turn, 2), *(round(s, 3) for s in stretch)])
            xs.append(x)
            zs.append(z)
        over.append([building, round(min(xs) - 1, 1), round(min(zs) - 1, 1), round(max(xs) + 1, 1), round(max(zs) + 1, 1)])
    (out / "abbey.ffmodels").write_text(json.dumps({"meshes": [f for _, f, _ in sorted(names.values())], "copies": copies, "over": over},
                                                   separators=(",", ":")))
    size = sum(f.stat().st_size for f in (out / "meshes").glob("*.glb"))
    print(f"{len(names)} meshes ({size / 1e6:.0f} MB), {len(copies)} copies, {tris} triangles in all at level {level}")


if __name__ == "__main__":
    main()
