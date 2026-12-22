#!/usr/bin/env python3
"""Paints the frames, cards, buttons and other pieces of the menus: skin.png with skin.json,
and the page that lies under everything, page.png. Own work, all from formulas.

    python3 crates/menus/art/make_skin.py      needs numpy, scipy and pillow

Every piece is a smooth shape lit from the upper left, painted at two pixels for each point.
`cut` is how much of its rim keeps its size when a piece is stretched (see `skin.rs`)."""
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).parent
LIGHT = np.array([-0.45, -0.72, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)

WOOD = (0.20, 0.135, 0.095)
IRON = (0.17, 0.165, 0.17)
BRASS = (0.80, 0.55, 0.22)
CARD = (0.205, 0.165, 0.138)
SUNK = (0.085, 0.068, 0.058)
EMBER = (1.0, 0.50, 0.16)
ENAMEL = (0.06, 0.14, 0.27)

rng = np.random.default_rng(1453)


def grid(w, h):
    y, x = np.mgrid[0:h, 0:w]
    return x + 0.5 - w / 2, y + 0.5 - h / 2


def rounded(w, h, r, grow=0.0):
    """Distance to a rounded box around the middle, below zero inside."""
    x, y = grid(w, h)
    qx, qy = np.abs(x) - (w / 2 + grow - r), np.abs(y) - (h / 2 + grow - r)
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def inside(d):
    return np.clip(0.5 - d, 0, 1)


def strokes(w, h, soft=5.0, long=22.0):
    """Slow brush marks between -1 and 1."""
    n = gaussian_filter(rng.standard_normal((h * 3, w * 3)), (soft, long), mode="wrap")[h:2 * h, w:2 * w]
    return n / (np.abs(n).max() + 1e-9)


def lit(height, colour, shine=0.25, gloss=18, paint=0.05):
    """Colour of a surface with this height map."""
    h, w = height.shape
    gy, gx = np.gradient(gaussian_filter(height, 1.2))
    n = np.dstack([-gx, -gy, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    fall = np.clip(n @ LIGHT, 0, 1)
    half = LIGHT + np.array([0, 0, 1])
    half /= np.linalg.norm(half)
    spark = np.clip(n @ half, 0, 1) ** gloss
    flat = LIGHT[2]
    tone = 0.32 + 0.68 * fall / flat
    tone *= 1 + paint * strokes(w, h)
    out = np.array(colour)[None, None] * tone[..., None]
    # Shadows lean to blue, lights to the fire.
    out *= 1 + (tone[..., None] - 1) * np.array([0.10, 0.0, -0.14])
    return out + shine * (spark - ((LIGHT[2] + 1) / 2) ** (gloss / 2))[..., None].clip(0) * np.array([1.0, 0.86, 0.62])


def bevel(d, width, height):
    """A rim that rises over `width` and is flat from there on."""
    t = np.clip(-d / width, 0, 1)
    return height * np.sin(t * np.pi / 2)


class Sheet:
    def __init__(self, w, h):
        self.rgb, self.a = np.zeros((h, w, 3)), np.zeros((h, w))
        self.w, self.h = w, h

    def over(self, rgb, a):
        rgb = np.broadcast_to(np.asarray(rgb, float), self.rgb.shape)
        out = a + self.a * (1 - a)
        self.rgb = np.where(out[..., None] > 0, (rgb * a[..., None] + self.rgb * (self.a * (1 - a))[..., None]) / np.maximum(out, 1e-6)[..., None], 0)
        self.a = out
        return self

    def shadow(self, d, blur, strength, colour=(0, 0, 0)):
        return self.over(colour, np.clip(gaussian_filter(inside(d), blur) * strength, 0, 1))

    def picture(self):
        return Image.fromarray((np.dstack([self.rgb.clip(0, 1), self.a.clip(0, 1)]) * 255 + 0.5).astype(np.uint8), "RGBA")


def raised(w, h, r, colour, edge=None, pad=6, rise=5.0, width=9.0, glow=None, shine=0.2):
    """A plate with a soft rim, on its own shadow."""
    s = Sheet(w, h)
    d = rounded(w, h, r, -pad)
    if glow:
        s.shadow(d, pad * 0.75, 0.95, glow)
    else:
        s.shadow(np.roll(d, 2, axis=0), 2.5, 0.6)
    s.over(lit(bevel(d, width, rise), colour, shine), inside(d))
    if edge:
        line = np.clip(1.3 - np.abs(d + 1.6), 0, 1)
        s.over(edge, line)
    return s


def sunk(w, h, r, colour, edge=(0.36, 0.27, 0.18), pad=2):
    s = Sheet(w, h)
    d = rounded(w, h, r, -pad)
    # Light falls on the lower rim of a hollow.
    s.over(lit(-bevel(d, 10, 5.0), colour, 0.05), inside(d))
    x, y = grid(w, h)
    s.over((0, 0, 0), inside(d) * np.clip(gaussian_filter(1 - inside(np.roll(d, 5, axis=0)), 4) * 0.8, 0, 1))
    s.over(edge, np.clip(1.1 - np.abs(d + 0.6), 0, 1) * (0.35 + 0.5 * np.clip(y / h + 0.5, 0, 1)))
    return s


def window():
    """Dark oak with a brass inlay and an iron cap on every corner. The middle is open: the page shows."""
    n = 320
    s = Sheet(n, n)
    outer, inner = rounded(n, n, 30, -14), rounded(n, n, 12, -46)
    s.shadow(np.roll(outer, 4, axis=0), 7, 0.85)
    s.a *= 1 - inside(inner)
    band = np.maximum(outer, -inner)
    s.over(lit(bevel(band, 15, 13), WOOD, 0.22, 14, 0.12), inside(band))
    for d, wide in [(rounded(n, n, 22, -27), 2.4), (inner + 1.5, 2.0)]:
        ring = np.abs(d) - wide
        s.over(lit(bevel(ring, 2.6, 3.4), BRASS, 0.6, 22), inside(ring))
    # The page lies lower and gets the shadow of the frame.
    s.over((0, 0, 0), np.clip(inside(inner) * gaussian_filter(1 - inside(np.roll(inner, 5, axis=0)), 7) * 0.9, 0, 1) * inside(inner + 3))
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * (n / 2 - 38), sy * (n / 2 - 38)
            x, y = grid(n, n)
            qx, qy = np.abs(x - cx) - 12, np.abs(y - cy) - 12
            cap = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - 11
            s.shadow(np.roll(cap, 3, axis=0), 4, 0.7)
            s.over(lit(bevel(cap, 9, 8), IRON, 0.35, 20), inside(cap))
            stud = np.hypot(x - cx, y - cy) - 7
            s.over(lit(bevel(stud, 7, 7), BRASS, 0.5, 20), inside(stud))
    return s


def round_plate(n, r, colour, rim, glow=None):
    s = Sheet(n, n)
    x, y = grid(n, n)
    d = np.hypot(x, y) - r
    s.shadow(np.roll(d, 3, axis=0), 4, 0.8)
    if glow:
        s.shadow(d - 2, 7, 0.9, glow)
    s.over(lit(bevel(d, 7, 7), rim, 0.55, 20), inside(d))
    s.over(lit(-bevel(d + 9, 6, 4), colour, 0.1), inside(d + 9))
    return s


def initial():
    """Blue enamel in a brass frame that ends in a pointed arch, behind the first letter of a title."""
    w, h = 136, 176
    x, y = grid(w, h)
    y = y - 8

    def arch(grow):
        half, top = 50 + grow, -20
        # Two circles that meet in a point.
        reach = 84 + grow
        side = np.maximum(np.hypot(x - (84 - 50), y - top) - reach, np.hypot(x + (84 - 50), y - top) - reach)
        up = np.where(y < top, side, np.abs(x) - half)
        return np.maximum(up, y - (70 + grow))

    s = Sheet(w, h)
    d = arch(4)
    s.shadow(np.roll(d, 4, axis=0), 5, 0.85)
    s.over(lit(bevel(d, 8, 8), BRASS, 0.55, 20), inside(d))
    i = arch(-7)
    deep = lit(-bevel(i, 9, 5), ENAMEL, 0.25)
    light = np.exp(-((x / 46) ** 2 + ((y - 14) / 54) ** 2))
    s.over(deep * (0.55 + 1.15 * light[..., None]), inside(i))
    # Fine gold rays from the foot.
    rays = np.clip(np.cos(np.arctan2(x, 90 - y) * 46) * 3 - 2.3, 0, 1) * inside(i + 5) * 0.28
    s.over((0.95, 0.72, 0.32), rays)
    return s


def glow_spot():
    n = 128
    x, y = grid(n, n)
    s = Sheet(n, n)
    s.over((1, 1, 1), np.clip(1 - np.hypot(x, y) / (n / 2), 0, 1) ** 2.2)
    return s


def knob():
    """The handle of a lever: a brass grip in an iron clamp."""
    w, h = 60, 84
    s = Sheet(w, h)
    d = rounded(w, h, 13, -7)
    s.shadow(np.roll(d, 4, axis=0), 4, 0.9)
    s.over(lit(bevel(d, 9, 9), IRON, 0.6, 20), inside(d))
    x, y = grid(w, h)
    grip = np.maximum(np.abs(x) - 9, np.abs(y) - 23)
    s.over(lit(bevel(grip, 8, 8), BRASS, 0.6, 22), inside(grip))
    for at in (-12, 0, 12):
        s.over(np.array(BRASS) * 0.3, inside(np.maximum(np.abs(y - at) - 1.3, np.abs(x) - 7)) * 0.8)
    return s


def rule():
    """Under a headline: a brass line with a small diamond at its beginning."""
    w, h = 128, 20
    x, y = grid(w, h)
    s = Sheet(w, h)
    s.over(lit(bevel(np.abs(y) - 1.6, 1.6, 2), BRASS, 0.5), inside(np.abs(y) - 1.6) * np.clip((x + 56) / 6, 0, 1))
    d = np.abs(x + 52) + np.abs(y) - 8
    s.over(lit(bevel(d, 6, 5), BRASS, 0.6), inside(d))
    return s


def leaf():
    """The quiet leaf in the corner during play: thin, dark, with stitches of thread."""
    w, h = 128, 128
    s = Sheet(w, h)
    d = rounded(w, h, 16, -8)
    s.shadow(np.roll(d, 2, axis=0), 4, 0.5)
    s.over(lit(bevel(d, 7, 2.5), (0.125, 0.1, 0.085), 0.1), inside(d) * 0.88)
    s.over((0.62, 0.44, 0.2), np.clip(1.0 - np.abs(d + 5), 0, 1) * 0.55)
    return s


def page():
    n = 512
    big = sum(gaussian_filter(rng.standard_normal((n, n)), (a, b), mode="wrap") * k for a, b, k in [(40, 60, 40), (12, 34, 9), (5, 16, 2.2)])
    big = big / np.abs(big).max()
    tone = 1 + 0.17 * big
    rgb = np.array([0.150, 0.122, 0.108])[None, None] * tone[..., None]
    rgb += np.clip(big, 0, 1)[..., None] * np.array([0.012, 0.006, 0.0])
    Image.fromarray((rgb.clip(0, 1) * 255 + rng.random((n, n, 1))).astype(np.uint8), "RGB").save(HERE / "page.png")


def main():
    pieces = {
        "window": (window(), 112),
        "card": (raised(96, 96, 16, CARD, (0.36, 0.28, 0.2)), 32),
        "card_over": (raised(96, 96, 16, (0.265, 0.205, 0.16), (0.72, 0.5, 0.22)), 32),
        "card_hot": (raised(96, 96, 16, (0.33, 0.20, 0.115), (1.0, 0.72, 0.34), pad=11, glow=EMBER), 36),
        "card_off": (raised(96, 96, 16, (0.13, 0.112, 0.102), None, rise=2.5), 32),
        "sunk": (sunk(96, 96, 18, SUNK), 34),
        "slot": (sunk(96, 96, 18, (0.30, 0.235, 0.175), (0.62, 0.46, 0.26)), 34),
        "slot_hot": (raised(96, 96, 18, (0.52, 0.33, 0.16), (1.0, 0.78, 0.4), pad=9, glow=EMBER, rise=3), 34),
        "slot_bad": (sunk(96, 96, 18, (0.34, 0.10, 0.07), (0.95, 0.35, 0.22)), 34),
        "button": (raised(96, 80, 18, (0.245, 0.185, 0.145), (0.55, 0.4, 0.22), rise=7, width=11), 34),
        "button_over": (raised(96, 80, 18, (0.33, 0.24, 0.17), (0.95, 0.7, 0.34), rise=7, width=11), 34),
        "button_down": (sunk(96, 80, 18, (0.40, 0.24, 0.11), (0.95, 0.66, 0.3), pad=6), 34),
        "button_gold": (raised(96, 80, 18, (0.74, 0.47, 0.16), (1.0, 0.83, 0.46), rise=8, width=12, shine=0.5), 34),
        "button_gold_over": (raised(96, 80, 18, (0.86, 0.56, 0.2), (1.0, 0.9, 0.6), rise=8, width=12, shine=0.55, pad=9, glow=EMBER), 36),
        "button_off": (raised(96, 80, 18, (0.14, 0.12, 0.108), (0.24, 0.2, 0.17), rise=3), 34),
        "track": (sunk(64, 32, 13, SUNK, pad=1), 14),
        "leaf": (leaf(), 34),
        "ribbon": (raised(96, 72, 20, (0.13, 0.102, 0.085), (0.55, 0.4, 0.2), rise=4), 32),
        "ribbon_bad": (raised(96, 72, 20, (0.40, 0.10, 0.065), (0.95, 0.5, 0.32), rise=4), 32),
        "lamp": (round_plate(128, 52, SUNK, BRASS), 0),
        "initial": (initial(), 0),
        "glow": (glow_spot(), 0),
        "knob": (knob(), 0),
        "rule": (rule(), 0),
    }
    wide, at, x, y, row = 1024, {}, 2, 2, 0
    places = {}
    for name, (s, cut) in sorted(pieces.items(), key=lambda p: -p[1][0].h):
        if x + s.w + 2 > wide:
            x, y, row = 2, y + row + 2, 0
        places[name] = (x, y)
        at[name] = {"at": [x, y, s.w, s.h], "cut": cut}
        x, row = x + s.w + 2, max(row, s.h)
    sheet = Image.new("RGBA", (wide, y + row + 2))
    for name, (s, _) in pieces.items():
        sheet.paste(s.picture(), places[name])
    sheet.save(HERE / "skin.png", optimize=True)
    lines = ",\n".join(f'  "{k}": {json.dumps(at[k])}' for k in sorted(at))
    (HERE / "skin.json").write_text("{\n" + lines + "\n}\n")
    page()


if __name__ == "__main__":
    main()
