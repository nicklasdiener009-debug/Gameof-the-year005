#!/usr/bin/env python3
"""The extraction maps' models for the game: one .glb per different piece, and where every copy stands.

    python gamemodels.py OUTDIR [abbey kings_road salt_mine] [--level 1]      needs bpy; a few minutes the first time

OUTDIR/meshes/*.glb and OUTDIR/<map>.ffmodels (JSON). Metres in the map's own axes: x east, y up, z north,
`turn` in degrees from east towards north, `scale` along the model's own axes. The models are glTF (y up,
z south). `over` lists the buildings the models cover, as boxes x0, z0, x1, z1: the plain stand-in blocks
inside them need not be drawn (they still stop bodies). Not in git: the files are large.
"""
import hashlib
import json
import random
import sys
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import abbey_blocks  # noqa: E402
import bigmap  # noqa: E402
import build_abbey  # noqa: E402
import export  # noqa: E402
import interiors  # noqa: E402
import look  # noqa: E402
import mineroofs  # noqa: E402
import mineworks  # noqa: E402
import stage  # noqa: E402


def floors():
    """{building: the height of its floor in the map}, as build_abbey.py lays them."""
    plan = json.loads((HERE.parents[1] / "docs/plan/world-art/map/expedition.json").read_text("utf-8"))
    heights = build_abbey.build(plan)[1]
    size, cell = build_abbey.SIZE, build_abbey.CELL
    named = lambda p: p["name"].lower().replace("'", "").replace(" ", "_")
    above = {named(p): float(heights[round((p["z"] + size / 2) / cell), round((p["x"] + size / 2) / cell)]) / 100 for p in plan["buildings"]}
    return above | {named(p): build_abbey.CRYPT_FLOOR for p in plan["crypt"]}


MOST = 30_000                                           # triangles of one mesh


def made(name, make):
    """A piece of its own for the game, next to the designed ones."""
    if name not in stage.PIECES:
        make.__name__, make.__module__ = name, "gamemodels"
        stage.piece(tris=bigmap.ANY)(make)
    return name


def abbey():
    """(piece, numbers, x, y, z, turn, scale) for every copy, and the boxes they cover."""
    rows, places = stage.layout()
    height = floors()
    copies, over = [], []
    for building, mine in rows.items():
        place, ground = places[building], height[building]
        xs, zs = [], []
        for piece, numbers, at, turn, stretch in mine:
            copies.append((piece, numbers, place.x + at[0], ground + at[2], place.z + at[1], turn, stretch))
            xs.append(copies[-1][2])
            zs.append(copies[-1][4])
        over.append([building, min(xs) - 1, min(zs) - 1, max(xs) + 1, max(zs) + 1])
    return copies, over


def one(piece, x, z, turn=0, y=export.GROUND_AT):
    return (piece, {}, x, y, z, turn, (1, 1, 1))


def round_(name, x, z, w, d):
    return [name, x - w / 2 - .7, z - d / 2 - .7, x + w / 2 + .7, z + d / 2 + .7]


def kings_road():
    """The houses with what is in them, and what the loot list puts along the road."""
    shell_rows = [r for r in export.rows("building_shells.json") if r["map"] == "kings_road"]
    copies, over = [], []
    for r in shell_rows:
        kind = "watchtower" if r["kind"] == "tower" and r["w"] < 9 else r["kind"]
        name = made(f"shell_{kind}_{r['w']}x{r['d']}", lambda level, k=kind, w=r["w"], d=r["d"]: bigmap.KINDS[k](w, d))
        copies.append(one(name, r["x"], r["y"]))
        over.append(round_(r["place"], r["x"], r["y"], r["w"], r["d"]))
    out = export.kings_road()[0]
    for s in interiors.buildings():
        if s["map"] != "kings_road":
            continue
        above = interiors.upstairs(s)[1] if s["kind"] in interiors.ABOVE else []

        def fit(level, s=s, above=above):
            interiors.block(interiors.FLOOR_OF.get(s["kind"], interiors.PALE), (-s["w"] / 2, -s["d"] / 2, -.25), (s["w"] / 2, s["d"] / 2, .01), leave="d")
            interiors.dress(s)
            for k, (thing, x, y, turn, *_) in enumerate(interiors.laid(s)):
                if thing != "stairs":                   # built below, where the pack has it
                    with mineworks.at(x, y, turn):
                        interiors.THINGS[thing][3](k)
            for k, (thing, x, y, turn, *_) in enumerate(above):
                with mineworks.at(x, y, turn), interiors.placed((0, 0, export.UP)):
                    interiors.THINGS[thing][3](k + 1)
            # The stair and the boards upstairs are the pack's own boxes, so that one sees what one stands on.
            for k, at in out.blocks:
                kind = abbey_blocks.KINDS[k]
                x0, y0, z0, x1, y1, z1 = (v / 1000 for v in at)
                if kind in ("floor", "stairs") and abs((x0 + x1) / 2 - s["x"]) < s["w"] / 2 and abs((z0 + z1) / 2 - s["y"]) < s["d"] / 2:
                    interiors.block("oak", (x0 - s["x"], z0 - s["y"], y0 - export.GROUND_AT), (x1 - s["x"], z1 - s["y"], y1 - export.GROUND_AT))
        copies.append(one(made("fit_" + interiors.name_of(s)[4:], fit), s["x"], s["y"]))
    for r in export.rows("loot_spots.json"):
        if r["map"] == "kings_road" and r["piece"] in stage.PIECES:
            copies.append(one(r["piece"], r["x"], r["z"], r["turn"]))
            over.append(round_(r["place"], r["x"], r["z"], 1.6, 1.6))
    return copies, over


