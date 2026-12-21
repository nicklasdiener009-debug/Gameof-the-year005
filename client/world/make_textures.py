#!/usr/bin/env python3
"""Makes the pictures of the land and its plants from noise. Nothing is copied from anywhere.

    python3 client/world/make_textures.py          about 20 seconds, needs numpy, scipy, pillow

Writes three files next to the map, in client/world/maps/, which stays out of git: they
are large and this always makes the same ones. The order of LAND and PLANTS is known to
the shaders. A file is the number of pictures, the length of each, then the pictures as
PNG; numbers are 4 bytes, low byte first.
"""
import io
import pathlib
import struct
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

OUT = pathlib.Path(__file__).parent / "maps"
N = 1024            # one picture of the land
P = 512             # one picture of a plant
LAND = ["grass", "forest", "heath", "rock", "sand", "dirt", "pebbles", "mud", "scree", "snow"]
PLANTS = ["bark", "bark_birch", "oak_leaves", "needles", "birch_leaves", "bush", "fern", "tuft", "dry_tuft", "flowers",
          "reed", "far_oak", "far_pine", "far_birch", "far_dead", "stone"]


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t, dtype=np.float32)[..., None]
    return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t


class Maker:
    """Everything here repeats without a seam."""

    def __init__(self, name, size):
        self.n = size
        self.rng = np.random.default_rng(sum(ord(c) * (i + 7) for i, c in enumerate(name)))
        f = np.fft.fftfreq(size) * size
        self.fx, self.fy = np.meshgrid(f, f)

    def noise(self, low, high, fall=1.3, ax=1.0, ay=1.0):
        k = np.hypot(self.fx * ax, self.fy * ay)
        a = np.where((k >= low) & (k <= high), 1 / np.maximum(k, 1) ** fall, 0)
        v = np.real(np.fft.ifft2(a * np.exp(2j * np.pi * self.rng.random((self.n, self.n)))))
        return ((v - v.mean()) / v.std()).astype(np.float32)

    def cells(self, count):
        """Distance to the nearest and second nearest of some places, and which one it is."""
        p = self.rng.random((count, 2)) * self.n
        y, x = np.mgrid[0:self.n, 0:self.n]
        d, i = cKDTree(p, boxsize=self.n).query(np.stack([y.ravel(), x.ravel()], 1).astype(float), k=2)
        return d[:, 0].reshape(self.n, self.n), d[:, 1].reshape(self.n, self.n), i[:, 0].reshape(self.n, self.n)

    def strokes(self, count, length, width, colours, lean=None, curve=.35, base=None):
        """Blades and needles lying over each other. Later ones lie higher."""
        n, r = self.n, self.rng
        im, hi = base if base else (Image.new("RGB", (n, n)), Image.new("L", (n, n), 0))
        d, dh = ImageDraw.Draw(im), ImageDraw.Draw(hi)
        x, y = r.random((2, count)) * n
        a = r.uniform(0, 2 * np.pi, count) if lean is None else r.normal(lean[0], lean[1], count)
        long = r.uniform(*length, count)
        w = r.uniform(*width, count)
        c = np.asarray(colours, float)[r.integers(0, len(colours), count)] * r.uniform(.72, 1.22, count)[:, None]
        for i in range(count):
            up = 60 + 180 * i // count
            dx, dy = np.cos(a[i]) * long[i], np.sin(a[i]) * long[i]
            bx, by = -dy * curve * (i % 3 - 1), dx * curve * (i % 3 - 1)
            ox, oy = -dy / long[i] * w[i] / 2, dx / long[i] * w[i] / 2
            shape = [(ox, oy), (dx * .5 + bx * .5 + ox * .8, dy * .5 + by * .5 + oy * .8), (dx + bx, dy + by),
                     (dx * .5 + bx * .5 - ox * .8, dy * .5 + by * .5 - oy * .8), (-ox, -oy)]
            reach = long[i] * 1.5
            for sx in ([0, n] if x[i] < reach else [0, -n] if x[i] > n - reach else [0]):
                for sy in ([0, n] if y[i] < reach else [0, -n] if y[i] > n - reach else [0]):
                    q = [(x[i] + sx + u, y[i] + sy + v) for u, v in shape]
                    d.polygon(q, fill=tuple(int(min(255, v)) for v in c[i]))
                    dh.polygon(q, fill=int(up))
        return im, hi

    def stones(self, count, share, round_px, seed_colours, flat=.5):
        """Set stones: height, where they are, and their colours."""
        a, b, i = self.cells(count)
        r = self.rng
        there = (r.random(count) < share)[i]
        edge = (b - a) + self.noise(8, 90, .9) * 1.6
        dome = np.sqrt(np.clip(smooth(0, round_px, edge), 0, 1)) * there
        colour = np.asarray(seed_colours, float)[r.integers(0, len(seed_colours), count)] * r.uniform(.72, 1.18, count)[:, None]
        tilt = (r.uniform(-1, 1, (count, 2)) * flat)[i]
        y, x = np.mgrid[0:self.n, 0:self.n]
        return dome * (1 + .02 * (tilt[..., 0] * ((x * 7) % 40 - 20) / 20)) * r.uniform(.6, 1, count)[i], smooth(1, 5, edge) * there, colour[i]


