"""A small simulation of hot air that carries smoke, for make_smoke.py and make_fire.py. Needs numpy and scipy."""
import numpy as np
from scipy import fft
from scipy.ndimage import gaussian_filter, map_coordinates


class Air:
    """Speeds are cells per step. Axes are x, y and up; the box is closed in none of them."""

    def __init__(self, shape, seed):
        self.shape = shape
        self.dice = np.random.default_rng(seed)
        self.speed = np.zeros((3, *shape), np.float32)
        self.at = np.stack(np.meshgrid(*(np.arange(n, dtype=np.float32) for n in shape), indexing="ij"))
        waves = np.meshgrid(*(fft.fftfreq(n).astype(np.float32) for n in shape[:2]),
                            fft.rfftfreq(shape[2]).astype(np.float32), indexing="ij")
        self.waves = np.stack(waves)
        self.long = np.maximum((self.waves ** 2).sum(0), 1e-12)

    def carry(self, field):
        """`field` one step later, where the wind has taken it."""
        return map_coordinates(field, self.back, order=1, mode="constant", prefilter=False)

    def step(self, push, swirl):
        """`push` lifts, `swirl` brings back the small eddies that a coarse box loses."""
        self.speed[2] += push
        turn = np.stack([d(self.speed) for d in (
            lambda v: np.gradient(v[2], axis=1) - np.gradient(v[1], axis=2),
            lambda v: np.gradient(v[0], axis=2) - np.gradient(v[2], axis=0),
            lambda v: np.gradient(v[1], axis=0) - np.gradient(v[0], axis=1))])
        size = np.sqrt((turn ** 2).sum(0))
        to = np.stack(np.gradient(size))
        to /= np.sqrt((to ** 2).sum(0)) + 1e-5
        self.speed += swirl * np.cross(to, turn, axis=0)
        # No air is squeezed: what would be is taken out.
        parts = np.stack([fft.rfftn(v, workers=2) for v in self.speed])
        parts -= self.waves * (self.waves * parts).sum(0) / self.long
        self.speed = np.stack([fft.irfftn(p, self.shape, workers=2) for p in parts]).astype(np.float32)
        self.back = self.at - self.speed
        self.speed = np.stack([self.carry(v) for v in self.speed])

    def noise(self, wide):
        made = gaussian_filter(self.dice.standard_normal(self.shape).astype(np.float32), wide, mode="wrap")
        return made / made.std()


def sheet(frames, across):
    """Frames of height x width x channels, row by row in one picture."""
    rows = [np.concatenate(frames[i:i + across], axis=1) for i in range(0, len(frames), across)]
    return np.concatenate(rows, axis=0)
