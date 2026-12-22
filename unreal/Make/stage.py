"""Gets models ready to be looked at in Unreal, one by one or together, without the rest of the game.

A job is a folder with models (.glb, our directions: x east, y up, z south, metres) and, if wanted, job.json:

    place    [{"model": "hearth.glb", "at": [0, 0, 0], "turn": 90}]     without it: all in a row
    views    [{"name": "front", "eye": [x, y, z], "on": [x, y, z], "wide": 60}]   without it: five of our own
    light    what is different from unreal/Data/light.json
    ground   a surface of assets/style, or false for none ("earth")
    lamps    [{"at": [x, y, z], "colour": [r, g, b], "candela": 40, "reach": 8}]
    marks    {"fire": {"candela": 14, "reach": 4.5, "colour": [1, 0.36, 0.09]}, "light": {...}}: how the flames and lamps
             inside the models shine; whatever is left out stays as it was
    glow     how strongly pieces shine that have NAME_glow.png, 3 if not said: {"melt": 6}
    layers   {"oak": {"Wear": 0.5}}: vertex colours are wear, shade, soot and piece, see Make/layers.py ({} is enough)
    style    a branch of our repository: its assets/style is used instead of ours

A piece called like a surface of assets/style gets that surface; one called NAME with NAME_colour.png,
NAME_normal.png, NAME_orm.png or NAME_glow.png beside the model gets those pictures; all others keep the
material inside the file. Empty nodes fire_* and smoke_* become fire and smoke, light_* a warm lamp.
Only the finest level is shown. Whatever moves stands still.
"""
import json
import math
import re
import shutil
from pathlib import Path

import numpy as np

import layers
import turn

KINDS = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDE = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
KEEP = ("POSITION", "NORMAL", "TANGENT", "TEXCOORD_0", "TEXCOORD_1", "TEXCOORD_2", "TEXCOORD_3", "COLOR_0")
COARSE = re.compile(r"_lod[1-9]$")
MARK = re.compile(r"(fire|smoke|light)(_|$)")
# How the flames and lamps inside a model shine: candela, metres, colour.
MARKS = {"fire": {"candela": 60, "reach": 9, "colour": [1, 0.44, 0.14]}, "light": {"candela": 12, "reach": 5, "colour": [1, 0.44, 0.14]}}


def table(head, body, index):
    a = head["accessors"][index]
    if "sparse" in a or "bufferView" not in a:
        raise ValueError("a table without plain data")
    view, kind, wide = head["bufferViews"][a["bufferView"]], np.dtype(KINDS[a["componentType"]]), WIDE[a["type"]]
    start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    step = view.get("byteStride", kind.itemsize * wide)
    got = np.ndarray((a["count"], wide), kind, bytes(body), start, (step, kind.itemsize))
    return got / float(np.iinfo(kind).max) if a.get("normalized") else got.copy()


def matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    out = np.eye(4)
    out[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * node.get("scale", (1, 1, 1))
    out[:3, 3] = node.get("translation", (0, 0, 0))
    return out


def gather(head, body):
    """Everything that is seen, in the model's own place: {material number: [pieces]}, and the marks."""
    pieces, marks = {}, []
    roots = head["scenes"][head.get("scene", 0)]["nodes"] if head.get("scenes") else sorted(
        set(range(len(head["nodes"]))) - {c for n in head["nodes"] for c in n.get("children", ())})
    todo = [(r, np.eye(4)) for r in roots]
    while todo:
        index, above = todo.pop()
        node = head["nodes"][index]
        name, here = node.get("name", ""), above @ matrix(node)
        if COARSE.search(name):
            continue
        todo += [(c, here) for c in node.get("children", ())]
        if "mesh" not in node:
            if MARK.match(name):
                marks.append({"kind": MARK.match(name)[1], "at": here[:3, 3].tolist()})
            continue
        mirrored, flat = np.linalg.det(here[:3, :3]) < 0, np.linalg.inv(here[:3, :3]).T
        for part in head["meshes"][node["mesh"]]["primitives"]:
            if part.get("mode", 4) != 4:
                raise ValueError(f"{name}: only triangles")
            piece = {k: table(head, body, part["attributes"][k]).astype("<f4") for k in KEEP if k in part["attributes"]}
            piece["POSITION"] = piece["POSITION"] @ here[:3, :3].T + here[:3, 3]
            for key, by in (("NORMAL", flat), ("TANGENT", here[:3, :3])):
                if key in piece:
                    v = piece[key][:, :3] @ by.T
                    piece[key][:, :3] = v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
            order = table(head, body, part["indices"])[:, 0].astype("<u4") if "indices" in part else np.arange(len(piece["POSITION"]), dtype="<u4")
            if mirrored:
                order = order.reshape(-1, 3)[:, ::-1].reshape(-1)
            pieces.setdefault(part.get("material"), []).append((piece, order))
    return pieces, marks


def written(target, name, pieces, head=None, body=b""):
    """One mesh, turned for Unreal as in turn.py. Gives its low and high corner, still unturned."""
    head = head or {}
    out = bytearray()
    new = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}],
           "accessors": [], "bufferViews": [], **{k: json.loads(json.dumps(head[k])) for k in ("materials", "textures", "samplers", "images") if k in head}}

    def add(data):
        out.extend(b"\0" * (-len(out) % 4))
        new["bufferViews"].append({"buffer": 0, "byteOffset": len(out), "byteLength": len(data)})
        out.extend(data)
        return len(new["bufferViews"]) - 1

    for image in new.get("images", ()):
        if "bufferView" not in image:
            raise ValueError("pictures must be inside the .glb")
        view = head["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        image["bufferView"] = add(bytes(body[start:start + view["byteLength"]]))
    low, high, parts = np.full(3, np.inf), np.full(3, -np.inf), []
    for material, group in pieces.items():
        shared = [k for k in KEEP if all(k in piece for piece, _ in group)]
        at, orders = 0, []
        for piece, order in group:
            orders.append(order + at)
            at += len(piece["POSITION"])
        part = {"attributes": {}}
        for key in shared:
            data = np.concatenate([piece[key] for piece, _ in group]).astype("<f4")
            if key == "POSITION":
                low, high = np.minimum(low, data.min(0)), np.maximum(high, data.max(0))
            if key in ("POSITION", "NORMAL", "TANGENT"):
                data[:, :3] = data[:, :3] @ turn.QUARTER.T
            accessor = {"bufferView": add(data.tobytes()), "componentType": 5126, "count": len(data), "type": f"VEC{data.shape[1]}"}
            if key == "POSITION":
                accessor.update(min=data.min(0).tolist(), max=data.max(0).tolist())
            new["accessors"].append(accessor)
            part["attributes"][key] = len(new["accessors"]) - 1
        order = np.concatenate(orders).astype("<u4")
        new["accessors"].append({"bufferView": add(order.tobytes()), "componentType": 5125, "count": len(order), "type": "SCALAR"})
        part["indices"] = len(new["accessors"]) - 1
        if material is not None:
            part["material"] = material
        parts.append(part)
    new["meshes"] = [{"name": name, "primitives": parts}]
    new["buffers"] = [{"byteLength": len(out) + -len(out) % 4}]
    turn.write(target, new, out)
    return low, high


def ground(target, surface):
    """800 metres of land, so that its end is in the haze. One picture is 4 metres wide."""
    s = 400.0
    places = np.array([[-s, 0, -s], [-s, 0, s], [s, 0, s], [s, 0, -s]], "<f4")
    piece = {"POSITION": places, "NORMAL": np.tile(np.array([0, 1, 0], "<f4"), (4, 1)), "TANGENT": np.tile(np.array([1, 0, 0, 1], "<f4"), (4, 1)),
             "TEXCOORD_0": places[:, [0, 2]] / 4.0, "COLOR_0": np.ones((4, 4), "<f4")}
    written(target, "ground", {0: [(piece, np.array([0, 1, 2, 0, 2, 3], "<u4"))]}, {"materials": [{"name": surface}]})


def views(low, high):
    """Round the whole, from where a player stands, and close up. In the model's directions."""
    middle, size = (low + high) / 2, high - low
    far = max(size[0], size[2], size[1] * 1.6) * 1.15 + 1.5

    def seen(name, degrees, distance, eye, on, wide=60):
        a = math.radians(degrees)
        return {"name": name, "eye": [middle[0] + math.sin(a) * distance, eye, middle[2] + math.cos(a) * distance],
                "on": [middle[0], on, middle[2]], "wide": wide}
    chest, half = min(1.7, high[1] + 0.8), low[1] + size[1] * 0.45
    return [seen("1-corner", 35, far, max(chest, 0.4), half), seen("2-front", 0, far, max(chest, 0.4), half),
            seen("3-other-corner", -140, far, max(chest, 0.4), half), seen("4-above", 40, far * 1.05, high[1] + far * 0.55, half),
            seen("5-close", 25, max(size[0], size[2]) * 0.5 + 0.9, max(chest, 0.4), min(half, 1.2), 50)]


def prepare(job, target, light):
    """Fills `target` (emptied first) with turned models, their pictures, light.json and stage.json."""
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    file = job / "job.json"
    asked = json.loads(file.read_text("utf-8")) if file.exists() else {}
    unknown = asked.keys() - {"place", "views", "light", "ground", "lamps", "marks", "glow", "layers", "style"}
    if unknown:
        raise ValueError(f"job.json: what is {sorted(unknown)}?")
    shine = {}
    for kind, given in asked.get("marks", {}).items():
        if kind not in MARKS or given.keys() - MARKS[kind].keys():
            raise ValueError(f"job.json: marks can't say {kind} {sorted(given)}")
        shine[kind] = {**MARKS[kind], **given}
    found = {}
    for source in sorted(job.glob("*.glb")):
        if not re.fullmatch(r"[a-z][a-z0-9_]*", source.stem) or source.stem == "ground":
            raise ValueError(f"{source.name}: small letters, digits and _ only, and not ground")
        head, body = turn.read(source)
        pieces, marks = gather(head, body)
        if not pieces:
            raise ValueError(f"{source.name}: nothing to see")
        found[source.stem] = (*written(target / source.name, source.stem, pieces, head, body), marks)
    if not found:
        raise ValueError("no models")
    for picture in job.glob("*.png"):
        shutil.copyfile(picture, target / picture.name)

    place, x = asked.get("place"), 0.0
    if not place:
        place = []
        for name, (low, high, _) in found.items():
            place.append({"model": name, "at": [x - low[0], 0, 0]})
            x += high[0] - low[0] + 1.5
    things, effects, whole = [], [], []
    for one in place:
        name = one["model"].removesuffix(".glb")
        low, high, marks = found[name]
        a, at = math.radians(one.get("turn", 0)), np.array(one.get("at", (0, 0, 0)), float)
        # Clockwise seen from above, from north.
        round_ = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
        things.append({"name": name, "at": at.tolist(), "turn": one.get("turn", 0)})
        effects += [{"kind": m["kind"], "at": (round_ @ m["at"] + at).tolist(), **{**MARKS, **shine}.get(m["kind"], {})} for m in marks]
        whole += [round_ @ [(low, high)[i][0], (low, high)[j][1], (low, high)[k][2]] + at for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    if asked.get("ground", "earth"):
        ground(target / "ground.glb", asked.get("ground", "earth"))
        things.append({"name": "ground", "at": [0, 0, 0], "turn": 0})
    if "layers" in asked:
        for numbers in asked["layers"].values():
            layers.values(numbers)
        (target / "layers.json").write_text(json.dumps(asked["layers"], indent=1), "utf-8")
    plan = {"things": things, "effects": effects, "lamps": asked.get("lamps", []), "glow": asked.get("glow", {}),
            "views": asked.get("views") or views(np.min(whole, 0), np.max(whole, 0))}
    (target / "stage.json").write_text(json.dumps(plan, indent=1), "utf-8")
    base = json.loads(light.read_text("utf-8"))
    for key, value in asked.get("light", {}).items():
        base[key] = {**base[key], **value} if isinstance(value, dict) else value
    (target / "light.json").write_text(json.dumps(base, indent=1), "utf-8")
    return asked
