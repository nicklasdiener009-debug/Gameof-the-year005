"""The painted look: one material, one instance for every surface in assets/style/looks.json, and the sky.

Other areas take them by name: /Game/Made/Look/MI_oak, MI_slate, ... Runs inside Unreal's editor.
"""
import os
import sys

from common import ASSETS, PROJECT, fail, save

sys.path.insert(0, os.path.join(os.path.dirname(os.path.normpath(PROJECT)), "assets/style"))
import unreal_style as style  # noqa: E402


def make():
    style.build()
    missing = [one["name"] for one in style.plan() if not ASSETS.does_asset_exist(f"{style.TO}/{one['name']}")]
    if missing:
        fail(f"surfaces that were not made: {missing}")
    save()