def as_float(pair):
    im, hi = pair
    return np.asarray(im, np.float32) / 255, np.asarray(hi, np.float32) / 255


def grass(m):
    c, h = as_float(m.strokes(26000, (22, 58), (2.5, 5), [(86, 104, 38), (104, 120, 46), (70, 92, 34), (122, 126, 58), (134, 122, 70)]))
    c = c * (.55 + .5 * smooth(.1, .8, h))[..., None] * (1 + .07 * m.noise(1, 9))[..., None]
    return c, gaussian_filter(h, .8, mode="wrap") * 5 + m.noise(2, 12) * .5, .93


def forest(m):
    soil = mix((.13, .10, .07), (.24, .18, .11), smooth(-2, 2, m.noise(3, 300)))
    base = Image.fromarray((soil * 255).astype(np.uint8)), Image.new("L", (N, N), 0)
    base = m.strokes(9000, (30, 64), (2, 3), [(108, 78, 44), (84, 60, 36), (126, 96, 56)], base=base, curve=.08)
    leaves = m.strokes(5200, (20, 36), (13, 22), [(132, 84, 34), (150, 104, 44), (104, 66, 32), (92, 82, 38), (164, 122, 60)], base=base, curve=.2)
    c, h = as_float(leaves)
    return c * (.6 + .45 * smooth(0, .7, h))[..., None], gaussian_filter(h, .7, mode="wrap") * 5, .9


def heath(m):
    soil = mix((.24, .20, .13), (.36, .31, .20), smooth(-2, 2, m.noise(3, 300)))
    base = Image.fromarray((soil * 255).astype(np.uint8)), Image.new("L", (N, N), 0)
    c, h = as_float(m.strokes(17000, (24, 66), (2, 4.5), [(146, 128, 78), (166, 146, 92), (118, 112, 62), (104, 92, 58), (96, 104, 56)], base=base))
    return c * (.58 + .48 * smooth(0, .8, h))[..., None], gaussian_filter(h, .8, mode="wrap") * 5, .94


def rock(m):
    big, fine = m.noise(2, 16, 1.2), m.noise(6, 400, 1.05)
    a, b, i = m.cells(46)
    face = m.rng.uniform(-1, 1, 46)[i]
    crack = 1 - smooth(0, 9, b - a + fine * 3)
    a2, b2, _ = m.cells(420)
    small = (1 - smooth(0, 4, b2 - a2 + fine * 2)) * smooth(-.3, 1, big)
    layers = np.sin(np.mgrid[0:N, 0:N][0] / N * 2 * np.pi * 11 + big * 1.6)
    h = face * 3.5 + fine * 1.5 + layers * .9 - crack * 6 - small * 2.5
    c = mix((.36, .345, .325), (.60, .58, .545), smooth(-2.2, 2.2, fine * .6 + face * .9 + layers * .5))
    c *= (1 - .55 * crack - .3 * small)[..., None]
    lichen = smooth(1.0, 1.9, m.noise(4, 70, 1.0))
    return mix(c, (.47, .49, .33), lichen * .5), h, .88 - .06 * lichen


