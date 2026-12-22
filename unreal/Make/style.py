"""The painted look of the whole world, from assets/style, into /Game/Made/Style.

FF_STYLE names another folder of that kind to try out; it lands in /Game/Made/StyleTry and changes nothing else.
"""
import os
import sys

import common

TRY = os.environ.get("FF_STYLE")
TO = "/Game/Made/StyleTry" if TRY else "/Game/Made/Style"

sys.path.insert(0, TRY or os.path.join(common.PROJECT, "../assets/style"))
import unreal_style  # noqa: E402


def make():
    unreal_style.TO = TO
    unreal_style.build()
    common.save()
