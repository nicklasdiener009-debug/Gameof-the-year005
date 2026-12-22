#!/usr/bin/env python3
"""Paints the three brush pictures of the land. Nothing is copied from anywhere.

    python3 world/unreal/make_marks.py <folder>        a few seconds, needs numpy, scipy, pillow

soft for earth and snow, blades for grass and leaves, slabs for rock. They hold no colour:
red is the tone, green the height, blue and alpha how the surface leans east and north.
Colours come from regions.json, so one picture serves every region. All repeat without a seam.
"""
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

N = 1024
# How many strokes, how long and wide in points, how much their direction varies, how soft.
BRUSH = {"soft": (150, 420, 170, .30, 13), "blades": (420, 250, 74, .50, 6), "slabs": (120, 420, 190, .25, 7)}


def noise(rng, low, high, fall=1.4):
    f = np.fft.fftfreq(N) * N
    k = np.hypot(*np.meshgrid(f, f))
    a = np.where((k >= low) & (k <= high), 1 / np.maximum(k, 1) ** fall, 0)
    v = np.real(np.fft.ifft2(a * np.exp(2j * np.pi * rng.random((N, N)))))
    return (v - v.mean()) / v.std()


def slabs(rng):
    """Faces of split rock: large plates, each at its own height and slant."""
    p = rng.random((34, 2)) * N
    y, x = np.mgrid[0:N, 0:N]
    bend = noise(rng, 2, 9) * 14
    at = np.stack([(y + bend) % N, (x + np.roll(bend, 300, 0)) % N], -1).reshape(-1, 2)
    d, i = cKDTree(p, boxsize=N).query(at, k=2)
    i = i[:, 0].reshape(N, N)
    away = (at.reshape(N, N, 2) - p[i] + N / 2) % N - N / 2
    slant = rng.normal(0, .0022, (34, 2))[i]
    edge = np.clip((d[:, 1] - d[:, 0]).reshape(N, N) / 26, 0, 1)
    return rng.uniform(.25, .85, 34)[i] + (away * slant).sum(-1) - .45 * (1 - edge) ** 2


def marks(job):
    name, folder = job
    count, long, wide, loose, soft = BRUSH[name]
    rng = np.random.default_rng(sum(map(ord, name)))
    under = slabs(rng) if name == "slabs" else .5 + .16 * noise(rng, 1, 7)
    turn = noise(rng, 1, 4) * .7
    im = Image.fromarray((np.clip(under, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    look = gaussian_filter(under, 20, mode="wrap")
    for k in range(count):
        x, y = rng.random(2) * N
        a = turn[int(y), int(x)] + rng.normal(0, loose)
        size = (1.6 if k < count * .3 else 1.0) * rng.uniform(.6, 1.2) / 2
        l, w = long * size, wide * size
        c, s = np.cos(a), np.sin(a)
        tone = int(np.clip(look[int(y), int(x)] + rng.uniform(-.17, .17), 0, 1) * 255)
        # Pointed for grass, ragged as the hairs of a brush leave it for the rest.
        side = [(-1, 0), (-.3, -.9), (.4, -.8), (1, 0), (.4, .8), (-.3, .9)] if name == "blades" else \
            [(-1, -.8), (-.86, -.3), (-1.05, .1), (-.9, .8), (.8, 1), (1.05, .5), (.88, .1), (1.1, -.4), (.85, -1)]
        shape = [(u * l * c - v * w * s, u * l * s + v * w * c) for u, v in side]
        for sx in (-N, 0, N):
            for sy in (-N, 0, N):
                d.polygon([(x + sx + u, y + sy + v) for u, v in shape], fill=tone)
    painted = np.asarray(im, np.float32) / 255
    if name == "slabs":
        painted = .45 * painted + .55 * np.clip(under, 0, 1)
    # Worked wet into wet: most edges melt, a few stay to be seen.
    calm = np.clip(.5 + .5 * noise(rng, 1, 5), 0, 1)
    tone = gaussian_filter(painted, soft * 2.2, mode="wrap") * calm + gaussian_filter(painted, soft * .55, mode="wrap") * (1 - calm)
    high = gaussian_filter(painted, soft, mode="wrap")
    stretch = lambda v: np.clip((v - np.percentile(v, 1)) / np.ptp(np.percentile(v, [1, 99])), 0, 1)
    tone, high = stretch(tone), stretch(high)
    deep = {"soft": 26, "blades": 24, "slabs": 60}[name]
    lean = [(np.roll(high, 1, axis) - np.roll(high, -1, axis)) * .5 * deep for axis in (1, 0)]
    size = np.sqrt(lean[0] ** 2 + lean[1] ** 2 + 1)
    layers = [tone, high, .5 + .5 * lean[0] / size, .5 + .5 * lean[1] / size]
    pixels = np.stack([np.round(np.clip(v, 0, 1) * 255) for v in layers], -1).astype(np.uint8)
    Image.fromarray(pixels, "RGBA").save(folder / f"marks_{name}.png")


def main(folder):
    folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor() as pool:
        list(pool.map(marks, [(name, folder) for name in BRUSH]))


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]))
