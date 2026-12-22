"""Builds the land in Unreal: ground, water, trees, rocks, plants. Owner: world and terrain.

unreal/Make/assets.py calls make() inside the editor. The files it reads come from

    python3 world/unreal/make_files.py            (needs no Unreal)

Everything goes to /Game/Made/World and is replaced each time; nothing there is edited by
hand. The level is /Game/Made/World/L_World. Light and sky are not made here: they belong
to assets/style.

Written from the documentation of Unreal 5.9 and not run yet.
"""
import json

from world_parts import build, plan


def make():
    about = plan.FILES / "land.json"
    if not about.exists():
        raise RuntimeError(f"{about} is missing: run python3 world/unreal/make_files.py first")
    build.build(plan.FILES, json.loads(about.read_text("utf-8")))
