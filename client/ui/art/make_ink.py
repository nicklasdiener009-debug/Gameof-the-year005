#!/usr/bin/env python3
"""Turns the machine icons into ink drawings with a thin wash of colour, for the planner's sketch.

    python3 client/ui/art/make_ink.py        writes ink.png and ink.json beside this file

Needs Pillow and numpy. Reads ui/icons/icons.png, so run it after make_icons.py.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ICONS = HERE.parent / "icons"
INK = np.array([42, 33, 26], float)
COLUMNS = 8


def sketch(cell):
    """Dark lines stay, colours fade to a wash, and the shaded side gets pen strokes."""
    side = cell.width
    rgba = np.asarray(cell, float)
    rgb, alpha = rgba[..., :3], rgba[..., 3] / 255
    light = rgb @ [0.3, 0.59, 0.11] / 255
    lines = np.clip((0.36 - light) / 0.2, 0, 1) * alpha
    y, x = np.mgrid[0:side, 0:side]
    strokes = (np.sin((x + y) * 1.15 + np.sin(y * 0.4) * 0.5) > 0.35) * np.clip((0.62 - light) / 0.25, 0, 1) * (x > side * 0.45)
    ink = np.clip(lines + 0.5 * strokes * alpha, 0, 1)
    grey = light[..., None] * 255
    wash = grey + (rgb - grey) * 0.75
    wash_alpha = alpha * (0.62 - 0.3 * light)
    out_alpha = ink + wash_alpha * (1 - ink)
    mix = (INK * ink[..., None] + wash * (wash_alpha * (1 - ink))[..., None]) / np.maximum(out_alpha, 1e-6)[..., None]
    return Image.fromarray(np.dstack([mix, out_alpha * 255]).clip(0, 255).astype("uint8"), "RGBA")


def main():
    index = json.loads((ICONS / "icons.json").read_text())
    sheet = Image.open(ICONS / "icons.png").convert("RGBA")
    cell = index["cell"]
    keys = sorted(k for k in index["at"] if k.startswith("machine."))
    out = Image.new("RGBA", (COLUMNS * cell, -(-len(keys) // COLUMNS) * cell))
    at = {}
    for n, key in enumerate(keys):
        col, row = index["at"][key]
        box = (col * cell, row * cell, (col + 1) * cell, (row + 1) * cell)
        at[key] = [n % COLUMNS, n // COLUMNS]
        out.paste(sketch(sheet.crop(box)), (at[key][0] * cell, at[key][1] * cell))
    out.save(HERE / "ink.png")
    (HERE / "ink.json").write_text(json.dumps({"cell": cell, "at": at}) + "\n")


if __name__ == "__main__":
    main()
