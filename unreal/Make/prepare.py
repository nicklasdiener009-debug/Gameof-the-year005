"""What can be made without Unreal: models and pictures into Content/Made/Source.

Runs with an ordinary Python that has numpy, scipy and Pillow.
"""
import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import calm
import layers as looks
import turn

sys.path[:0] = [str(Path(__file__).resolve().parent / part) for part in ("factory_parts", "effects_parts")]
import bake  # noqa: E402
import fighter_files  # noqa: E402
import people_files  # noqa: E402
import pieces  # noqa: E402

UNREAL = Path(__file__).resolve().parents[1]
MADE = UNREAL / "Data/Made"
MODELS = MADE / "models"
YARD = UNREAL.parent / "assets/yard"


def yard():
    """The forge yard, from the scripts in assets/yard."""
    made, pictures = MADE / "yard", MODELS / "yard"
    subprocess.run([sys.executable, str(YARD / "yard.py"), str(made)], check=True)
    shutil.rmtree(pictures, ignore_errors=True)
    subprocess.run([sys.executable, str(YARD / "banners.py"), str(pictures)], check=True)
    places = turn.turn(made / "yard.glb", MODELS / "yard.glb")
    plan = json.loads((made / "yard.json").read_text("utf-8"))
    shutil.rmtree(made)
    (MADE / "yard.json").write_text(json.dumps(yard_plan(places, plan)), "utf-8")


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
    the pack `models`, or in the folders that FF_MODELS names, with a `:` between them (`;` on Windows);
    the later goes before the earlier. Whatever has none gets a plain piece. A surface that a model names
    may bring its pictures NAME_colour.png, _normal, _orm and _glow, and `layers.json` its numbers for
    Make/layers.py: {"oak": {"Wear": 0.5}}."""
    named = os.environ.get("FF_MODELS")
    sources = [Path(p) for p in named.split(os.pathsep)] if named else [UNREAL.parent / "assets/packs/models"]
    target = MODELS / "factory"
    shutil.rmtree(target, ignore_errors=True)
    if not any(list(source.glob("*.glb")) for source in sources):
        print("no finished machines, belts and goods: only plain pieces")
    listed = bake.make(sources, target, UNREAL.parent / "content/data")
    used = {material for levels in listed.values() for level in levels.values() for material in level["materials"]}
    layers, scans = {}, {}
    for source in sources:
        for material in used:
            if (source / f"{material}_colour.png").exists() and not calm.left(material):
                scans[material] = source
            for end in ("colour", "normal", "orm", "glow"):
                if (source / f"{material}_{end}.png").exists():
                    shutil.copyfile(source / f"{material}_{end}.png", target / f"{material}_{end}.png")
        if (source / "layers.json").exists():
            layers.update(json.loads((source / "layers.json").read_text("utf-8")))
    with ThreadPoolExecutor(min(os.cpu_count() or 1, 4)) as many:
        list(many.map(lambda one: calm.surface(one[0], one[1], target), scans.items()))
    (target / "layers.json").write_text(json.dumps({k: {**layers.get(k, {}), **looks.HOUSE.get(k, {})} for k in sorted(used) if k in layers or k in looks.HOUSE}, indent=1), "utf-8")


def effects():
    """The loose squares of smoke, fire, sparks, rain and leaves."""
    pieces.make(MODELS / "effects")


def fighters():
    """The suits of armour and the sword are in the pack `fighters`, or in the folder that FF_FIGHTERS names."""
    source = Path(os.environ.get("FF_FIGHTERS") or UNREAL.parent / "assets/packs/fighters")
    if source.exists():
        fighter_files.make(source, MODELS / "fighters")
    else:
        print(f"no fighters: no models in {source}")


def people():
    """Everybody who isn't fighting: the pack `people-1`, or the folder that FF_PEOPLE names."""
    source = Path(os.environ.get("FF_PEOPLE") or UNREAL.parent / "assets/packs/people-1")
    if source.exists():
        people_files.make(source, MODELS / "people")
    else:
        print(f"no people: no models in {source}")


def world():
    """The land: heights, pictures, trees and water, from the map."""
    script = UNREAL.parent / "world/unreal/make_files.py"
    if shutil.which("cargo") and (UNREAL.parent / "client/world/maps/world.ffmap").exists():
        subprocess.run([sys.executable, str(script)], check=True)
    else:
        ready = (MADE / "world/land.json").exists()
        print("no Rust or no map here: " + ("the ready land is used" if ready else "no land is made"))


if __name__ == "__main__":
    yard()
    effects()
    factory()
    fighters()
    people()
    world()
