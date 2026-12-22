"""The place where the recorded duel is shown: a round court of old masonry, before Unreal sees it.

    make(pictures, target)   pictures: the folder `court` of the pack `fighters`; target: Data/Made/models/fighters

court_floor.glb is the paved ground, court_side.glb one twelfth of the wall around it, with its buttress, crown and torch.
Stones and blocks stand out as real shapes, from the height pictures. Directions as in our models: y up, metres.
Everything is counted from the middle of the court; the side stands in the middle of its wall and looks along +z, inwards.
"""
import shutil
from pathlib import Path

import numpy as np

import turn

SIDES, RADIUS, HEIGHT = 12, 10.5, 4.6
WIDE = 2 * RADIUS * np.tan(np.pi / SIDES)
# metres that one picture covers
FLOOR, BLOCK = 2.4, 3.0
PICTURES = [f"{name}_{end}.jpg" for name in ("cobble", "block") for end in ("d", "n", "r", "h")]


class Shape:
    """Triangles by material."""

    def __init__(self):
        self.parts = {}

    def add(self, material, corners, normals, places, triangles):
        self.parts.setdefault(material, []).append([np.asarray(a, np.float32) for a in (corners, normals, places)] + [np.asarray(triangles, np.uint32)])

    def sheet(self, material, corners, places):
        """A grid of corners [rows, columns, 3], seen from where rows x columns points to."""
        along, across = np.gradient(corners, axis=1), np.gradient(corners, axis=0)
        normals = np.cross(along, across)
        normals /= np.linalg.norm(normals, axis=-1, keepdims=True)
        rows, columns = corners.shape[:2]
        at = np.arange(rows * columns).reshape(rows, columns)
        a, b, c, d = at[:-1, :-1], at[:-1, 1:], at[1:, 1:], at[1:, :-1]
        triangles = np.stack([a, b, c, a, c, d], -1).reshape(-1, 3)
        self.add(material, corners.reshape(-1, 3), normals.reshape(-1, 3), places.reshape(-1, 2), triangles)

    def face(self, material, corners, scale=1.0, shift=(0.0, 0.0)):
        """A flat piece with its corners against the clock, and pictures laid on by its direction."""
        corners = np.asarray(corners, float)
        normal = np.cross(corners[1] - corners[0], corners[2] - corners[0])
        long = np.linalg.norm(normal)
        if long < 1e-9:
            return
        normal /= long
        way = np.abs(normal).argmax()
        u, v = ((2, 1), (0, 2), (0, 1))[way]
        places = np.stack([corners[:, u] + shift[0], -corners[:, v] + shift[1]], 1) / scale
        fan = [(0, i, i + 1) for i in range(1, len(corners) - 1)]
        self.add(material, corners, np.tile(normal, (len(corners), 1)), places, fan)

    def block(self, material, low, high, edge=0.03, scale=BLOCK, top=None, shift=(0.0, 0.0)):
        """A block with broken edges. `top`: how much smaller each side is at the top."""
        low, high = np.asarray(low, float), np.asarray(high, float)
        middle, half = (low + high) / 2, (high - low) / 2
        slim = np.asarray(top if top is not None else (0.0, 0.0), float)

        def at(sign, axis):
            """The corner at these signs, on the face of this axis."""
            p = middle + sign * (half - edge * (np.arange(3) != axis))
            if sign[1] > 0:
                p[[0, 2]] -= sign[[0, 2]] * slim
            return p
        for axis in range(3):
            u, v = (axis + 1) % 3, (axis + 2) % 3
            for s in (-1, 1):
                def corner(a, b, of=axis):
                    sign = np.empty(3)
                    sign[axis], sign[u], sign[v] = s, a, b
                    return at(sign, of)
                ring = [corner(-1, -1), corner(1, -1), corner(1, 1), corner(-1, 1)]
                self.face(material, ring if s > 0 else ring[::-1], scale, shift)
                # the broken edge towards the next axis
                for t in (-1, 1):
                    strip = [corner(t, -1), corner(t, 1), corner(t, 1, u), corner(t, -1, u)]
                    self.face(material, strip[::-1] if s * t > 0 else strip, scale, shift)
        for sign in np.array(np.meshgrid([-1, 1], [-1, 1], [-1, 1])).reshape(3, -1).T:
            three = [at(sign, axis) for axis in range(3)]
            self.face(material, three if sign.prod() > 0 else three[::-1], scale, shift)

    def tube(self, material, points, radii, sides=10):
        """A round bar along these points."""
        points = np.asarray(points, float)
        radii = np.broadcast_to(radii, len(points))
        way = np.gradient(points, axis=0)
        way /= np.linalg.norm(way, axis=1, keepdims=True)
        side = np.cross(way, [0.31, 0.17, 0.93])
        side /= np.linalg.norm(side, axis=1, keepdims=True)
        other = np.cross(way, side)
        round_ = np.linspace(0, 2 * np.pi, sides + 1)[:, None, None]
        rings = points + (np.cos(round_) * side - np.sin(round_) * other) * radii[:, None]
        length = np.concatenate([[0], np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()])
        places = np.stack(np.broadcast_arrays(np.linspace(0, 1, sides + 1)[:, None], length), -1)
        self.sheet(material, rings, places)

    def write(self, file, name):
        out, views, accessors, primitives = bytearray(), [], [], []

        def store(table, kind, code, **more):
            views.append({"buffer": 0, "byteOffset": len(out), "byteLength": table.nbytes})
            out.extend(table.tobytes())
            accessors.append({"bufferView": len(views) - 1, "componentType": code, "count": table.size if kind == "SCALAR" else len(table), "type": kind, **more})
            return len(accessors) - 1
        for number, group in enumerate(self.parts.values()):
            starts = np.cumsum([0] + [len(part[0]) for part in group])
            corners, normals, places = (np.concatenate([part[k] for part in group]) for k in range(3))
            triangles = np.concatenate([part[3] + np.uint32(start) for part, start in zip(group, starts)])
            primitives.append({"attributes": {
                "POSITION": store(corners, "VEC3", 5126, min=corners.min(0).tolist(), max=corners.max(0).tolist()),
                "NORMAL": store(normals, "VEC3", 5126), "TEXCOORD_0": store(places, "VEC2", 5126)},
                "indices": store(triangles.reshape(-1), "SCALAR", 5125), "material": number})
        turn.write(file, {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}],
                          "meshes": [{"name": name, "primitives": primitives}], "materials": [{"name": m} for m in self.parts],
                          "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(out)}]}, out)


