#!/usr/bin/env python3
"""Draws the overview map. Usage: draw_map.py MAP_DIR OUT_PNG FONT_DIR     Needs numpy, scipy, Pillow."""
import json, math, sys, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import zoom, gaussian_filter, binary_erosion
d = pathlib.Path(sys.argv[1]); m = json.load(open(d / "map.json")); H = np.load(d / "heights_cm.npy") / 100; fd = pathlib.Path(sys.argv[3])
W = 1800; S = m["size_m"]; N = H.shape[0]; view = 7900; HEAD, LEG = 150, 400
F = lambda n, s: ImageFont.truetype(str(fd / n), s)
bold, med, title = lambda s: F("AlegreyaSans-Bold.ttf", s), lambda s: F("AlegreyaSans-Medium.ttf", s), lambda s: F("Cinzel%5Bwght%5D.ttf", s)
P = lambda x, z: ((x + view / 2) / view * W, HEAD + (view / 2 - z) / view * W)
g = (np.arange(W) + .5) / W * view - view / 2; ix = (g + S / 2) / S * N - .5
from scipy.ndimage import map_coordinates
gz, gx = np.meshgrid(ix[::-1], ix, indexing="ij"); up = lambda a, o=1: map_coordinates(a, [gz, gx], order=o, mode="nearest")
h = up(H, 3)
stops = [(0, (201, 196, 152)), (25, (168, 178, 122)), (60, (146, 160, 104)), (130, (150, 146, 104)), (230, (142, 126, 102)), (330, (160, 150, 138)), (430, (232, 230, 224))]
rgb = np.stack([np.interp(h, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)], -1)
tint = {"iron_hills": (176, 98, 74), "stonevale": (214, 200, 160), "dyers_meadow": (186, 84, 120), "tar_marsh": (74, 92, 84), "greatwood": (52, 104, 62)}
X, Z = np.meshgrid(g, g[::-1]); R = np.hypot(X, Z); K = len(m["regions"]); sec = np.round((np.degrees(np.arctan2(X, Z)) % 360) / (360 / K)).astype(int) % K
for i, r in enumerate(m["regions"]):
    w = gaussian_filter((sec == i).astype(np.float32), 25)[..., None] * (.34 if r not in ("greatwood", "tar_marsh") else .42); rgb = rgb * (1 - w) + np.array(tint.get(r, (150, 150, 150))) * w
gy, gxx = np.gradient(gaussian_filter(h, 1.2), view / W); shade = np.clip(1 + (gy - gxx) * 1.5, .55, 1.4); rgb *= shade[..., None]
coastal = h < 0; rgb[coastal] = np.stack([np.interp(h[coastal], [-40, 0], c) for c in ((70, 122), (104, 156), (128, 168))], -1)
lake = (R < 800) & (h < 11.8); rgb[lake] = (104, 146, 166)
wildmap = m["variant"] == "wild_lands"
if wildmap:
    s = gaussian_filter(up((np.load(d / "home_land.npy") > 0).astype(float)), 3); landm = (h > .5) & ~lake & (R > 760); mix = np.clip((.62 - s) / .24, 0, 1)[..., None] * landm[..., None]
    grey = rgb.mean(-1, keepdims=True); dead = (grey * .75 + rgb * .25) * np.array([.80, .70, .72]); live = np.clip(rgb * 1.12 + np.array([4, 12, 0]), 0, 255); rgb = np.where(landm[..., None], live * (1 - mix) + dead * mix, rgb)
im = Image.new("RGB", (W, HEAD + W + LEG), (34, 32, 30)); im.paste(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)), (0, HEAD)); dr = ImageDraw.Draw(im)
def line(pts, fill, w, dash=None):
    q = [P(*p) for p in pts]
    if not dash: dr.line(q, fill=fill, width=w, joint="curve"); return
    acc = 0
    for a, b in zip(q, q[1:]):
        L = math.dist(a, b); n = max(1, int(L / 3))
        for k in range(n):
            if (acc % (dash * 2)) < dash: dr.line([tuple(a[j] + (b[j] - a[j]) * k / n for j in (0, 1)), tuple(a[j] + (b[j] - a[j]) * (k + 1) / n for j in (0, 1))], fill=fill, width=w)
            acc += L / n
