"""Makes clouds.png, all from our own numbers: red large clouds, green their edges, blue high thin streaks. Repeats without a seam."""
import sys
import numpy as np
from PIL import Image

N = 1024


def noise(rng, across, down=None, n=N):
    """Smooth noise with `across` by `down` cells that repeats."""
    down = down or across
    grid = rng.random((down, across))
    y, x = np.arange(n) * down / n, np.arange(n) * across / n
    i, j = y.astype(int), x.astype(int)
    f, g = y - i, x - j
    f, g = (f * f * f * (f * (f * 6 - 15) + 10))[:, None], (g * g * g * (g * (g * 6 - 15) + 10))[None]
    a, b = grid[np.ix_(i, j)], grid[np.ix_(i, (j + 1) % across)]
    c, d = grid[np.ix_((i + 1) % down, j)], grid[np.ix_((i + 1) % down, (j + 1) % across)]
    return (a * (1 - g) + b * g) * (1 - f) + (c * (1 - g) + d * g) * f


def cells(rng, across, n=N):
    """1 in the middle of round cells, 0 at their borders: the puffs of a cloud."""
    grid = np.stack([rng.random((across, across)), rng.random((across, across))], -1)
    v = np.arange(n) * across / n
    x, y = np.meshgrid(v, v)
    i, j = y.astype(int), x.astype(int)
    best = np.full((n, n), 9.0)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            p = grid[(i + di) % across, (j + dj) % across]
            best = np.minimum(best, (x - j - dj - p[..., 0]) ** 2 + (y - i - di - p[..., 1]) ** 2)
    return 1 - np.sqrt(best).clip(0, 1)


def level(a):
    """Every brightness equally often, so that the share of clouds is a plain number."""
    order = np.empty(a.size, np.float32)
    order[np.argsort(a, axis=None)] = np.linspace(0, 1, a.size)
    return order.reshape(a.shape)


def main(target):
    rng = np.random.default_rng(1153)
    large = sum(noise(rng, 3 * 2 ** k) * 0.55 ** k for k in range(5))
    puffs = sum(cells(rng, 9 * 2 ** k) * 0.5 ** k for k in range(4))
    large = level(large / np.std(large) + 0.55 * puffs / np.std(puffs))
    edges = level(sum(cells(rng, 24 * 2 ** k) * 0.55 ** k for k in range(3)) + sum(noise(rng, 24 * 2 ** k) * 0.5 ** k for k in range(4)))
    # High ice clouds: combed by the wind, and bent so that no streak is straight.
    comb = sum(noise(rng, 2 * 2 ** k, 9 * 2 ** k) * 0.62 ** k for k in range(5))
    bend = ((noise(rng, 3) + 0.4 * noise(rng, 7)) * 0.16 * N).astype(int)
    comb = comb[(np.arange(N)[:, None] + bend) % N, np.arange(N)[None]]
    streaks = level(comb / np.std(comb) + 1.1 * noise(rng, 4) / np.std(noise(rng, 4)))
    # Steps too small to see, so that the file stays small.
    edges, streaks = np.round(edges * 28) / 28, np.round(streaks * 32) / 32
    Image.fromarray((np.dstack([large, edges, streaks]) * 255 + 0.5).astype(np.uint8)).save(target, compress_level=9)


if __name__ == "__main__":
    main(sys.argv[1])
