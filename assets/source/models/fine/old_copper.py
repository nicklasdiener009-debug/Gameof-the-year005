"""python old_copper.py FOLDER: copper that has hung in a smoky workshop for years, made from the scanned copper in FOLDER.

Brown and rather dull, with a breath of green in broad clouds. The bright metal shows only where hands and wedges rub it,
which the wear of each model decides.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from melt import noise


def main(folder):
    colour = np.asarray(Image.open(folder / "copper_colour.png").convert("RGB"), "f4") / 255
    orm = np.asarray(Image.open(folder / "copper_orm.png").convert("RGB"), "f4") / 255
    size = colour.shape[1], colour.shape[0]
    rng = np.random.default_rng(29)

    def cloud(cells, low, high):
        wide = noise(rng, cells)
        wide = Image.fromarray(np.uint8(np.clip((wide - low) / (high - low), 0, 1) * 255)).resize(size, Image.Resampling.BICUBIC)
        return np.asarray(wide, "f4")[..., None] / 255
    light = colour ** 2.2
    grey = light.mean(-1, keepdims=True)
    brown = (light * .6 + grey * .4) * np.array((.50, .42, .36))
    green = grey * np.array((.44, .66, .56))
    brown *= .72 + .5 * cloud(9, -.7, .7)
    mixed = brown + (green - brown) * .42 * cloud(5, .05, .75) * cloud(26, -.5, .6)
    Image.fromarray(np.uint8(np.clip(mixed, 0, 1) ** (1 / 2.2) * 255 + .5)).save(folder / "copper_old_colour.png")
    orm = np.concatenate([orm[..., :1], np.clip(orm[..., 1:2] + .16 + .12 * cloud(9, -.7, .7), 0, 1), orm[..., 2:] * (1 - .35 * cloud(5, .05, .75))], -1)
    Image.fromarray(np.uint8(orm * 255 + .5)).save(folder / "copper_old_orm.png")
    (folder / "copper_old_normal.png").write_bytes((folder / "copper_normal.png").read_bytes())
    known = json.loads((folder / "materials.json").read_text("utf-8"))
    known["copper_old"] = json.loads((Path(__file__).parent / "surfaces.json").read_text("utf-8"))["copper_old"]
    (folder / "materials.json").write_text(json.dumps(known, indent=1), "utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