def sand(m):
    ripple = np.sin(np.mgrid[0:N, 0:N][0] / N * 2 * np.pi * 14 + m.noise(1, 7) * 2.4)
    grain = m.noise(60, 500, .3)
    dome, there, colour = m.stones(1400, .05, 9, [(150, 140, 120), (176, 160, 132), (120, 112, 102)])
    c = mix((.58, .49, .34), (.76, .67, .50), smooth(-2, 2, ripple * .7 + m.noise(2, 60) * .6 + grain * .4))
    return mix(c, colour / 255, there), ripple * .8 + grain * .25 + dome * 5, .95


def dirt(m):
    fine, big = m.noise(4, 500, 1.0), m.noise(1, 9)
    dome, there, colour = m.stones(1500, .2, 12, [(138, 126, 108), (120, 110, 96), (156, 140, 116), (104, 92, 78)])
    c = mix((.26, .19, .12), (.48, .37, .24), smooth(-2.2, 2.2, fine * .8 + big * .7))
    c = mix(c, colour / 255, there * .9)
    return c * (.72 + .28 * smooth(-1, 1, fine))[..., None], fine * .9 + dome * 5, .95


def pebbles(m):
    dome, there, colour = m.stones(900, 1, 22, [(112, 116, 108), (140, 132, 114), (92, 96, 94), (150, 142, 128), (124, 104, 82)])
    fine = m.noise(8, 500, .9)
    c = mix((.17, .16, .12), colour / 255, there) * (.45 + .6 * dome)[..., None] * (1 + .06 * fine)[..., None]
    return c, dome * 11 + fine * .3, .7


def mud(m):
    big, fine = m.noise(1, 9), m.noise(5, 400, 1.1)
    wet = smooth(.2, 1.1, -big)
    c = mix((.15, .13, .085), (.27, .24, .15), smooth(-2, 2, fine * .7 + big))
    base = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)), Image.new("L", (N, N), 0)
    c, h = as_float(m.strokes(2600, (24, 60), (2, 5), [(84, 92, 44), (104, 98, 56), (66, 78, 40)], base=base))
    return c * (1 - .35 * wet)[..., None], fine * .9 * (1 - wet) + h * 3, .92 - .7 * wet


def scree(m):
    a, b, i = m.cells(520)
    face, fine = m.rng.uniform(0, 1, 520)[i], m.noise(6, 450, 1.0)
    gap = 1 - smooth(0, 7, b - a + fine)
    y, x = np.mgrid[0:N, 0:N]
    slant = m.rng.uniform(-1, 1, (520, 2))[i]
    h = face * 5 + (slant[..., 0] * np.sin(x / N * 2 * np.pi) + slant[..., 1] * np.sin(y / N * 2 * np.pi)) - gap * 7 + fine * .8
    c = mix((.33, .315, .295), (.60, .575, .53), smooth(-.4, 1.4, face + fine * .22)) * (1 - .7 * gap)[..., None]
    return c, h, .92


def snow(m):
    soft, grain = m.noise(1, 14, 1.6), m.noise(80, 500, .4)
    return mix((.80, .85, .92), (.95, .965, .98), smooth(-2, 1.5, soft + grain * .3)), soft * 2.2 + grain * .15, .62


def png(pixels):
    file = io.BytesIO()
    Image.fromarray(pixels).save(file, "PNG", compress_level=6)
    return file.getvalue()


# How the brush goes over each kind of ground: strokes, their length and width, and how
# strongly their direction is kept.
BRUSH = {"grass": (5200, 46, 13, .5), "forest": (4200, 40, 17, .9), "heath": (4600, 50, 13, .5), "rock": (2600, 92, 34, .35),
         "sand": (2200, 110, 26, .15), "dirt": (1900, 104, 40, .35), "pebbles": (3600, 34, 18, .9), "mud": (2600, 80, 24, .3),
         "scree": (3000, 58, 26, .5), "snow": (1500, 130, 40, .2)}
# Deep, earthy colours: what each picture is pulled towards, and how far.
EARTH = {"grass": (.20, .22, .09), "forest": (.24, .15, .08), "heath": (.30, .25, .13), "rock": (.30, .29, .28), "sand": (.52, .43, .29),
         "dirt": (.21, .165, .125), "pebbles": (.27, .27, .25), "mud": (.14, .13, .08), "scree": (.36, .33, .29), "snow": (.76, .80, .86)}