def heights(file):
    """The height picture as a function of places in pictures, 0 to 1."""
    from PIL import Image
    table = np.asarray(Image.open(file).convert("L").resize((512, 512), Image.BOX), float) / 255
    low, high = np.percentile(table, (1, 99))
    table = np.clip((table - low) / (high - low), 0, 1)

    def at(u, v):
        x, y = u * 512 - 0.5, v * 512 - 0.5
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        a, b = x - i, y - j
        t = lambda m, n: table[n % 512, m % 512]
        return (t(i, j) * (1 - a) + t(i + 1, j) * a) * (1 - b) + (t(i, j + 1) * (1 - a) + t(i + 1, j + 1) * a) * b
    return at


def floor(stones):
    """Fine where they fight, coarser towards the wall. The tops of the stones are at height 0, where the feet stand."""
    shape = Shape()
    line = np.concatenate([np.arange(-11.5, -6, 0.1), np.arange(-6, 6, 0.03), np.arange(6, 11.6, 0.1)])
    x, z = np.meshgrid(line, line)
    u, v = x / FLOOR, z / FLOOR
    y = (stones(u, v) - 1) * 0.022
    # lower along the wall, where the water runs
    far = np.hypot(x, z)
    y -= 0.05 * np.clip((far - 8.6) / 1.2, 0, 1) ** 2
    shape.sheet("cobble", np.stack([x, y, z], -1)[::-1], np.stack([u, v], -1)[::-1])
    return shape


def side(blocks):
    """The wall stands at z = 0 and its inner side looks along +z."""
    shape = Shape()
    x, y = np.meshgrid(np.linspace(-WIDE / 2, WIDE / 2, 150), np.linspace(-0.1, HEIGHT, 125))
    u, v = x / BLOCK, -y / BLOCK
    out = blocks(u, v) * 0.05 + 0.10 * np.clip(1 - y / 1.6, 0, 1) ** 1.5
    shape.sheet("block", np.stack([x, y, out], -1), np.stack([u, v], -1))
    # the crown: a course that sticks out on small stones, then a wall with gaps
    for k in range(9):
        at = (k - 4) * WIDE / 9
        shape.block("block", (at - 0.10, HEIGHT - 0.24, -0.2), (at + 0.10, HEIGHT, 0.24), 0.025, shift=(k * 0.37, 0.2))
    for k in range(5):
        at = -WIDE / 2 + (k + 0.5) * WIDE / 5
        shape.block("block", (at - WIDE / 10 + 0.006, HEIGHT, -0.6), (at + WIDE / 10 - 0.006, HEIGHT + 0.22, 0.30), 0.03, shift=(k * 0.71, 0.4))
    for k in range(3):
        at = (k - 1) * WIDE / 3
        shape.block("block", (at - 0.52, HEIGHT + 0.22, -0.25), (at + 0.52, HEIGHT + 0.98, 0.22), 0.03, shift=(k * 0.93, 0.7))
        shape.block("block", (at - 0.58, HEIGHT + 0.98, -0.32), (at + 0.58, HEIGHT + 1.10, 0.29), 0.035, shift=(k * 0.53, 0.1), top=(0.05, 0.07))
    # the buttress stands over the seam to the next side
    turn_ = np.pi / SIDES
    pillar = Shape()
    for low, high, wide, deep in ((0.0, 0.42, 0.66, 0.86), (0.42, 2.9, 0.54, 0.70), (2.9, 3.9, 0.46, 0.52)):
        course = 0.42 if low == 0 else (high - low) / round((high - low) / 0.36)
        for k in range(round((high - low) / course)):
            y0 = low + k * course
            # blocks that lie across each other from course to course
            for s in (-1, 1):
                seam = 0.12 if k % 2 else -0.12
                a, b = (-wide, seam) if s < 0 else (seam, wide)
                pillar.block("block", (a + 0.004, y0 + 0.004, -0.3), (b - 0.004, y0 + course - 0.004, deep), 0.018, shift=(k * 0.61 + s * 0.3, k * 0.27))
        pillar.block("block", (-wide - 0.05, high - 0.03, -0.3), (wide + 0.05, high + 0.09, deep + 0.05), 0.03, top=(0.07, 0.09), shift=(high, 0.0))
    pillar.block("block", (-0.42, 3.99, -0.3), (0.42, HEIGHT - 0.24, 0.40), 0.03, top=(0.0, 0.0))
    c, s = np.cos(turn_), np.sin(turn_)
    matrix = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T
    for material, group in pillar.parts.items():
        for corners, normals, places, triangles in group:
            # turned halfway to the next side and moved to where the two meet
            shape.add(material, corners @ matrix.T + [-WIDE / 2, 0, 0], normals @ matrix.T, places, triangles)
    torch(shape)
    return shape


