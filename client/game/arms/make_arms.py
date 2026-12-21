"""Cuts the arms out of the whole character and dresses them: rolled linen, leather bracers with
brass buckles, and a smith's hammer. For the player's own eyes; others see the whole character.

    python3 make_arms.py character.glb arms.glb

character.glb is made by the world and look area (own work on a CC0 body).
"""
import io
import json
import struct
import sys

import numpy as np
from PIL import Image

KIND = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
TYPE = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
SMALL = 512
MATERIALS = [
    ("skin", (0.86, 0.80, 0.76), 0.0, 0.62, "skin"),
    ("linen", (0.62, 0.55, 0.45), 0.0, 0.95, "linen"),
    ("leather", (0.62, 0.50, 0.42), 0.0, 0.55, "leather"),
    ("strap", (0.030, 0.017, 0.010), 0.0, 0.50, None),
    ("brass", (0.50, 0.32, 0.10), 1.0, 0.38, None),
    ("iron", (0.10, 0.10, 0.105), 0.85, 0.50, None),
    ("bright_iron", (0.36, 0.36, 0.37), 1.0, 0.36, None),
    ("ash", (0.17, 0.085, 0.038), 0.0, 0.42, None),
]


class Source:
    def __init__(self, path):
        raw = open(path, "rb").read()
        size = struct.unpack("<I", raw[12:16])[0]
        self.head, self.blob = json.loads(raw[20:20 + size]), raw[28 + size:]

    def view(self, index):
        v = self.head["bufferViews"][index]
        return self.blob[v.get("byteOffset", 0):][:v["byteLength"]]

    def read(self, index):
        a = self.head["accessors"][index]
        out = np.frombuffer(self.view(a["bufferView"]), TYPE[a["componentType"]], a["count"] * KIND[a["type"]], a.get("byteOffset", 0))
        out = out.reshape(-1, KIND[a["type"]]) if KIND[a["type"]] > 1 else out
        return out / np.iinfo(out.dtype).max if a.get("normalized") else out

    def mesh(self, name):
        part = next(m for m in self.head["meshes"] if m["name"] == name)["primitives"][0]
        data = [self.read(part["attributes"][k]) for k in ("POSITION", "NORMAL", "TEXCOORD_0", "JOINTS_0", "WEIGHTS_0")]
        return [d.astype(float) if i != 3 else d.astype(int) for i, d in enumerate(data)] + [self.read(part["indices"]).reshape(-1, 3).astype(int)]


class Out:
    def __init__(self):
        self.blob, self.views, self.accessors = bytearray(), [], []

    def raw(self, data):
        self.views.append({"buffer": 0, "byteOffset": len(self.blob), "byteLength": len(data)})
        self.blob += data + b"\0" * (-len(data) % 4)
        return len(self.views) - 1

    def data(self, array, kind, component):
        array = np.asarray(array).astype(TYPE[component])
        entry = {"bufferView": self.raw(array.tobytes()), "componentType": component, "count": len(array), "type": kind}
        if kind == "VEC3":
            entry["min"], entry["max"] = array.min(0).tolist(), array.max(0).tolist()
        self.accessors.append(entry)
        return len(self.accessors) - 1

    def part(self, material, mesh):
        p, n, uv, joints, weights, tris = mesh
        used, tris = np.unique(tris, return_inverse=True)
        n = n[used] / np.maximum(np.linalg.norm(n[used], axis=1), 1e-9)[:, None]
        attributes = {"POSITION": self.data(p[used], "VEC3", 5126), "NORMAL": self.data(n, "VEC3", 5126),
                      "TEXCOORD_0": self.data(uv[used], "VEC2", 5126)}
        if joints is not None:
            attributes["JOINTS_0"] = self.data(joints[used], "VEC4", 5123)
            attributes["WEIGHTS_0"] = self.data(weights[used], "VEC4", 5126)
        return {"material": [m[0] for m in MATERIALS].index(material), "attributes": attributes,
                "indices": self.data(tris.reshape(-1), "SCALAR", 5123)}


def flat(quads, joint=None):
    """Flat-shaded faces of four corners, turned outward by their order."""
    p, n, tris = [], [], []
    for quad in quads:
        quad = [np.asarray(c, float) for c in quad]
        normal = np.cross(quad[1] - quad[0], quad[2] - quad[0])
        k = len(p)
        p += quad
        n += [normal] * 4
        tris += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
    count = len(p)
    joints = weights = None
    if joint is not None:
        joints, weights = np.zeros((count, 4), int), np.zeros((count, 4))
        joints[:, 0], weights[:, 0] = joint, 1
    return [np.array(p), np.array(n), np.zeros((count, 2)), joints, weights, np.array(tris)]


