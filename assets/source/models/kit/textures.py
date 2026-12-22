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
    t = .53 + fibre * .022 + broad * .075 + patch * .20 + shade * .8 - knots * .10 - cracks * .10 - gap * .6
    height = fibre * .00015 + broad * .0006 - cracks * .001 - gap * .010
    grey = smooth(patch, .1, .7)[..., None] * .18       # bleached by rain
    colour = ramp(t, *colours)
    colour = colour * (1 - grey) + colour.mean(-1, keepdims=True) * np.array([1.12, 1.03, .92]) * grey
    return colour, height, .66 + fibre * .01 + cracks * .05 - smooth(-patch, .2, .7) * .12, np.zeros((h, W), np.float32)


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
    solid = np.ones((H, W), np.float32)         # 0 in joints: the brush stays on the stones

    def put(name, c, z, r, m=0., body=1.):
        y, h = layout()[name]
        solid[y:y + h] = body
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
        fine = broken(g, h, 4, 60, 1.1) * .10
        stain, big = noise(g, h, 45, 30), noise(g, h, 150, 90)
        # small holes, in some places only
        pits = smooth(noise(g, h, 26, 20), .55, .9) * .5
        return fine, stain, big, pits

    def mossy(c, where):
        green = ramp(.5 + noise(g, c.shape[0], 5, 5) * .9, (.11, .115, .05), (.23, .235, .10), (.38, .37, .18))
        return c * (1 - where[..., None]) + green * where[..., None]

    g = rng("masonry")
    chips = noise(g, 768, 16, 16) * 9
    body, val = blocks(g, 768, 6, 170, 360, 3, 24, 7)
    body = np.clip(body - smooth(chips, 3.2, 6) * (1 - smooth(body, .75, 1)) * .8, 0, 1)
    fine, stain, big, pits = grain(g, 768)
    c = ramp(.58 + (val - .5) * .30 + fine * .2 + stain * .12 + big * .20 - pits * .2,
             (.17, .16, .16), (.36, .34, .325), (.53, .49, .445), (.74, .68, .58))
    sand = smooth(np.sin(val * 91), .55, .9)[..., None] * .4
    c = c * (1 - sand) + c * np.array([1.16, .93, .72]) * sand
    dark = smooth(np.sin(val * 57), .8, .95)[..., None] * .35
    c = c * (1 - dark)
    mortar = ramp(.45 + fine * .7, (.27, .25, .23), (.42, .39, .35))
    c = mortar * (1 - body[..., None]) + c * body[..., None]
    moss = smooth((1 - body) * .55 + noise(g, 768, 90, 60) * 1.0 + noise(g, 768, 20, 20) * .2, .8, 1.15) * .8
    put("masonry", mossy(c, moss), body * (.016 + val * .010) + fine * .001 + stain * .003 - pits * .001 + moss * .003,
        .90 - body * .06 + moss * .05, body=body)

    g = rng("stone")            # one large block without joints: corners, wedge stones, feet, paving
    fine, stain, big, pits = grain(g, 256)
    c = ramp(.56 + fine * .2 + stain * .14 + big * .26 - pits * .2, (.28, .26, .235), (.50, .47, .42), (.68, .64, .57), (.86, .82, .74))
    moss = smooth(noise(g, 256, 90, 60) + noise(g, 256, 8, 8) * .3, .42, .75) * .6
    put("stone", mossy(c, moss), fine * .001 + stain * .002 - pits * .001, .84)

    g = rng("brick")
    body, val = blocks(g, 384, 6, 118, 138, 3, 14, 3, offset=True)
    fine, big = noise(g, 384, 5, 5), noise(g, 384, 50, 50)
    chips = smooth(noise(g, 384, 9, 9), .3, .6)
    body = np.clip(body - chips * (1 - smooth(body, .7, 1)) * .8, 0, 1)
    red = ramp(.52 + (val - .5) * .6 + fine * .08 + big * .3 - chips * .08,
               (.16, .09, .08), (.34, .18, .13), (.50, .28, .20), (.64, .43, .32))
    sooty = smooth(np.sin(val * 77), .75, .95)[..., None] * .55
    red = red * (1 - sooty)
    c = ramp(.5 + fine * .5, (.34, .31, .27), (.56, .52, .45)) * (1 - body[..., None]) + red * body[..., None]
    put("brick", c, body * .014 + fine * .0004 + big * .002 - chips * .001, .8, body=body)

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
    body, val = blocks(g, 384, 3, 130, 240, 2, 14, 4)
    fine, big, wet = noise(g, 384, 3, 40), noise(g, 384, 80, 80), noise(g, 384, 14, 90)
    speck = noise(g, 384, 4, 4)
    y = (np.arange(384, dtype=np.float32)[:, None] % 128) / 128
    t = .60 + (val - .5) * .45 - (val > .84) * .1 + fine * .07 + speck * .02 + wet * .12 + big * .22 - (1 - smooth(y, 0, .16)) * .35
    c = ramp(t, (.17, .16, .16), (.46, .45, .44), (.76, .75, .73), (1, .98, .95)) * (.2 + .8 * body[..., None])
    lichen = smooth(noise(g, 384, 22, 22) + speck * .4, .45, .7)[..., None] * .4
    c = c * (1 - lichen) + np.array([.62, .62, .42], np.float32) * lichen
    put("shingle", c, y * .022 * body + val * .008 * body + fine * .0006, .72, body=body)

    g = rng("thatch")
    straw, big = noise(g, 256, 2, 90), noise(g, 256, 60, 60)
    y = (np.arange(256, dtype=np.float32)[:, None] % 128) / 128
    put("thatch", ramp(.5 + straw * .28 + big * .3 - (1 - smooth(y, 0, .2)) * .3,
                       (.16, .11, .05), (.42, .31, .15), (.66, .52, .28), (.84, .71, .43)),
        straw * .006 + y * .016, .95)

    g = rng("iron")
    dents, fine, big = noise(g, 128, 26, 26), noise(g, 128, 4, 4), noise(g, 128, 120, 80)
    rusty = smooth(big + fine * .5, .38, .85) * .8
    scratch = smooth(noise(g, 128, 60, 1.5), .35, .6)
    dents = np.where(dents < 0, dents * 1.6, dents * .6)
    c = ramp(.5 + dents * .28 + fine * .04 + scratch * .1, (.13, .13, .14), (.30, .30, .315), (.58, .57, .56))
    c = c * (1 - rusty[..., None]) + ramp(.5 + fine * .6, (.13, .065, .035), (.31, .155, .08)) * rusty[..., None]
    put("iron", c, dents * .004, .42 + rusty * .35 + fine * .02 - scratch * .04, .92 - rusty * .75)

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
    put("rock", ramp(.5 + n * .35 + fine * .05 + glint * .3, (.17, .16, .16), (.42, .40, .38), (.66, .64, .61), (.95, .9, .84)),
        n * .004 + fine * .0003, .88 - glint * .5, glint * .6)

    return colour, height, rough, metal, solid


