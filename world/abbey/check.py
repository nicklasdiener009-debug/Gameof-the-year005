"""Measures the models against the boxes that stop a body: python check.py [building ...]

in the way    something seen stands more than 15 cm into free room, lower than 1.9 m over a floor: one walks through it
unseen        a box that a body runs into, or a floor it stands on, with nothing to see within 35 cm (floors: 12 cm)
"""
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import look
import stage
from record import plan

OUT, DEEP, HEAD, SKIN = .15, .35, 1.9, .12


def solid(place):
    """Low and high corners of a place's boxes, x, north, up, and which of them can be stood on."""
    kinds = [plan.KINDS[k] for k, _ in place.blocks]
    at = np.array([b for _, b in place.blocks], "f8") / 1000
    middle = np.array([place.x, place.z, 0])
    low, high = at[:, [0, 2, 1]] - middle, at[:, [3, 5, 4]] - middle
    stands = np.array([k in ("floor", "stairs") for k in kinds]) | ((high[:, 2] < 1.35) & (low[:, 2] < .1))
    return kinds, low, high, stands


def floor_under(p, low, high, stands):
    """Height of the floor below each point; the ground is 0."""
    out = np.zeros(len(p))
    for lo, hi in zip(low[stands], high[stands]):
        on = (np.abs(p[:, :2] - (lo + hi)[:2] / 2) < (hi - lo)[:2] / 2 + .05).all(1) & (hi[2] <= p[:, 2] + .16)
        out[on] = np.maximum(out[on], hi[2])
    return out


def in_the_way(rows, low, high, stands):
    found = []
    for name, numbers, at, turn, stretch in rows:
        mesh = look.built(name, numbers, 0)
        m = np.array(look.turned(at, turn, stretch))
        v = np.empty(len(mesh.vertices) * 3, "f4")
        mesh.vertices.foreach_get("co", v)
        mesh.calc_loop_triangles()
        tri = np.empty(len(mesh.loop_triangles) * 3, "i4")
        mesh.loop_triangles.foreach_get("vertices", tri)
        v = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        a, b, c = (v[tri.reshape(-1, 3)[:, i]] for i in range(3))
        # Points all over each triangle, not only at its corners.
        n = int(np.clip(np.ceil(max(np.linalg.norm(b - a, axis=1).max(), np.linalg.norm(c - a, axis=1).max()) / .4), 2, 12))
        p = np.concatenate([a + (b - a) * i / n + (c - a) * j / n for i in range(n + 1) for j in range(n + 1 - i)])
        p = np.unique(np.round(p / .06).astype("i4"), axis=0) * .06
        near = ((low < p.max(0) + 1) & (high > p.min(0) - 1)).all(1)
        away = np.full(len(p), np.inf)
        for lo, hi in zip(low[near], high[near]):
            away = np.minimum(away, np.maximum(np.maximum(lo - p, p - hi), 0).max(1))
        over = p[:, 2] - floor_under(p, low, high, stands)
        # Above a roof or a wall nobody stands; `over` counts from the floor below all of them.
        bad = (away > OUT + .03) & (over < HEAD - .03) & (over > SKIN + .03)
        for lo, hi in zip(low[~stands & near], high[~stands & near]):
            bad &= ~((np.abs(p[:, :2] - (lo + hi)[:2] / 2) < (hi - lo)[:2] / 2 + OUT + .03).all(1) & (p[:, 2] > hi[2] - .05))
        if bad.sum() > 2:
            worst = p[bad][np.argmax(away[bad])]
            found.append((float(away[bad].max()) if np.isfinite(away[bad].max()) else 9.0, f"in the way  {stage.key(name, numbers)} at {np.round(at, 1).tolist()}: {bad.sum()} points, worst {np.round(worst, 2).tolist()}"))
    return found