def paint(m, name, colour, h):
    """Paints a picture over with a flat brush: every stroke takes the colour from under its middle."""
    count, long, wide, loose = BRUSH[name]
    n, r = m.n, m.rng
    soft = np.stack([gaussian_filter(colour[..., c], 3, mode="wrap") for c in range(3)], -1)
    light = gaussian_filter(h, 4, mode="wrap")
    light = np.clip((light - light.mean()) / (light.std() * 4) + .5, 0, 1)
    turn = m.noise(1, 5) * .8
    im = Image.fromarray((np.clip(soft, 0, 1) * 255).astype(np.uint8))
    hi = Image.fromarray((light * 150).astype(np.uint8))
    d, dh = ImageDraw.Draw(im), ImageDraw.Draw(hi)
    for part, scale in ((.3, 1.7), (.7, 1.0)):
        for _ in range(int(count * part)):
            x, y = r.random(2) * n
            i, j = int(y), int(x)
            a = turn[i, j] + r.normal(0, loose)
            l, w = long * scale * r.uniform(.6, 1.2) / 2, wide * scale * r.uniform(.6, 1.2) / 2
            up = light[i, j]
            c = soft[i, j] * (.74 + .5 * up) * r.uniform(.88, 1.12) + r.normal(0, .012, 3)
            c = tuple(int(v) for v in np.clip(c, 0, 1) * 255)
            k, q = np.cos(a), np.sin(a)
            # Ragged ends, as the hairs of a brush leave them.
            side = [(-1, -.8), (-.86, -.3), (-1.05, .1), (-.9, .8), (.8, 1), (1.05, .5), (.88, .1), (1.1, -.4), (.85, -1)]
            shape = [(u * l * k - v * w * q, u * l * q + v * w * k) for u, v in side]
            for sx in (-n, 0, n):
                for sy in (-n, 0, n):
                    if -2 * long < x + sx < n + 2 * long and -2 * long < y + sy < n + 2 * long:
                        p = [(x + sx + u, y + sy + v) for u, v in shape]
                        d.polygon(p, fill=c)
                        dh.polygon(p, fill=int(40 + 160 * up + r.uniform(-22, 22)))
    out, top = np.asarray(im, np.float32) / 255, np.asarray(hi, np.float32) / 255
    # Pull towards deep earth colours, keeping light and dark.
    grey = out.mean(-1, keepdims=True)
    earth = np.array(EARTH[name], np.float32)
    out = .5 * out * earth / out.mean((0, 1)) + .5 * grey / grey.mean() * earth
    return out, gaussian_filter(top, .7, mode="wrap") * 7


def land_picture(name):
    m = Maker(name, N)
    colour, h, rough = globals()[name](m)
    painted, strokes = paint(m, name, colour, h)
    # Single pebbles stay to be seen under the brush.
    keep = .5 if name == "pebbles" else .12
    colour, h = painted * (1 - keep) + keep * colour * np.array(EARTH[name]) / colour.mean((0, 1)), strokes + keep * h
    gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * .5
    long = np.sqrt(gx ** 2 + gy ** 2 + 1)
    low, high = np.percentile(h, [1, 99])
    height = np.clip((h - low) / (high - low), 0, 1)
    hollow = np.clip(1 - .9 * np.clip(gaussian_filter(height, 7, mode="wrap") - height, 0, 1) * 1.6, 0, 1)
    out = lambda *layers: np.stack([np.clip(v * np.ones((N, N)), 0, 1) * 255 for v in layers], -1).astype(np.uint8)
    return (png(out(colour[..., 0], colour[..., 1], colour[..., 2], height)),
            png(out(.5 - .5 * gx / long, .5 - .5 * gy / long, rough, hollow)))


# --- plants: colour with alpha

def leaf(d, x, y, long, wide, a, c):
    s, k = np.sin(a), np.cos(a)
    q = [(0, 0), (.3, .5), (.62, .42), (1, 0), (.62, -.42), (.3, -.5)]
    d.polygon([(x + k * u * long - s * v * wide, y + s * u * long + k * v * wide) for u, v in q], fill=(*[int(min(255, max(0, v))) for v in c], 255))


