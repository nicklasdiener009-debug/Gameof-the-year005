"""Tests that need no Unreal: python3 -m unittest -q test_make, in this folder."""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

import prepare
import turn

UNREAL = Path(__file__).resolve().parents[1]


def small_model(file):
    """Two nodes with one triangle each; the second stands away from the origin."""
    corners = np.array([[0, 0, 0], [2, 0, 0], [0, 3, 5]], "<f4")
    up = np.array([[0, 0, 1]] * 3, "<f4")
    order = np.array([0, 1, 2], "<u2")
    head = {
        "asset": {"version": "2.0"},
        "nodes": [{"name": "still", "mesh": 0}, {"name": "goods_ore_0", "mesh": 0, "translation": [1, 2, 3]}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2}]}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 3, "type": "VEC3", "min": [0, 0, 0], "max": [2, 3, 5]},
            {"bufferView": 1, "componentType": 5126, "count": 3, "type": "VEC3"},
            {"bufferView": 2, "componentType": 5123, "count": 3, "type": "SCALAR"}],
        "bufferViews": [{"buffer": 0, "byteOffset": o, "byteLength": n} for o, n in ((0, 36), (36, 36), (72, 6))],
        "buffers": [{"byteLength": 80}],
    }
    turn.write(file, head, corners.tobytes() + up.tobytes() + order.tobytes() + b"\0\0")


class Make(unittest.TestCase):
    def test_places_and_turns(self):
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder) / "place"
            subprocess.run(["c++", "-std=c++20", "-Wall", "-Wextra", "-Werror", f"-I{UNREAL / 'Source/FFLink/Public'}",
                            str(UNREAL / "Tests/place.cpp"), "-o", str(program)], check=True)
            subprocess.run([str(program)], check=True)

    def test_a_turned_model_faces_north(self):
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder) / "a.glb", Path(folder) / "out/b.glb"
            small_model(source)
            places = turn.turn(source, target)
            self.assertEqual(places, {"still": [0.0, 0.0, 0.0], "goods_ore_0": [1, 2, 3]})
            head, body = turn.read(target)
            self.assertFalse(any("translation" in node for node in head["nodes"]))
            got = np.frombuffer(bytes(body), "<f4", 18).reshape(-1, 3)
            # What Unreal's import makes of it: (x, z, y). East must be Y, up Z, south -X.
            np.testing.assert_allclose(got[:3][:, [0, 2, 1]], [[0, 0, 0], [0, 2, 0], [-5, 0, 3]])
            np.testing.assert_allclose(got[3:][:, [0, 2, 1]], [[-1, 0, 0]] * 3)
            self.assertEqual(head["accessors"][0]["min"], [-5, 0, 0])

    def test_the_plan_of_the_yard(self):
        plan = {"moves": {"mill": {"axis": "x", "turns": -0.4}}, "belts": [1], "lights": [2], "fx": [3]}
        made = prepare.yard_plan({"mill": [1, 2, 3], "goods_ore_0": [0, 0, 0]}, plan)
        self.assertEqual(made["parts"][0], {"name": "mill", "place": [1, 2, 3], "axis": "x", "turns": -0.4})
        self.assertEqual(made["parts"][1]["goods"], "ore")

    def test_the_parts_fit_together(self):
        """Every module is listed and starts, and areas don't know each other."""
        listed = [m["Name"] for m in json.loads((UNREAL / "FactoryFighter.uproject").read_text("utf-8"))["Modules"]]
        folders = [f.parent.name for f in (UNREAL / "Source").glob("*/*.Build.cs")]
        self.assertEqual(sorted(listed), sorted(folders))
        allowed = {"FactoryFighter": set(listed), "FFTests": set(listed), "FFWorldEditor": {"FFWorld", "FFLink"}}
        for name in folders:
            code = "\n".join(f.read_text("utf-8") for f in (UNREAL / "Source" / name / "Private").glob("*.cpp"))
            self.assertRegex(code, rf"IMPLEMENT_(PRIMARY_GAME_)?MODULE\([^)]*\b{name}\b")
            build = (UNREAL / "Source" / name / f"{name}.Build.cs").read_text("utf-8")
            used = set(re.findall(r'"(FF[A-Z][a-z]\w*)"', build)) - {name}
            self.assertLessEqual(used, allowed.get(name, {"FFLink"}), name)
        parts = re.findall(r"^\+Parts=/Script/(\w+)\.(\w+)", (UNREAL / "Config/DefaultGame.ini").read_text("utf-8"), re.M)
        self.assertTrue(parts)
        for module, actor in parts:
            code = "\n".join(f.read_text("utf-8") for f in (UNREAL / "Source" / module).rglob("*.h"))
            self.assertRegex(code, rf"class \w+_API A{actor} ")

    def test_the_walk(self):
        walk = json.loads((UNREAL / "Data/walk.json").read_text("utf-8"))
        times = [p["at"] for p in walk["way"]]
        self.assertEqual(times, sorted(set(times)))
        self.assertEqual(times[-1], walk["seconds"])
        self.assertLess(max(walk["pictures"]), walk["seconds"])


if __name__ == "__main__":
    unittest.main()