def tube(rings, joint=None, caps=False):
    """Skin over rings of the same number of points."""
    quads = []
    for a, b in zip(rings, rings[1:]):
        for i in range(len(a)):
            j = (i + 1) % len(a)
            quads.append((a[i], a[j], b[j], b[i]))
    if caps:
        for ring, way in ((rings[0], -1), (rings[-1], 1)):
            mid = np.mean(ring, 0)
            for i in range(len(ring)):
                j = (i + 1) % len(ring)
                quads.append((mid, ring[i], ring[j], mid)[::1 if way > 0 else -1])
    return flat(quads, joint)


def rounded(half_x, half_z, y, cut=0.3, off=(0, 0)):
    """An eight-sided ring in the plane y."""
    c = min(half_x, half_z) * cut
    corners = [(half_x, half_z - c), (half_x - c, half_z), (c - half_x, half_z), (-half_x, half_z - c),
               (-half_x, c - half_z), (c - half_x, -half_z), (half_x - c, -half_z), (half_x, c - half_z)]
    return [np.array((x + off[0], y, z + off[1])) for x, z in corners][::-1]


def hammer():
    """Origin in the middle of the hold, handle along +y, face along +z."""
    parts = []
    handle = [(-.085, .0165, .021), (-.078, .019, .024), (-.03, .0165, .021), (.03, .0155, .020), (.12, .0135, .018), (.245, .013, .017)]
    parts.append(("ash", tube([rounded(x, z, y, .7) for y, x, z in handle], caps=True)))
    for y in (-.055, .052):
        parts.append(("strap", tube([rounded(.0185, .0235, y - .007, .7), rounded(.0185, .0235, y + .007, .7)], caps=True)))
    parts.append(("brass", tube([rounded(.0225, .0265, .170, .6), rounded(.0225, .0265, .196, .6)], caps=True)))
    # The head: rings along z, so made along y and turned.
    turn = lambda ring, y0: [np.array((p[0], p[2] + y0, -p[1])) for p in ring]
    head = [(-.070, .010, .024), (-.045, .021, .025), (-.030, .027, .027), (.030, .027, .027), (.040, .022, .022), (.052, .022, .022), (.058, .029, .029)]
    parts.append(("iron", tube([turn(rounded(x, y, -z, .45), .222) for z, x, y in head][::-1])))
    parts.append(("bright_iron", tube([turn(rounded(.029, .029, -.058, .45), .222), turn(rounded(.029, .029, -.072, .45), .222), turn(rounded(.023, .023, -.077, .45), .222)][::-1], caps=True)))
    parts.append(("bright_iron", tube([turn(rounded(.010, .024, .070, .45), .222), turn(rounded(.004, .022, .078, .45), .222)][::-1], caps=True)))
    return parts