def smoothpts(p):
    a = np.array(p, float); 
    if len(a) < 5: return a.tolist()
    b = a.copy(); b[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4; b[2:-2] = (b[1:-3] + 2 * b[2:-2] + b[3:-1]) / 4; return b.tolist()
WATER = (104, 146, 166)
for p in m["rivers"]: line(p, WATER, 9)
for r in m["routes"]:
    if r["possible"] and r["kind"] == "rail": line(smoothpts(r["points"]), (48, 42, 48), 5, 9)
for r in m["routes"]:
    if r["possible"] and r["kind"] == "cart": line(smoothpts(r["points"]), (92, 58, 30), 7); 
for r in m["routes"]:
    if r["possible"] and r["kind"] == "cart": line(smoothpts(r["points"]), (240, 218, 170), 4)
for p in m["places"]: x, y = P(p["x"], p["z"]); dr.polygon([(x, y - 6), (x + 6, y), (x, y + 6), (x - 6, y)], fill=(250, 246, 230), outline=(60, 50, 40))
def text(xy, t, f, fill=(255, 250, 235), anchor="mm", stroke=5): dr.text(xy, t, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=(38, 32, 28))
COL = {"home": (246, 240, 222), "near": (232, 190, 96), "special": (120, 190, 110), "high": (214, 104, 66), "frontier": (176, 60, 110)}
def wall(x, y, r):
    n = 10; q = [(x + r * math.sin(2 * math.pi * (k + .5) / n), y + r * math.cos(2 * math.pi * (k + .5) / n)) for k in range(n)]
    for c, w in (((38, 32, 28), 13), ((222, 214, 198), 7)): dr.line(q + [q[0]], fill=c, width=w, joint="curve")
    for a, b in q: dr.rectangle([a - 6, b - 6, a + 6, b + 6], fill=(222, 214, 198), outline=(38, 32, 28), width=2)
def mark(kind, x, y, k=1.0):
    r = (30 if kind == "home" else 20) * k; o = (38, 32, 28)
    if kind == "home": dr.rectangle([x - r, y - r * .5, x + r, y + r * .8], fill=COL[kind], outline=o, width=4); [dr.rectangle([x + a * r - r * .24, y - r * .95, x + a * r + r * .24, y - r * .4], fill=COL[kind], outline=o, width=4) for a in (-.76, 0, .76)]
    elif kind == "frontier": dr.polygon([(x, y - r * 1.25), (x + r * 1.25, y), (x, y + r * 1.25), (x - r * 1.25, y)], fill=COL[kind], outline=o, width=4)
    elif kind == "high": dr.polygon([(x, y - r * 1.2), (x + r * 1.2, y + r * .85), (x - r * 1.2, y + r * .85)], fill=COL[kind], outline=o, width=4)
    else: dr.ellipse([x - r, y - r, x + r, y + r], fill=COL[kind], outline=o, width=4)
for s in m["sites"]:
    if wildmap: wall(*P(s["x"], s["z"]), 52 if s["kind"] == "home" else 41)
for s in m["sites"]: mark(s["kind"], *P(s["x"], s["z"]))
if wildmap:
    for q in m["lands"]["visitor_gates"]:
        x, y = P(q["x"], q["z"]); dr.arc([x - 24, y - 26, x + 24, y + 26], 180, 360, fill=(150, 220, 255), width=11); [dr.line([x + a, y, x + a, y + 24], fill=(150, 220, 255), width=11) for a in (-19, 19)]
tx, ty = P(0, 0); dr.ellipse([tx - 34, ty - 34, tx + 34, ty + 34], fill=(250, 226, 150), outline=(38, 32, 28), width=5); dr.line([tx, ty - 22, tx, ty + 22], fill=(38, 32, 28), width=7); dr.line([tx - 14, ty - 8, tx + 14, ty - 8], fill=(38, 32, 28), width=7)
text((tx, ty + 64), "Cathedral town", bold(40))
special = {"iron_hills": "iron, coal, gold", "stonevale": "stone, clay, wool, marble", "dyers_meadow": "flax, grain, dyes", "tar_marsh": "oil, salt, sand", "greatwood": "wood, hides, silk"}
for i, r in enumerate(m["regions"]):
    s = next(s for s in m["sites"] if s["region"] == r and s["kind"] == "home"); x, y = P(s["x"], s["z"]); nm = {"dyers_meadow": "Dyers' Meadow"}.get(r, r.replace("_", " ").title())
    dy = 70; text((x, y + dy), nm, title(46), stroke=6); text((x, y + dy + 44), special.get(r, ""), bold(36))
if wildmap:
    for i in range(K): a = math.radians((i + .5) * 360 / K); text(P(1560 * math.sin(a), 1560 * math.cos(a)), "WILD", title(40), (255, 176, 150))
text((W / 2, 50), "World map: home lands and wild lands" if wildmap else "World map, planning version", title(58), stroke=0); text((W / 2, 112), "8 by 8 km, five teams of up to four. Places and numbers are starting values.", med(40), (214, 204, 186), stroke=0)
x0, y0 = P(-3750, -3780); px = 1000 / view * W; dr.line([x0, y0, x0 + px, y0], fill=(255, 250, 235), width=7); [dr.line([a, y0 - 12, a, y0 + 12], fill=(255, 250, 235), width=7) for a in (x0, x0 + px)]
text((x0 + px / 2, y0 - 62), "1 km", bold(38)); text((x0 + px / 2 + 40, y0 - 28), "3:20 run, 1:40 ride", med(32))
lx, ly = 60, HEAD + W + 48; f = med(38)
items = [("home", "Home: all early ores"), ("near", "Second site"), ("special", "Rich site: the region's own resource"), ("high", "Mountain mine: rarest ores, wild"), ("frontier", "Border site: rich, wild, between two teams")]
for k, (a, b) in enumerate(items): y = ly + k * 66; mark(a, lx + 20, y, .8); dr.text((lx + 70, y), b, font=f, fill=(240, 232, 214), anchor="lm")
cx = 960
rows = [("cart", "Cart road"), ("rail", "Rail line, later stage"), ("river", "River, with barges"), ("poi", "Something to discover")] + ([("safe", "Wall you build and feed"), ] if wildmap else [])
for k, (a, b) in enumerate(rows):
    y = ly + k * 66
    if a == "cart": dr.line([cx, y, cx + 80, y], fill=(92, 58, 30), width=12); dr.line([cx, y, cx + 80, y], fill=(240, 218, 170), width=7)
    if a == "rail": [dr.line([cx + q * 22, y, cx + q * 22 + 12, y], fill=(170, 160, 170), width=8) for q in range(4)]
    if a == "river": dr.line([cx, y, cx + 80, y], fill=WATER, width=12)
    if a == "poi": dr.polygon([(cx + 40, y - 12), (cx + 52, y), (cx + 40, y + 12), (cx + 28, y)], fill=(250, 246, 230))
    if a == "safe": dr.line([cx, y, cx + 80, y], fill=(222, 214, 198), width=8); [dr.rectangle([cx + q - 8, y - 11, cx + q + 8, y + 11], fill=(222, 214, 198)) for q in (4, 40, 76)]
    dr.text((cx + 105, y), b, font=f, fill=(240, 232, 214), anchor="lm")
if wildmap: y = ly + 1 * 66; dr.arc([1500, y - 22, 1540, y + 22], 180, 360, fill=(150, 220, 255), width=9); dr.line([1504, y, 1504, y + 20], fill=(150, 220, 255), width=9); dr.line([1536, y, 1536, y + 20], fill=(150, 220, 255), width=9); dr.text((1560, y - 18), "Raiders from", font=med(34), fill=(240, 232, 214), anchor="lm"); dr.text((1560, y + 18), "other worlds", font=med(34), fill=(240, 232, 214), anchor="lm")
im.save(sys.argv[2])
