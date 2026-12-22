"""python melt.py FOLDER: the glow of iron that sets, as pictures that repeat after half a metre.

melt3 is freshly closed over, melt4 has been cooling for a while. A thin skin forms in plates; some seams between them stay
hotter. The picture is first a temperature in degrees and then gets the colour that iron has at that heat.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N = 1024
KINDS = {"melt": (1330, 45, 0, 5), "melt3": (1130, 90, 60, 5), "melt4": (880, 85, 95, 6)}      # middle, slow change, seams, plates across


def noise(rng, cells, stretch=1):
    """Smooth, repeating, -1 to 1."""
    wide = np.fft.fftfreq(N, 1 / N)
    x, y = np.meshgrid(wide, wide)
    far = np.hypot(x, y * stretch)
    waves = np.fft.fft2(rng.standard_normal((N, N))) * np.exp(-((far - cells) / (cells * .45)) ** 2)
    out = np.fft.ifft2(waves).real
    return out / (np.abs(out).max() + 1e-9)


def plates(rng, across, bend):
    """Distance to the nearest seam, in widths of a plate, and a number for each plate."""
    y, x = np.mgrid[0:N, 0:N] / N
    x, y = x + bend[0], y + bend[1]
    first, second, which = np.full((N, N), 9.0), np.full((N, N), 9.0), np.zeros((N, N))
    own = rng.random((across, across))
    for i in range(across):
        for j in range(across):
            px, py = (i + .15 + .7 * rng.random()) / across, (j + .15 + .7 * rng.random()) / across
            d = np.hypot((x - px + .5) % 1 - .5, (y - py + .5) % 1 - .5) * across
            near = d < first
            second = np.where(near, first, np.minimum(second, d))
            which = np.where(near, own[i, j], which)
            first = np.where(near, d, first)
    return second - first, which


def colour(degrees):
    """What iron of this heat looks like: dark red, cherry, orange, straw; linear light."""
    heat = np.array([600, 750, 850, 950, 1050, 1150, 1250, 1400])
    steps = np.array([(.010, .001, .000), (.07, .004, .001), (.20, .012, .002), (.42, .045, .004), (.70, .13, .010), (.90, .28, .030), (1, .47, .085), (1, .70, .25)])
    return np.stack([np.interp(degrees, heat, steps[:, c]) for c in range(3)], -1)


def main():
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    for seed, (name, (middle, slow, seam, across)) in enumerate(KINDS.items()):
        rng = np.random.default_rng(seed + 5)
        bend = [.075 * noise(rng, 4) + .018 * noise(rng, 14) + .004 * noise(rng, 45) for _ in range(2)]
        gap, which = plates(rng, across, bend)
        line = np.exp(-(gap / .035) ** 2) * (.15 + 1.6 * noise(rng, 5)).clip(0, 1)
        warm = np.exp(-(gap / .22) ** 2) * (.4 + .9 * noise(rng, 4)).clip(0, 1)
        degrees = middle + slow * noise(rng, 2) + slow * .35 * noise(rng, 7) + seam * (.75 * line + .45 * warm - .15 * which) + slow * .18 * noise(rng, 40, 3) * (1 - warm)
        light = colour(degrees)
        shown = np.where(light < .0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - .055)
        Image.fromarray((shown.clip(0, 1) * 255 + .5).astype(np.uint8)).save(folder / f"{name}_glow.png")


if __name__ == "__main__":
    main()
