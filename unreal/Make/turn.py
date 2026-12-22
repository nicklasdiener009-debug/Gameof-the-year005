"""Turns our models for Unreal, before Unreal sees them.

Our models are glTF: x east, y up, z south. Unreal's glTF import gives (x, z, y) times 100.
Turned a quarter here, they arrive as X north, Y east, Z up, so that the simulation's turn
is their yaw. Each node is moved to the origin; where it stood is given back.
"""
import json
import struct

import numpy as np

QUARTER = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], np.float32)  # x' = -z, y' = y, z' = x


def read(file):
    data = file.read_bytes()
    magic, version, _ = struct.unpack_from("<4sII", data)
    assert magic == b"glTF" and version == 2, f"{file} is no glb"
    size = struct.unpack_from("<I", data, 12)[0]
    head = json.loads(data[20:20 + size])
    return head, bytearray(data[28 + size:])


def write(file, head, body):
    text = json.dumps(head, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    body = bytes(body) + b"\0" * (-len(body) % 4)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(body))
                     + struct.pack("<I4s", len(text), b"JSON") + text
                     + struct.pack("<I4s", len(body), b"BIN\0") + body)


def turn(source, target):
    """Writes the turned model and gives {node: [x, y, z]}, in the model's own directions."""
    head, body = read(source)
    vectors = set()
    for mesh in head["meshes"]:
        for part in mesh["primitives"]:
            assert not part.get("targets"), f"{source}: shapes that change are not supported"
            vectors |= {part["attributes"][a] for a in ("POSITION", "NORMAL", "TANGENT") if a in part["attributes"]}
    for index in vectors:
        accessor = head["accessors"][index]
        assert accessor["componentType"] == 5126 and "sparse" not in accessor, f"{source}: vectors must be plain floats"
        view = head["bufferViews"][accessor["bufferView"]]
        wide = {"VEC3": 3, "VEC4": 4}[accessor["type"]]
        step = view.get("byteStride", wide * 4)
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        table = np.ndarray((accessor["count"], 3), "<f4", body, start, (step, 4))
        table[:] = table @ QUARTER.T
        if "min" in accessor:
            accessor["min"][:3], accessor["max"][:3] = table.min(0).tolist(), table.max(0).tolist()
    places = {}
    for node in head["nodes"]:
        assert not node.keys() & {"rotation", "scale", "matrix", "children", "skin"}, f"{source}: {node['name']} is not a plain node"
        places[node["name"]] = node.pop("translation", [0.0, 0.0, 0.0])
    write(target, head, body)
    return places
