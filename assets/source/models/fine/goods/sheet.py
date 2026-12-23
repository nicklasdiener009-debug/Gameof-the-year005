"""Picture of one stage's goods with their names: python goods/sheet.py BUILT AREA OUT.jpg (run from fine/)."""
import importlib
import math
import subprocess
import sys

sys.path[:0] = [".", "../kit"]
from PIL import Image, ImageDraw, ImageFont

built, area, out = sys.argv[1:4]
goods = importlib.import_module(area.replace("/", "."))
WIDE, HIGH, LENS = 1800, 1700, 70
rows = (len(goods.GOODS) + goods.ACROSS - 1) // goods.ACROSS
tall = rows * goods.ROW
on = (0.0, -.15, 0.0)
far = max(tall * 2.25, goods.ACROSS * goods.STEP * 2.05)
eye = (0.0, on[1] - far * math.cos(.82), far * math.sin(.82))
subprocess.run([sys.executable, "make.py", "look", built, out, area, "--eye", *map(str, eye), "--on", *map(str, on),
                "--lens", str(LENS), "--size", str(WIDE), str(HIGH), "--rays", "24"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def dot(a, b):
    return sum(i * j for i, j in zip(a, b))


f = [o - e for o, e in zip(on, eye)]
f = [v / math.sqrt(dot(f, f)) for v in f]
right = (1, 0, 0)
up = (right[1] * f[2] - right[2] * f[1], right[2] * f[0] - right[0] * f[2], right[0] * f[1] - right[1] * f[0])
focal = LENS / 36 * max(WIDE, HIGH)
image = Image.open(out).convert("RGB")
draw = ImageDraw.Draw(image)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
for i, (name, _) in enumerate(goods.GOODS):
    x, y = goods.place(i)
    v = [x - eye[0], y - .28 - eye[1], -eye[2]]
    depth = dot(v, f)
    draw.text((WIDE / 2 + focal * dot(v, right) / depth, HIGH / 2 - focal * dot(v, up) / depth), name, font=font, fill=(25, 25, 25), anchor="mm",
              stroke_width=3, stroke_fill=(225, 222, 214))
image.crop((0, 260, WIDE, 1500)).save(out, quality=88)
