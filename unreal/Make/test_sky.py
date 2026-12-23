"""Tests of sky.py that need no Unreal: python3 -m unittest -q test_sky, in this folder."""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import sky

TOOL = shutil.which("glslangValidator")


class Sky(unittest.TestCase):
    def test_the_light_file_and_the_material_name_the_same_numbers(self):
        light = json.loads((Path(__file__).parents[1] / "Data/light.json").read_text("utf-8"))
        for name in sky.NUMBERS:
            self.assertIn(name.lower(), light["sky"])

    @unittest.skipUnless(TOOL, "needs glslangValidator")
    def test_the_code_compiles(self):
        kinds = {"View": "float3", "Air": "float3", "ToSun": "float3", "SunLux": "float3", "Around": "float3", "Time": "float",
                 **{name: "float" for name in sky.NUMBERS}}
        ins = ", ".join(f"{kind} {name}" for name, kind in kinds.items())
        call = ", ".join(f"({kind})X.x" for kind in kinds.values())
        code = ("#define Texture2DSample(T, S, UV) T.Sample(S, UV)\n#define Texture2DSampleBias(T, S, UV, B) T.SampleBias(S, UV, B)\nTexture2D Tex : register(t0);\nSamplerState TexSampler : register(s1);\n"
                f"float3 Node({ins})\n{{\n{sky.CODE}\n}}\nfloat4 main(float4 X : TEXCOORD0) : SV_Target\n{{\n  return float4(Node({call}), 1.0);\n}}\n")
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "sky.frag"
            file.write_text(code, "utf-8")
            done = subprocess.run([TOOL, "-D", "-V", "-e", "main", "-o", str(Path(folder) / "out"), str(file)], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stdout)


if __name__ == "__main__":
    unittest.main()
