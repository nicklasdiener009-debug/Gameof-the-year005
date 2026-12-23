"""Laid surfaces of the abbey, put together from the shared CC0 scans: walls, paving and roofs that need no triangles.

    python surfaces.py FOLDER          FOLDER holds the shared set (NAME_colour, _normal, _orm); adds the ones below

A first version, until the look area has passed its showpiece; only the numbers here change then.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

N = 2048
FOLDER = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def scan(name):
    return np.asarray(Image.open(FOLDER / f"{name}.png").convert("RGB").resize((N, N), Image.LANCZOS)).astype("f4") / 255


def linear(a):
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def shown(a):
    return np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)


def noise(cells, seed):
    """Smooth noise that repeats at the edge of the picture, 0..1."""
    grid = np.pad(np.random.default_rng(seed).random((cells, cells)), 2, mode="wrap").astype("f4")
    whole = (cells + 4) * N // cells
    skip = 2 * N // cells
    return np.asarray(Image.fromarray(grid).resize((whole, whole), Image.BICUBIC))[skip:skip + N, skip:skip + N]


def blur(a, k):
    y, x = np.fft.fftfreq(N)[:, None], np.fft.rfftfreq(N)[None]
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * k) ** 2 * (x * x + y * y)), (N, N)).astype("f4")


def relief(h, metres, own, much):
    """Heights in metres and the scan's own relief as one picture, green up."""
    dot = metres / N
    nx = -(np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * dot) + (own[..., 0] * 2 - 1) * much
    ny = -(np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * dot) + (own[..., 1] * 2 - 1) * much
    n = np.stack([nx, ny, np.ones_like(nx)], 2)
    return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def moved(name, ident, metres, size, dice):
    """The scan from another place for every piece."""
    y, x = np.mgrid[0:N, 0:N]
    ox, oy = dice.integers(0, N, int(ident.max()) + 1), dice.integers(0, N, int(ident.max()) + 1)
    x, y = (x * metres / size + ox[ident]).astype(int) % N, (y * metres / size + oy[ident]).astype(int) % N
    return [scan(f"{name}_{end}")[y, x] for end in ("colour", "normal", "orm")]


def save(name, colour, h, own, much, metres, rough):
    shade = np.clip(1 - .9 * (blur(h, 16) - h) / .012, .4, 1)
    for end, a in (("colour", shown(np.maximum(colour, .002) * (.7 + .3 * shade[..., None]))), ("normal", relief(h, metres, own, much)),
                   ("orm", np.stack([shade, rough, np.zeros_like(rough)], 2))):
        Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("u1")).save(FOLDER / f"{name}_{end}.png")


def rows(edges, lengths, seed, wander):
    """Courses of blocks. Gives the number of the block at each dot and how far, in shares of the picture, its edge is."""
    dice = np.random.default_rng(seed)
    y, x = np.mgrid[0:N, 0:N].astype("f4") / N
    y = 1 - y
    x, y = (x + (noise(24, seed + 1) - .5) * wander) % 1, (y + (noise(24, seed + 2) - .5) * wander) % 1
    row = np.clip(np.searchsorted(edges, y, "right") - 1, 0, len(edges) - 2)
    ident, edge = np.zeros((N, N), int), np.zeros((N, N), "f4")
    count = 0
    for r in range(len(edges) - 1):
        cuts = [0.0]
        while cuts[-1] < 1:
            cuts.append(cuts[-1] + dice.uniform(*lengths))
        cuts = np.array(cuts) / cuts[-1]
        mine = row == r
        s = (x[mine] + dice.random()) % 1
        k = np.clip(np.searchsorted(cuts, s, "right") - 1, 0, len(cuts) - 2)
        ident[mine] = count + k
        edge[mine] = np.minimum(np.minimum(s - cuts[k], cuts[k + 1] - s), np.minimum(y[mine] - edges[r], edges[r + 1] - y[mine]))
        count += len(cuts) - 1
    return ident, edge


