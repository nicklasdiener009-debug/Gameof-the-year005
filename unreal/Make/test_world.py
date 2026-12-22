"""Tests of the land that need no Unreal: python3 -m unittest -q test_world, in this folder."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from world_parts import plan, shaders

UNREAL = Path(__file__).resolve().parents[1]
ORDER = ["iron_hills", "stonevale", "dyers_meadow", "tar_marsh", "greatwood"]


class World(unittest.TestCase):
    def test_every_text_can_be_read(self):
        for name in ("ground", "growth", "leaf", "solid", "sway", "water"):
            code, inputs, _ = shaders.read(name, ORDER)
            self.assertNotIn("//!", code)
            self.assertEqual(code.count("{"), code.count("}"), name)
            for kind, one in inputs:
                self.assertIn(one, code, name)
                if kind == "Texture2D":
                    self.assertIn(plan.PICTURE_OF[one], plan.PICTURES)

    def test_colours_cover_all_ground_in_all_regions(self):
        code = shaders.colours(ORDER)
        self.assertIn("DARK[60]", code)
        self.assertIn("LIGHT[60]", code)
        self.assertEqual(shaders.linear("#FFFFFF"), [1.0, 1.0, 1.0])

    def test_growth_knows_every_plant(self):
        code = shaders.read("growth", ORDER)[0]
        self.assertIn(f"MANY[{12 * len(plan.PLANTS)}]", code)

    def test_every_part_has_a_material(self):
        for shape in ("oak", "pine", "grass", "boulder"):
            for part in ("Leaf", "Bark", "Stone", "Ore"):
                self.assertIn(plan.material_of(shape, part)[0], ("M_Leaf", "M_Solid"))

    @unittest.skipUnless((plan.FILES / "land.json").exists(), "the map is not in git; world/unreal/make_files.py makes these files")
    def test_the_game_reads_all_things(self):
        land = json.loads((plan.FILES / "land.json").read_text("utf-8"))
        with tempfile.TemporaryDirectory() as folder:
            program = Path(folder) / "things"
            subprocess.run(["c++", "-std=c++20", "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined", f"-I{UNREAL / 'Source/FFWorld/Public'}",
                            str(UNREAL / "Tests/things.cpp"), "-o", str(program)], check=True)
            subprocess.run([str(program), str(plan.FILES / "things.bin"), *(f"{k}={v}" for k, v in land["things"].items())], check=True)


if __name__ == "__main__":
    unittest.main()
