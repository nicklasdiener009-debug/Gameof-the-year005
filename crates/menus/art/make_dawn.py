#!/usr/bin/env python3
"""The picture behind the start screen: the great clock of the town at dawn, stopped at seven
minutes to twelve. Painted here from shapes and noise, so it is our own. Makes `dawn.png`."""

import math
import random
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H, K = 1600, 900, 2  # size of the picture, painted K times larger for smooth edges
rnd = random.Random(1153)


def big(*v):
    return tuple(int(round(x * K)) for x in v)


def mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def ramp(stops, t):
    for (t0, a), (t1, b) in zip(stops, stops[1:]):
        if t <= t1:
            return mix(a, b, (t - t0) / (t1 - t0))
    return stops[-1][1]


def noise(cell_x, cell_y):
    """Soft grey clouds of this grain."""
    small = Image.new("L", (W // cell_x + 2, H // cell_y + 2))
    small.putdata([rnd.randrange(256) for _ in range(small.width * small.height)])
    return small.resize((W * K, H * K), Image.BICUBIC)


def over(picture, colour, mask):
    picture.paste(Image.new("RGB", picture.size, colour), (0, 0), mask)


def glow(picture, at, rx, ry, colour, strength):
    mask = Image.new("L", picture.size, 0)
    ImageDraw.Draw(mask).ellipse(big(at[0] - rx, at[1] - ry, at[0] + rx, at[1] + ry), fill=int(255 * strength))
    over(picture, colour, mask.filter(ImageFilter.GaussianBlur(min(rx, ry) * K * 0.55)))


# The sky, and the sun just under the hills.
SKY = [(0, (24, 28, 38)), (0.3, (52, 57, 72)), (0.52, (104, 91, 96)), (0.66, (181, 128, 98)),
       (0.76, (232, 176, 116)), (1, (240, 196, 138))]
column = Image.new("RGB", (1, H * K))
column.putdata([ramp(SKY, y / (H * K * 0.86)) for y in range(H * K)])
picture = column.resize((W * K, H * K))
SUN = (1130, 640)
glow(picture, SUN, 620, 250, (255, 190, 120), 0.62)
glow(picture, SUN, 260, 120, (255, 226, 170), 0.8)

# Long thin clouds, lit from below.
for y0, high, dark, light, seed_cell in [(190, 34, (50, 50, 66), (170, 112, 100), 150),
                                        (300, 26, (76, 66, 80), (226, 150, 110), 110),
                                        (420, 18, (120, 90, 92), (255, 196, 130), 90)]:
    n = noise(seed_cell, max(6, high // 2))
    band = Image.new("L", picture.size, 0)
    ImageDraw.Draw(band).ellipse(big(-200, y0 - high, W + 200, y0 + high), fill=255)
    band = band.filter(ImageFilter.GaussianBlur(high * K * 0.7))
    cloud = ImageChops.multiply(band, n.point(lambda v: max(0, min(255, (v - 108) * 4))))
    over(picture, dark, cloud.point(lambda v: int(v * 0.66)))
    under = ImageChops.subtract(cloud, ImageChops.offset(cloud, 0, 9 * K))
    over(picture, light, under.filter(ImageFilter.GaussianBlur(4 * K)))


def ridge(base, rough, seed):
    r = random.Random(seed)
    waves = [(r.uniform(0.002, 0.004), rough, r.random() * 6), (r.uniform(0.007, 0.012), rough * 0.4, r.random() * 6),
             (r.uniform(0.02, 0.04), rough * 0.12, r.random() * 6), (r.uniform(0.07, 0.12), rough * 0.04, r.random() * 6)]
    return [(x, base + sum(a * math.sin(x * f + p) for f, a, p in waves)) for x in range(-10, W + 11, 4)]


def land(points, colour, mist, mist_high):
    mask = Image.new("L", picture.size, 0)
    ImageDraw.Draw(mask).polygon([big(*p) for p in points] + [big(W + 10, H), big(-10, H)], fill=255)
    over(picture, colour, mask)
    # Mist lies in the low of every range.
    top = sum(y for _, y in points) / len(points)
    fog = Image.new("L", picture.size, 0)
    ImageDraw.Draw(fog).rectangle(big(0, top + mist_high * 0.6, W, top + mist_high * 2.2), fill=150)
    fog = ImageChops.multiply(fog.filter(ImageFilter.GaussianBlur(mist_high * K * 0.5)),
                              noise(220, 26).point(lambda v: min(255, 90 + v)))
    over(picture, mist, ImageChops.multiply(fog, mask))


land(ridge(636, 30, 3), (139, 101, 97), (214, 160, 124), 30)
land(ridge(676, 26, 9), (103, 78, 82), (188, 137, 112), 30)
land(ridge(722, 22, 21), (68, 55, 62), (142, 106, 98), 34)

# The town at the foot of the tower: roofs and chimneys, a few windows lit.
d = ImageDraw.Draw(picture)
FOOT = 792
windows = []
for row, (base, shade, rim) in enumerate([(FOOT - 26, (50, 41, 47), (150, 104, 86)),
                                          (FOOT + 14, (33, 28, 33), (112, 78, 68)),
                                          (FOOT + 62, (21, 18, 21), (70, 50, 46))]):
    x = -60 + row * 23
    while x < 1640:
        wide = rnd.uniform(46, 96)
        # The town lies lower away from the tower.
        wall = base - rnd.uniform(6, 40) + max(0, 560 - x) * 0.11
        peak = wall - rnd.uniform(18, 46)
        mid = x + wide * rnd.uniform(0.4, 0.6)
        d.polygon([big(x, H), big(x, wall), big(mid, peak), big(x + wide, wall), big(x + wide, H)], fill=shade)
        # The side that looks to the sun has a lit edge.
        d.line([big(mid, peak), big(x + wide, wall)], fill=rim, width=int(1.6 * K))
        if rnd.random() < 0.5:
            cx = x + wide * rnd.uniform(0.15, 0.3)
            d.rectangle(big(cx, peak + 4, cx + 7, wall), fill=shade)
        if rnd.random() < 0.3:
            windows.append((mid + rnd.uniform(-14, 10), wall + rnd.uniform(8, 22)))
        x += wide * rnd.uniform(0.72, 1.0)

# The tower. Its right side takes the first light.
CX = 1110
STONE, LIT, EDGE = (40, 33, 40), (78, 58, 58), (214, 148, 104)


def body(top, bottom, half, side):
    d.polygon([big(CX - half, top), big(CX + half - side, top), big(CX + half - side, bottom), big(CX - half, bottom)],
              fill=STONE)
    d.rectangle(big(CX + half - side, top, CX + half, bottom), fill=LIT)
    d.line([big(CX + half, top), big(CX + half, bottom)], fill=EDGE, width=int(1.6 * K))


def ledge(y, half, high=9):
    d.rectangle(big(CX - half, y, CX + half, y + high), fill=(31, 26, 32))
    d.line([big(CX - half, y), big(CX + half, y)], fill=(170, 118, 90), width=K)


body(560, H, 92, 46)
ledge(548, 104, 14)
body(318, 550, 82, 40)
# Courses of stone.
for y in range(330, 860, 17):
    half = 82 if y < 550 else 92
    d.line([big(CX - half, y), big(CX + half - 44, y)], fill=(47, 38, 45), width=K)
    for x in range(-half + (y // 17 % 2) * 14, half - 44, 30):
        d.line([big(CX + x, y), big(CX + x, y + 17)], fill=(47, 38, 45), width=K)
ledge(306, 96, 14)
# The belfry, open to the sky.
body(236, 306, 70, 34)
for x in (-46, -6):
    arch = [big(CX + x, 306), big(CX + x, 266), big(CX + x + 6, 253), big(CX + x + 15, 248), big(CX + x + 24, 253),
            big(CX + x + 30, 266), big(CX + x + 30, 306)]
    d.polygon(arch, fill=(196, 140, 112))
    d.polygon([big(CX + x + 9, 292), big(CX + x + 13, 272), big(CX + x + 17, 272), big(CX + x + 21, 292)], fill=STONE)
ledge(226, 84, 11)
# The roof and its vane.
d.polygon([big(CX - 78, 228), big(CX, 92), big(CX + 26, 228)], fill=(29, 26, 35))
d.polygon([big(CX, 92), big(CX + 78, 228), big(CX + 26, 228)], fill=(66, 49, 55))
d.line([big(CX, 92), big(CX + 78, 228)], fill=EDGE, width=int(1.6 * K))
d.line([big(CX, 50), big(CX, 94)], fill=(29, 26, 35), width=3 * K)
d.ellipse(big(CX - 6, 60, CX + 6, 72), fill=(120, 86, 70))
d.polygon([big(CX, 50), big(CX - 30, 56), big(CX - 20, 50), big(CX - 30, 44)], fill=(29, 26, 35))
for x in (-96, 96):
    d.polygon([big(CX + x - 8, 548), big(CX + x, 500), big(CX + x + 8, 548)], fill=STONE if x < 0 else LIT)

# The dial, and the hands that have stood for a long time.
C, R = (CX - 5, 420), 72
glow(picture, C, 150, 150, (232, 186, 130), 0.28)
d = ImageDraw.Draw(picture)
d.ellipse(big(C[0] - R - 9, C[1] - R - 9, C[0] + R + 9, C[1] + R + 9), fill=(24, 20, 25))
d.ellipse(big(C[0] - R, C[1] - R, C[0] + R, C[1] + R), fill=(218, 196, 164))
face = Image.new("L", picture.size, 0)
ImageDraw.Draw(face).ellipse(big(C[0] - R, C[1] - R, C[0] + R, C[1] + R), fill=255)
dim = Image.new("L", picture.size, 0)
ImageDraw.Draw(dim).ellipse(big(C[0] - R * 2.3, C[1] - R * 1.7, C[0] + R * 0.5, C[1] + R * 1.1), fill=150)
over(picture, (132, 106, 98), ImageChops.multiply(dim.filter(ImageFilter.GaussianBlur(34 * K)), face))
over(picture, (150, 124, 104), ImageChops.multiply(noise(9, 9).point(lambda v: max(0, v - 150)), face))
d = ImageDraw.Draw(picture)


def at(minute, radius):
    a = minute / 60 * math.tau
    return (C[0] + math.sin(a) * radius, C[1] - math.cos(a) * radius)


d.ellipse(big(C[0] - R + 7, C[1] - R + 7, C[0] + R - 7, C[1] + R - 7), outline=(74, 56, 52), width=K)
for m in range(60):
    hour = m % 5 == 0
    d.line([big(*at(m, R - (19 if hour else 12))), big(*at(m, R - 7))], fill=(46, 34, 36),
           width=int((3.4 if hour else 1.1) * K))


def hand(minute, long, wide, tail):
    side = at(minute + 15, wide)
    off = (side[0] - C[0], side[1] - C[1])
    back = at(minute + 30, tail)
    d.polygon([big(*at(minute, long)), big(C[0] + off[0], C[1] + off[1]), big(*back),
               big(C[0] - off[0], C[1] - off[1])], fill=(30, 22, 27))


hand(59.4, R * 0.56, 6, 14)  # the hour hand, not quite at twelve
hand(53, R * 0.86, 4, 18)
d.ellipse(big(C[0] - 6, C[1] - 6, C[0] + 6, C[1] + 6), fill=(30, 22, 27))

# Birds, far off.
for x, y, s in [(905, 330, 9), (934, 312, 7), (952, 344, 6), (1340, 262, 8), (1368, 276, 5)]:
    d.line([big(x - s, y - s * 0.35), big(x, y), big(x + s, y - s * 0.45)], fill=(46, 36, 46), width=int(1.6 * K))

for x, y in windows:
    glow(picture, (x + 3, y + 4), 16, 16, (255, 172, 82), 0.55)
    ImageDraw.Draw(picture).rectangle(big(x, y, x + 5, y + 8), fill=(255, 205, 128))

# Thin mist through the town, and the warm light over all of it.
fog = Image.new("L", picture.size, 0)
ImageDraw.Draw(fog).rectangle(big(0, 772, W, 812), fill=110)
fog = ImageChops.multiply(fog.filter(ImageFilter.GaussianBlur(22 * K)), noise(180, 18))
over(picture, (184, 136, 118), fog)
glow(picture, (1190, 660), 330, 150, (255, 188, 128), 0.16)

picture = picture.resize((W, H), Image.LANCZOS)
# A little grain, as on paint.
grain = Image.new("L", (W, H))
grain.putdata([128 + rnd.randint(-5, 5) for _ in range(W * H)])
picture = ImageChops.add(picture, Image.merge("RGB", [grain] * 3), 1.0, -128)
picture = picture.quantize(256, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
picture.save(Path(__file__).with_name("dawn.png"), optimize=True)
