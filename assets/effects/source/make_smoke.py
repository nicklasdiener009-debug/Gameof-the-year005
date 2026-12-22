"""Makes ../smoke.png: one puff of smoke as it rolls, spreads and thins out, 8 x 8 moments, from a simulation.

    python3 make_smoke.py [folder]        about two minutes

Red, green and blue say how much light it sends on when it comes from the right, the left and above, alpha how much
the puff hides. So the game lights one picture by day, at dusk and by night, whichever way the sun stands.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

from fluid import Air, sheet

SIDE, FRAMES, ACROSS, PIXELS = 72, 64, 8, 128


def main(folder):
    air = Air((SIDE,) * 3, 11)
    half = (SIDE - 1) / 2
    far = np.sqrt(((air.at - half) ** 2).sum(0)) / half
    lump = 0.50 + 0.055 * air.noise(5.5) + 0.035 * air.noise(2.4)
    smoke = np.clip((lump - far) * 12.0, 0.0, 1.0)
    heat = smoke.copy()
    air.speed += 0.30 * np.stack([air.noise(5.0) for _ in range(3)])
    frames, steps = [], 2 * FRAMES
    for n in range(steps + 8):
        air.step(0.055 * heat, 0.22)
        # The picture stays with the puff.
        air.speed[2] -= (air.speed[2] * smoke).sum() / max(smoke.sum(), 1.0)
        smoke, heat = air.carry(smoke), air.carry(heat) * 0.985
        if n >= 8 and n % 2 == 0:
            frames.append(picture(smoke, len(frames) / FRAMES, far))
            print(f"\r{len(frames)} of {FRAMES}", end="", flush=True)
    whole = sheet(frames, ACROSS)
    # 48 steps are enough for the light, and keep the file small.
    whole[..., :3] = np.round(whole[..., :3] * 47.0) / 47.0
    made = np.clip(whole * 255.0 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(made, "RGBA").save(Path(folder) / "smoke.png", optimize=True)


def picture(smoke, age, far):
    """Seen from the south."""
    # Nothing may touch the edge of its square.
    thick = zoom(smoke * np.clip((1.0 - far) * 6.0, 0.0, 1.0), PIXELS / SIDE, order=1) * (0.22 - 0.10 * age)
    dims = 0.45 * thick
    seen = np.exp(-(np.cumsum(thick, axis=1) - thick))
    light = []
    for axis, back in ((0, True), (0, False), (2, True)):
        along = np.flip(np.cumsum(np.flip(dims, axis), axis), axis) if back else np.cumsum(dims, axis)
        # Light that has bounced inside gets further than light that comes straight.
        reaches = 0.72 * np.exp(-along) + 0.28 * np.exp(-0.22 * along)
        light.append((reaches * (1.0 - np.exp(-thick)) * seen).sum(axis=1))
    hides = 1.0 - np.exp(-thick.sum(axis=1))
    clear = np.maximum(hides, 0.02)
    # Outside the puff the last colour goes on, or its rim would darken in the distance.
    wide = gaussian_filter(hides, 4.0) + 1e-4
    parts = []
    for one in light:
        spread = gaussian_filter(one, 4.0) / wide
        parts.append(np.where(wide < 0.002, 0.5, np.where(hides > 0.02, one / clear, spread)))
    # From across and up to rows from the top.
    return np.stack([p.T[::-1] for p in (*parts, hides)], axis=-1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1])
