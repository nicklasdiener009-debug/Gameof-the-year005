#!/usr/bin/env python3
"""Copies the finished models into the benchmark, with the import settings the engine needs.

    python3 collect.py <folder with .glb and kit_*.png> project/kit
"""
import shutil
import sys
from pathlib import Path

TEXTURE = """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=2
compress/normal_map={normal}
mipmaps/generate=true
detect_3d/compress_to=0
"""


def main(source, target):
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    for f in sorted(Path(source).iterdir()):
        if f.suffix == ".glb":
            # Read by our own loader, so the engine must leave it as it is.
            settings = '[remap]\n\nimporter="keep"\n'
        elif f.suffix == ".png":
            settings = TEXTURE.format(normal=1 if "normal" in f.name else 0)
        else:
            continue
        shutil.copyfile(f, target / f.name)
        (target / (f.name + ".import")).write_text(settings, encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
