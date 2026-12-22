"""Adds the surfaces of farms and storage buildings to the shared set, from public-domain scans and from our own set.

    python more_surfaces.py SCANS SET          SCANS holds NAME_diff.jpg, _nor_gl.jpg, _rough.jpg, _ao.jpg from Poly Haven (2k)

SET is the folder FF_SURFACES points to; its materials.json gets their lines too.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N = 2048
# colour: the wanted mean in linear light. contrast, own: how much of the scan's light and dark, and of its own hues, stays.
# rough: mean and contrast. bump: strength of the relief. metres: width of one picture.
SCANS = {
    "thatch": dict(scan="thatch_roof_angled", colour=(.150, .112, .066), contrast=.9, own=.5, rough=(.90, .5), bump=1.5, metres=1.6),
    "straw": dict(scan="thatch_roof_angled", colour=(.330, .225, .090), contrast=.8, own=.4, rough=(.84, .5), bump=1.4, metres=1.0),
    "bark": dict(scan="jolcham_oak_bark_01", colour=(.082, .062, .044), contrast=.75, own=.22, rough=(.90, .5), bump=1.5, metres=1.2),
    "wool": dict(scan="curly_teddy_natural", colour=(.420, .365, .280), contrast=1.0, own=.5, rough=(.95, .4), bump=1.3, metres=.45),
    "linen": dict(scan="rough_linen", colour=(.360, .310, .225), contrast=1.2, own=.1, rough=(.88, .5), bump=1.2, metres=.40),
    "earth": dict(scan="farm_soil", colour=(.070, .047, .030), contrast=.9, own=.6, rough=(.94, .4), bump=1.5, metres=2.0),
}
# From the set itself: another colour of the same scan.
OWN = {
    "tile_clay": dict(of="brick_fire", tint=(.80, .70, .66), what="darker, for roof tiles"),
    "oak_green": dict(of="oak_dark", tint=(.72, 1.22, .92), what="green-grey, for old shingles"),
    "oak_grey": dict(of="oak", tint=(.80, .98, 1.32), what="weathered grey"),
}


def linear(a):
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def shown(a):
    return np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)


def read(path, mode="RGB"):
    return np.asarray(Image.open(path).convert(mode).resize((N, N), Image.LANCZOS), "f4") / 255


def write(path, a):
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("u1")).save(path, compress_level=3)


def from_scan(scans, out, name, d):
    c = linear(read(scans / f"{d['scan']}_diff.jpg"))
    light = c.mean(2, keepdims=True)
    hue = (c / np.maximum(light, 1e-4)) / (c.mean((0, 1)) / light.mean())
    lum = np.maximum(light / light.mean(), 1e-3) ** d["contrast"]
    c = np.array(d["colour"]) * lum / lum.mean() * (1 + (np.clip(hue, .3, 3) - 1) * d["own"])
    r = read(scans / f"{d['scan']}_rough.jpg", "L")
    r = np.clip(d["rough"][0] + (r - r.mean()) * d["rough"][1], .06, 1)
    shade = scans / f"{d['scan']}_ao.jpg"
    shade = read(shade, "L") if shade.exists() else np.ones((N, N), "f4")
    n = read(scans / f"{d['scan']}_nor_gl.jpg") * 2 - 1
    n[..., :2] *= d["bump"]
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    write(out / f"{name}_colour.png", shown(np.clip(c, 0, 1)))
    write(out / f"{name}_normal.png", n * .5 + .5)
    write(out / f"{name}_orm.png", np.dstack([shade, r, np.zeros_like(r)]))
    return {"metres": d["metres"], "sources": [{"name": d["scan"], "from": "Poly Haven", "page": f"https://polyhaven.com/a/{d['scan']}", "licence": "CC0-1.0"}], "changes": "colour, contrast and roughness adjusted"}


def from_own(out, name, d, known):
    write(out / f"{name}_colour.png", shown(linear(read(out / f"{d['of']}_colour.png")) * np.array(d["tint"])))
    for end in ("normal", "orm"):
        write(out / f"{name}_{end}.png", read(out / f"{d['of']}_{end}.png"))
    old = known[d["of"]]
    return {"metres": old["metres"], "sources": old["sources"], "changes": f"made from our own surface {d['of']}: {d['what']}"}


def main():
    scans, out = Path(sys.argv[1]), Path(sys.argv[2])
    known = json.loads((out / "materials.json").read_text("utf-8"))
    for name, d in SCANS.items():
        known[name] = from_scan(scans, out, name, d)
    for name, d in OWN.items():
        known[name] = from_own(out, name, d, known)
    (out / "materials.json").write_text(json.dumps(known, indent=1) + "\n", "utf-8")


if __name__ == "__main__":
    main()
