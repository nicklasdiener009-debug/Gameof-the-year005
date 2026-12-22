"""Tests of the factory's part that need no Unreal: python3 -m unittest -q test_factory, in this folder.

The movement baked into the meshes is the same as in the models, and the code of the materials
compiles as HLSL. Unreal puts the code of a Custom node into a function with the inputs as arguments;
`program` does the same. It needs `glslangValidator`; without it that part is left out.
"""
import math
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent / "factory_parts"))
import bake  # noqa: E402
import nodes  # noqa: E402
import turn  # noqa: E402


VIEW = "struct FView { float3 ViewRight; float3 ViewUp; };\ncbuffer V { FView ResolvedView; };\n"
TOOL = shutil.which("glslangValidator")


def program(node):
    ins = [f"{kind} {name}" for name, kind in node["in"].items()]
    outs = [f"inout {kind} {name}" for name, kind in node["out"].items()]
    values = "".join(f"  {kind} {name} = 0;\n" for name, kind in node["out"].items())
    call = ", ".join([f"({kind})X.x" for kind in node["in"].values()] + list(node["out"]))
    total = " + ".join(["Made.x"] + [f"{n}.x" if k != "float" else n for n, k in node["out"].items()])
    return (f"{VIEW}float3 Node({', '.join(ins + outs)})\n{{\n{nodes.code(node)}\n}}\n"
            f"float4 main(float4 X : TEXCOORD0) : SV_Target\n{{\n{values}  float3 Made = Node({call});\n"
            f"  return {total};\n}}\n")


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def around(axis, angle):
    s = math.sin(angle / 2)
    return tuple(a * s for a in axis) + (math.cos(angle / 2),)


def turned(v, q):
    """As in motion.hlsl."""
    t = tuple(c + q[3] * e for c, e in zip(cross(q[:3], v), v))
    return tuple(c + 2 * e for c, e in zip(v, cross(q[:3], t)))


def imported(v):
    """What Unreal's import makes of a place in a .glb: metres, before its factor of 100."""
    return (v[0], v[2], v[1])


def small_glb(path, extras, at):
    """One triangle that moves, on all four levels."""
    corner = {"at": [(1.0, 0.2, 0.3), (0.1, 1.0, -0.4), (0.0, 0.5, 1.0)], "normal": [(0.0, 1.0, 0.0)] * 3,
              "tangent": [(1.0, 0.0, 0.0, 1.0)] * 3, "colour": [(1.0,) * 4] * 3, "index": [0, 1, 2],
              "uv": [[(0.0, 0.0)] * 3] * 7}
    bake.write(path, "part", {"oak": corner})
    glb = bake.Glb(path)
    part = dict(glb.nodes[0], translation=list(at), extras=extras)
    glb.nodes[:] = [part] + [{"name": f"wheel_lod{n}", "children": [0]} for n in range(4)]
    return glb, corner["at"]