def leaves(m, colours, count, size, spread, wide=.62):
    im = Image.new("RGBA", (P, P), (*colours[0], 0))
    d, r = ImageDraw.Draw(im), m.rng
    for t in np.linspace(0, 2 * np.pi, 9)[:-1]:
        d.line([(P / 2, P / 2), (P / 2 + np.cos(t) * P * .36, P / 2 + np.sin(t) * P * .36)], fill=(82, 62, 42, 255), width=4)
    for i in range(count):
        far = np.sqrt(r.random()) * spread * P
        t = r.uniform(0, 2 * np.pi)
        long = r.uniform(*size)
        x, y = P / 2 + np.cos(t) * far, P / 2 + np.sin(t) * far
        c = np.array(colours[r.integers(len(colours))]) * r.uniform(.6, 1.0) * (.62 + .5 * i / count)
        leaf(d, x, y, long, long * wide, t + r.normal(0, .8), c)
    return im


def oak_leaves(m): return leaves(m, [(92, 98, 44), (74, 86, 38), (116, 108, 48), (128, 96, 44)], 210, (56, 92), .37, .58)
def birch_leaves(m): return leaves(m, [(140, 124, 52), (158, 130, 54), (112, 112, 48)], 240, (34, 56), .39, .66)
def bush(m): return leaves(m, [(74, 82, 40), (60, 72, 36), (96, 90, 46)], 260, (38, 66), .39, .46)


def needles(m):
    im = Image.new("RGBA", (P, P), (62, 84, 48, 0))
    d, r = ImageDraw.Draw(im), m.rng
    def twig(x, y, a, long, thick):
        for i in range(int(long / 4)):
            t = i * 4 / long
            px, py = x + np.cos(a) * i * 4, y + np.sin(a) * i * 4
            for side in (-1, 1):
                b, l = a + side * r.uniform(.55, .95), (30 * (1 - t * .5)) * r.uniform(.7, 1.1)
                c = np.array([(56, 72, 48), (44, 60, 42), (74, 84, 50)][r.integers(3)]) * r.uniform(.65, 1.1)
                d.line([(px, py), (px + np.cos(b) * l, py + np.sin(b) * l)], fill=(*c.astype(int), 255), width=4)
        d.line([(x, y), (x + np.cos(a) * long, y + np.sin(a) * long)], fill=(88, 64, 44, 255), width=thick)
    for i in range(13):
        t = (i + .5) / 13
        for side in (-1, 1):
            twig(12 + t * 440, P / 2, side * (1.05 - .35 * t) + r.normal(0, .06), 235 * (1 - t) ** .75 * r.uniform(.8, 1.05) + 24, 4)
    twig(4, P / 2, 0, 480, 8)
    return im


def blades(m, count, colours, width, spread, lean, tip=None):
    im = Image.new("RGBA", (P, P), (*colours[0], 0))
    d, r = ImageDraw.Draw(im), m.rng
    for i in range(count):
        x = P / 2 + r.normal(0, spread) * P
        top, over = P * r.uniform(.05, .62) ** 1.0, r.normal(0, lean) * P + (x - P / 2) * .6
        w = r.uniform(*width)
        c = np.array(colours[r.integers(len(colours))]) * r.uniform(.62, 1.1)
        at = lambda t: (x + over * t ** 1.8, P - (P - top) * t)
        for k in range(8):
            a, b = at(k / 8), at((k + 1) / 8)
            wa, wb = w * (1 - k / 8) ** .7, w * (1 - (k + 1) / 8) ** .7
            shade = tuple((c * (.5 + .5 * (k + 1) / 8)).astype(int).clip(0, 255))
            d.polygon([(a[0] - wa, a[1]), (a[0] + wa, a[1]), (b[0] + wb, b[1]), (b[0] - wb, b[1])], fill=(*shade, 255))
        if tip and i % tip[0] == 0:
            tip[1](d, r, *at(1))
    return im


def tuft(m): return blades(m, 46, [(88, 98, 42), (70, 84, 36), (112, 108, 52)], (6, 11), .16, .18)
def dry_tuft(m): return blades(m, 42, [(142, 120, 72), (118, 100, 60), (96, 90, 50)], (5, 9), .14, .2)