def salt_mine():
    """The chambers with their roofs, the galleries of each level in one piece, adits, ladders."""
    dug = export.rows("mine_galleries.json")
    copies, over = [], []
    roofs = export.salt_mine()[0]
    for s in mineworks.chambers():
        x = s["x"] + export.ASIDE[s["level"]]
        copies.append(one(mineworks.scene_name(s["place"]), x, s["y"]))
        name = made("roof_" + mineworks.scene_name(s["place"]), lambda level, s=s: mineroofs.ceiling(s))
        copies.append(one(name, x, s["y"]))
    for level, runs in dug["walls"].items():
        level = int(level)
        east = export.ASIDE[level]

        def walls(lv, runs=runs, level=level, east=east):
            d = random.Random(level)
            face = "salt" if level == 3 else "rock"
            for x0, z0, x1, z1 in runs:
                wide, deep = x1 - x0, z1 - z0
                n = max(1, round(max(wide, deep) / 2.6))
                for k in range(n):
                    u = (k + .5) / n
                    x, z = (x0 + wide * u, (z0 + z1) / 2) if wide > deep else ((x0 + x1) / 2, z0 + deep * u)
                    size = (wide / n + .2 if wide > deep else wide + .1, deep / n + .2 if deep >= wide else deep + .1, 4.0)
                    mineworks.crag(face, (x, z, 2.0), size, 1, d.randrange(999))
            for k, at in roofs.blocks:
                bx0, y0, bz0, bx1, y1, bz1 = (v / 1000 for v in at)
                if abbey_blocks.KINDS[k] == "roof" and y0 - export.GROUND_AT < 3.7 and abs((bx0 + bx1) / 2 - east) < 225:
                    interiors.block(face, (bx0 - east, bz0, 3.6), (bx1 - east, bz1, 4.0))
        copies.append(one(made(f"galleries_{level}", walls), east, 0))
        over.append([f"level {level}", min(r[0] for r in runs) + east - 14, min(r[1] for r in runs) - 14,
                     max(r[2] for r in runs) + east + 14, max(r[3] for r in runs) + 14])
    for e in dug["exits"]:
        if e["kind"] != "cage":
            copies.append(one("adit", e["x"] + export.ASIDE[e["level"]], e["y"], {"N": 0, "S": 180, "W": 90, "E": -90}[e["way"]]))
    for c in dug["connectors"]:
        upper, lower = c["levels"]
        copies.append(one("ladder_head", c["x"] + export.ASIDE[upper], c["y"]))
        copies.append(one("ladder_foot", c.get("x2", c["x"]) + export.ASIDE[lower], c.get("y2", c["y"])))
    return copies, over


def main():
    level = int(sys.argv[sys.argv.index("--level") + 1]) if "--level" in sys.argv else 1
    args = [a for i, a in enumerate(sys.argv) if i and sys.argv[i - 1] != "--level" and a != "--level"]
    out, maps = Path(args[0]), args[1:] or list(MAPS)
    (out / "meshes").mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage.load()
    exported = {}
    for name in maps:
        rows, over = MAPS[name]()
        names, copies, tris = {}, [], 0
        for piece, numbers, x, y, z, turn, stretch in rows:
            key = stage.key(piece, numbers)
            if key not in exported:
                file = f"{piece}-{hashlib.sha1(key.encode()).hexdigest()[:8]}"
                mesh = look.built(piece, numbers, level)
                thing = bpy.data.objects.new(file, mesh.copy())
                bpy.context.scene.collection.objects.link(thing)
                if look.triangles(thing.data) > MOST:          # chambers of crags come out far too heavy
                    look.thinned(thing, MOST)
                thing.select_set(True)
                bpy.ops.export_scene.gltf(filepath=str(out / "meshes" / f"{file}.glb"), export_format="GLB", use_selection=True,
                                          export_yup=True, export_extras=True)
                have = look.triangles(thing.data)
                bpy.data.objects.remove(thing)
                exported[key] = (file, have)
            file, n = exported[key]
            number = names.setdefault(file, len(names))
            tris += n
            copies.append([number, round(x, 3), round(y, 3), round(z, 3), round(turn, 2), *(round(s, 3) for s in stretch)])
        (out / f"{name}.ffmodels").write_text(json.dumps({"meshes": list(names), "copies": copies,
                                                          "over": [[o[0], *(round(v, 1) for v in o[1:])] for o in over]}, separators=(",", ":")))
        size = sum((out / "meshes" / f"{f}.glb").stat().st_size for f in names)
        print(f"{name}: {len(names)} meshes ({size / 1e6:.0f} MB), {len(copies)} copies, {tris} triangles in all at level {level}")


MAPS = {"abbey": abbey, "kings_road": kings_road, "salt_mine": salt_mine}


if __name__ == "__main__":
    main()
