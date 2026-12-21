"""Makes the shared texture sheet (colour, normal, roughness/metal) from noise. No outside pictures.

Each material is a horizontal strip that repeats sideways. 512 pixels are one metre.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H, PPM = 2048, 4096, 512
# name -> height in pixels, from the top of the sheet
STRIPS = [("oak", 256), ("oak_dark", 256), ("planks", 384), ("masonry", 768), ("stone", 256), ("brick", 384),
          ("plaster", 192), ("water", 64), ("shingle", 384), ("thatch", 256), ("iron", 128), ("bronze", 64),
          ("rope", 64), ("belt", 256), ("endgrain", 128), ("ember", 128), ("cloth", 64), ("rock", 64)]


def layout():
    out, y = {}, 0
    for name, h in STRIPS:
        out[name] = (y, h)
        y += h
    assert y == H
    return out


def noise(rng, h, sx, sy, w=W):
    """Smooth noise from -1 to 1 that repeats in both directions; sx, sy = feature size in pixels."""
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    spec = np.fft.rfft2(rng.standard_normal((h, w))) * np.exp(-((fx * sx) ** 2 + (fy * sy) ** 2) * 8)
    n = np.fft.irfft2(spec, s=(h, w))
    return (n / (np.abs(n).max() + 1e-9)).astype(np.float32)


def broken(rng, h, lo, hi, beta, stretch=1., w=W):
    """Broken noise with detail at every size, spread 1, as wood fibre and stone have it. lo, hi = waves per
    two metres; stretch = how many times longer than high the marks are."""
    fy, fx = np.fft.fftfreq(h)[:, None] * 1024, np.fft.rfftfreq(w)[None, :] * 1024
    k = np.hypot(fx * stretch, fy)
    a = np.where((k >= lo) & (k <= hi), 1 / np.maximum(k, 1) ** beta, 0)
    n = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((h, w))) * a, s=(h, w))
    return ((n - n.mean()) / n.std()).astype(np.float32)


def ramp(t, *stops):
    t = np.clip(t, 0, 1)
    xs = np.linspace(0, 1, len(stops))
    return np.stack([np.interp(t, xs, [s[c] for s in stops]) for c in range(3)], -1).astype(np.float32)


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def wood(rng, h, colours, board=None):
    """Grain runs sideways. Returns colour, height (metres), roughness, metal."""
    y = np.arange(h, dtype=np.float32)[:, None]
    fibre = broken(rng, h, 3, 420, .95, 14)
    broad = broken(rng, h, 2, 26, 1.1, 7)            # wide dark and pale bands, never quite parallel
    patch = noise(rng, h, 300, 120)
    cracks = smooth(broken(rng, h, 5, 120, .7, 26), 1.6, 2.5)
    shade, gap = np.zeros((h, W), np.float32), np.zeros((h, W), np.float32)
    if board:
        for i in range(h // board):
            s = slice(i * board, (i + 1) * board)
            shade[s] = rng.uniform(-.15, .15)
            fibre[s], broad[s] = np.roll(fibre[s], rng.integers(W), 1), np.roll(broad[s], rng.integers(W), 1)
            edge = np.minimum(y[s] - i * board, (i + 1) * board - 1 - y[s])
            gap[s] = 1 - smooth(edge + noise(rng, board, 90, 9) * 1.5, 1, 6)
    knots = np.zeros((h, W), np.float32)
    for _ in range(5 * h // 256):
        cx, cy, size = rng.uniform(0, W), rng.uniform(.15, .85) * h, rng.uniform(7, 15)
        dx = np.abs(np.arange(W) - cx)
        dx = np.minimum(dx, W - dx)[None, :] / 1.8
        d = np.sqrt(dx ** 2 + (y - cy) ** 2) / size
        k = np.exp(-d ** 2 * .8)
        fibre = fibre * (1 - k) + np.sin(d * 6) * k
        knots = np.maximum(knots, k)
    t = .53 + fibre * .125 + broad * .125 + patch * .30 + shade - knots * .30 - cracks * .42 - gap * .7
    height = fibre * .0009 + broad * .0006 - cracks * .005 - gap * .012
    grey = smooth(patch, .1, .7)[..., None] * .32       # bleached by rain
    colour = ramp(t, *colours)
    colour = colour * (1 - grey) + colour.mean(-1, keepdims=True) * np.array([1.12, 1.03, .92]) * grey
    return colour, height, .76 + fibre * .03 + cracks * .12 - smooth(-patch, .2, .7) * .14, np.zeros((h, W), np.float32)


def blocks(rng, h, courses, lo, hi, joint, round_px, bump, offset=False):
    """Stones or bricks in rows. Returns height 0..1 per stone, a random value per stone, joint mask."""
    y = np.arange(h, dtype=np.float32)[:, None]
    x = np.arange(W, dtype=np.float32)[None, :]
    wob_x, wob_y = noise(rng, h, 60, 60) * bump, noise(rng, h, 60, 60) * bump
    body, value = np.zeros((h, W), np.float32), np.zeros((h, W), np.float32)
    edges = np.round(np.linspace(0, h, courses + 1)).astype(int)
    for c in range(courses):
        a, b = edges[c], edges[c + 1]
        widths = []
        while sum(widths) < W:
            widths.append(rng.uniform(lo, hi))
        widths = np.array(widths) * W / sum(widths)
        cuts = np.concatenate([[0], np.cumsum(widths)])
        shift = (c % 2) * lo / 2 if offset else rng.uniform(0, W)
        s = slice(a, b)
        xx = (x + wob_x[s] + shift) % W
        idx = np.clip(np.searchsorted(cuts, xx) - 1, 0, len(widths) - 1)
        dx = np.minimum(xx - cuts[idx], cuts[idx + 1] - xx)
        yy = y[s] + wob_y[s]
        dy = np.minimum(yy - a, b - yy)
        d = np.minimum(dx, dy)
        corner = np.where((dx < round_px) & (dy < round_px),
                          round_px - np.hypot(round_px - dx, round_px - dy), d)
        body[s] = smooth(corner, joint, joint + round_px)
        value[s] = rng.uniform(0, 1, len(widths))[idx]
    return body, value


def make(seed=7):
    colour = np.zeros((H, W, 3), np.float32)
    height = np.zeros((H, W), np.float32)
    rough = np.full((H, W), .8, np.float32)
    metal = np.zeros((H, W), np.float32)

    def put(name, c, z, r, m=0.):
        y, h = layout()[name]
        colour[y:y + h], height[y:y + h], rough[y:y + h], metal[y:y + h] = c, z, r, m

    def rng(name):
        return np.random.default_rng([seed, [n for n, _ in STRIPS].index(name)])

    oak = [(.11, .062, .036), (.30, .175, .092), (.50, .315, .17), (.70, .49, .29)]
    dark = [(.055, .032, .026), (.155, .088, .058), (.27, .16, .095), (.42, .27, .16)]
    pale = [(.10, .06, .035), (.36, .23, .13), (.57, .40, .24), (.74, .57, .38)]
    put("oak", *wood(rng("oak"), 256, oak))
    put("oak_dark", *wood(rng("oak_dark"), 256, dark))
    put("planks", *wood(rng("planks"), 384, pale, board=128))

    def grain(g, h):
        """Fine speckle, stains, pits and chips, the same for all cut stone."""
        fine = broken(g, h, 8, 500, .8) * .30
        stain, big = noise(g, h, 45, 30), noise(g, h, 150, 90)
        # small holes, in some places only
        pits = smooth(broken(g, h, 40, 220, .5), 1.7, 2.8) * smooth(noise(g, h, 120, 80), -.1, .35)
        return fine, stain, big, pits

    def mossy(c, where):
        green = ramp(.5 + noise(g, c.shape[0], 5, 5) * .9, (.11, .115, .05), (.23, .235, .10), (.38, .37, .18))
        return c * (1 - where[..., None]) + green * where[..., None]

    g = rng("masonry")
    chips = noise(g, 768, 16, 16) * 9
    body, val = blocks(g, 768, 6, 170, 360, 3, 10, 5)
    body = np.clip(body - smooth(chips, 3.2, 6) * (1 - smooth(body, .75, 1)) * .8, 0, 1)
    fine, stain, big, pits = grain(g, 768)
    c = ramp(.58 + (val - .5) * .50 + fine * .34 + stain * .26 + big * .22 - pits * .40,
             (.17, .16, .16), (.36, .34, .325), (.53, .49, .445), (.74, .68, .58))
    sand = smooth(np.sin(val * 91), .55, .9)[..., None] * .55
    c = c * (1 - sand) + c * np.array([1.16, .93, .72]) * sand
    dark = smooth(np.sin(val * 57), .8, .95)[..., None] * .35
    c = c * (1 - dark)
    mortar = ramp(.45 + fine * .7, (.15, .135, .12), (.30, .27, .23))
    c = mortar * (1 - body[..., None]) + c * body[..., None]
    moss = smooth((1 - body) * .55 + noise(g, 768, 60, 40) * 1.0 + noise(g, 768, 9, 9) * .35, .62, .95) * .85
    put("masonry", mossy(c, moss), body * (.011 + val * .012) + fine * .0025 + stain * .003 - pits * .004 + moss * .003,
        .90 - body * .06 + moss * .05)

    g = rng("stone")            # one large block without joints: corners, wedge stones, feet, paving
    fine, stain, big, pits = grain(g, 256)
    c = ramp(.56 + fine * .36 + stain * .34 + big * .34 - pits * .42, (.28, .26, .235), (.50, .47, .42), (.68, .64, .57), (.86, .82, .74))
    moss = smooth(noise(g, 256, 90, 60) + noise(g, 256, 8, 8) * .3, .42, .75) * .6
    put("stone", mossy(c, moss), fine * .003 + stain * .003 - pits * .004, .9)

    g = rng("brick")
    body, val = blocks(g, 384, 6, 118, 138, 3, 8, 3, offset=True)
    fine, big = noise(g, 384, 5, 5), noise(g, 384, 50, 50)
    chips = smooth(noise(g, 384, 9, 9), .3, .6)
    body = np.clip(body - chips * (1 - smooth(body, .7, 1)) * .8, 0, 1)
    red = ramp(.52 + (val - .5) * .85 + fine * .42 + big * .4 - chips * .25,
               (.13, .06, .05), (.36, .15, .09), (.56, .26, .15), (.72, .45, .29))
    sooty = smooth(np.sin(val * 77), .75, .95)[..., None] * .55
    red = red * (1 - sooty)
    c = ramp(.5 + fine * .5, (.34, .31, .27), (.56, .52, .45)) * (1 - body[..., None]) + red * body[..., None]
    put("brick", c, body * .014 + fine * .003 + big * .003 - chips * .004, .86)

    g = rng("plaster")
    fine, big = noise(g, 192, 6, 6), noise(g, 192, 130, 90)
    crack = 1 - smooth(np.abs(noise(g, 192, 90, 90)), .0, .012)
    crack *= smooth(noise(g, 192, 200, 120), .05, .4)
    t = .62 + big * .4 + fine * .12 - crack * .5
    put("plaster", ramp(t + noise(g, 192, 40, 120) * .45, (.33, .25, .16), (.62, .52, .38), (.80, .73, .59), (.90, .85, .74)),
        big * .006 + fine * .001 - crack * .004, .93)

    g = rng("water")            # runs along U: dark green with pale foam
    flow = broken(g, 64, 4, 300, 1., 7)
    foam = smooth(flow, .9, 2.2)
    c = ramp(.45 + flow * .16, (.02, .05, .05), (.06, .14, .13), (.16, .29, .26))
    put("water", c * (1 - foam[..., None]) + np.array([.62, .72, .68]) * foam[..., None], flow * .004, .10 + foam * .5)

    g = rng("shingle")          # pale, because the roof colour comes from the vertex colour; grain runs down
    body, val = blocks(g, 384, 3, 78, 150, 2, 5, 4)
    fine, big, wet = noise(g, 384, 3, 40), noise(g, 384, 80, 80), noise(g, 384, 14, 90)
    speck = noise(g, 384, 4, 4)
    y = (np.arange(384, dtype=np.float32)[:, None] % 128) / 128
    t = .60 + (val - .5) * .75 - (val > .84) * .25 + fine * .40 + speck * .2 + wet * .35 + big * .25 - (1 - smooth(y, 0, .16)) * .35
    c = ramp(t, (.17, .16, .16), (.46, .45, .44), (.76, .75, .73), (1, .98, .95)) * (.2 + .8 * body[..., None])
    lichen = smooth(noise(g, 384, 22, 22) + speck * .4, .45, .7)[..., None] * .4
    c = c * (1 - lichen) + np.array([.62, .62, .42], np.float32) * lichen
    put("shingle", c, y * .022 * body + val * .008 * body + fine * .005 + speck * .001, .8)

    g = rng("thatch")
    straw, big = noise(g, 256, 2, 90), noise(g, 256, 60, 60)
    y = (np.arange(256, dtype=np.float32)[:, None] % 128) / 128
    put("thatch", ramp(.5 + straw * .55 + big * .3 - (1 - smooth(y, 0, .2)) * .3,
                       (.16, .11, .05), (.42, .31, .15), (.66, .52, .28), (.84, .71, .43)),
        straw * .006 + y * .016, .95)

    g = rng("iron")
    dents, fine, big = noise(g, 128, 26, 26), noise(g, 128, 4, 4), noise(g, 128, 120, 80)
    rusty = smooth(big + fine * .5, .38, .85) * .8
    scratch = smooth(noise(g, 128, 60, 1.5), .35, .6)
    dents = np.where(dents < 0, dents * 1.6, dents * .6)
    c = ramp(.5 + dents * .45 + fine * .3 + scratch * .35, (.13, .13, .14), (.30, .30, .315), (.58, .57, .56))
    c = c * (1 - rusty[..., None]) + ramp(.5 + fine * .6, (.13, .065, .035), (.31, .155, .08)) * rusty[..., None]
    put("iron", c, dents * .006 + fine * .0008, .44 + rusty * .4 + fine * .08 - scratch * .1, .92 - rusty * .75)

    g = rng("bronze")
    dents, fine, big = noise(g, 64, 24, 24), noise(g, 64, 4, 4), noise(g, 64, 100, 40)
    green = smooth(big, .3, .7) * .5
    c = ramp(.5 + dents * .3 + fine * .15, (.34, .19, .075), (.62, .39, .17), (.80, .56, .28))
    c = c * (1 - green[..., None]) + np.array([.21, .36, .29], np.float32) * green[..., None]
    put("bronze", c, dents * .0015, .36 + green * .5, .95 - green * .7)

    x = np.arange(W, dtype=np.float32)[None, :]
    y = np.arange(64, dtype=np.float32)[:, None]
    g = rng("rope")
    strand = np.abs(np.sin((x / 32 + y / 32) * np.pi))
    fine = noise(g, 64, 5, 3)
    put("rope", ramp(strand * .8 + fine * .3, (.16, .11, .06), (.46, .35, .21), (.68, .56, .38)),
        strand * .008 + fine * .001, .95)

    # Running surface: canvas between two ropes, with an oak slat every 0.25 m.
    g = rng("belt")
    y = np.arange(256, dtype=np.float32)[:, None] * 1.5     # the strip is squeezed: 256 pixels for .77 m
    weave = np.sin(x / 8 * 2 * np.pi) * np.sin(y / 8 * 2 * np.pi)
    dirt, fibre = noise(g, 256, 120, 90), noise(g, 256, 3, 130)
    c = ramp(.45 + weave * .16 + dirt * .4, (.17, .13, .09), (.36, .29, .20), (.52, .44, .32))
    z, r = weave * .0008, np.full((256, W), .95, np.float32)
    px = x % 128
    slat = smooth(np.minimum(px - 34, 94 - px), 0, 5) * smooth(np.minimum(y - 14, 370 - y), 0, 5)
    val = g.uniform(-.2, .2, 16)[(x // 128).astype(int)]
    sc = ramp(.55 + fibre * .5 + val + dirt * .2, *pale)
    c = c * (1 - slat[..., None]) + sc * slat[..., None]
    z = z * (1 - slat) + slat * (.014 + fibre * .0015)
    for yy in (40, 344):        # iron rivets
        d = np.hypot(px - 64, y - yy)
        nail = 1 - smooth(d, 7, 10)
        c = c * (1 - nail[..., None]) + np.array([.16, .155, .15]) * nail[..., None]
        z = z + nail * .003
    put("belt", c, z, r - slat * .2)

    g = rng("endgrain")         # sixteen cut logs side by side
    y = np.arange(128, dtype=np.float32)[:, None]
    d = np.hypot((x % 128) - 64 + noise(g, 128, 40, 40) * 5, y - 64 + noise(g, 128, 40, 40) * 5)
    ang = np.arctan2(y - 64, (x % 128) - 64)
    split = smooth(np.cos(ang * 5 + noise(g, 128, 50, 50) * 3), .975, .995) * smooth(d, 8, 40)
    t = .6 + np.sin(d * .95) * .14 + noise(g, 128, 4, 4) * .2 - split * .5
    put("endgrain", ramp(t, *pale), -split * .004 + np.sin(d * .95) * .0005, .85)

    g = rng("ember")
    lump, fine = np.abs(noise(g, 128, 26, 26)), noise(g, 128, 5, 5)
    hot = 1 - smooth(lump + fine * .06, .10, .62)
    put("ember", ramp(hot * .9 + noise(g, 128, 60, 50) * .3, (.07, .03, .025), (.50, .08, .02), (.95, .36, .05), (1, .76, .30)),
        -hot * .012 + fine * .002, .9)

    g = rng("cloth")
    weave = np.sin(x / 4 * 2 * np.pi) * np.sin(np.arange(64)[:, None] / 4 * 2 * np.pi)
    put("cloth", ramp(.75 + weave * .12 + noise(g, 64, 80, 40) * .15, (.4, .4, .4), (.95, .95, .95)), weave * .0008, .95)

    g = rng("rock")
    n, fine = noise(g, 64, 40, 30), broken(g, 64, 16, 500, .7)
    glint = smooth(broken(g, 64, 60, 300, .2), 2.2, 3.2)
    put("rock", ramp(.5 + n * .35 + fine * .16 + glint * .5, (.17, .16, .16), (.42, .40, .38), (.66, .64, .61), (.95, .9, .84)),
        n * .004 + fine * .0012, .88 - glint * .5, glint * .6)

    return colour, height, rough, metal


# name -> (length and width of the broad brush in pixels, spread of its direction in degrees)
BRUSH = {"oak": (90, 13, 5), "oak_dark": (90, 13, 5), "planks": (80, 11, 4), "masonry": (40, 17, 50), "stone": (46, 18, 60),
         "brick": (28, 11, 25), "plaster": (54, 17, 70), "water": (60, 7, 6), "shingle": (15, 44, 12), "thatch": (8, 60, 8), "iron": (30, 12, 60),
         "bronze": (26, 10, 40), "rock": (22, 10, 70), "cloth": (34, 9, 10), "endgrain": (14, 6, 70)}


def painted(colour, height):
    """Paints every strip over with flat brush strokes, broad ones first and smaller ones where the picture is
    still too far off, such as at joints. A stroke has one colour and its own small thickness, so light catches it."""
    colour, height = colour.copy(), height.copy()
    for number, (name, h) in enumerate(STRIPS):
        if name not in BRUSH:
            continue
        g, y0 = np.random.default_rng([11, number]), layout()[name][0]
        length, width, spread = BRUSH[name]
        want, z = np.clip(colour[y0:y0 + h], 0, 1), height[y0:y0 + h].copy()
        source = Image.fromarray((want * 255).astype(np.uint8))
        canvas = source.filter(ImageFilter.GaussianBlur(6))
        relief = Image.fromarray(z)
        for step, size in enumerate((1., .55, .3)):
            soft = np.asarray(source.filter(ImageFilter.GaussianBlur(min(length, width) * size * .3)), np.float32)
            off = np.abs(np.asarray(canvas, np.float32) - soft).max(-1)
            n = int(W * h / (length * width * size * size) * (1.7 if step == 0 else 1.3))
            pen, pen_z = ImageDraw.Draw(canvas), ImageDraw.Draw(relief)
            for cx, cy, turn, scale, shade, lift in zip(g.uniform(0, W, n), g.uniform(0, h, n), g.normal(0, spread / 2, n),
                                                        g.uniform(.7, 1.3, n), g.normal(1, .055, n), g.uniform(-1, 1, n)):
                px, py = int(cx), int(cy)
                if step and off[py, px] < (16 if step == 1 else 24):
                    continue
                c = tuple(int(min(255, v * shade)) for v in soft[py, px])
                a = np.radians(turn)
                u, v = np.array([np.cos(a), np.sin(a)]) * length * size * scale / 2, np.array([-np.sin(a), np.cos(a)]) * width * size * scale / 2
                level = float(z[py, px]) + lift * .0011
                for wrap in (0, W, -W) if cx < length or cx > W - length else (0,):
                    m = np.array([cx + wrap, cy])
                    # a brush leaves a slanted, tapering end
                    p = [tuple(m + k) for k in (-u - v * .8, u * .85 - v, u + v * .5, -u * .8 + v)]
                    pen.polygon(p, fill=c)
                    pen_z.polygon(p, fill=level)
        colour[y0:y0 + h] = np.asarray(canvas, np.float32) / 255 * .88 + want * .12
        height[y0:y0 + h] = np.asarray(relief) * .75 + z * .25
    return colour, height


def normal_map(height):
    """Per strip, so that no strip bends the edge of its neighbour. +Y up, as glTF wants."""
    out = np.zeros((H, W, 3), np.float32)
    for y, h in layout().values():
        z = height[y:y + h] * PPM
        dx = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / 2
        dy = np.gradient(z, axis=0)
        n = np.stack([-dx, dy, np.ones_like(z)], -1)
        out[y:y + h] = n / np.linalg.norm(n, axis=-1, keepdims=True)
    return out * .5 + .5


def save(folder):
    os.makedirs(folder, exist_ok=True)
    colour, height, rough, metal = make()
    colour = colour ** .88           # brighter: the shading in the corners is baked per model
    grey = colour.mean(-1, keepdims=True)
    colour = np.clip(grey + (colour - grey) * 1.22, 0, 1)       # deep, earthy
    colour, height = painted(colour, height)
    cavity = np.zeros_like(height)
    for y, h in layout().values():      # dark in joints and cracks
        z = height[y:y + h]
        img = Image.fromarray(np.clip((z - z.min()) / (np.ptp(z) + 1e-9) * 255, 0, 255).astype(np.uint8))
        blur = np.asarray(img.filter(ImageFilter.GaussianBlur(8)), np.float32) / 255 * np.ptp(z) + z.min()
        cavity[y:y + h] = np.clip((blur - z) * 45, 0, .6)

    def out(a, name):
        Image.fromarray(np.clip(a * 255 + .5, 0, 255).astype(np.uint8)).save(os.path.join(folder, name))
    out(colour * (1 - cavity[..., None]), "kit_colour.png")
    out(normal_map(height), "kit_normal.png")
    glow = np.zeros_like(colour)
    y, h = layout()["ember"]
    glow[y:y + h] = np.clip(colour[y:y + h] * 1.2 - .3, 0, 1)
    out(glow, "kit_glow.png")
    out(np.stack([1 - cavity, np.clip(rough, .05, 1), metal], -1), "kit_orm.png")


if __name__ == "__main__":
    save(sys.argv[1])
