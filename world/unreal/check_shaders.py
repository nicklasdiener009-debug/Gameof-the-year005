#!/usr/bin/env python3
"""Compiles the text of the land's materials without Unreal.

    python3 world/unreal/check_shaders.py [path to dxc]

dxc is Microsoft's free shader compiler. Unreal puts each body into a function like the one
made here, so a slip of the pen shows up now and not at the build station.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "unreal/Make"))
from world_parts import shaders  # noqa: E402

ORDER = ["iron_hills", "stonevale", "dyers_meadow", "tar_marsh", "greatwood"]
NAMES = ["ground", "growth", "leaf", "solid", "sway", "water"]


def function(name):
    """The body as a function, the way Unreal wraps it: every picture brings its sampler."""
    code, inputs, outputs = shaders.read(name, ORDER)
    args = []
    for kind, one in inputs:
        args += [f"{kind} {one}"] + ([f"SamplerState {one}Sampler"] if kind == "Texture2D" else [])
    args += [f"inout {kind} {one}" for kind, one in outputs]
    return f"{shaders.result(name)} {name}_({', '.join(args)})\n{{\n{code}\n}}\n", inputs, outputs


def whole(name):
    body, inputs, outputs = function(name)
    pictures = [one for kind, one in inputs if kind == "Texture2D"]
    text = "".join(f"Texture2D {p} : register(t{i}); SamplerState {p}Sampler : register(s{i});\n" for i, p in enumerate(pictures))
    numbers = [(kind, one) for kind, one in inputs if kind != "Texture2D"]
    text += "struct From { float4 Where : SV_Position; " + " ".join(f"{k} {n} : IN{i};" for i, (k, n) in enumerate(numbers)) + " };\n"
    text += body
    give = [f"{one}, {one}Sampler" if kind == "Texture2D" else f"i.{one}" for kind, one in inputs] + [one for _, one in outputs]
    text += "float4 main(From i) : SV_Target {\n" + "".join(f"{k} {n} = ({k})0;\n" for k, n in outputs)
    text += f"float4 sum = float4({name}_({', '.join(give)}){', 0' if shaders.result(name) == 'float3' else '.xxxx'});\n"
    text += "".join(f"sum.x += dot({n}, 1);\n" for _, n in outputs) + "return sum;\n}\n"
    return text


def main(dxc):
    bad = 0
    with tempfile.TemporaryDirectory() as folder:
        for name in NAMES:
            path = pathlib.Path(folder) / f"{name}.hlsl"
            path.write_text(whole(name), "utf-8")
            done = subprocess.run([dxc, "-T", "ps_6_6", "-E", "main", "-WX", str(path), "-Fo", str(path) + ".o"], capture_output=True, text=True)
            print(f"{name}: {'good' if done.returncode == 0 else 'BROKEN'}")
            if done.returncode:
                print(done.stderr[:3000])
                bad += 1
    return bad


if __name__ == "__main__":
    tool = sys.argv[1] if len(sys.argv) > 1 else shutil.which("dxc")
    if not tool:
        sys.exit("dxc not found: github.com/microsoft/DirectXShaderCompiler, releases")
    sys.exit(main(tool))