# name -> (length and width of the broad brush in pixels, spread of its direction in degrees)
BRUSH = {"oak": (300, 30, 3), "oak_dark": (300, 30, 3), "planks": (280, 26, 2), "masonry": (74, 34, 40), "stone": (130, 48, 50),
         "brick": (40, 20, 18), "plaster": (130, 44, 60), "water": (150, 12, 5), "shingle": (30, 74, 10), "thatch": (14, 110, 6),
         "iron": (90, 34, 40), "bronze": (80, 22, 25), "rock": (60, 24, 50), "cloth": (120, 20, 8), "endgrain": (24, 10, 60)}
# the middle colour of each material, as the design guide gives it
COLOURS = {"oak": "6E4B33", "oak_dark": "4A3527", "planks": "755139", "masonry": "7C7A78", "stone": "85817B", "iron": "4E4F55",
           "bronze": "A8763C", "brick": "7A4636"}


def painted(colour, height, solid):
    """Paints every strip over with flat brush strokes, broad ones first and smaller ones where the picture is
    still too far off, such as at joints. A stroke has one colour and its own small thickness, so light catches it."""
    colour, height = colour.copy(), height.copy()
    for number, (name, h) in enumerate(STRIPS):
        if name not in BRUSH:
            continue
        g, y0 = np.random.default_rng([11, number]), layout()[name][0]
        length, width, spread = BRUSH[name]
        want, z = np.clip(colour[y0:y0 + h], 0, 1), height[y0:y0 + h].copy()
        on = solid[y0:y0 + h]
        joints = on.min() < .5
        source = Image.fromarray((want * 255).astype(np.uint8))
        canvas = source.filter(ImageFilter.GaussianBlur(6))
        relief = Image.fromarray(z)
        for step, size in enumerate((1., .55)):
            soft = np.asarray(source.filter(ImageFilter.GaussianBlur(min(length, width) * size * .22)), np.float32)
            off = np.abs(np.asarray(canvas, np.float32) - soft).max(-1)
            n = int(W * h / (length * width * size * size) * (1.7 if step == 0 else 1.3))
            pen, pen_z = ImageDraw.Draw(canvas), ImageDraw.Draw(relief)
            for cx, cy, turn, scale, shade, lift in zip(g.uniform(0, W, n), g.uniform(0, h, n), g.normal(0, spread / 2, n),
                                                        g.uniform(.7, 1.3, n), g.normal(1, .028, n), g.uniform(-1, 1, n)):
                px, py = int(cx), int(cy)
                if step and off[py, px] < 26 or on[py, px] < .97:
                    continue
                c = tuple(int(min(255, v * shade)) for v in soft[py, px])
                a = np.radians(turn)
                u, v = np.array([np.cos(a), np.sin(a)]) * length * size * scale / 2, np.array([-np.sin(a), np.cos(a)]) * width * size * scale / 2
                level = float(z[py, px]) + lift * .0004
                for wrap in (0, W, -W) if cx < length or cx > W - length else (0,):
                    m = np.array([cx + wrap, cy])
                    # a brush leaves a slanted, tapering end
                    p = [tuple(m + k) for k in (-u - v * .8, u * .85 - v, u + v * .5, -u * .8 + v)]
                    pen.polygon(p, fill=c)
                    pen_z.polygon(p, fill=level)
        keep = smooth(on, .55, .95)[..., None] * (.6 if joints else .8)
        colour[y0:y0 + h] = np.asarray(canvas, np.float32) / 255 * keep + want * (1 - keep)
        height[y0:y0 + h] = np.asarray(relief) * keep[..., 0] + z * (1 - keep[..., 0])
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
    colour, height, rough, metal, solid = make()
    colour = colour ** .88           # brighter: the shading in the corners is baked per model
    grey = colour.mean(-1, keepdims=True)
    colour = np.clip(grey + (colour - grey) * 1.22, 0, 1)       # deep, earthy
    for name, wanted in COLOURS.items():
        y, h = layout()[name]
        target = np.array([int(wanted[i:i + 2], 16) / 255 for i in (0, 2, 4)])
        colour[y:y + h] = np.clip(colour[y:y + h] * (target / colour[y:y + h].mean((0, 1)))[None, None], 0, 1)
    colour, height = painted(colour, height, solid)
    cavity = np.zeros_like(height)
    for y, h in layout().values():      # dark in joints and cracks
        z = height[y:y + h]
        img = Image.fromarray(np.clip((z - z.min()) / (np.ptp(z) + 1e-9) * 255, 0, 255).astype(np.uint8))
        blur = np.asarray(img.filter(ImageFilter.GaussianBlur(8)), np.float32) / 255 * np.ptp(z) + z.min()
        cavity[y:y + h] = np.clip((blur - z) * 28, 0, .35)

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
