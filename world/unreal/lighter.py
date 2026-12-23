"""Lighter versions of small plants, for further away.

Unreal's Nanite can't join loose blades: far grass stays as dear as near grass. So each plant gets steps
like the trees have: first the same blades with fewer bends, then fewer and wider ones that cover as much.
brook_files.py makes them. For files that were made without them, about a minute:

    python3 world/unreal/lighter.py [unreal/Data/Made/brook]
"""
import heapq
import json
import struct
import sys
from pathlib import Path

import numpy as np

import trees

# From so many metres on each step stands in. The first is what one sees at one's feet.
FROM = [0, 4, 10, 25, 55]
# Triangles of each step, for shapes whose name starts like this.
STEPS = {
    "turf_high": (7500, 3000, 800, 180, 60), "turf": (7000, 2400, 600, 340, 220), "heather": (8000, 3400, 800, 360, 220),
    "fern": (1600, 800, 260, 90, 40), "nettle": (2400, 900, 300, 100, 40), "celandine": (900, 300, 80, 24, 12),
    "reed": (1400, 700, 300, 120, 60), "shrub": (5000, 2200, 700, 220, 80), "weld": (2000, 1000, 320, 120, 50),
    "woad": (2400, 1000, 320, 120, 50), "madder": (1800, 900, 320, 120, 50),
}
# A piece is made at most so many times as wide; a single triangle at most this part of its length.
WIDEST, WIDE = 1.6, .25


def of_shape(name):
    return next((many for start, many in STEPS.items() if name.startswith(start)), None)


def write(parts, path):
    """Like trees.write, and beside it the lighter versions, <name>_far1 and on, if this plant has them."""
    many = of_shape(path.stem)
    if not many:
        return trees.write(parts, path)
    (kind, part), = parts.items()
    return [trees.write({kind: step(part, most)}, path.with_name(f"{path.stem}{f'_far{k}' if k else ''}.glb")) for k, most in enumerate(many)][0]


def weld(p, i):
    """The first corner at each place, for every corner; triangles without a face left out."""
    _, first, same = np.unique(np.round(p, 5), axis=0, return_index=True, return_inverse=True)
    i = first[same.ravel()][i]
    return i[(i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 0] != i[:, 2])]


def pieces(count, i):
    """For each corner the lowest corner that hangs together with it."""
    of = np.arange(count)
    while True:
        low = of[i].min(1)
        new = of.copy()
        for k in range(3):
            np.minimum.at(new, i[:, k], low)
        new = new[new]
        if (new == of).all():
            return of
        of = new


def face(p, i):
    n = np.cross(p[i[:, 1]] - p[i[:, 0]], p[i[:, 2]] - p[i[:, 0]])
    size = np.linalg.norm(n, axis=1)
    return n / np.maximum(size, 1e-12)[:, None], size / 2


def fewer(p, i, most):
    """The same shape with at most `most` triangles, as far as every piece keeps one. Corners only move onto
    corners that are there, so that pictures, colours and normals stay right."""
    n, area = face(p, i)
    planes = np.zeros((len(p), 4, 4))

    def pull(corners, normal, weight):
        plane = np.concatenate([normal, -(normal * p[corners]).sum(1)[:, None]], 1)
        np.add.at(planes, corners, plane[:, :, None] * plane[:, None, :] * weight[:, None, None])

    for k in range(3):
        pull(i[:, k], n, area)
    # Along an open edge a wall stands up, so that the outline holds.
    edges = np.concatenate([i[:, [0, 1]], i[:, [1, 2]], i[:, [2, 0]]])
    key = np.sort(edges, 1) @ np.array([len(p), 1])
    _, at, many = np.unique(key, return_inverse=True, return_counts=True)
    open_ = many[at.ravel()] == 1
    a, b = edges[open_].T
    along = p[b] - p[a]
    wall = np.cross(along, np.tile(n, (3, 1))[open_])
    wall /= np.maximum(np.linalg.norm(wall, axis=1), 1e-12)[:, None]
    for corner in (a, b):
        pull(corner, wall, (along ** 2).sum(1))

    faces = [list(t) for t in i.tolist()]
    at_corner = {}
    for f, t in enumerate(faces):
        for c in t:
            at_corner.setdefault(c, set()).add(f)
    of = pieces(len(p), i)
    left = dict(zip(*np.unique(of[i[:, 0]], return_counts=True)))
    alive, q = len(faces), np.concatenate([p, np.ones((len(p), 1))], 1)
    age = np.zeros(len(p), int)

    def cost(a, b):
        """Of moving corner a onto b."""
        return float(q[b] @ (planes[a] + planes[b]) @ q[b]) + 1e-12 * float(((p[a] - p[b]) ** 2).sum())

    heap = [(cost(x, y), x, y, 0, 0) for x, y in {tuple(e) for e in np.concatenate([edges, edges[:, ::-1]]).tolist()}]
    heapq.heapify(heap)
    while alive > most and heap:
        _, a, b, was_a, was_b = heapq.heappop(heap)
        if age[a] != was_a or age[b] != was_b or a not in at_corner or b not in at_corner:
            continue
        gone = at_corner[a] & at_corner[b]
        if not gone or left[of[a]] <= len(gone):
            continue
        moved = at_corner[a] - gone
        turned = False
        for f in moved:
            old = p[faces[f]]
            new = p[[b if c == a else c for c in faces[f]]]
            x, y = np.cross(old[1] - old[0], old[2] - old[0]), np.cross(new[1] - new[0], new[2] - new[0])
            if x @ y <= .2 * np.sqrt((x @ x) * (y @ y)):
                turned = True
                break
        if turned:
            continue
        for f in gone:
            for c in faces[f]:
                at_corner[c].discard(f)
        for f in moved:
            faces[f] = [b if c == a else c for c in faces[f]]
            at_corner[b].add(f)
        del at_corner[a]
        alive -= len(gone)
        left[of[a]] -= len(gone)
        planes[b] += planes[a]
        age[b] += 1
        around = {c for f in at_corner[b] for c in faces[f]} - {b}
        for c in around:
            heapq.heappush(heap, (cost(b, c), b, c, age[b], age[c]))
            heapq.heappush(heap, (cost(c, b), c, b, age[c], age[b]))
    return np.array([faces[f] for f in sorted(set().union(*at_corner.values()))])


