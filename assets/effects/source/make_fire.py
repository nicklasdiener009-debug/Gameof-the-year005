"""Makes ../fire.png: a flame that burns on for ever, 8 x 8 moments, from a simulation.

    python3 make_fire.py [folder]        about a minute

One channel: how hot the flame is that the eye looks through. The material gives it its colour, so the same
picture serves a forge, a torch and the pale fire of the ruins. The last moments run over into the first.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

from fluid import Air, sheet

WIDE, DEEP, HIGH = 64, 32, 96
FRAMES, ACROSS, PIXELS = 64, 8, 128
# So many moments are mixed with those before the beginning.
JOIN = 20
START = 90


def main(folder):
    air = Air((WIDE, DEEP, HIGH), 5)
    x, y, z = air.at
    # A bed of coals, hotter in the middle, whose places flare up and die down.
    away = np.sqrt(((x - WIDE / 2) / 19.0) ** 2 + ((y - DEEP / 2) / 11.0) ** 2)
    bed = np.clip(1.25 - away, 0.0, 1.0) * np.clip(1.0 - np.abs(z - 6.0) / 5.0, 0.0, 1.0)
    draught = np.exp(-(((x - WIDE / 2) / 13.0) ** 2 + ((y - DEEP / 2) / 9.0) ** 2))
    # The air at the rim stands still, so that no flame comes in again from the other side.
    calm = np.clip(np.minimum(np.minimum(x, WIDE - 1 - x) / 8.0, np.minimum(y, DEEP - 1 - y) / 5.0), 0.0, 1.0)
    calm *= np.clip((HIGH - 1 - z) / 16.0, 0.0, 1.0)
    heat = np.zeros(air.shape, np.float32)
    drift = [air.noise(4.0) for _ in range(6)]
    pictures = []
    for n in range(START + 2 * (FRAMES + JOIN)):
        turn = 2.0 * np.pi * n / 37.0
        flare = 0.70 + 0.38 * (np.sin(turn) * drift[0] + np.cos(turn * 1.3) * drift[1] + np.sin(turn * 0.6) * drift[2])
        heat = np.maximum(heat, bed * np.clip(flare, 0.0, 1.3))
        sway = 0.06 * (np.sin(turn * 0.8) * drift[3] + np.cos(turn * 1.1) * drift[4])
        air.speed[0] += sway * bed
        air.speed[2] += 0.035 * draught
        air.step(0.075 * heat, 0.24)
        air.speed *= calm
        heat = np.maximum(air.carry(heat) * 0.993 - 0.0035, 0.0) * calm
        if n >= START and n % 2 == 0:
            pictures.append(seen(heat))
            print(f"\r{len(pictures)} of {FRAMES + JOIN}", end="", flush=True)
    frames = pictures[JOIN:]
    for n in range(JOIN):
        # Towards the end it becomes what came before the first moment.
        part = (n + 1) / (JOIN + 1)
        frames[FRAMES - JOIN + n] = np.sqrt((1 - part) * frames[FRAMES - JOIN + n] ** 2 + part * pictures[n] ** 2)
    whole = sheet(frames, ACROSS)
    whole = whole / np.quantile(whole[whole > 0.05], 0.995)
    Image.fromarray(np.clip(whole * 255.0 + 0.5, 0, 255).astype(np.uint8), "L").save(Path(folder) / "fire.png", optimize=True)


def seen(heat):
    """From the south. Fire hides nothing, so everything along the way adds up."""
    # The bed itself is the business of whoever draws the coals.
    above = np.clip((np.arange(HIGH) - 4.0) / 9.0, 0.0, 1.0) * np.clip((HIGH - 12.0 - np.arange(HIGH)) / 26.0, 0.0, 1.0)
    glow = (np.clip(heat - 0.05, 0.0, None) ** 1.4).sum(axis=1) * above
    glow = 1.0 - np.exp(-0.22 * glow)
    scale = PIXELS / HIGH
    square = np.zeros((HIGH, HIGH), np.float32)
    square[(HIGH - WIDE) // 2:(HIGH + WIDE) // 2] = glow
    big = gaussian_filter(zoom(square, scale, order=1), 0.5)
    return big.T[::-1]


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
