"""What can be made without Unreal: models and pictures into Content/Made/Source.

Runs with an ordinary Python that has numpy, scipy and Pillow.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import turn

sys.path.insert(0, str(Path(__file__).resolve().parent / "factory_parts"))
import bake  # noqa: E402

UNREAL = Path(__file__).resolve().parents[1]
MADE = UNREAL / "Data/Made"
MODELS = MADE / "models"
YARD = UNREAL.parent / "client/yard"


def yard(again=False):
    """The forge yard, from the scripts that also serve the Godot client."""
    made = YARD / "made"
    if again or not (made / "yard.glb").exists():
        (made / "textures").mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, str(YARD / "make/tex.py"), str(made / "textures")], check=True)
        subprocess.run([sys.executable, str(YARD / "make/yard.py"), str(made)], check=True)
    places = turn.turn(made / "yard.glb", MODELS / "yard.glb")
    plan = json.loads((made / "yard.json").read_text("utf-8"))
    MADE.mkdir(parents=True, exist_ok=True)
    (MADE / "yard.json").write_text(json.dumps(yard_plan(places, plan)), "utf-8")
    pictures = MODELS / "yard"
    pictures.mkdir(parents=True, exist_ok=True)
    for picture in (made / "textures").glob("*.png"):
        shutil.copyfile(picture, pictures / picture.name)


def yard_plan(places, plan):
    parts = []
    for name, place in places.items():
        part = {"name": name, "place": place, **plan["moves"].get(name, {})}
        if name.startswith("goods_"):
            part["goods"] = name.split("_")[1]
        parts.append(part)
    return {"parts": parts, **{key: plan[key] for key in ("belts", "lights", "fx")}}


def factory():
    """Machines, belts and goods. The finished models are too large for the repository: they are in
    the pack `models`, or in the folder that FF_MODELS names."""
    source = Path(os.environ.get("FF_MODELS") or UNREAL.parent / "assets/packs/models")
    target = MODELS / "factory"
    shutil.rmtree(target, ignore_errors=True)
    if not list(source.glob("*.glb")):
        print(f"no machines, belts and goods: no models in {source}")
        return
    bake.make(source, target)
    for picture in source.glob("kit_*.png"):
        shutil.copyfile(picture, target / picture.name)


if __name__ == "__main__":
    yard("--again" in sys.argv)
    factory()