def masonry(name, metres, courses, lengths, joint, round_, tone, tint, uneven, seed, wander=0.0, base="stone_cut", size=1.6, moss=0.0):
    dice = np.random.default_rng(seed)
    high = dice.uniform(1 - uneven, 1 + uneven, courses)
    edges = np.r_[0, np.cumsum(high) / high.sum()]
    edges[-1] = 1.0001
    ident, edge = rows(edges, lengths, seed, wander)
    count = int(ident.max()) + 1
    face = np.clip((edge * metres - joint / 2) / round_, 0, 1)
    face = np.sqrt(np.clip(1 - (1 - face) ** 2, 0, 1))
    c, n, o = moved(base, ident, metres, size, dice)
    own = dice.normal(0, 1, count)[ident]
    warm = dice.normal(0, 1, (count, 1))[ident] * np.array([.05, .0, -.06])
    stone = linear(c) * np.array(tint) * (1 + tone * own[..., None] + warm)
    # Weather: broad dark streaks, pale bloom and a little green in what lies deep.
    stone *= (.72 + .5 * noise(6, seed + 5) * (.6 + .8 * noise(40, seed + 6)))[..., None]
    mortar = linear(scan("lime_colour")) * np.array((.30, .29, .26))
    colour = mortar * (1 - face[..., None]) + stone * face[..., None]
    green = np.clip((noise(9, seed + 7) - .5) * 3 + (1 - face) * .5 - .35 + noise(90, seed + 8) * .4, 0, 1) * moss
    colour = colour * (1 - green[..., None]) + np.array((.052, .066, .024)) * (.6 + .8 * noise(200, seed + 9))[..., None] * green[..., None]
    h = face * (round_ * .55) + dice.normal(0, round_ * .12, count)[ident] * face + (noise(180, seed + 10) - .5) * round_ * .1 + green * .003
    save(name, colour, blur(h, .8), n, .7, metres, np.clip(o[..., 1] * .5 + .45 + .1 * green, 0, 1))


def roof(name, base, size, metres, rows_, across, thick, tone, tint, tip, seed, moss=0.0):
    """Overlapping pieces, every other row moved by half a piece."""
    dice = np.random.default_rng(seed)
    y, x = np.mgrid[0:N, 0:N].astype("f4") / N
    v, w = (1 - y) * rows_, x * across
    low = dice.uniform(-.05, .05, rows_ * across)

    def row(q):
        s = w + (q % 2) * .5
        i = np.floor(s).astype(int)
        j = (q % rows_) * across + i % across
        a = s - i
        return j, a, v - (q + tip * np.abs(a - .5) * 2 + low[j])
    top = np.floor(v).astype(int) + 1
    j, a, r = row(top)
    free = r < 0
    for back in (1, 2):
        j2, a2, r2 = row(top - back)
        j, a, r = np.where(free, j2, j), np.where(free, a2, a), np.where(free, r2, r)
        free &= r2 < 0
    c, n, o = moved(base, j, metres, size, dice)
    side = np.minimum(a, 1 - a) * metres / across
    h = thick * (1.2 - np.clip(r, 0, 1.6) * .6 + dice.uniform(-.1, .1, rows_ * across)[j]) - np.where(side < .003, thick * .8, 0)
    colour = linear(c) * np.array(tint) * (1 + tone * dice.normal(0, 1, rows_ * across)[j])[..., None]
    green = np.clip((noise(8, seed + 3) - .52) * 3.2 + noise(120, seed + 4) * .5 - .2, 0, 1) * moss
    colour = colour * (1 - green[..., None]) + np.array((.050, .062, .022)) * (.6 + .8 * noise(200, seed + 5))[..., None] * green[..., None]
    save(name, colour, blur(h, .9), n, .7, metres, np.clip(o[..., 1] * .6 + .35 + green * .1, 0, 1))


