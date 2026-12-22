"""Finds parts that run through each other while a machine turns.

    python clash.py OUT TURNS AREA...       OUT holds the built areas, TURNS of the drive shaft are looked at in 16 steps

Prints, for each pair of nodes, the places where their surfaces cross and in how many of the steps. "still" is all that
does not move. Teeth that touch, axles in their bearings and pins in their holes are fine; everything else must go.
"""
import argparse
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make  # noqa: E402
import moves  # noqa: E402

STEPS, ROOM = 16, .08       # crossings in the same cube of this many metres count as one


def clashes(out, turns, areas):
    things = [t for t in make.fetch(out, areas) if t.type == "MESH"]
    run = moves.Moves(areas[0].split("/")[0], things)
    faces = {t: [tuple(p.vertices) for p in t.data.polygons] for t in things}
    trees, seen = {}, {}
    for step in range(STEPS):
        run.show(turns * step / STEPS)
        bpy.context.view_layer.update()
        for t in things:
            if step == 0 or t in run.rows:
                spots = [t.matrix_world @ v.co for v in t.data.vertices]
                trees[t] = None if t.hide_render or not spots else (spots, BVHTree.FromPolygons(spots, faces[t]))
        for i, a in enumerate(things):
            for b in things[i + 1:]:
                if not trees[a] or not trees[b] or (step and a not in run.rows and b not in run.rows):
                    continue
                for p, _ in trees[a][1].overlap(trees[b][1]):
                    middle = sum((trees[a][0][k] for k in faces[a][p]), start=trees[a][0][0] * 0) / len(faces[a][p])
                    names = tuple(t.name.split(".")[0] for t in (a, b))
                    seen.setdefault((names, tuple(round(v / ROOM) for v in middle)), set()).add(step)
    return seen


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("out", type=Path)
    ask.add_argument("turns", type=float)
    ask.add_argument("areas", nargs="+")
    a = ask.parse_args()
    pairs = {}
    for (names, room), steps in sorted(clashes(a.out, a.turns, a.areas).items()):
        pairs.setdefault(names, []).append((np.round(np.array(room) * ROOM, 2).tolist(), len(steps)))
    for names, spots in pairs.items():
        print(f"{names[0]} and {names[1]}: {len(spots)} places")
        for place, count in sorted(spots, key=lambda s: -s[1])[:12]:
            print(f"    {place} in {count} of {STEPS} steps")
    print("nothing crosses" if not pairs else f"{len(pairs)} pairs")


if __name__ == "__main__":
    main()