# where the flame burns, from the middle of a wall: up and inwards
FLAME = (0.0, 2.42, 0.62)


def torch(shape):
    """An iron basket on an arm, with coals and a flame in it."""
    _, up, out = FLAME
    shape.block("iron", (-0.07, up - 0.62, 0.02), (0.07, up - 0.10, 0.10), 0.012, 1.0)
    for y in (up - 0.54, up - 0.18):
        shape.block("iron", (-0.018, y - 0.018, 0.10), (0.018, y + 0.018, 0.125), 0.006, 1.0)
    bend = np.linspace(0, 1, 14)
    shape.tube("iron", np.stack([0 * bend, up - 0.50 + 0.26 * bend ** 2, 0.09 + (out - 0.09) * np.sin(bend * np.pi / 2)], 1), 0.016)
    ring = np.linspace(0, 2 * np.pi, 33)
    for y, wide in ((up - 0.22, 0.075), (up - 0.09, 0.125), (up + 0.05, 0.155)):
        shape.tube("iron", np.stack([wide * np.cos(ring), np.full(33, y), out + wide * np.sin(ring)], 1), 0.009, 8)
    for a in np.arange(10) * np.pi / 5:
        steps = np.linspace(0, 1, 9)
        wide = 0.03 + 0.135 * np.sin(steps * np.pi / 2)
        shape.tube("iron", np.stack([wide * np.cos(a), up - 0.26 + 0.36 * steps, out + wide * np.sin(a)], 1), np.linspace(0.008, 0.005, 9), 6)
    luck = np.random.default_rng(5)
    for _ in range(26):
        a, far, big = luck.uniform(0, 2 * np.pi), 0.10 * np.sqrt(luck.uniform()), luck.uniform(0.02, 0.036)
        p = np.array([far * np.cos(a), up - 0.12 + luck.uniform(0, 0.07), out + far * np.sin(a)])
        shape.block("coal", p - big, p + big, big * 0.35, 1.0)
    for _ in range(9):
        a, far, high = luck.uniform(0, 2 * np.pi), luck.uniform(0, 0.07), luck.uniform(0.16, 0.38)
        steps = np.linspace(0, 1, 12)
        sway = 0.03 * np.sin(steps * 5 + luck.uniform(0, 6)) * steps
        middle = np.stack([far * np.cos(a) * (1 - steps * 0.6) + sway, up - 0.06 + high * steps, out + far * np.sin(a) * (1 - steps * 0.6) + sway[::-1]], 1)
        shape.tube("flame", middle, 0.034 * np.sin(np.pi * np.clip(steps * 0.8 + 0.2, 0, 1)) + 0.0008, 8)


def make(pictures, target):
    pictures, target = Path(pictures), Path(target)
    missing = [name for name in PICTURES if not (pictures / name).exists()]
    if missing:
        raise FileNotFoundError(f"{pictures}: {', '.join(missing)}")
    target.mkdir(parents=True, exist_ok=True)
    floor(heights(pictures / "cobble_h.jpg")).write(target / "court_floor.glb", "court_floor")
    side(heights(pictures / "block_h.jpg")).write(target / "court_side.glb", "court_side")
    for name in PICTURES:
        if not name.endswith("_h.jpg"):
            shutil.copyfile(pictures / name, target / name)