def main(source, target):
    src = Source(source)
    out = Out()
    nodes = src.head["nodes"]
    joints = src.head["skins"][0]["joints"]
    bone = {nodes[k]["name"]: i for i, k in enumerate(joints)}
    binds = src.read(src.head["skins"][0]["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    at = {name: np.linalg.inv(binds[i])[:3, 3] for name, i in bone.items()}

    hands = src.mesh("Hands")
    tunic = src.mesh("Tunic")
    arms = [("skin", hands)]
    p, n, uv, joint, weight, tris = tunic
    for side in "lr":
        elbow, wrist = at["lowerarm_" + side], at["hand_" + side]
        axis, long = (wrist - elbow) / np.linalg.norm(wrist - elbow), np.linalg.norm(wrist - elbow)
        mine = [bone[b + side] for b in ("upperarm_", "lowerarm_", "hand_")]
        share = np.where(np.isin(joint, mine), weight, 0).sum(1)
        lower = np.where(np.isin(joint, mine[1:]), weight, 0).sum(1)
        t = (p - elbow) @ axis / long
        sleeve = tris[(share[tris] > .75).all(1)]
        arms.append(("linen", [p, n, uv, joint, weight, sleeve]))
        guard = tris[((lower[tris] > .5) & (t[tris] > .30)).all(1)]
        thick = p + n * (.0075 + .003 * np.sin(np.clip(t, 0, 1) * np.pi)[:, None])
        arms.append(("leather", [thick, n, uv * 1.7, joint, weight, guard]))
        # Straps follow the outline of the bracer where they lie.
        used = np.unique(guard)
        across = np.cross(axis, (0, 0, 1.)); across /= np.linalg.norm(across); over = np.cross(axis, across)
        off = thick[used] - elbow
        angle, far = np.arctan2(off @ over, off @ across), np.hypot(off @ over, off @ across)
        steps = np.arange(20) * 2 * np.pi / 20
        for place in (.44, .68, .90):
            near = np.abs(t[used] - place) < .10
            if not near.any():
                continue
            size = []
            for a in steps:
                apart = np.abs((angle[near] - a + np.pi) % (2 * np.pi) - np.pi)
                pull = np.exp(-(apart / .35) ** 2) + 1e-9
                size.append((far[near] * pull).sum() / pull.sum())
            ring = lambda d, grow: [elbow + axis * (place * long + d) + (across * np.cos(a) + over * np.sin(a)) * (r + grow) for a, r in zip(steps, size)]
            band = tube([ring(-.010, -.004), ring(-.010, .0035), ring(.010, .0035), ring(.010, -.004)], bone["lowerarm_" + side])
            arms.append(("strap", band))
            k = 15 if side == "r" else 5
            out_way = across * np.cos(steps[k]) + over * np.sin(steps[k])
            mid = elbow + axis * place * long + out_way * (size[k] + .005)
            round_way = np.cross(out_way, axis)
            corner = lambda x, y, z: mid + round_way * x + axis * y + out_way * z
            for x, y, w, h in ((-.012, 0, .003, .015), (.012, 0, .003, .015), (0, -.0135, .012, .003), (0, .0135, .012, .003), (.002, 0, .011, .0018)):
                low = [corner(x + sx * w, y + sy * h, -.003) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                high = [corner(x + sx * w * .8, y + sy * h * .8, .003) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                arms.append(("brass", tube([low, high], bone["lowerarm_" + side], caps=True)))

    merged = {}
    for name, mesh in arms:
        merged.setdefault(name, []).append(mesh)
    parts = []
    for name, meshes in merged.items():
        starts = np.cumsum([0] + [len(m[0]) for m in meshes])
        parts.append(out.part(name, [np.concatenate([m[k] for m in meshes]) for k in range(5)] + [np.concatenate([m[5] + s for m, s in zip(meshes, starts)])]))
    tool = [out.part(name, mesh) for name, mesh in hammer()]

    pictures = {i["name"]: src.view(i["bufferView"]) for i in src.head["images"]}
    images, materials = [], []
    for name, colour, metal, rough, picture in MATERIALS:
        surface = {"baseColorFactor": [*colour, 1], "metallicFactor": metal, "roughnessFactor": rough}
        if picture:
            small = io.BytesIO()
            image = Image.open(io.BytesIO(pictures[picture])).convert("RGB")
            image.resize((SMALL, SMALL), Image.LANCZOS).save(small, "PNG")
            images.append({"name": picture, "mimeType": "image/png", "bufferView": out.raw(small.getvalue())})
            surface["baseColorTexture"] = {"index": len(images) - 1}
        materials.append({"name": name, "pbrMetallicRoughness": surface})

    # The skeleton keeps its bones, their names and their order.
    order = {k: i for i, k in enumerate(joints)}
    bones = [{**{f: v for f, v in nodes[k].items() if f in ("name", "translation", "rotation", "scale")},
              **({"children": [order[c] for c in nodes[k]["children"] if c in order]} if nodes[k].get("children") else {})} for k in joints]
    head = {
        "asset": {"version": "2.0"}, "scene": 0,
        "nodes": bones + [{"name": "Arms", "mesh": 0, "skin": 0}, {"name": "Hammer", "mesh": 1}],
        "scenes": [{"nodes": [0, len(bones), len(bones) + 1]}],
        "meshes": [{"name": "Arms", "primitives": parts}, {"name": "Hammer", "primitives": tool}],
        "skins": [{"joints": list(range(len(bones))), "skeleton": 0, "inverseBindMatrices": out.data(binds.transpose(0, 2, 1).reshape(-1, 16), "MAT4", 5126)}],
        "materials": materials, "images": images, "textures": [{"source": i} for i in range(len(images))],
        "bufferViews": out.views, "accessors": out.accessors, "buffers": [{"byteLength": len(out.blob)}],
    }
    text = json.dumps(head, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(target, "wb") as file:
        file.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(out.blob)))
        file.write(struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(out.blob), b"BIN\0") + out.blob)
    count = lambda ps: sum(out.accessors[x["indices"]]["count"] // 3 for x in ps)
    print(f"arms {count(parts)} triangles, hammer {count(tool)}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
