"""The files of the fighters, before Unreal sees them: suits of armour on one skeleton, the sword, how the body stands.

    make(source, target)   source: the pack `fighters`, see SOURCES; target: Data/Made/models/fighters

A suit becomes one skinned mesh, with one part for each material and only what is seen of the body under it.
SUIT.txt is what Source/FFCombat/Private/FFCostume reads: joints at rest, the breathing guard, what cloth lies on.
Everything keeps the directions of our models: x to the body's left, y up, z forward, metres.
"""
import json
import shutil
from pathlib import Path

import numpy as np

import court
import stage
import turn

SUITS = {"plate": "armour-plate", "leather": "armour-leather"}
SOURCES = ["character-motion.glb", "longsword.glb"] + [f"{file}.{end}" for file in SUITS.values() for end in ("glb", "json")]
# The bones that FFBodyPose moves, in its order.
BONES = ("root pelvis spine_01 spine_02 spine_03 clavicle_l upperarm_l lowerarm_l hand_l clavicle_r upperarm_r lowerarm_r "
         "hand_r neck_01 head thigh_l calf_l foot_l thigh_r calf_r foot_r").split()
GUARD, SECONDS, RATE = "guard", 4.8, 10
WITH = ("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0", "JOINTS_0", "WEIGHTS_0")


class Model:
    def __init__(self, file):
        self.head, self.body = turn.read(file)
        nodes = self.head["nodes"]
        self.parent = {c: i for i, n in enumerate(nodes) for c in n.get("children", ())}
        self.joints = self.head["skins"][0]["joints"]
        self.names = [nodes[i]["name"] for i in self.joints]
        self.known = {}

    def table(self, index):
        return stage.table(self.head, self.body, index)

    def place(self, node):
        """Where a node is at rest, in the model."""
        if node not in self.known:
            above = self.place(self.parent[node]) if node in self.parent else np.eye(4)
            self.known[node] = above @ stage.matrix(self.head["nodes"][node])
        return self.known[node]

    def above(self, k):
        """The number of the joint above joint k, or -1."""
        up = self.parent.get(self.joints[k])
        return self.joints.index(up) if up in self.joints else -1

    def pieces(self, wanted):
        for node in self.head["nodes"]:
            if "mesh" in node and wanted(node["name"]):
                for part in self.head["meshes"][node["mesh"]]["primitives"]:
                    name = self.head["materials"][part["material"]]["name"].split(".")[0]
                    data = {k: self.table(i) for k, i in part["attributes"].items() if k in WITH}
                    yield name, data, self.table(part["indices"])[:, 0].astype("<u4")


def quaternion(m):
    """(x, y, z, w) of a turn."""
    q = np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], 0.0])
    trace = np.trace(m[:3, :3])
    if trace > -0.9:
        q[3] = 1 + trace
    else:
        i = int(np.argmax(np.diag(m[:3, :3])))
        j, k = (i + 1) % 3, (i + 2) % 3
        q = np.zeros(4)
        q[i], q[j], q[k] = 1 + m[i, i] - m[j, j] - m[k, k], m[j, i] + m[i, j], m[k, i] + m[i, k]
        q[3] = m[k, j] - m[j, k]
    return q / np.linalg.norm(q)


def guard(model):
    """The breathing guard: for every picture and bone its turn and place beside its parent."""
    clip = next(a for a in model.head["animations"] if a["name"] == GUARD)
    nodes = model.head["nodes"]
    tracks = {}
    for channel in clip["channels"]:
        sampler, target = clip["samplers"][channel["sampler"]], channel["target"]
        times, values = model.table(sampler["input"])[:, 0], model.table(sampler["output"]).astype(float)
        if sampler.get("interpolation") == "CUBICSPLINE":
            values = values[1::3]  # between the two slopes
        tracks[nodes[target["node"]]["name"], target["path"]] = times, values

    def at(track, t):
        times, values = track
        i = int(np.clip(np.searchsorted(times, t + 1e-5) - 1, 0, len(times) - 1))
        if i + 1 == len(times):
            return values[i]
        a, b = values[i], values[i + 1]
        if len(a) == 4 and a @ b < 0:
            b = -b
        out = a + (b - a) * np.clip((t - times[i]) / max(times[i + 1] - times[i], 1e-6), 0, 1)
        return out / np.linalg.norm(out) if len(a) == 4 else out

    for f in range(int(SECONDS * RATE)):
        for bone in BONES:
            node = nodes[model.joints[model.names.index(bone)]]
            for path, rest in (("rotation", [0, 0, 0, 1]), ("translation", [0, 0, 0])):
                track = tracks.get((bone, path))
                yield from at(track, f / RATE) if track else node.get(path, rest)


def numbers(values):
    return " ".join(f"{float(v):.5f}".rstrip("0").rstrip(".") for v in values)