def thatch(name, metres, seed):
    """Combed straw in broad coats, one lying over the next."""
    y, x = np.mgrid[0:N, 0:N].astype("f4") / N
    fibre = np.zeros((N, N), "f4")
    for k, cells in enumerate((512, 256, 128)):
        dice = np.random.default_rng(seed + k)
        line = dice.random((8, cells)).astype("f4")
        big = np.asarray(Image.fromarray(np.pad(line, ((1, 1), (2, 2)), mode="wrap")).resize(((cells + 4) * N // cells, 10 * N // 8), Image.BICUBIC))
        fibre += big[N // 8:N // 8 + N, 2 * N // cells:2 * N // cells + N] / (k + 1.5)
    fibre = (fibre - fibre.mean()) / fibre.std()
    coat = ((1 - y) * 4 + (noise(20, seed + 7) - .5) * .12) % 1
    h = fibre * .003 + (1 - coat) * .035
    colour = np.array((.155, .122, .072)) * (1 + .22 * fibre + .5 * (noise(7, seed + 8) - .5))[..., None] * (.62 + .38 * np.clip(coat * 7, 0, 1))[..., None]
    green = np.clip((noise(6, seed + 9) - .55) * 3 + noise(150, seed + 10) * .4 - .15, 0, 1)[..., None] * .7
    colour = colour * (1 - green) + np.array((.048, .060, .022)) * green
    save(name, colour, blur(h, .8), np.full((N, N, 3), (.5, .5, 1), "f4"), 0, metres, np.full((N, N), .93, "f4"))


def strata(name, metres, tint, bands, rough, seed, base="stone_cut", own_=1.0):
    """Bare rock in beds: ledges that run level, each bed its own tone, no joints."""
    y = 1 - np.mgrid[0:N, 0:N][0].astype("f4") / N
    warp = (noise(5, seed) - .5) * .12 + (noise(23, seed + 1) - .5) * .03
    at = ((y + warp) % 1) * bands
    bed, part = at.astype(int) % bands, at % 1
    own = np.random.default_rng(seed).normal(0, 1, (bands, 1))[bed] * np.array([.16, .14, .12]) * own_
    c, n = linear(scan(f"{base}_colour")), scan(f"{base}_normal")
    colour = c * np.array(tint) * (1 + own) * (.7 + .6 * noise(8, seed + 2))[..., None]
    crack = np.clip(1 - np.abs(noise(14, seed + 3) - .5) * 70, 0, 1) * np.clip((noise(11, seed + 7) - .45) * 4, 0, 1)
    colour *= (1 - .25 * crack)[..., None]
    h = .05 * np.sqrt(part) + .07 * noise(9, seed + 4) + .025 * noise(40, seed + 5) - .02 * crack
    save(name, colour, blur(h, 1.5), n, 1.0, metres, rough + .2 * noise(60, seed + 6))


# name: (metres of the picture, made of, how)
MADE = {
    "ashlar": (3.2, ["stone_cut", "lime"], lambda n, m: masonry(n, m, 10, (.13, .30), .006, .010, .13, (.76, .78, .76), .10, 11, .0015, moss=.35)),
    "rubble": (3.2, ["stone_cut", "lime"], lambda n, m: masonry(n, m, 15, (.06, .16), .022, .032, .20, (.64, .65, .63), .30, 12, .016, moss=.45)),
    "paving": (3.2, ["stone_cut", "lime"], lambda n, m: masonry(n, m, 5, (.18, .32), .010, .012, .12, (.86, .85, .80), .12, 13, .002, moss=.35)),
    "slate_laid": (2.0, ["slate"], lambda n, m: roof(n, "slate", 1.1, m, 10, 10, .012, .14, (1.05, .98, .90), .0, 14, moss=.45)),
    "shingle_old": (2.0, ["oak_dark"], lambda n, m: roof(n, "oak_dark", 1.1, m, 8, 14, .016, .16, (1.25, 1.35, 1.40), .0, 15, moss=.6)),
    "thatch": (2.4, [], lambda n, m: thatch(n, m, 16)),
    "rock": (3.2, ["stone_cut"], lambda n, m: strata(n, m, (.42, .39, .35), 7, .68, 31)),
    "salt": (3.2, ["lime"], lambda n, m: strata(n, m, (1.55, 1.48, 1.50), 11, .22, 41, "lime", .5)),
}


if __name__ == "__main__":
    known = json.loads((FOLDER / "materials.json").read_text("utf-8"))
    for name, (metres, of, make) in MADE.items():
        if len(sys.argv) > 2 and name not in sys.argv[2:]:
            continue
        make(name, metres)
        known[name] = {"metres": metres, "sources": [one for k in of for one in known[k]["sources"]], "changes": "put together by world/abbey/surfaces.py"}
        print(name)
    (FOLDER / "materials.json").write_text(json.dumps(known, indent=1), "utf-8")