def flowers(m):
    def bloom(d, r, x, y):
        c = [(158, 48, 40), (188, 138, 48), (92, 80, 138), (206, 196, 176)][r.integers(4)]
        for t in np.linspace(0, 2 * np.pi, 7)[:-1]:
            leaf(d, x, y + 6, 17, 13, t, np.array(c) * r.uniform(.8, 1.1))
        d.ellipse([x - 5, y + 1, x + 5, y + 11], fill=(222, 186, 70, 255))
    return blades(m, 38, [(84, 96, 42), (70, 84, 38)], (5, 9), .16, .15, (5, bloom))


def reed(m):
    def head(d, r, x, y):
        d.rounded_rectangle([x - 6, y - 4, x + 6, y + 56], 6, fill=(96, 62, 38, 255))
    return blades(m, 46, [(126, 128, 66), (104, 112, 56), (150, 140, 84)], (3, 6), .13, .07, (6, head))


def fern(m):
    im = Image.new("RGBA", (P, P), (84, 108, 46, 0))
    d, r = ImageDraw.Draw(im), m.rng
    for k in np.linspace(-1.1, 1.1, 7):
        long, bend = P * r.uniform(.62, .86), k * .5
        for i in range(30):
            t = i / 30
            a = -np.pi / 2 + k * .55 + bend * t
            x, y = P / 2 + np.sin(k * .55 + bend * t * .5) * long * t, P - 4 - np.cos(k * .55 + bend * t * .5) * long * t
            c = np.array((82, 92, 44)) * r.uniform(.6, 1.1) * (.6 + .5 * t)
            for side in (-1, 1):
                leaf(d, x, y, 62 * (1 - t) ** .8 + 5, 13, a + side * 1.15, c)
    return im


def bark(m):
    f, w = m.noise(3, 200, 1.0, 1, 7), m.noise(1, 8)
    ridge = np.abs(np.sin(np.mgrid[0:P, 0:P][1] / P * 2 * np.pi * 7 + w * 1.4 + f * .5))
    c = mix((.17, .125, .09), (.44, .355, .27), smooth(0, 1, ridge * .7 + f * .15 + .15))
    im = Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
    d, r, a = ImageDraw.Draw(im), m.rng, np.clip(c, 0, 1)
    for _ in range(900):
        x, y, long, w = r.integers(P), r.integers(P), r.uniform(14, 46), r.uniform(3, 8)
        shade = tuple((a[y, x] * r.uniform(.6, 1.25) * 255).clip(0, 255).astype(int)) + (255,)
        for u in (-P, 0, P):
            for v in (-P, 0, P):
                d.polygon([(x + u - w, y + v - long * .8), (x + u + w * .6, y + v - long), (x + u + w, y + v + long * .9), (x + u - w * .7, y + v + long)], fill=shade)
    return im


def bark_birch(m):
    mark = smooth(1.1, 1.9, m.noise(3, 90, .9, 1, .16))
    c = mix((.80, .77, .70), (.92, .90, .85), smooth(-1.5, 1.5, m.noise(3, 200)))
    c = mix(c, (.16, .14, .13), mark)
    return Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones((P, P))]) * 255).astype(np.uint8))


def stone(m):
    m = Maker("rock", N)
    c, h, _ = rock(m)
    c = .8 * paint(m, "rock", c, h)[0] + .2 * c
    return Image.fromarray((np.dstack([np.clip(c, 0, 1), np.ones((N, N))]) * 255).astype(np.uint8)).resize((P, P), Image.LANCZOS)