class Baked(unittest.TestCase):
    def test_parts_turn_the_same_way_after_the_import(self):
        dice = random.Random(1)
        with tempfile.TemporaryDirectory() as folder:
            for _ in range(50):
                axis = [dice.uniform(-1, 1) for _ in range(3)]
                size = math.sqrt(sum(a * a for a in axis))
                axis = [a / size for a in axis]
                at = [dice.uniform(-3, 3) for _ in range(3)]
                glb, corners = small_glb(Path(folder) / "a.glb", {"motion": "spin", "axis": axis, "turns": 1.0}, at)
                (m,) = bake.bake(glb, glb.nodes[1]).values()
                angle = dice.uniform(-3, 3)
                for i, corner in enumerate(corners):
                    # In the model: around the axis, by the right hand.
                    true = [c + o for c, o in zip(bake.rotate(around(axis, angle), corner), at)]
                    true = imported(bake.turned(true))
                    # In the engine, as motion.hlsl does it.
                    a, b, c, d = (m["uv"][n][i] for n in (3, 4, 5, 6))
                    pivot, baked = (a[0], a[1], b[0]), (c[0], c[1], d[0])
                    self.assertEqual(int(b[1]), bake.SPIN)
                    moved = turned([p - o for p, o in zip(imported(m["at"][i]), pivot)], around(baked, angle))
                    for got, want in zip((p + o for p, o in zip(moved, pivot)), true):
                        self.assertAlmostEqual(got, want, places=5)

    def test_north_and_east_and_up(self):
        self.assertEqual(imported(bake.turned((0, 0, -1))), (1, 0, 0))
        self.assertEqual(imported(bake.turned((1, 0, 0))), (0, 1, 0))
        self.assertEqual(imported(bake.turned((0, 1, 0))), (0, 0, 1))
        for v in ((1, 2, 3), (-4, 5, 0.5)):
            self.assertEqual(imported(bake.turned(v)), bake.placed(v))

    def test_written_files_can_be_read_again(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "fire.glb"
            puffs = bake.puffs(5, 0.5, 2.0)
            bake.write(file, "fire", {"fire": puffs})
            glb = bake.Glb(file)
            attributes = glb.json["meshes"][0]["primitives"][0]["attributes"]
            self.assertEqual(len(glb.read(attributes["POSITION"])), 20)
            self.assertEqual(glb.read(attributes["TEXCOORD_0"])[:4], [(0, 0), (1, 0), (1, 1), (0, 1)])

    def test_laid_pieces_touch(self):
        self.assertEqual([bake.closed(x) for x in (-0.486, 0.486, 0.5, 0.47, 0.0)], [-0.5, 0.5, 0.5, 0.47, 0.0])

    def test_unknown_movements_are_refused(self):
        with self.assertRaises(ValueError):
            bake.motion({"motion": "wobble"}, (0, 0, 0, 1))



class Script(unittest.TestCase):
    """factory.py runs from start to end against a stand-in that says yes to everything. This finds
    slips in our own code; whether Unreal agrees only shows in Unreal."""

    def test_it_runs_through(self):
        style = Path(__file__).parents[2] / "assets/style"
        if not style.exists():
            self.skipTest("assets/style is not here yet")
        engine = mock.MagicMock()
        subsystem = engine.get_editor_subsystem.return_value
        subsystem.set_lod_from_static_mesh.side_effect = lambda mesh, level, *_: level
        subsystem.get_num_uv_channels.return_value = 7
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "source"
            source.mkdir()
            corner = {"at": [(0.0, 0.0, 0.0)] * 3, "normal": [(0.0, 1.0, 0.0)] * 3, "index": [0, 1, 2],
                      "tangent": [(1.0, 0.0, 0.0, 1.0)] * 3, "colour": [(1.0,) * 4] * 3, "uv": [[(0.0, 0.0)] * 3] * 7}
            for name in ("hearth", "belt_1", "item_iron_ore"):
                bake.write(source / f"{name}.glb", "part", {"oak": corner})
                glb = bake.Glb(source / f"{name}.glb")
                head = dict(glb.json, scenes=[{"nodes": [1, 2, 3, 4]}])
                head["nodes"] = [{"mesh": 0}] + [{"name": f"{name}_lod{n}", "children": [0]} for n in range(4)]
                turn.write(source / f"{name}.glb", head, glb.bytes)
            bake.make(source, Path(folder) / "models/factory")
            slot = mock.MagicMock()
            slot.get_editor_property.return_value = "oak"
            files = engine.EditorAssetLibrary
            files.duplicate_asset.return_value.get_editor_property.return_value = [slot]
            with mock.patch.dict(sys.modules, unreal=engine):
                import factory
                with (mock.patch.object(factory, "FROM", str(Path(folder) / "models/factory")),
                      mock.patch.object(factory, "picture"),
                      mock.patch.object(factory.common, "models", return_value={"a": mock.MagicMock()})):
                    factory.make()
        given = {c.args[0]: c.args[1] for c in engine.AssetToolsHelpers.get_asset_tools.return_value.create_asset
                 .return_value.set_editor_property.call_args_list}
        self.assertEqual(len(given["models"]), 4)
        self.assertEqual(list(given["goods"]), ["iron_ore"])


@unittest.skipUnless(TOOL, "glslangValidator is not installed")
class Compiles(unittest.TestCase):
    def test_every_node(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, node in nodes.NODES.items():
                file = Path(folder) / f"{name}.frag"
                file.write_text(program(node), "utf-8")
                done = subprocess.run([TOOL, "-D", "-V", "-e", "main", "-o", str(file) + ".spv", str(file)],
                                      capture_output=True, text=True)
                self.assertEqual(done.returncode, 0, f"{name}:\n{done.stdout}")


if __name__ == "__main__":
    unittest.main()