def unseen(rows, kinds, low, high, stands):
    points, faces = [], []
    base = 0
    for name, numbers, at, turn, stretch in rows:
        mesh = look.built(name, numbers, 0)
        m = np.array(look.turned(at, turn, stretch))
        v = np.empty(len(mesh.vertices) * 3, "f4")
        mesh.vertices.foreach_get("co", v)
        points.append(v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
        mesh.calc_loop_triangles()
        tri = np.empty(len(mesh.loop_triangles) * 3, "i4")
        mesh.loop_triangles.foreach_get("vertices", tri)
        faces.append(tri.reshape(-1, 3) + base)
        base += len(v) // 3
    tree = BVHTree.FromPolygons(np.concatenate(points).tolist(), np.concatenate(faces).tolist(), all_triangles=True)
    free = lambda p: ~((p[:, None] > low[None] + .001) & (p[:, None] < high[None] - .001)).all(2).any(1)
    found = []
    for k, (kind, lo, hi) in enumerate(zip(kinds, low, high)):
        probes, ways, reach = [], [], []
        up = np.arange(lo[2] + .25, hi[2], .5) if hi[2] - lo[2] > .5 else np.array([(lo[2] + hi[2]) / 2])
        for axis in (0, 1):
            other = 1 - axis
            along = np.arange(lo[other] + .25, hi[other], .5) if hi[other] - lo[other] > .5 else np.array([(lo[other] + hi[other]) / 2])
            for side, face in ((-1, lo[axis]), (1, hi[axis])):
                p = np.zeros((len(along) * len(up), 3))
                p[:, other], p[:, 2] = np.repeat(along, len(up)), np.tile(up, len(along))
                p[:, axis] = face + side * .2
                probes.append(p), ways.append(np.tile([-side if i == axis else 0 for i in range(3)], (len(p), 1))), reach.append(np.full(len(p), .2 + DEEP))
        if stands[k]:
            x, y = (np.arange(lo[i] + .25, hi[i], .5) if hi[i] - lo[i] > .5 else np.array([(lo[i] + hi[i]) / 2]) for i in (0, 1))
            p = np.stack([np.repeat(x, len(y)), np.tile(y, len(x)), np.full(len(x) * len(y), hi[2] + .2)], 1)
            probes.append(p), ways.append(np.tile([0, 0, -1], (len(p), 1))), reach.append(np.full(len(p), .2 + SKIN + .02))
        p, w, r = np.concatenate(probes), np.concatenate(ways), np.concatenate(reach)
        use = free(p) & (p[:, 2] - floor_under(p, low, high, stands) < 2.0) & (p[:, 2] > 0)
        lost = [q for q, d, far in zip(p[use], w[use], r[use]) if tree.ray_cast(Vector(q), Vector(d), far)[0] is None]
        if lost:
            found.append((len(lost) / max(1, use.sum()), f"unseen      {kind} {np.round(lo, 1).tolist()} to {np.round(hi, 1).tolist()}: {len(lost)} of {use.sum()} places, first {np.round(lost[0], 2).tolist()}"))
    return found


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    stage.load()

    rows, places = stage.layout(sys.argv[1:])
    bad = 0
    for name, mine in rows.items():
        here = places[name]
        kinds, low, high, stands = solid(here)
        walls = [low, high, stands]
        if here.z < -400:                               # the halls of the crypt stand open to each other
            for other in places.values():
                if other.z < -400 and other is not here:
                    _, a, b, s = solid(other)
                    move = np.array([other.x - here.x, other.z - here.z, 0])
                    walls = [np.concatenate([walls[0], a + move]), np.concatenate([walls[1], b + move]), np.concatenate([walls[2], s])]
        found = sorted(in_the_way(mine, *walls) + unseen(mine, kinds, low, high, stands), reverse=True)
        bad += len(found)
        print(f"{name}: {len(mine)} pieces, {len(found)} faults")
        for _, text in found[:40]:
            print("  ", text)
    raise SystemExit(bad > 0)
