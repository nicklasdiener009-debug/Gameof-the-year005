"""Draws the coats of arms on the yard's banners. banners.py FOLDER"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(sys.argv[1])
CLOCK, SHIELD, CHEQUERS = range(3)


def turned(middle, corners):
    return [(middle[0] + r * np.cos(a), middle[1] + r * np.sin(a)) for r, a in corners]


def banner(name, field, second, gold, kind):
    image = Image.new("RGB", (512, 1024), field)
    draw = ImageDraw.Draw(image)
    if kind == CLOCK:
        draw.rectangle([256, 0, 512, 1024], fill=second)
    if kind == SHIELD:
        for y in (40, 660):
            draw.polygon([(0, y), (256, y + 130), (512, y), (512, y + 100), (256, y + 230), (0, y + 100)], fill=second)
    if kind == CHEQUERS:
        for x in range(4):
            for y in range(8):
                if (x + y) % 2:
                    draw.rectangle([x * 128, y * 128, x * 128 + 128, y * 128 + 128], fill=second)
        draw.rectangle([60, 300, 452, 720], fill=field)
    if kind == SHIELD:
        draw.polygon([(256, 330), (360, 430), (360, 560), (256, 650), (152, 560), (152, 430)], fill=gold)
        draw.rectangle([236, 360, 276, 620], fill=field)
        draw.rectangle([180, 440, 332, 480], fill=field)
    else:
        x, y = middle = (256, 500)
        for i in range(12):
            a = i * np.pi / 6
            draw.polygon(turned(middle, ((120, a - .13), (172, a - .09), (172, a + .09), (120, a + .13))), fill=gold)
        draw.ellipse([x - 132, y - 132, x + 132, y + 132], fill=gold)
        draw.ellipse([x - 88, y - 88, x + 88, y + 88], fill=field)
        draw.rectangle([x - 34, y - 46, x + 34, y + 56], fill=gold)
        for side in (-24, 0, 24):
            draw.rectangle([x + side - 10, y - 66, x + side + 10, y - 40], fill=gold)
    draw.rectangle([0, 0, 511, 1023], outline=gold, width=18)
    image.save(OUT / f"{name}.png")


OUT.mkdir(parents=True, exist_ok=True)
banner("ban0", (116, 22, 28), (78, 14, 20), (206, 160, 62), CLOCK)
banner("ban1", (28, 52, 92), (206, 200, 182), (212, 170, 72), SHIELD)
banner("ban2", (38, 76, 48), (196, 186, 156), (224, 190, 92), CHEQUERS)
