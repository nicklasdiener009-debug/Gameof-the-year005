"""Tests of layers.py that need no Unreal: python3 -m unittest -q test_layers, in this folder."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import layers

TOOL = shutil.which("glslangValidator")


class Layers(unittest.TestCase):
    def test_wrong_names_and_kinds_are_refused(self):
        numbers, colours = layers.values({"Wear": 1, "WearColour": [0.1, 0.2, 0.3]})
        self.assertEqual((numbers, colours), ({"Wear": 1.0}, {"WearColour": (0.1, 0.2, 0.3, 0.0)}))
        for wrong in ({"Waer": 1}, {"Wear": [1, 2, 3]}, {"WearColour": 1}):
            with self.assertRaises(ValueError):
                layers.values(wrong)

    @unittest.skipUnless(TOOL, "needs glslangValidator")
    def test_the_code_compiles(self):
        """Unreal puts the code of a Custom node into a function with the inputs as arguments."""
        kinds = {"C": "float3", "ORM": "float3", "V": "float3", "Piece": "float", "P": "float3"}
        kinds.update({k: "float3" if isinstance(v, tuple) else "float" for k, v in layers.LAYERS.items() if k not in ("Glow", "Cool", "Relief")})
        ins = ", ".join(f"{kind} {name}" for name, kind in kinds.items())
        call = ", ".join(f"({kind})X.x" for kind in kinds.values())
        code = (f"float3 Node({ins}, inout float Rough, inout float Metal, inout float Shade)\n{{\n{layers.CODE}\n}}\n"
                "float4 main(float4 X : TEXCOORD0) : SV_Target\n{\n  float a = 0, b = 0, c = 0;\n"
                f"  float3 made = Node({call}, a, b, c);\n  return float4(made + a, b + c);\n}}\n")
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "layers.frag"
            file.write_text(code, "utf-8")
            done = subprocess.run([TOOL, "-D", "-V", "-e", "main", "-o", str(Path(folder) / "out"), str(file)], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout)


if __name__ == "__main__":
    unittest.main()
