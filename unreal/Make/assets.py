"""Runs the scripts of every area inside Unreal's editor, in this order. Called by unreal/make.py.

An area adds its file here: unreal/Make/<area>.py with a function make().
Effects come last: nothing is built on them, so a fault in them stops no other area.
"""
import importlib
import os
import sys
import time
import traceback

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
AREAS = ["style", "sky", "player", "yard", "effects", "factory", "world", "brook", "abbey", "fighters", "people"]

sys.path.insert(0, HERE)
# Unreal does not hand on the exit code everywhere, so the result is left in a file.
RESULT = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "assets.txt")


def main():
    wanted = [a for a in os.environ.get("FF_AREAS", "").split(",") if a] or AREAS
    fields = unreal.SystemLibrary.get_console_variable_int_value("r.GenerateMeshDistanceFields")
    lines = [f"distance fields during the import: {'on, which is slow' if fields else 'off'}"]
    for area in wanted:
        start = time.monotonic()
        try:
            importlib.import_module(area).make()
            lines.append(f"good {area} {time.monotonic() - start:.0f} s")
        except Exception:
            lines.append(f"failed {area}\n{traceback.format_exc()}")
            break
    os.makedirs(os.path.dirname(RESULT), exist_ok=True)
    with open(RESULT, "w", encoding="utf-8") as file:
        file.write("\n".join(lines) + "\n")
    print("\n".join(lines))


main()