def costume(suit, info, stance):
    """The text for FFCostume."""
    lines = [f"joints {len(suit.names)}"]
    for k, name in enumerate(suit.names):
        rest = suit.place(suit.joints[k])
        lines.append(f"{name} {suit.above(k)} {numbers([*quaternion(rest), *rest[:3, 3]])}")
    lines += [f"guard {int(SECONDS * RATE)} {RATE}"]
    wide = len(BONES) * 7
    lines += [numbers(stance[i:i + wide]) for i in range(0, len(stance), wide)]
    lines += [f"limbs {len(info['capsules'])}"]
    lines += [f"{c['name']} {c['bone_a']} {c['bone_b']} {numbers([*c['a'], *c['b'], c['ra'], c['rb']])}" for c in info["capsules"]]
    b = info["between"]
    lines += [f"between {numbers([0.5 * b['drop'] / (b['leg'] * 0.66), b['ra'], b['rb'], b['ca'], b['cb']])}"]
    lines += [f"plates {len(info['tassets'])}"]
    lines += [f"{name} {len(points)} {numbers(np.ravel(points))}" for name, points in info["tassets"].items()]
    return "\n".join(lines) + "\n"


def dressed(target, name, suit, body, hidden):
    """One skinned mesh out of the armour and what it leaves free of the body."""
    kept = [n["name"] for n in body.head["nodes"] if "mesh" in n and n["name"] not in hidden]
    order = np.array([suit.names.index(n) for n in body.names])
    groups = {}
    for model, wanted, joints in ((suit, lambda n: True, None), (body, lambda n: n in kept, order)):
        for material, data, triangles in model.pieces(wanted):
            many = len(data["POSITION"])
            if joints is not None:
                data["JOINTS_0"] = joints[data["JOINTS_0"]]
            # no traces of use on the body itself, and one size of texture
            data.setdefault("COLOR_0", np.tile([0.0, 0.0, 0.5, 1.0], (many, 1)))
            groups.setdefault(material, []).append((data, triangles))
    out, new = bytearray(), {"accessors": [], "bufferViews": []}

    def add(data, kind, code, **more):
        out.extend(b"\0" * (-len(out) % 4))
        new["bufferViews"].append({"buffer": 0, "byteOffset": len(out), "byteLength": data.nbytes})
        out.extend(data.tobytes())
        new["accessors"].append({"bufferView": len(new["bufferViews"]) - 1, "componentType": code, "count": len(data), "type": kind, **more})
        return len(new["accessors"]) - 1

    parts = []
    for number, (material, group) in enumerate(groups.items()):
        at, triangles = 0, []
        for data, own in group:
            triangles.append(own + at)
            at += len(data["POSITION"])
        both = {k: np.concatenate([data[k] for data, _ in group]) for k in WITH}
        weights = both["WEIGHTS_0"] / both["WEIGHTS_0"].sum(1, keepdims=True)
        corners = both["POSITION"].astype("<f4")
        attributes = {"POSITION": add(corners, "VEC3", 5126, min=corners.min(0).tolist(), max=corners.max(0).tolist()),
                      "JOINTS_0": add(both["JOINTS_0"].astype("<u2"), "VEC4", 5123), "WEIGHTS_0": add(weights.astype("<f4"), "VEC4", 5126)}
        for key in ("NORMAL", "TEXCOORD_0", "COLOR_0"):
            data = both[key].astype("<f4")
            attributes[key] = add(data, f"VEC{data.shape[1]}", 5126)
        parts.append({"attributes": attributes, "indices": add(np.concatenate(triangles), "SCALAR", 5125), "material": number})

    nodes = []
    for k, joint in enumerate(suit.joints):
        node = {key: v for key, v in suit.head["nodes"][joint].items() if key in ("name", "rotation", "translation")}
        children = [i for i in range(len(suit.joints)) if suit.above(i) == k]
        nodes.append({**node, **({"children": children} if children else {})})
    back = np.stack([np.linalg.inv(suit.place(j)).T for j in suit.joints]).reshape(-1, 16).astype("<f4")
    roots = [k for k in range(len(suit.joints)) if suit.above(k) < 0]
    nodes.append({"name": name, "mesh": 0, "skin": 0})
    skin = {"name": name, "joints": list(range(len(suit.joints))), "inverseBindMatrices": add(back, "MAT4", 5126), "skeleton": roots[0]}
    turn.write(target, {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [*roots, len(nodes) - 1]}], "nodes": nodes,
                        "meshes": [{"name": name, "primitives": parts}], "skins": [skin], "materials": [{"name": m} for m in groups],
                        "buffers": [{"byteLength": len(out) + -len(out) % 4}], **new}, out)


def make(source, target):
    source, target = Path(source), Path(target)
    missing = [name for name in SOURCES if not (source / name).exists()]
    if missing:
        raise FileNotFoundError(f"{source}: {', '.join(missing)}")
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    body = Model(source / "character-motion.glb")
    stance = list(guard(body))
    for name, file in SUITS.items():
        suit, info = Model(source / f"{file}.glb"), json.loads((source / f"{file}.json").read_text("utf-8"))
        (target / f"{name}.txt").write_text(costume(suit, info, stance), "utf-8")
        dressed(target / f"{name}.glb", name, suit, body, info["hide"])
    shutil.copyfile(source / "longsword.glb", target / "longsword.glb")
    for picture in sorted((source / "tex").glob("*.png")):
        shutil.copyfile(picture, target / picture.name)
    if (source / "court").exists():
        court.make(source / "court", target)
