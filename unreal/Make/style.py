"""The painted look of the whole world, from assets/style, into /Game/Made/Style."""
import os
import sys

import common

sys.path.insert(0, os.path.join(common.PROJECT, "../assets/style"))
import unreal_style  # noqa: E402

TO = "/Game/Made/Style"


def make():
    unreal_style.TO = TO
    unreal_style.build()
    common.save()
