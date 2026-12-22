"""Writes one binary glTF file with many meshes. Only what the yard needs."""
import json
import struct

import numpy as np

FLOAT, SHORT, INT = 5126, 5123, 5125


class Gltf:
    def __init__(self):
        self.blob = bytearray()
        self.views, self.accessors, self.meshes, self.nodes, self.materials = [], [], [], [], []

    def data(self, array, kind, component, target, normalized=False, bounds=False):
        raw = array.tobytes()
        self.views.append({"buffer": 0, "byteOffset": len(self.blob), "byteLength": len(raw), "target": target})
        self.blob.extend(raw)
        self.blob.extend(b"\0" * (-len(self.blob) % 4))
        count = array.size if kind == "SCALAR" else len(array)
        entry = {"bufferView": len(self.views) - 1, "componentType": component, "count": count, "type": kind}
        if normalized:
            entry["normalized"] = True
        if bounds:
            entry["min"], entry["max"] = array.min(0).tolist(), array.max(0).tolist()
        self.accessors.append(entry)
        return len(self.accessors) - 1

    def material(self, name):
        if name not in self.materials:
            self.materials.append(name)
        return self.materials.index(name)

    def node(self, name, surfaces, pos=(0, 0, 0)):
        """`surfaces`: (material, places, normals, tangents, uv, colours 0..1, triangles, distances to
        four edges). The distances become the second and third UV."""
        out = []
        for material, p, n, t, uv, c, i, edges in surfaces:
            n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
            t = t.copy()
            t[:, :3] -= n * (n * t[:, :3]).sum(1)[:, None]
            t[:, :3] /= np.maximum(np.linalg.norm(t[:, :3], axis=1), 1e-9)[:, None]
            # The kit winds its triangles the other way round than glTF.
            i = i[:, ::-1]
            index = (i.astype("<u2"), SHORT) if len(p) < 65535 else (i.astype("<u4"), INT)
            out.append({
                "material": self.material(material),
                "indices": self.data(index[0], "SCALAR", index[1], 34963),
                "attributes": {
                    "POSITION": self.data(p.astype("<f4"), "VEC3", FLOAT, 34962, bounds=True),
                    "NORMAL": self.data(n.astype("<f4"), "VEC3", FLOAT, 34962),
                    "TANGENT": self.data(t.astype("<f4"), "VEC4", FLOAT, 34962),
                    "TEXCOORD_0": self.data(uv.astype("<f4"), "VEC2", FLOAT, 34962),
                    "TEXCOORD_1": self.data(edges[:, :2].astype("<f4"), "VEC2", FLOAT, 34962),
                    "TEXCOORD_2": self.data(edges[:, 2:].astype("<f4"), "VEC2", FLOAT, 34962),
                    "COLOR_0": self.data((c * 65535).round().astype("<u2"), "VEC4", SHORT, 34962, normalized=True),
                },
            })
        self.meshes.append({"name": name, "primitives": out})
        self.nodes.append({"name": name, "mesh": len(self.meshes) - 1, "translation": list(pos)})

    def write(self, path):
        head = {
            "asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": list(range(len(self.nodes)))}],
            "nodes": self.nodes, "meshes": self.meshes, "materials": [{"name": m} for m in self.materials],
            "buffers": [{"byteLength": len(self.blob)}], "bufferViews": self.views, "accessors": self.accessors,
        }
        text = json.dumps(head, separators=(",", ":")).encode()
        text += b" " * (-len(text) % 4)
        size = 12 + 8 + len(text) + 8 + len(self.blob)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, size))
            f.write(struct.pack("<I4s", len(text), b"JSON") + text)
            f.write(struct.pack("<I4s", len(self.blob), b"BIN\0") + self.blob)