def spikes(part, i, most, seed):
    """One triangle for each of `most` blades, from its foot to its tip, together as large as all blades were."""
    p, whole = np.asarray(part["p"], float), face(np.asarray(part["p"], float), i)[1]
    of = pieces(len(p), i)[i[:, 0]]
    names, at = np.unique(of, return_inverse=True)
    size = np.bincount(at.ravel(), whole)
    luck = np.random.default_rng(seed).random(len(names)) ** (1 / np.sqrt(np.maximum(size / size.max(), 1e-6)))
    corners, made = [], []
    for name in np.sort(names[np.argsort(-luck)[:most]]):
        mine = np.unique(i[of == name])
        foot = mine[p[mine, 1].argmin()]
        tip = mine[((p[mine] - p[foot]) ** 2).sum(1).argmax()]
        long = p[tip] - p[foot]
        side = np.cross(long, np.asarray(part["n"])[mine].mean(0))
        if np.linalg.norm(side) < 1e-9:
            side = np.cross(long, [1.0, .3, .2])
        corners.append((foot, foot, tip))
        made.append((p[foot], side / np.linalg.norm(side), p[tip], np.linalg.norm(long)))
    wide = 2 * whole.sum() / sum(one[3] for one in made)
    q = [(foot - side * w / 2, foot + side * w / 2, tip) for foot, side, tip, long in made for w in [min(wide, long * WIDE)]]
    corners = np.array(corners).ravel()
    return dict(p=np.array(q).reshape(-1, 3), i=np.arange(len(corners)).reshape(-1, 3), **{key: np.asarray(part[key])[corners] for key in ("n", "uv", "c")})


def step(part, most, seed=1):
    """One lighter version of a part of a plant: dict(p, n, uv, i, c) like trees.write takes."""
    p = np.asarray(part["p"], float)
    i = weld(p, np.asarray(part["i"]).reshape(-1, 3))
    if most < 2 * len(np.unique(pieces(len(p), i)[i[:, 0]])):
        return spikes(part, i, most, seed)
    if len(i) > most:
        whole = face(p, i)[1].sum()
        i = fewer(p, i, most)
        p = wider(p, i, whole)
    used, new = np.unique(i, return_inverse=True)
    return dict(p=p[used], i=new.reshape(-1, 3), **{key: np.asarray(part[key])[used] for key in ("n", "uv", "c")})


def wider(p, i, whole):
    """Each piece wider across its length, until all cover as much as before."""
    by = min(WIDEST, whole / face(p, i)[1].sum())
    p, of = p.copy(), pieces(len(p), i)[i[:, 0]]
    for name in np.unique(of) if by > 1.02 else ():
        mine = np.unique(i[of == name])
        middle = p[mine].mean(0)
        out = p[mine] - middle
        along = np.linalg.svd(out, full_matrices=False)[2][0]
        length = np.outer(out @ along, along)
        p[mine] = middle + length + (out - length) * by
    return p


def again(file):
    """Reads what trees.write wrote with one part, and writes it again with its steps."""
    data = file.read_bytes()
    size, = struct.unpack("<I", data[12:16])
    head, body = json.loads(data[20:20 + size]), data[28 + size:]
    one, = head["meshes"][0]["primitives"]

    def table(index):
        a = head["accessors"][index]
        view, kind = head["bufferViews"][a["bufferView"]], {5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]]
        wide = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        return np.frombuffer(body, kind, a["count"] * wide, view["byteOffset"]).reshape(-1, wide)

    p, n, uv, c = (table(one["attributes"][key]) for key in ("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0"))
    return write({head["materials"][0]["name"]: dict(p=p, n=n, uv=uv, c=c / 65535, i=table(one["indices"]).reshape(-1, 3).astype(int))}, file)


def main(folder):
    about = json.loads((folder / "brook.json").read_text("utf-8"))
    if about.get("lighter"):
        print("already there")
        return
    for name in about["shapes"]:
        if of_shape(name):
            about["shapes"][name] = again(folder / f"shapes/{name}.glb")
    about["lighter"], about["lighter_from"] = listed(about["shapes"]), FROM
    (folder / "brook.json").write_text(json.dumps(about, indent=1), "utf-8")
    print(f"{len(about['lighter'])} plants have lighter versions")


def listed(shapes):
    """How many steps each of these shapes has, if any."""
    return {name: len(of_shape(name)) for name in shapes if of_shape(name)}


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2] / "unreal/Data/Made/brook")