def far_tree(m, card, blobs, trunk, bark_colour, size, count):
    """A whole tree on one picture, put together from the same leaves as the near one."""
    im = Image.new("RGBA", (P, P), (*np.asarray(card.resize((1, 1)))[0, 0, :3].tolist(), 0))
    d, r = ImageDraw.Draw(im), m.rng
    d.polygon([(P / 2 - trunk, P), (P / 2 + trunk, P), (P / 2 + 2, P * .25), (P / 2 - 2, P * .25)], fill=(*bark_colour, 255))
    spots = []
    for _ in range(count):
        x, y, wx, wy = blobs(r)
        a = r.uniform(0, 2 * np.pi)
        f = np.sqrt(r.random())
        spots.append((x + np.cos(a) * f * wx, y + np.sin(a) * f * wy))
    for x, y in sorted(spots, key=lambda s: -s[1]):
        s = int(size * r.uniform(.75, 1.2))
        c = card.rotate(r.uniform(0, 360)).resize((s, s))
        a = np.asarray(c).copy()
        # Lighter on top, and a little on the side of the sun.
        a[..., :3] = np.clip(a[..., :3] * (1.12 - .5 * y / P + .1 * (x / P - .5)), 0, 255).astype(np.uint8)
        a[..., 3] = np.where(a[..., 3] > 110, 255, 0)
        im.alpha_composite(Image.fromarray(a), (int(np.clip(x * 1 - s / 2, 0, P - s)), int(np.clip(y - s / 2, 0, P - s))))
    return im


def far_oak(m): return far_tree(m, oak_leaves(Maker("oak_leaves", P)), lambda r: (P * .5, P * .36, P * .40, P * .27), 13, (84, 66, 48), 130, 110)
def far_birch(m): return far_tree(m, birch_leaves(Maker("birch_leaves", P)), lambda r: (P * .5, P * .40, P * .22, P * .33), 6, (206, 200, 188), 100, 95)


def far_pine(m):
    im = Image.new("RGBA", (P, P), (62, 84, 48, 0))
    d, r = ImageDraw.Draw(im), m.rng
    d.polygon([(P / 2 - 9, P), (P / 2 + 9, P), (P / 2, 10)], fill=(88, 66, 48, 255))
    for i in range(34):
        t = i / 34
        y, half = P * (.90 - .87 * t), P * .34 * (1 - t) ** .85 + 8
        for _ in range(9):
            x = r.uniform(-1, 1) * half
            c = np.array((52, 68, 44)) * r.uniform(.55, 1.05) * (.72 + .4 * t)
            for k in range(9):
                u = x + r.normal(0, 9)
                d.line([(P / 2 + u, y), (P / 2 + u + np.sign(x) * r.uniform(6, 22), y + r.uniform(9, 26))], fill=(*c.astype(int), 255), width=5)
    return im


def far_dead(m):
    im = Image.new("RGBA", (P, P), (120, 108, 96, 0))
    d, r = ImageDraw.Draw(im), m.rng
    def limb(x, y, a, long, w):
        ex, ey = x + np.cos(a) * long, y + np.sin(a) * long
        d.line([(x, y), (ex, ey)], fill=(120, 108, 96, 255), width=max(2, int(w)))
        if long > 26:
            for _ in range(3):
                t = r.uniform(.45, 1)
                limb(x + (ex - x) * t, y + (ey - y) * t, a + r.normal(0, .6), long * r.uniform(.45, .68), w * .55)
    limb(P / 2, P, -np.pi / 2, P * .42, 20)
    return im


def plant_picture(name):
    im = globals()[name](Maker(name, P))
    a = np.asarray(im).copy()
    if name not in ("bark", "bark_birch", "stone"):
        # Colour goes on past the edge of a leaf, else smaller copies get a dark rim.
        solid = a[..., 3:] / 255.0
        rgb, sum_, w = a[..., :3] * solid, 0, 0
        for s in (2, 6, 20, 60):
            k = 100.0 ** -np.log2(s)
            sum_ = sum_ + np.stack([gaussian_filter(rgb[..., c], s) for c in range(3)], -1) * k
            w = w + gaussian_filter(solid[..., 0], s)[..., None] * k
        a[..., :3] = np.where(solid > .5, a[..., :3], np.clip(sum_ / np.maximum(w, 1e-9), 0, 255))
    return png(a)


def write(name, pictures):
    sizes = struct.pack(f"<{len(pictures) + 1}I", len(pictures), *map(len, pictures))
    (OUT / f"{name}.ffpix").write_bytes(sizes + b"".join(pictures))


def main():
    OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor() as pool:
        land, plants = pool.map(land_picture, LAND), pool.map(plant_picture, PLANTS)
        colours, shapes = zip(*land)
        write("land_colour", colours)
        write("land_shape", shapes)
        write("plants", list(plants))


if __name__ == "__main__":
    main()
