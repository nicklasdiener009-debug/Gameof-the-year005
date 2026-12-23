#!/usr/bin/env python3
"""Draw the icon sheet of the game screens.

Run:  python3 make_icons.py <content folder>        (needs Pillow)
      e.g. python3 make_icons.py ../../../content

Writes icons.png (cells of 96 x 96 px) and icons.json next to this script:
{"cell": 96, "columns": N, "at": {"item.iron_ore": [column, row], ...}}

How it is built: `Pen` draws outlined flat shapes in a 0..96 square. The shape
functions below it (ore, bar, gear, house ...) take colours and parameters. The
tables ITEMS, MACHINES, TRANSPORTS, STRUCTURES, CATEGORIES and UI map each id to
`(function, arguments ...)`, so a new item is usually one more line in a table.
An id that is in the content but not in a table gets its category's picture and
a warning.
"""
import json
import math
import sys
from contextlib import contextmanager
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

CELL, SCALE, COLUMNS, STAGES = 96, 4, 16, (1, 2)
MARGIN = 10  # room around the cell while drawing, see Pen.result
FULL = (CELL + 2 * MARGIN) * SCALE

# ---------------------------------------------------------------- colours
LINE = "#2A211A"
STRAW, SLATE, GREEN, CLAY = "#C9A050", "#4F6478", "#5E8F55", "#B0553F"  # roofs
OAK, DARK_OAK, PALE_OAK = "#A9713F", "#7A4B2A", "#D3A468"
PLASTER, STONE, PALE_STONE, DARK_STONE = "#E2D2AC", "#A89C88", "#D9D0BA", "#7C7468"
IRON, STEEL, TIN, LEAD = "#8E8A88", "#8FB0C8", "#D5DBDC", "#6D7690"
COPPER, BRONZE, BRASS = "#D97B45", "#B98A35", "#E3B64C"
RUST, BRICK, WET_CLAY = "#A4523A", "#C05A3C", "#B98B72"
LINEN, FLAX, CREAM, WHITE = "#EADFC2", "#E2C77E", "#F1E8D0", "#F7F3E8"
LEATHER, HIDE = "#9C5A31", "#E0B79A"
COAL, PITCH = "#4B4A55", "#3F3A48"
LEAF, DARK_LEAF, HERB = "#6FA34F", "#4C7A41", "#8DBB55"
WATER, TANNIN, FOUL, GLASS = "#4E96C4", "#A5642C", "#7F8748", "#A9D5D8"
RED, FIRE, FLAME, SMOKE = "#C23A3A", "#E8742C", "#F8CB4F", "#CFC6B8"
DISC = "#3F6F70"  # the round plate behind every machine part


def rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, share):
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * share) for x, y in zip(rgb(a), rgb(b)))


def light(colour, share=.35):
    return mix(colour, "#FFF6DC", share)


def dark(colour, share=.32):
    return mix(colour, "#1E1420", share)


# ---------------------------------------------------------------- geometry
def arc(x, y, rx, ry=None, start=0, end=360, steps=40):
    """Points on an ellipse; degrees, 0 = right, 90 = down."""
    ry = rx if ry is None else ry
    angles = [math.radians(start + (end - start) * i / steps) for i in range(steps + 1)]
    return [(x + rx * math.cos(a), y + ry * math.sin(a)) for a in angles]


def rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def smooth(points, closed=True, steps=8):
    """A soft curve through the points."""
    n, out = len(points), []
    for i in range(n if closed else n - 1):
        if closed:
            a, b, c, d = (points[(i + k) % n] for k in (-1, 0, 1, 2))
        else:
            a, b, c, d = (points[min(max(i + k, 0), n - 1)] for k in (-1, 0, 1, 2))
        for s in range(steps):
            t = s / steps
            out.append(tuple(.5 * (2 * q + (r - o) * t + (2 * o - 5 * q + 4 * r - u) * t * t
                                   + (3 * q - o - 3 * r + u) * t ** 3)
                             for o, q, r, u in zip(a, b, c, d)))
    return out if closed else out + [points[-1]]


class Pen:
    """Outlined flat shapes on one icon, in units of the finished 96 px cell."""

    def __init__(self):
        self.image = Image.new("RGBA", (FULL, FULL))
        self.mask = Image.new("L", (FULL, FULL))
        self.frame = (MARGIN, MARGIN, 1, 0)

    @contextmanager
    def at(self, x=0, y=0, scale=1, turn=0):
        """Move, scale and turn everything drawn inside; outlines keep their width."""
        old = self.frame
        ox, oy = self._place([(x, y)])[0]
        self.frame = (ox / SCALE, oy / SCALE, old[2] * scale, old[3] + math.radians(turn))
        yield self
        self.frame = old

    def _place(self, points):
        x, y, scale, turn = self.frame
        c, s = math.cos(turn) * scale, math.sin(turn) * scale
        return [((x + px * c - py * s) * SCALE, (y + px * s + py * c) * SCALE) for px, py in points]

    @staticmethod
    def _stroke(draw, points, width, value=255):
        draw.line(points, fill=value, width=max(1, round(width)))
        r = width / 2
        if r > 1.5:
            for x, y in points:
                draw.ellipse((x - r, y - r, x + r, y + r), fill=value)

    def _paint(self, colour, mask):
        self.image.paste(rgb(colour) + (255,), (0, 0), mask)

    def _finish(self, colour, outline, mask, bevel):
        if outline:
            self._paint(LINE, outline)
        self._paint(colour, mask)
        d = round(bevel * SCALE)
        if d:
            for tone, step in ((light(colour), d), (dark(colour), -d)):
                moved = Image.new("L", mask.size)
                moved.paste(mask, (step, step))
                self._paint(tone, ImageChops.subtract(mask, moved))
        self.mask = mask

    def shape(self, points, colour, holes=(), bevel=3, line=3):
        """A filled polygon with outline, a lit upper left and a dark lower right edge."""
        outer, inner = self._place(points), [self._place(h) for h in holes]
        mask, outline = Image.new("L", (FULL, FULL)), Image.new("L", (FULL, FULL))
        for layer in (mask, outline):
            draw = ImageDraw.Draw(layer)
            draw.polygon(outer, fill=255)
            for hole in inner:
                draw.polygon(hole, fill=0)
        if line:
            for ring in [outer, *inner]:
                self._stroke(ImageDraw.Draw(outline), ring + ring[:1], 2 * line * SCALE)
        self._finish(colour, line and outline, mask, bevel)

    def path(self, points, width, colour, bevel=None, line=3):
        """A thick outlined line: rope, rod, strap."""
        placed = self._place(points)
        wide = width * self.frame[2] * SCALE
        mask, outline = Image.new("L", (FULL, FULL)), Image.new("L", (FULL, FULL))
        self._stroke(ImageDraw.Draw(mask), placed, wide)
        if line:
            self._stroke(ImageDraw.Draw(outline), placed, wide + 2 * line * SCALE)
        self._finish(colour, line and outline, mask, width * .22 if bevel is None else bevel)

    def facet(self, points, colour):
        """A flat patch, cut to the shape drawn last."""
        patch = Image.new("L", (FULL, FULL))
        ImageDraw.Draw(patch).polygon(self._place(points), fill=255)
        self._paint(colour, ImageChops.multiply(patch, self.mask))

    def mark(self, points, width, colour=LINE):
        """A plain line without outline, cut to the shape drawn last."""
        patch = Image.new("L", (FULL, FULL))
        self._stroke(ImageDraw.Draw(patch), self._place(points), width * SCALE * self.frame[2])
        self._paint(colour, ImageChops.multiply(patch, self.mask))

    def disc(self, x, y, r, colour, **more):
        self.shape(arc(x, y, r), colour, **more)

    def box(self, x, y, w, h, depth, colour):
        """A block seen from the front, a little from above and from the right."""
        d = depth
        self.shape([(x, y), (x + d, y - d), (x + w + d, y - d), (x + w + d, y + h - d),
                    (x + w, y + h), (x, y + h)], colour, bevel=0)
        self.facet([(x, y), (x + d, y - d), (x + w + d, y - d), (x + w, y)], light(colour))
        self.facet([(x + w, y), (x + w + d, y - d), (x + w + d, y + h - d), (x + w, y + h)], dark(colour))

    def result(self):
        """The finished cell. A drawing that sticks out is moved, or shrunk if it must be."""
        left, top, right, bottom = self.image.getbbox()
        size = max(CELL * SCALE, right - left + 2 * SCALE, bottom - top + 2 * SCALE)
        x = min(max((FULL - size) // 2, right + SCALE - size), left - SCALE)
        y = min(max((FULL - size) // 2, bottom + SCALE - size), top - SCALE)
        # Shrink with weighted alpha, so edges get no dark fringe.
        cell = self.image.convert("RGBa").crop((x, y, x + size, y + size)).resize((CELL, CELL), Image.BOX).convert("RGBA")
        # Drop the two lowest colour bits: nobody sees it and the file gets much smaller.
        return cell.point(([v & 252 for v in range(256)]) * 3 + list(range(256)))


# ---------------------------------------------------------------- shapes: raw goods
LUMP = [(-18, 4), (-14, -11), (-2, -17), (12, -12), (18, 2), (12, 14), (-10, 15)]


def lump(p, x, y, size, colour, turn=0, fleck=None):
    with p.at(x, y, size, turn):
        p.shape(LUMP, colour, bevel=0)
        p.facet([(-18, 4), (-14, -11), (-2, -17), (12, -12), (0, -4)], light(colour))
        p.facet([(12, -12), (18, 2), (12, 14), (2, 15), (0, -4)], dark(colour))
        if fleck:
            p.facet([(-10, 1), (-4, -3), (0, 4), (-6, 8)], fleck)
            p.facet([(3, -13), (8, -10), (4, -6)], light(fleck, .2))
            p.facet([(6, 3), (12, 1), (9, 8)], fleck)


def ore(p, colour, fleck=None):
    """Three broken lumps with veins."""
    lump(p, 48, 32, 1.15, colour, 20, fleck)
    lump(p, 28, 62, 1.2, colour, -8, fleck)
    lump(p, 66, 64, 1.2, colour, 0, fleck)


def pebbles(p, colour, shine):
    """Many small round stones."""
    for x, y, r in ((36, 34, 12), (60, 32, 13), (22, 56, 13), (47, 54, 14), (73, 56, 13), (34, 76, 12), (60, 77, 13)):
        p.shape(arc(x, y, r, r * .82), colour, bevel=2.5)
        p.facet(arc(x - 3, y - 3, 4, 2.6), shine)


def crystals(p, colour, matrix):
    """Square crystals on a lump of rock."""
    lump(p, 48, 62, 2.0, matrix, 4)
    p.box(18, 40, 24, 24, 9, colour)
    p.box(48, 26, 24, 24, 9, colour)
    p.box(47, 58, 18, 18, 7, colour)


def limestone(p, colour):
    p.box(12, 56, 36, 26, 9, dark(colour, .12))
    p.box(48, 58, 28, 24, 9, dark(colour, .06))
    p.box(26, 28, 36, 26, 10, colour)
    p.mark([(32, 40), (42, 37), (52, 42)], 2.5, dark(colour))


def heap(p, colour, specks=None, top=24):
    """A smooth heap of something loose."""
    p.shape(smooth([(8, 80), (24, 56), (38, top + 8), (50, top), (62, top + 10), (74, 54), (88, 80), (48, 85)]), colour, bevel=0)
    p.facet([(50, top - 4), (54, 50), (64, 90), (96, 90), (80, 40)], dark(colour, .2))
    p.facet([(50, top - 4), (20, 56), (4, 84), (30, 84), (42, 54)], light(colour))
    for i, (x, y) in enumerate(((44, 44), (56, 54), (34, 66), (50, 72), (68, 72), (24, 76), (58, 38), (78, 78))):
        if specks:
            p.facet(arc(x, y, 3 if i % 2 else 2.3), specks)


def soft_clod(p, colour):
    """Clay as it is dug: rounded, with a smear."""
    p.shape(smooth([(10, 70), (16, 48), (32, 40), (38, 24), (58, 20), (70, 36), (84, 50), (86, 74), (60, 82), (28, 82)]), colour, bevel=5)
    p.mark(smooth([(26, 60), (40, 52), (56, 56), (70, 52)], False), 3.5, dark(colour))
    p.mark(smooth([(44, 36), (54, 32), (62, 38)], False), 3.5, light(colour, .5))


def log(p, x, y, length, r, bark, wood, turn=0):
    with p.at(x, y, 1, turn):
        p.shape(arc(-length / 2, 0, r * .6, r, 90, 270) + arc(length / 2, 0, r * .6, r, -90, 90), bark, bevel=0)
        p.facet(rect(-length, -r, 2 * length, r * .6), light(bark))
        p.facet(rect(-length, r * .45, 2 * length, r), dark(bark))
        p.shape(arc(length / 2, 0, r * .6, r), wood, bevel=0)
        p.mark(arc(length / 2, 0, r * .28, r * .5), 1.8, dark(wood))


def oak_log(p):
    log(p, 40, 66, 48, 16, DARK_OAK, PALE_OAK, -8)
    log(p, 46, 34, 52, 17, DARK_OAK, PALE_OAK, -8)


def charcoal(p):
    log(p, 40, 74, 44, 12, COAL, "#77747F", 6)
    log(p, 54, 50, 44, 12, COAL, "#77747F", -24)
    log(p, 38, 28, 36, 12, COAL, "#77747F", 10)


def coke(p):
    for x, y, s, t in ((48, 32, 1.2, 10), (27, 63, 1.2, 60), (67, 63, 1.2, -20)):
        lump(p, x, y, s, "#85828A", t)
        for dx, dy in ((-9, -4), (1, -9), (4, 5), (-6, 8), (11, -1)):
            with p.at(x, y):
                p.facet(arc(dx, dy, 2.8), COAL)


def slag(p):
    """Dark clinker that still glows in the cracks."""
    p.shape([(8, 78), (14, 56), (28, 50), (34, 30), (50, 20), (62, 34), (76, 42), (88, 78), (52, 86)], "#6A5C5C", bevel=4)
    p.mark([(24, 74), (36, 60), (46, 64), (54, 44), (50, 32)], 4, FIRE)
    p.mark([(46, 64), (62, 72), (74, 62)], 4, FIRE)
    p.mark([(36, 60), (46, 64), (54, 44)], 1.6, FLAME)


def bowl(p, colour, fill, mound=0, specks=None):
    """A bowl of powder or paste."""
    top = 46
    p.shape(arc(48, top, 36, 10, 0, 180) + arc(48, top, 36, 10 + mound, 180, 360), fill, bevel=3)
    for x, y in ((36, 38), (50, 34), (60, 40), (44, 44), (28, 45), (68, 46)):
        if specks:
            p.facet(arc(x, y, 3), specks)
    p.shape(arc(48, top, 36, 10, 180, 0) + arc(48, top + 4, 36, 36, 0, 180), colour, bevel=4)
    p.shape(rect(34, 80, 28, 6), colour, bevel=2)


def sack(p, powder):
    """An open sack, full to the brim."""
    p.shape(smooth([(24, 34), (34, 18), (48, 12), (62, 18), (72, 34), (48, 44)]), powder, bevel=4)
    p.shape(smooth([(20, 34), (34, 40), (48, 42), (62, 40), (76, 34), (82, 60), (84, 82), (66, 88), (30, 88), (12, 82), (14, 60)], steps=6), "#B08D5C", bevel=5)
    p.path(smooth([(20, 35), (34, 41), (48, 43), (62, 41), (76, 35)], False), 7, "#C9A878")
    p.shape([(48, 54), (58, 65), (48, 76), (38, 65)], powder, bevel=0, line=0)


def straw_heap(p):
    p.shape(smooth([(8, 80), (22, 56), (48, 42), (74, 56), (88, 80), (48, 85)]), FLAX, bevel=4)
    for a, b in (((16, 60), (46, 40)), ((26, 78), (58, 50)), ((44, 26), (56, 60)), ((62, 36), (44, 70)), ((82, 58), (54, 72)), ((20, 72), (44, 74))):
        p.path([a, b], 3.5, light(FLAX, .3), bevel=0, line=2)


def shavings(p):
    """Sawdust with two curls of wood on top."""
    heap(p, PALE_OAK, DARK_OAK, 40)
    for x, y in ((36, 34), (62, 42)):
        p.path(arc(x, y, 11, 11, -20, 250), 5, light(PALE_OAK, .4), line=2.5)


def bale(p):
    p.box(10, 38, 58, 42, 16, FLAX)
    for x in (22, 34, 46, 58):
        p.mark([(x, 46), (x + 3, 74)], 1.6, dark(FLAX))
    for x in (26, 54):
        p.mark([(x + 16, 22), (x, 38), (x, 80)], 4, DARK_OAK)
    for a in ((74, 22), (86, 30)):
        p.path([(72, 42), a], 3, light(FLAX), line=2)


# ---------------------------------------------------------------- shapes: plants, hides
def leaf(p, x, y, length, turn, colour):
    with p.at(x, y, length / 30, turn):
        p.shape(smooth([(0, 0), (8, -7), (20, -7), (30, 0), (20, 7), (8, 7)]), colour, bevel=0)
        p.facet([(0, 0), (30, 0), (30, 12), (0, 12)], dark(colour, .25))


def flax(p):
    for x, top, lean in ((30, 26, -4), (66, 28, 4), (48, 18, 0)):
        p.path([(48 + lean, 86), (x, top)], 4, LEAF, line=2.5)
    leaf(p, 46, 66, 24, -150, LEAF)
    leaf(p, 50, 60, 24, -30, LEAF)
    for x, y in ((28, 28), (68, 30), (48, 18)):
        for a in range(0, 360, 72):
            with p.at(x, y, 1, a - 90):
                p.shape(arc(8, 0, 6, 5), "#6F95DB", bevel=1.5, line=2.5)
        p.disc(x, y, 4, FLAME, bevel=0, line=0)


def barley(p):
    for turn, x in ((-22, 34), (22, 62), (0, 48)):
        with p.at(x, 52, 1, turn):
            p.path([(0, 36), (0, 0)], 4, "#B78B3C", line=2.5)
            for y in (0, -9, -18, -27):
                for side in (-1, 1):
                    with p.at(side * 5, y, 1, side * 28):
                        p.shape(arc(0, 0, 5, 8), BRASS, bevel=2, line=2.5)
            p.shape(arc(0, -36, 4.5, 8), BRASS, bevel=2, line=2.5)
    p.path([(36, 72), (60, 72)], 6, RED)


def herb(p, colour=LEAF):
    p.path(smooth([(48, 88), (46, 60), (50, 20)], False), 4.5, dark(colour), line=2.5)
    for y, n in ((76, 30), (56, 32), (38, 28)):
        leaf(p, 48, y, n, -35, colour)
        leaf(p, 47, y, n, -145, colour)
    leaf(p, 50, 30, 26, -90, light(colour, .2))


def poppy(p):
    for x, y, s, lean in ((28, 42, .85, -8), (70, 46, .8, 10), (48, 28, 1.1, 0)):
        p.path(smooth([(48, 90), (x - lean / 2, 70), (x, y)], False), 4, LEAF, line=2.5)
        with p.at(x, y, s, lean):
            p.shape(smooth([(0, -14), (12, -8), (13, 4), (0, 15), (-13, 4), (-12, -8)]), "#B9A56C", bevel=3)
            p.shape([(-11, -12), (-13, -19), (-5, -16), (0, -21), (5, -16), (13, -19), (11, -12)], "#8E7748", bevel=1, line=2.5)
            p.mark([(0, -10), (0, 12)], 2, dark("#B9A56C"))


PELT = [(48, 14), (58, 18), (78, 10), (84, 22), (72, 34), (74, 56), (88, 72), (78, 84), (62, 74), (48, 86),
        (34, 74), (18, 84), (8, 72), (22, 56), (24, 34), (12, 22), (18, 10), (38, 18)]


def hide(p):
    """A raw hide with hair and spots."""
    p.shape(smooth(PELT, steps=4), HIDE, bevel=3)
    for x, y, r in ((38, 36, 8), (58, 48, 10), (40, 62, 6)):
        p.facet(smooth([(x - r, y), (x, y - r * .7), (x + r, y - 2), (x + r * .5, y + r)]), "#8A5A40")


def leather(p):
    """A finished skin, rolled up at the top; the legs still hang down."""
    p.shape(smooth([(22, 40), (74, 40), (76, 56), (90, 72), (82, 86), (64, 76), (48, 87), (32, 76), (14, 86), (6, 72), (20, 56)], steps=5), LEATHER, bevel=4)
    for x in (30, 40, 50, 60):
        p.mark([(x, 66), (x + 5, 66)], 2.5, light(LEATHER, .6))
    p.shape(arc(16, 28, 7, 15, 90, 270) + arc(80, 28, 7, 15, -90, 90), LEATHER, bevel=4)
    p.shape(arc(80, 28, 7, 15), light(LEATHER, .3), bevel=0)
    p.mark(arc(80, 28, 3, 8), 2.2, dark(LEATHER))


def bark(p):
    for x, y, t in ((36, 56, -12), (62, 46, 14)):
        with p.at(x, y, 1, t):
            p.shape([(-13, -32), (-4, -36), (8, -32), (13, -28), (11, 28), (4, 36), (-8, 33), (-14, 28)], DARK_OAK, bevel=0)
            p.facet(rect(3, -40, 14, 80), light("#B9804F", .15))
            for y1 in (-20, -4, 12):
                p.mark([(-9, y1), (-7, y1 + 12)], 2.5, dark(DARK_OAK))
                p.mark([(-2, y1 + 6), (-1, y1 + 16)], 2.5, light(DARK_OAK, .25))


# ---------------------------------------------------------------- shapes: bars, blocks, boards
def ingot(p, x, y, colour, w=44):
    """One cast bar seen from its end corner; x, y is the lower left corner."""
    p.shape([(x, y), (x + 6, y - 18), (x + 18, y - 28), (x + w + 10, y - 28), (x + w + 16, y - 12), (x + w, y)], colour, bevel=0)
    p.facet([(x + 6, y - 18), (x + 18, y - 28), (x + w + 10, y - 28), (x + w - 6, y - 18)], light(colour, .45))
    p.facet([(x + w - 6, y - 18), (x + w + 10, y - 28), (x + w + 16, y - 12), (x + w, y)], dark(colour))


def bar_pile(p, colour):
    ingot(p, 6, 82, colour, 30)
    ingot(p, 44, 82, colour, 30)
    ingot(p, 25, 54, colour, 30)


def bar_pair(p, colour):
    ingot(p, 8, 84, colour, 60)
    ingot(p, 14, 54, colour, 54)


def bar_big(p, colour):
    with p.at(-20, -26, 1.38):
        ingot(p, 19, 76, colour, 46)


def bar_long(p, colour, count, tie=None):
    """Forged bars in a bundle, slanted."""
    for i in range(count):
        with p.at(48, 48 + (i - (count - 1) / 2) * 20, 1, -24):
            p.box(-38, -4, 66, 11, 7, colour)
    if tie:
        with p.at(48, 48, 1, -24):
            p.path([(-6, -34), (6, 32)], 6, tie)


def pig_iron(p):
    """A rough casting: a runner with short pigs on both sides."""
    p.shape([(40, 8), (56, 8), (57, 18), (86, 15), (88, 31), (57, 33), (57, 41), (88, 39), (87, 55), (57, 56), (57, 64), (86, 63), (87, 79), (57, 79),
             (56, 88), (40, 88), (39, 80), (9, 82), (8, 66), (39, 65), (39, 57), (8, 58), (9, 42), (39, 42), (39, 34), (10, 34), (8, 18), (39, 18)],
            "#77706F", bevel=3.5)
    for x, y in ((22, 26), (72, 24), (48, 36), (24, 50), (74, 47), (48, 62), (23, 74), (72, 71)):
        p.facet(arc(x, y, 3), dark("#77706F"))


def lead_bar(p):
    """Lead is poured into round-backed pigs."""
    for x, y in ((14, 58), (22, 84)):
        p.shape([(x, y)] + arc(x + 10, y - 12, 10, 15, 180, 270) + arc(x + 50, y - 12, 12, 15, 270, 360) + [(x + 60, y)], LEAD, bevel=5)
        p.shape(arc(x + 31, y - 14, 7, 5), dark(LEAD, .2), bevel=0, line=0)


def slag_block(p):
    p.box(12, 34, 54, 48, 18, "#857672")
    for x, y, r in ((24, 48, 5), (48, 60, 6), (30, 68, 4), (54, 42, 3)):
        p.facet(arc(x, y, r), FIRE if r > 4 else "#52484A")


def planks(p):
    for x, y in ((10, 82), (16, 64), (8, 46)):
        p.box(x, y - 12, 62, 12, 10, PALE_OAK)
        p.mark([(x + 6, y - 6), (x + 40, y - 6)], 1.6, dark(PALE_OAK))
    p.facet(arc(56, 40, 3), dark(PALE_OAK))


def beam(p):
    with p.at(48, 48, 1, -34):
        p.shape([(-42, -10), (-34, -18), (42, -18), (42, 6), (34, 14), (-42, 14)], OAK, bevel=0)
        p.facet([(-42, -10), (-34, -18), (42, -18), (34, -10)], light(OAK))
        p.facet([(34, -10), (42, -18), (42, 6), (34, 14)], dark(OAK))
        p.mark([(-32, 0), (10, 0)], 2, dark(OAK))
        p.mark([(-10, 7), (24, 7)], 2, dark(OAK))


def pegs(p):
    for x, t in ((34, -18), (62, 14)):
        with p.at(x, 50, 1, t):
            p.shape([(-9, -32), (9, -32), (8, 22), (0, 36), (-8, 22)], PALE_OAK, bevel=4)
            p.shape(arc(0, -32, 9, 5), light(PALE_OAK), bevel=0)


def bricks(p, colour):
    p.box(8, 62, 32, 18, 9, colour)
    p.box(48, 62, 32, 18, 9, colour)
    p.box(27, 34, 34, 18, 9, colour)


def clay_block(p):
    """One soft block with a thumb print."""
    p.box(8, 42, 62, 34, 16, WET_CLAY)
    p.facet(arc(42, 34, 13, 4.5), dark(WET_CLAY))
    p.mark(smooth([(16, 62), (36, 58), (60, 64)], False), 3, dark(WET_CLAY, .2))


def cut_stone(p):
    p.box(10, 32, 54, 50, 20, PALE_STONE)
    p.mark(rect(18, 40, 38, 34) + [(18, 40)], 2.5, dark(PALE_STONE, .25))


def courses(p):
    """Foundation: wide stones in two rows on mortar."""
    p.box(4, 60, 26, 20, 8, STONE)
    p.box(32, 60, 26, 20, 8, STONE)
    p.box(60, 60, 24, 20, 8, STONE)
    p.box(10, 36, 34, 18, 8, PALE_STONE)
    p.box(47, 36, 32, 18, 8, PALE_STONE)


def brick_panel(p):
    p.shape(rect(10, 14, 76, 70), OAK, bevel=3)
    p.shape(rect(19, 23, 58, 52), LINEN, bevel=0)
    for row in range(4):
        for col in range(-1, 3):
            x = 21 + col * 21 + (10 if row % 2 else 0)
            left, right = max(x, 20), min(x + 18, 76)
            if right - left > 4:
                p.shape(rect(left, 25 + row * 12.7, right - left, 10), BRICK, bevel=1.6, line=0)


def roof_tiles(p):
    for y in (64, 42, 20):
        for x in ((14, 38, 62) if y != 42 else (2, 26, 50, 74)):
            left, right = max(x, 8), min(x + 22, 88)
            p.shape([(left, y - 8), (right, y - 8), (right, y + 10)] + arc((left + right) / 2, y + 10, (right - left) / 2, 11, 0, 180), "#4F9A78", bevel=3)


def plate(p, colour, rivets=True):
    """Two flat sheets lying on each other."""
    for y in (62, 42):
        p.shape([(6, y), (40, y - 20), (90, y - 6), (90, y), (56, y + 20), (6, y + 6)], colour, bevel=0)
        p.facet([(6, y), (40, y - 20), (90, y - 6), (56, y + 14)], light(colour))
        p.facet([(56, y + 14), (90, y - 6), (90, y + 20), (56, y + 20)], dark(colour))
    if rivets:
        for x, y in ((18, 42), (40, 28), (78, 37), (56, 50)):
            p.facet(arc(x, y, 3.2, 2.4), dark(colour, .5))


def foil(p, colour, thick=7):
    """A thin sheet that rolls up at one end."""
    p.shape([(30, 24), (88, 34), (74, 80), (14, 66)], colour, bevel=3)
    p.facet([(46, 27), (56, 29), (38, 72), (28, 69)], light(colour, .5))
    p.path([(28, 24), (13, 66)], thick * 2, colour)
    p.shape(arc(12.5, 67, thick, thick * .8), dark(colour, .4), bevel=0, line=2)


# ---------------------------------------------------------------- shapes: smith's work
def nail(p, x, y, turn, colour):
    with p.at(x, y, 1, turn):
        p.shape([(-5, -28), (5, -28), (4, 22), (0, 36), (-4, 22)], colour, bevel=2.5)
        p.shape([(-13, -34), (0, -39), (13, -34), (11, -27), (-11, -27)], colour, bevel=3)


def nails(p):
    nail(p, 32, 50, 16, IRON)
    nail(p, 64, 50, -14, IRON)


def strap(p):
    """A flat iron band, bent, with nail holes."""
    p.path(smooth([(12, 74), (30, 78), (44, 62), (52, 36), (68, 22), (86, 28)], False), 16, IRON, bevel=3.5)
    for x, y in ((20, 76), (46, 56), (76, 23)):
        p.disc(x, y, 3.6, LINE, bevel=0, line=0)


def axle(p, colour, r=6, hub=11, flange=False):
    """A straight rod; collars near the ends, or wide flanges."""
    with p.at(48, 48, 1, -40):
        p.path([(-42, 0), (42, 0)], r * 2, colour)
        for x in (-28, 28) if not flange else (-38, 38, 0):
            w = 5 if not flange else 6
            p.shape(rect(x - w, -hub, 2 * w, 2 * hub), dark(colour, .12) if not flange else BRONZE, bevel=3)


def fitting(p):
    p.shape([(12, 12), (34, 12), (34, 58), (82, 58), (82, 80), (12, 80)], IRON, bevel=4)
    for x, y in ((23, 24), (23, 46), (50, 69), (70, 69), (23, 69)):
        p.disc(x, y, 4, LINE, bevel=0, line=0)
    p.shape([(48, 14), (84, 14), (84, 44), (70, 44), (70, 28), (48, 28)], dark(IRON, .15), bevel=3)
    p.disc(77, 21, 3, LINE, bevel=0, line=0)


def chain(p, colour=IRON):
    for i, (x, y) in enumerate(((24, 74), (40, 56), (56, 38), (72, 20))):
        with p.at(x, y, 1, -48):
            if i % 2:
                p.path([(-13, 0), (13, 0)], 8, colour)
            else:
                p.shape(arc(-7, 0, 11, 11, 90, 270) + arc(7, 0, 11, 11, -90, 90), colour,
                        holes=[arc(-7, 0, 4, 4, 90, 270) + arc(7, 0, 4, 4, -90, 90)], bevel=2.5)


def ring(p, x, y, r, hole, colour, **more):
    p.shape(arc(x, y, r), colour, holes=[arc(x, y, hole)], **more)


def bearing(p):
    ring(p, 52, 44, 36, 18, dark(BRONZE, .25), bevel=0)
    ring(p, 44, 50, 36, 18, BRONZE, bevel=5)
    ring(p, 44, 50, 27, 25, dark(BRONZE, .4), bevel=0, line=0)


# ---------------------------------------------------------------- shapes: wheels and gears
def gear(p, x, y, r, teeth, colour, hub=None, spokes=0, turn=0, axis=LINE):
    points = []
    for i in range(teeth):
        for share, radius in ((-.30, .80), (-.20, 1), (.20, 1), (.30, .80)):
            a = math.radians(turn + (i + share) * 360 / teeth)
            points.append((x + r * radius * math.cos(a), y + r * radius * math.sin(a)))
    holes = []
    if spokes:
        for i in range(spokes):
            a, half = turn + i * 360 / spokes, 180 / spokes - 13
            holes.append(arc(x, y, r * .60, None, a - half, a + half, 10) + arc(x, y, r * .32, None, a + half, a - half, 6))
    p.shape(points, colour, holes=holes, bevel=max(2, r * .09), line=3 if r > 14 else 2.5)
    if hub:
        p.disc(x, y, r * .28, hub, bevel=2, line=2)
    p.disc(x, y, r * .13, axis, bevel=0, line=0)


def one_gear(p, colour, teeth, hub, spokes=0):
    gear(p, 48, 48, 41, teeth, colour, hub, spokes)


def gear_pair(p):
    gear(p, 32, 60, 28, 9, STEEL, BRONZE)
    gear(p, 67, 31, 25, 8, BRONZE, STEEL, turn=10)


def gear_shaft(p):
    p.path([(8, 78), (88, 18)], 11, IRON)
    gear(p, 48, 48, 32, 9, OAK, PALE_OAK)
    p.path([(48, 48), (88, 18)], 11, IRON)


def spoked(p, x, y, r, rim, wood, spokes=8, turn=0):
    for i in range(spokes):
        a = math.radians(turn + i * 360 / spokes)
        p.path([(x, y), (x + r * .85 * math.cos(a), y + r * .85 * math.sin(a))], max(r * .1, 2), wood, line=2)
    ring(p, x, y, r, r * .76, wood, bevel=r * .06, line=2.5)
    ring(p, x, y, r, r * .91, rim, bevel=0, line=0)
    p.disc(x, y, r * .22, rim, bevel=r * .07, line=2)


def one_wheel(p):
    spoked(p, 48, 48, 41, IRON, OAK, 8, 22)


def pulley(p):
    p.path([(26, 90), (26, 44)], 6, FLAX)
    p.path([(70, 78), (70, 44)], 6, FLAX)
    p.path(arc(48, 14, 8, 8, 100, 400), 5, IRON)
    p.disc(48, 48, 26, OAK, bevel=4)
    ring(p, 48, 48, 21, 18, dark(OAK), bevel=0, line=0)
    p.shape([(39, 20), (57, 20), (55, 60), (48, 66), (41, 60)], IRON, bevel=3)
    p.disc(48, 48, 4, LINE, bevel=0, line=0)


def roller(p):
    with p.at(48, 48, 1, -20):
        p.path([(-42, 0), (42, 0)], 9, IRON)
        p.shape(arc(-26, 0, 9, 20, 90, 270) + arc(26, 0, 9, 20, -90, 90), OAK, bevel=0)
        p.facet(rect(-40, -20, 80, 11), light(OAK))
        p.facet(rect(-40, 9, 80, 12), dark(OAK))
        p.shape(arc(26, 0, 9, 20), PALE_OAK, bevel=0)
        p.path([(27, 0), (42, 0)], 9, IRON)


def windlass(p):
    for x in (18, 70):
        p.path([(x - 8, 84), (x, 34), (x + 8, 84)], 6, OAK)
    p.path([(8, 34), (86, 34)], 6, IRON)
    p.shape(rect(26, 22, 36, 24), PALE_OAK, bevel=4)
    for x in (34, 41, 48, 55):
        p.path([(x, 21), (x - 2, 47)], 4, FLAX, bevel=0, line=1)
    p.path([(44, 46), (44, 66)], 4, FLAX, line=2)
    p.shape([(35, 66), (53, 66), (51, 84), (37, 84)], DARK_OAK, bevel=3)
    p.path([(86, 34), (86, 16), (92, 16)], 5, IRON, line=2.5)


# ---------------------------------------------------------------- shapes: frames and building parts
def frame(p, colour, brace=None, corner=None):
    """A square frame; brace = cross timbers, corner = metal corners, else pegs."""
    if brace:
        p.path([(20, 76), (76, 20)], 9, brace)
        p.path([(20, 20), (76, 76)], 9, brace)
    for x in (18, 78):
        p.shape(rect(x - 7, 10, 14, 76), colour, bevel=3)
    for y in (20, 76):
        p.shape(rect(6, y - 7, 84, 14), light(colour, .08), bevel=3)
    for x in (18, 78):
        for y in (20, 76):
            if corner:
                p.shape(rect(x - 9, y - 9, 18, 18), corner, bevel=3, line=2)
            p.disc(x, y, 3, DARK_OAK if not corner else LINE, bevel=0, line=1 if not corner else 0)


def timber_frame(p):
    frame(p, OAK)


def braced_frame(p):
    p.path([(22, 74), (74, 22)], 11, PALE_OAK)
    frame(p, OAK, None, IRON)


def steel_frame(p):
    """Tall: stone foot, steel posts, crossed chain."""
    for a, b in (((26, 26), (70, 66)), ((70, 26), (26, 66))):
        p.path([a, b], 5, IRON, line=2.5)
    p.shape(rect(8, 72, 80, 16), STONE, bevel=3)
    for x in (22, 74):
        p.shape(rect(x - 7, 16, 14, 58), STEEL, bevel=3.5)
    p.shape(rect(8, 8, 80, 14), OAK, bevel=3)
    for x in (22, 74):
        p.shape(rect(x - 9, 6, 18, 18), STEEL, bevel=3, line=2)
    p.disc(48, 46, 8, BRONZE, bevel=2.5)


def truss(p):
    p.path([(26, 72), (48, 48), (70, 72)], 7, OAK, line=2.5)
    p.path([(48, 24), (48, 74)], 8, OAK)
    p.path([(8, 74), (88, 74)], 10, OAK)
    p.path([(6, 70), (48, 22), (90, 70)], 12, LEAD)
    p.shape(rect(41, 68, 14, 13), IRON, bevel=3, line=2)


def vault_rib(p):
    """A pointed arch of cut stones."""
    left, right = arc(82, 84, 72, 72, 180, 236, 5), arc(82, 84, 50, 56, 180, 230, 5)
    for side in (1, -1):
        for i in range(5):
            block = [left[i], left[i + 1], right[i + 1], right[i]]
            p.shape([(48 + side * (x - 48), y) for x, y in block], PALE_STONE if i % 2 else STONE, bevel=2.5)
    p.shape([(38, 26), (48, 12), (58, 26), (54, 42), (42, 42)], light(PALE_STONE, .2), bevel=3)


def hoist(p):
    """Three legs, a pulley and a hanging stone."""
    for x in (14, 82):
        p.path([(48, 12), (x, 88)], 7, OAK)
    p.path([(27, 60), (30, 60)], 5, DARK_OAK, line=2)
    p.path([(48, 24), (48, 56)], 4, FLAX, line=2)
    p.path([(50, 24), (24, 62)], 3, FLAX, line=2)
    p.disc(48, 22, 10, IRON, bevel=3)
    p.disc(48, 22, 3, LINE, bevel=0, line=0)
    p.path([(36, 66), (48, 54), (60, 66)], 3, FLAX, line=2)
    p.shape(rect(33, 64, 30, 20), PALE_STONE, bevel=4)


def tower_crane(p):
    p.shape([(28, 88), (32, 52), (56, 52), (60, 88)], STONE, bevel=4)
    p.shape([(39, 88), (39, 74), (44, 68), (49, 74), (49, 88)], LINE, bevel=0, line=0)
    p.shape(rect(26, 44, 36, 10), OAK, bevel=3)
    p.path([(44, 46), (44, 16)], 8, OAK)
    p.path([(44, 40), (64, 20)], 5, OAK, line=2.5)
    p.path([(10, 22), (86, 14)], 8, OAK)
    p.shape(rect(6, 18, 14, 16), IRON, bevel=3)
    p.path([(82, 16), (82, 50)], 3, FLAX, line=2)
    p.shape(rect(73, 50, 18, 14), CLAY, bevel=3)


# ---------------------------------------------------------------- shapes: thread, cloth, paper
def spool(p, colour):
    p.shape(rect(28, 24, 40, 50), colour, bevel=5)
    for y in (32, 40, 48, 56, 64):
        p.mark([(26, y + 2), (70, y - 3)], 2.2, dark(colour, .25))
    for y in (16, 80):
        p.shape(arc(28, y, 8, 7, 90, 270) + arc(68, y, 8, 7, -90, 90), OAK, bevel=3)
    p.path(smooth([(66, 66), (80, 60), (84, 72), (90, 64)], False), 3, colour, bevel=0, line=2)


def hank(p, colour):
    """Combed fibre: a loop at the top, tied, and a long loose tail."""
    p.shape(smooth([(48, 6), (64, 14), (58, 32), (72, 54), (78, 88), (66, 82), (58, 90), (48, 83), (38, 90), (30, 82), (18, 88), (24, 54), (38, 32), (32, 14)]), colour, bevel=4)
    for x in (32, 42, 54, 64):
        p.mark(smooth([(48 + (x - 48) * .3, 38), (48 + (x - 48) * .8, 58), (x, 80)], False), 2.2, dark(colour, .3))
    p.shape(arc(48, 18, 5, 6), LINE, bevel=0, line=0)
    p.path([(38, 33), (58, 33)], 8, RED)


def rope_coil(p, colour):
    p.path(smooth([(70, 66), (84, 74), (82, 88)], False), 9, colour)
    for r in (34, 21):
        ring(p, 46, 46, r, r - 11, colour, bevel=3)
        for a in range(0, 360, 24 if r > 30 else 36):
            t = math.radians(a)
            p.mark([(46 + (r - 9) * math.cos(t), 46 + (r - 9) * math.sin(t)),
                    (46 + (r - 2) * math.cos(t + .25), 46 + (r - 2) * math.sin(t + .25))], 2, dark(colour, .4))


def cloth(p, colour, trim=None):
    """A bolt of cloth, partly unrolled."""
    p.shape(smooth([(24, 40), (74, 40), (80, 60), (76, 84), (56, 80), (40, 86), (22, 80), (18, 60)], steps=4), colour, bevel=3)
    for x in (36, 56):
        p.mark(smooth([(x, 46), (x + 3, 62), (x - 1, 78)], False), 2.5, dark(colour, .22))
    if trim:
        p.mark([(16, 72), (82, 72)], 4, trim)
    p.shape(arc(16, 30, 7, 15, 90, 270) + arc(78, 30, 7, 15, -90, 90), colour, bevel=4)
    p.shape(arc(78, 30, 7, 15), light(colour, .4), bevel=0)
    p.mark(arc(78, 30, 3, 8), 2, dark(colour))


def belting(p, colour, stitch, weave=False):
    """A thick band, coiled, with its end lying out."""
    p.path([(44, 80), (90, 80)], 14, colour, bevel=3)
    p.disc(40, 48, 38, colour, bevel=5)
    for r in (28, 18, 8):
        ring(p, 40, 48, r + 1.4, r - 1.4, dark(colour, .55), bevel=0, line=0)
    if weave:
        for a in range(0, 360, 20):
            t = math.radians(a)
            p.path([(40 + 31.5 * math.cos(t), 48 + 31.5 * math.sin(t)), (40 + 35 * math.cos(t), 48 + 35 * math.sin(t))], 3.5, stitch, bevel=0, line=0)
    for x in (54, 64, 74, 84):
        p.path([(x, 80), (x + (0 if weave else 4), 80)], 4 if weave else 2.4, stitch, bevel=0, line=0)


def bandage(p, colour, steam=False):
    if steam:
        for x in (26, 44, 62):
            p.path(smooth([(x, 28), (x - 5, 20), (x + 4, 14), (x, 6)], False), 4, "#BFE3EA", bevel=0, line=2)
    top = 14 if steam else 0
    p.shape([(38, 82), (38, 66), (88, 66), (92, 74), (88, 82)], colour, bevel=3)
    p.disc(38, 48 + top * .6, 34 - top * .4, colour, bevel=5)
    cy = 48 + top * .6
    for r in (22, 11) if not steam else (18, 9):
        ring(p, 38, cy, r + 1.3, r - 1.3, dark(colour, .35), bevel=0, line=0)
    p.shape(heart_shape(76, 40 if not steam else 47, 14), RED, bevel=2.5)  # no red cross: that emblem is protected


def splint(p):
    with p.at(48, 48, 1, 24):
        for x in (-12, 12):
            p.shape(arc(x, -30, 10, 10, 180, 360) + arc(x, 30, 10, 10, 0, 180), PALE_OAK, bevel=3.5)
        for y in (-17, 17):
            p.shape(rect(-27, y - 8, 54, 16), LINEN, bevel=3)
            p.mark([(-26, y + 2), (26, y - 2)], 2, dark(LINEN, .3))


def tourniquet(p):
    p.shape(arc(48, 60, 38, 26), LEATHER, holes=[arc(48, 58, 27, 14)], bevel=4)
    p.path([(48, 46), (48, 28)], 10, LEATHER)
    p.path([(18, 34), (78, 16)], 9, PALE_OAK)
    p.path([(42, 26), (55, 24)], 7, RED, line=2)


def paper(p):
    p.shape([(24, 16), (76, 10), (84, 76), (32, 84)], dark(CREAM, .12), bevel=0)
    p.shape([(14, 20), (62, 14), (74, 26), (80, 78), (22, 86)], CREAM, bevel=2)
    p.shape([(62, 14), (74, 26), (63, 28)], dark(CREAM, .2), bevel=0, line=2)
    for y in (40, 52, 64):
        p.path([(28, y + 1), (64, y - 4)], 2.6, "#A58E6A", bevel=0, line=0)


def pane(p):
    p.shape([(16, 16), (80, 10), (80, 80), (16, 86)], GLASS, bevel=4)
    p.facet([(30, 10), (46, 8), (16, 60), (16, 34)], WHITE)
    p.facet([(66, 8), (74, 8), (34, 90), (26, 90)], WHITE)
    for x, y, r in ((62, 58, 4), (68, 36, 2.6), (54, 74, 2.6)):
        p.disc(x, y, r, light(GLASS, .7), bevel=0, line=1)


# ---------------------------------------------------------------- shapes: liquids and vessels
def drop_shape(x, y, r):
    return smooth([(x, y - 1.75 * r), (x + .5 * r, y - .8 * r), (x + r, y + .1 * r), (x + .7 * r, y + .8 * r), (x, y + 1.08 * r),
                   (x - .7 * r, y + .8 * r), (x - r, y + .1 * r), (x - .5 * r, y - .8 * r)])


def drop(p, x, y, r, colour, **more):
    p.shape(drop_shape(x, y, r), colour, bevel=r * .14, **more)
    p.facet(arc(x - r * .42, y + r * .05, r * .17, r * .33), light(colour, .65))


def liquid(p, colour, sign=None):
    """A large drop; the sign inside tells liquids apart without colour."""
    drop(p, 48, 56, 30, colour)
    tone = light(colour, .5)
    if sign == "wave":
        for y in (60, 72):
            p.mark(smooth([(30, y), (39, y - 5), (48, y), (57, y + 5), (68, y)], False), 4, tone)
    elif sign == "leaf":
        leaf(p, 42, 74, 30, -50, "#D9A55A")
    elif sign == "specks":
        for x, y, r in ((48, 52, 4), (60, 62, 5), (44, 70, 5), (56, 76, 3), (50, 36, 3)):
            p.facet(arc(x, y, r), dark(colour, .5))
    elif sign == "fibres":
        for a, b, c in (((40, 52), (50, 46), (58, 54)), ((36, 68), (48, 74), (58, 68)), ((52, 62), (62, 60), (68, 66)), ((46, 38), (50, 34), (54, 40))):
            p.mark(smooth([a, b, c], False), 3, dark(colour, .35))


def tar(p):
    """Tar runs down slowly in thick strings."""
    p.shape(smooth([(8, 14), (48, 10), (88, 14), (88, 32), (80, 40), (78, 60), (70, 64), (64, 56), (62, 40), (54, 42), (54, 72), (45, 80), (36, 72),
                    (36, 44), (28, 42), (26, 52), (18, 56), (12, 48), (10, 32)]), PITCH, bevel=4)
    p.mark([(18, 22), (50, 19)], 4, light(PITCH, .6))
    p.mark([(43, 50), (43, 66)], 4, light(PITCH, .5))
    drop(p, 72, 82, 7, PITCH, line=2.5)


def pitch(p):
    """A cake of hard pitch, broken at one corner."""
    p.shape([(10, 56), (30, 34), (66, 30), (86, 46), (84, 66), (58, 82), (24, 78), (10, 68)], PITCH, bevel=0)
    p.facet([(10, 56), (30, 34), (66, 30), (86, 46), (56, 60)], light(PITCH, .3))
    p.facet([(56, 60), (86, 46), (84, 66), (58, 82)], dark(PITCH, .4))
    p.facet([(28, 48), (36, 40), (54, 38), (44, 46)], light(PITCH, .75))
    lump(p, 76, 76, .7, PITCH, 20)


def barrel(p, mark=None, sign=None):
    """An oak barrel; mark = colour of the drop on its front."""
    side = [(18, 14), (78, 14), (88, 48), (78, 84), (18, 84), (8, 48)]
    p.shape(side[:2] + smooth([(78, 14), (86, 32), (88, 49), (86, 66), (78, 84)], False) + smooth([(18, 84), (10, 66), (8, 49), (10, 32), (18, 14)], False), OAK, bevel=5)
    for x, bend in ((32, -4), (48, 0), (64, 4)):
        p.mark(smooth([(x, 14), (x + bend, 49), (x, 84)], False), 2, dark(OAK, .5))
    for y, half in ((26, 36), (72, 36)):
        p.shape([(48 - half, y - 5), (48 + half, y - 5), (48 + half + 1, y + 5), (48 - half - 1, y + 5)], IRON if not mark else dark(IRON, .1), bevel=2, line=2)
    if mark:
        p.disc(48, 50, 24, CREAM, bevel=0)
        drop(p, 48, 54, 13, mark, line=2)
        if sign == "leaf":
            leaf(p, 45, 63, 15, -60, "#E0B068")
        if sign == "wave":
            p.path(smooth([(40, 58), (45, 55), (51, 59), (56, 56)], False), 2.6, light(mark, .6), bevel=0, line=0)
    else:
        p.disc(48, 49, 5, DARK_OAK, bevel=0, line=2.5)


def stave(p):
    for x in (26, 50, 74):
        bow = smooth([(x - 2, 10), (x - 11, 48), (x - 2, 86)], False)
        p.shape(bow + [(px + 14, py) for px, py in reversed(bow)], PALE_OAK if x != 50 else OAK, bevel=3.5)


def jar(p, fill=None):
    glass = "#BFDDDC"
    p.shape(smooth([(26, 28), (70, 28), (80, 42), (80, 74), (70, 86), (26, 86), (16, 74), (16, 42)], steps=4), glass, bevel=4)
    if fill:
        p.shape(smooth([(24, 48), (72, 48), (74, 72), (66, 80), (30, 80), (22, 72)], steps=4), fill, bevel=3, line=0)
        p.shape(smooth([(20, 14), (76, 14), (82, 34), (66, 30), (48, 35), (30, 30), (14, 34)], steps=4), LINEN, bevel=3)
        p.path([(24, 27), (72, 27)], 4, RED, bevel=0, line=2)
        leaf(p, 36, 72, 26, -35, light(HERB, .5))
    else:
        p.shape(arc(48, 22, 28, 8), light(glass, .5), holes=[arc(48, 22, 20, 4)], bevel=0)
        p.path([(28, 46), (28, 70)], 6, WHITE, bevel=0, line=0)


def grease_pot(p):
    p.shape(smooth([(18, 42), (24, 22), (40, 26), (52, 12), (66, 24), (78, 42)]), "#E0C15A", bevel=4)
    p.shape([(14, 40), (82, 40), (76, 84), (20, 84)], DARK_OAK, bevel=4)
    p.mark([(14, 52), (82, 52)], 5, IRON)
    p.mark([(18, 74), (80, 74)], 5, IRON)
    p.path([(58, 34), (84, 10)], 7, PALE_OAK)
    drop(p, 32, 50, 7, "#E0C15A", line=2)


def mortar_and_pestle(p):
    p.path([(54, 40), (78, 10)], 11, PALE_STONE)
    p.shape(smooth([(16, 44), (32, 32), (50, 36), (66, 32), (80, 44), (48, 54)]), HERB, bevel=3)
    p.shape([(12, 44), (84, 44), (74, 72), (60, 78), (66, 87), (30, 87), (36, 78), (22, 72)], STONE, bevel=4)
    leaf(p, 26, 38, 24, -115, LEAF)


def lime_mortar(p):
    """A board with mortar and a trowel in it."""
    p.box(6, 72, 72, 8, 12, OAK)
    p.shape(smooth([(14, 70), (22, 52), (40, 44), (58, 50), (74, 68), (44, 74)]), PALE_STONE, bevel=5)
    p.shape([(38, 56), (62, 30), (76, 44), (50, 62)], STEEL, bevel=3)
    p.path([(69, 36), (76, 28)], 4, IRON, line=2.5)
    p.path([(77, 27), (87, 14)], 9, OAK)


# ---------------------------------------------------------------- shapes: assemblies
def bellows(p, turn=0):
    with p.at(48, 48, 1, -30 + turn):
        p.path([(26, 2), (44, 2)], 8, IRON)
        p.shape(smooth([(28, -4), (6, -26), (-24, -24), (-32, 0), (-24, 26), (6, 28), (28, 8)], steps=5), LEATHER, bevel=0)
        for r in (.45, .75):
            p.mark([(-32, -24 * r + 2), (28, 0)], 2.5, dark(LEATHER, .45))
            p.mark([(-32, 24 * r + 2), (28, 4)], 2.5, dark(LEATHER, .45))
        p.shape([(30, 0), (4, -32), (-28, -30), (-44, -26), (-44, -18), (-28, -18), (4, -16)], OAK, bevel=3)
        p.shape([(30, 4), (4, 34), (-28, 34), (-44, 30), (-44, 22), (-28, 22), (4, 20)], OAK, bevel=3)


def gearbox(p):
    p.box(8, 28, 62, 54, 15, OAK)
    p.shape(rect(15, 35, 48, 40), LINE, bevel=0, line=0)
    gear(p, 31, 58, 15, 8, BRONZE)
    gear(p, 51, 48, 12, 7, STEEL, turn=14)
    p.path([(78, 50), (92, 50)], 9, IRON)
    for x, y in ((12, 32), (66, 32), (12, 78), (66, 78)):
        p.disc(x, y, 2.6, BRASS, bevel=0, line=1)


def cart_body(p, x, y, colour=PALE_OAK, wheels=(20, 60)):
    p.shape([(x - 4, y - 18), (x + 82, y - 18), (x + 78, y), (x, y)], colour, bevel=3)
    p.mark([(x, y - 9), (x + 80, y - 9)], 2, dark(colour))
    for wx in wheels:
        spoked(p, x + wx, y + 8, 15, IRON, OAK, 6)


def goods_cart(p):
    for x in (20, 48, 76):
        p.path([(x, 60), (x, 34)], 5, OAK, line=2.5)
    p.path([(12, 36), (84, 36)], 6, OAK, line=2.5)
    p.path([(80, 62), (93, 74)], 5, OAK, line=2.5)
    cart_body(p, 8, 64)


def geared_heart(p):
    gear(p, 48, 48, 42, 11, BRASS)
    p.shape(heart_shape(48, 50, 24), RED, bevel=4)


def heart_shape(x, y, r):
    side = [(0, -.45), (.35, -.85), (.8, -.85), (1.05, -.4), (.9, .1), (.45, .65), (0, 1.05)]
    right = smooth(side, False)
    return [(x + r * a, y + r * b) for a, b in right] + [(x - r * a, y + r * b) for a, b in reversed(right)]


# ---------------------------------------------------------------- shapes: machine parts (on a plate)
def flame(p, x, y, r, **more):
    p.shape(smooth([(x, y - 1.7 * r), (x + .55 * r, y - .7 * r), (x + .95 * r, y - .9 * r), (x + r, y + .3 * r), (x + .4 * r, y + r), (x - .4 * r, y + r),
                    (x - r, y + .3 * r), (x - .7 * r, y - .6 * r), (x - .3 * r, y - .4 * r)]), FIRE, bevel=0, **more)
    p.facet(smooth([(x, y - .7 * r), (x + .5 * r, y + .2 * r), (x + .2 * r, y + r), (x - .3 * r, y + r), (x - .5 * r, y + .2 * r)]), FLAME)


def gust(p, points, colour=WHITE):
    """A curl of air with an arrow head."""
    p.path(smooth(points, False), 4.5, colour, bevel=0, line=2.5)
    (ax, ay), (bx, by) = points[-2:]
    with p.at(bx, by, 1, math.degrees(math.atan2(by - ay, bx - ax))):
        p.shape([(-1, -8), (11, 0), (-1, 8)], colour, bevel=0, line=2.5)
        p.path([(-5, 0), (2, 0)], 4.5, colour, bevel=0, line=0)


def on_plate(p, draw, *args):
    p.disc(48, 48, 43, BRASS, bevel=0)
    p.disc(48, 48, 38, DISC, bevel=0, line=1)
    draw(p, *args)


def broad_cutter(p):
    p.path([(26, 86), (60, 18)], 8, OAK)
    p.shape(smooth([(44, 26), (60, 34), (84, 22), (88, 46), (76, 68), (54, 56), (36, 48)], steps=5), STEEL, bevel=4)


def fine_cutter(p):
    with p.at(48, 48, 1, -35):
        teeth = [(x, 10 if i % 2 else 3) for i, x in enumerate(range(40, -26, -5))]
        p.shape([(-24, -10), (40, -5), *teeth, (-24, 8)], STEEL, bevel=2)
        p.shape([(-46, -12), (-24, -14), (-22, 12), (-44, 14)], OAK, holes=[rect(-38, -5, 9, 11)], bevel=3)


def brisk_gears(p):
    gear(p, 40, 62, 29, 11, IRON, BRONZE)
    gear(p, 63, 31, 15, 7, BRASS, RED, turn=20)
    for r in (20, 26):
        p.path(arc(63, 31, r, r, -75, 5), 3.5, WHITE, bevel=0, line=2)


def patient_gears(p):
    gear(p, 52, 36, 31, 12, OAK, BRONZE, 4)
    gear(p, 26, 72, 15, 7, IRON, turn=8)


def greased_drive(p):
    gear(p, 44, 52, 35, 10, IRON, BRONZE)
    drop(p, 70, 34, 15, "#EBCB55")


def strong_yoke(p):
    for x in (28, 68):
        p.path(arc(x, 44, 13, 34, 0, 180), 6, PALE_OAK)
    p.shape(smooth([(6, 34), (16, 24), (28, 34), (48, 24), (68, 34), (80, 24), (90, 34), (84, 48), (68, 44), (48, 44), (28, 44), (12, 48)], steps=5), OAK, bevel=4)
    ring(p, 48, 52, 9, 4.5, IRON, bevel=2)


def light_yoke(p):
    p.shape(arc(48, 52, 27, 36), LEATHER, holes=[arc(48, 55, 14, 23)], bevel=5)
    for x in (24, 72):
        ring(p, x, 48, 7, 3, BRASS, bevel=1.5, line=2.5)
    p.shape([(40, 10), (56, 10), (53, 24), (43, 24)], RED, bevel=2)


def thick_lining(p):
    for i in range(7):
        a = 180 + i * 180 / 7
        block = arc(48, 52, 40, 40, a, a + 180 / 7, 4) + arc(48, 52, 21, 21, a + 180 / 7, a, 4)
        p.shape(block, BRICK if i % 2 else PALE_STONE, bevel=2, line=2)
    for y in (54, 69):
        for x in (8, 69):
            p.shape(rect(x, y, 19, 13), PALE_STONE if (y == 69) else BRICK, bevel=2, line=2)
    flame(p, 48, 66, 14)


def strong_draught(p):
    flame(p, 60, 56, 25)
    for y, x in ((40, 30), (58, 26), (76, 32)):
        gust(p, [(4, y), ((4 + x) / 2, y - 3), (x, y)])


def fine_sieve(p):
    p.path([(72, 66), (90, 86)], 9, OAK)
    p.disc(44, 42, 34, OAK, bevel=4)
    p.disc(44, 42, 25, LINEN, bevel=0, line=2)
    for k in range(-20, 21, 8):
        p.mark([(44 + k, 12), (44 + k, 72)], 2, "#7D6B50")
        p.mark([(14, 42 + k), (74, 42 + k)], 2, "#7D6B50")


def quick_paddle(p):
    p.path([(66, 10), (48, 50)], 8, PALE_OAK)
    p.shape([(38, 42), (58, 50), (48, 80), (24, 70)], PALE_OAK, bevel=4)
    gust(p, arc(46, 62, 38, 18, 200, 30, 8), "#9CD3EA")


def choke_plate(p):
    ring(p, 48, 48, 36, 26, IRON, bevel=4)
    p.shape(arc(48, 48, 25, 25, 200, 380), COPPER, bevel=3)
    p.path([(48, 48), (48, 90)], 6, IRON)
    p.path([(8, 48), (88, 48)], 7, IRON)
    gust(p, [(40, 72), (52, 66), (60, 62)])


def forced_draught(p):
    """A fan wheel that blows air."""
    for a in range(0, 360, 90):
        with p.at(40, 48, 1, a):
            p.shape([(4, -4), (14, -20), (30, -16), (32, -6), (6, 6)], STEEL, bevel=3, line=2.5)
    p.disc(40, 48, 9, BRASS, bevel=3)
    for y in (28, 48, 68):
        gust(p, [(66, y), (73, y - 2), (81, y)])


# ---------------------------------------------------------------- shapes: buildings
def walls(p, x, y, w, h, beams=2, colour=PLASTER):
    """A plastered wall with dark timbers on a stone foot."""
    p.shape(rect(x, y, w, h), colour, bevel=0)
    p.facet(rect(x + w * .8, y, w, h), dark(colour, .15))
    if beams:
        for i in range(beams + 1):
            p.mark([(x + i * w / beams, y), (x + i * w / beams, y + h)], 4, DARK_OAK)
        p.mark([(x, y + h * .45), (x + w, y + h * .45)], 3, DARK_OAK)
    p.facet(rect(x, y + h - 5, w, 6), STONE)


def gable(p, x, y, w, h, colour):
    """A roof seen from its pointed end; x, y is the left end of the eaves."""
    p.shape([(x, y), (x + w / 2, y - h), (x + w, y)], colour, bevel=0)
    p.facet([(x + w / 2, y - h), (x + w, y), (x + w * .6, y)], dark(colour))
    p.facet([(x, y), (x + w / 2, y - h), (x + w / 2, y - h + 7), (x + 12, y)], light(colour))


def hip(p, x, y, w, h, colour, slope=.2):
    """A roof seen from its long side."""
    p.shape([(x, y), (x + w * slope, y - h), (x + w * (1 - slope), y - h), (x + w, y)], colour, bevel=0)
    p.facet([(x + w * (1 - slope), y - h), (x + w, y), (x + w * .72, y)], dark(colour))
    p.facet(rect(x, y - h, w, h * .28), light(colour))


def door(p, x, y, w, h, colour=DARK_OAK):
    p.shape([(x, y), (x, y - h * .7)] + arc(x + w / 2, y - h * .7, w / 2, h * .3, 180, 360, 10) + [(x + w, y)], colour, bevel=0, line=2)


def smoke(p, x, y, s=1, colour=SMOKE):
    for dx, dy, r in ((0, 0, 6), (11, -6, 7)):
        p.disc(x + dx * s, y + dy * s, r * s, colour, bevel=1.5, line=2.5)


def hearth(p):
    p.shape([(58, 50), (60, 18), (80, 18), (82, 50)], STONE, bevel=4)
    p.shape(rect(57, 12, 26, 8), DARK_STONE, bevel=2)
    walls(p, 14, 48, 68, 38, 0, STONE)
    gable(p, 4, 52, 66, 32, SLATE)
    door(p, 26, 86, 40, 32, LINE)
    flame(p, 46, 74, 11, line=0)


def shaping_bench(p):
    walls(p, 16, 46, 64, 40, 3)
    hip(p, 6, 48, 84, 28, GREEN)
    p.shape(rect(10, 66, 76, 9), PALE_OAK, bevel=3)
    for x in (18, 72):
        p.shape(rect(x, 75, 8, 13), OAK, bevel=2)
    p.shape([(26, 65), (70, 65)] + [(68 - i * 5, 56 if i % 2 else 50) for i in range(9)], STEEL, bevel=1.5, line=2.5)


def trip_mill(p):
    walls(p, 34, 48, 52, 38, 2)
    hip(p, 28, 50, 64, 28, SLATE)
    p.shape(rect(6, 74, 28, 13), STONE, bevel=3)
    p.path([(14, 42), (62, 60)], 8, OAK)
    p.shape([(5, 34), (24, 30), (29, 58), (10, 62)], IRON, bevel=4)
    gear(p, 64, 66, 17, 8, BRASS, OAK)


def kiln(p):
    """A beehive kiln: round, tall, with a fire hole."""
    p.shape(rect(39, 8, 18, 14), DARK_STONE, bevel=3)
    p.shape([(12, 87)] + smooth([(12, 80), (15, 54), (28, 32), (38, 24)], False) + smooth([(58, 24), (68, 32), (81, 54), (84, 80)], False) + [(84, 87)], BRICK, bevel=5)
    for y in (50, 61, 72):
        p.mark([(8, y), (88, y)], 2, dark(BRICK))
    p.shape([(20, 40), (36, 18), (60, 18), (76, 40)], SLATE, bevel=3)
    door(p, 34, 87, 28, 30, LINE)
    flame(p, 48, 77, 9, line=0)


def joiner(p):
    walls(p, 10, 50, 76, 36, 4)
    gable(p, 2, 52, 48, 32, CLAY)
    gable(p, 46, 52, 48, 32, CLAY)
    with p.at(48, 66):
        p.path([(-20, 14), (16, -12)], 6, OAK)
        p.path([(20, 14), (-16, -12)], 6, OAK)
        p.shape([(10, -22), (26, -8), (19, -1), (3, -15)], IRON, bevel=2.5)
        p.shape([(-10, -22), (-26, -8), (-19, -1), (-3, -15)], PALE_OAK, bevel=2.5)


def weaving_shed(p):
    walls(p, 8, 44, 80, 42, 4)
    hip(p, 2, 46, 92, 24, GREEN, .1)
    p.shape(rect(26, 50, 44, 34), LINEN, bevel=0)
    for i, c in enumerate((RED, WATER, RED, WATER)):
        p.facet(rect(26, 54 + i * 8, 44, 3.5), c)
    for x in (24, 72):
        p.path([(x, 48), (x, 86)], 5, OAK, line=2)
    p.path([(22, 50), (74, 50)], 5, OAK, line=2)


def headframe(p, wood, top, depth):
    """The tower over a mine shaft with its rope wheel."""
    for x in (18, 78):
        p.path([(x, 86), (48 + (x - 48) * .4, top)], 8, wood)
    for y in depth:
        half = 30 - (86 - y) * .24
        p.path([(48 - half, y), (48 + half, y)], 5, wood, line=2.5)


def mine_head_1(p):
    p.shape(rect(30, 66, 36, 20), LINE, bevel=0)
    headframe(p, OAK, 34, (62,))
    p.path([(48, 44), (48, 68)], 3, FLAX, line=2)
    p.shape([(39, 66), (57, 66), (55, 80), (41, 80)], IRON, bevel=3)
    hip(p, 14, 36, 68, 24, STRAW)
    p.shape(rect(8, 82, 80, 7), STONE, bevel=2)
    p.disc(48, 42, 8, OAK, bevel=2, line=2.5)


def mine_head_2(p):
    p.shape(rect(26, 66, 28, 20), LINE, bevel=0)
    with p.at(-8, 0):
        headframe(p, DARK_OAK, 28, (48, 68))
    p.path([(40, 28), (40, 72)], 3, FLAX, line=2)
    p.shape([(30, 68), (50, 68), (47, 83), (33, 83)], IRON, bevel=3)
    walls(p, 60, 60, 28, 26, 1)
    gable(p, 54, 62, 40, 20, STRAW)
    spoked(p, 40, 28, 19, IRON, OAK, 6)
    p.path([(54, 18), (76, 48)], 3, FLAX, line=2)
    p.shape(rect(4, 82, 88, 7), STONE, bevel=2)


def tree(p, x, y, s=1):
    p.path([(x, y), (x, y - 14 * s)], 6 * s, DARK_OAK, line=2.5)
    for dy, w in ((-10, 17), (-26, 13), (-40, 9)):
        p.shape([(x - w * s, y + dy * s), (x, y + (dy - 22) * s), (x + w * s, y + dy * s)], DARK_LEAF, bevel=2.5 * s)


def lodge(p):
    tree(p, 20, 86, 1.1)
    walls(p, 38, 54, 46, 32, 2)
    gable(p, 30, 56, 62, 32, STRAW)
    door(p, 54, 86, 14, 20)
    p.path([(24, 84), (40, 62)], 5, OAK, line=2.5)
    p.shape([(32, 58), (42, 54), (50, 64), (42, 70)], STEEL, bevel=2.5, line=2.5)


def farmstead(p):
    walls(p, 34, 42, 52, 30, 2)
    p.shape([(26, 46), (36, 20), (60, 10), (84, 20), (94, 46)], STRAW, bevel=0)
    p.facet([(60, 10), (84, 20), (94, 46), (74, 46)], dark(STRAW))
    door(p, 50, 72, 20, 24, CLAY)
    p.shape([(3, 88), (14, 70), (92, 70), (93, 88)], "#8A5B38", bevel=0)
    for x in (14, 32, 50, 68, 86):
        p.path([(x, 85), (x, 74)], 3, LEAF, line=2)
        p.shape(arc(x, 70, 4.5, 8), BRASS, bevel=2, line=2)


def horse(p, colour=LEATHER):
    """A horse in side view, looking right, about 60 x 56 units, feet at y = 56."""
    for x, lean in ((10, -3), (18, 2), (40, -2), (47, 3)):
        p.path([(x, 34), (x + lean, 53)], 5.5, dark(colour, .15), line=2.5)
    p.path(smooth([(5, 24), (-3, 32), (-2, 44)], False), 5, DARK_OAK, line=2.5)
    p.shape(smooth([(4, 24), (14, 19), (32, 21), (41, 12), (47, 2), (52, -2), (55, 3), (64, 11), (62, 17), (53, 15), (51, 28), (47, 38), (28, 38), (10, 39)], steps=5), colour, bevel=3)
    p.path([(33, 18), (41, 8), (46, 0)], 5, DARK_OAK, line=0)
    p.disc(55, 7, 1.6, LINE, bevel=0, line=0)


def horse_mill(p):
    p.path([(48, 26), (48, 60)], 8, OAK)
    p.shape([(4, 38), (28, 14), (48, 6), (68, 14), (92, 38)], STRAW, bevel=0)
    p.facet([(48, 6), (68, 14), (92, 38), (60, 38)], dark(STRAW))
    p.facet([(4, 38), (28, 14), (48, 6), (30, 38)], light(STRAW))
    for x in (12, 84):
        p.path([(x, 40), (x, 84)], 6, OAK)
    p.path([(34, 56), (78, 56)], 5, PALE_OAK, line=2.5)
    p.shape(arc(48, 86, 42, 6), "#8A5B38", bevel=0)
    with p.at(20, 42, .8):
        horse(p)


def water_wheel(p):
    walls(p, 48, 40, 40, 44, 2)
    gable(p, 40, 42, 54, 32, STRAW)
    spoked(p, 34, 52, 30, DARK_OAK, OAK, 8)
    for a in range(0, 360, 45):
        with p.at(34, 52, 1, a + 12):
            p.shape(rect(27, -4, 8, 8), PALE_OAK, bevel=1.5, line=2)
    p.shape(smooth([(2, 78), (14, 73), (26, 78), (38, 73), (50, 78), (62, 73), (74, 78), (94, 74)], False) + [(94, 90), (2, 90)], WATER, bevel=3)


def chest(p, wood=OAK, metal=IRON):
    p.shape([(10, 44), (10, 34)] + arc(48, 36, 38, 22, 180, 360) + [(86, 44)], wood, bevel=4)
    p.shape(rect(10, 44, 76, 40), wood, bevel=4)
    for x in (20, 68):
        p.shape([(x, 84), (x, 20), (x + 8, 18), (x + 8, 84)], metal, bevel=2, line=2)
    p.path([(10, 44), (86, 44)], 3, LINE, bevel=0, line=0)
    p.shape(rect(39, 38, 18, 20), BRASS, bevel=3)
    p.disc(48, 47, 3.2, LINE, bevel=0, line=0)


def goods_chest(p):
    """The storage chest has a little tiled roof, so it reads as a building."""
    p.shape(rect(14, 46, 68, 40), OAK, bevel=4)
    p.mark([(12, 66), (84, 66)], 2.5, dark(OAK))
    for x in (22, 66):
        p.shape(rect(x, 46, 8, 40), IRON, bevel=2, line=2)
    hip(p, 5, 48, 86, 26, CLAY)
    p.shape(rect(39, 42, 18, 20), BRASS, bevel=3)
    p.disc(48, 51, 3.2, LINE, bevel=0, line=0)


def storehouse(p):
    walls(p, 14, 42, 68, 44, 2)
    gable(p, 4, 44, 88, 36, CLAY)
    p.shape(rect(30, 52, 36, 34), DARK_OAK, bevel=0, line=2)
    p.mark([(30, 52), (66, 86)], 3, PALE_OAK)
    p.mark([(66, 52), (30, 86)], 3, PALE_OAK)
    p.mark([(48, 52), (48, 86)], 3, LINE)
    p.shape(rect(41, 24, 14, 12), LINE, bevel=0, line=0)


def market_hall(p):
    for x in (12, 36, 60, 84):
        p.path([(x, 48), (x, 84)], 6, OAK)
    p.shape(rect(20, 66, 56, 20), PALE_OAK, bevel=3)
    for i, c in enumerate((RED, LEAF, BRASS, WATER)):
        p.disc(28 + i * 13, 63, 6, c, bevel=2, line=2)
    p.shape([(40, 24), (48, 4), (56, 24)], CLAY, bevel=2)
    hip(p, 4, 38, 88, 18, CLAY, .14)
    for i in range(6):
        x = 4 + i * 14.7
        p.shape([(x, 38), (x + 14.7, 38), (x + 14.7, 48)] + arc(x + 7.3, 48, 7.3, 6, 0, 180, 8) + [(x, 48)], CREAM if i % 2 else RED, bevel=0, line=2)


def wall_store(p):
    """A squat stone tower with battlements and bricks inside."""
    hip(p, 14, 32, 68, 26, CLAY, .3)
    p.shape([(12, 88), (14, 34), (12, 34), (12, 20), (26, 20), (26, 28), (40, 28), (40, 20), (56, 20), (56, 28), (70, 28), (70, 20), (84, 20), (84, 34), (82, 34), (84, 88)], STONE, bevel=4)
    p.shape(rect(24, 46, 48, 42), LINE, bevel=0, line=0)
    for x, y in ((25, 76), (42, 76), (58, 76), (33, 64), (50, 64), (42, 52)):
        p.shape(rect(x, y, 14, 9), BRICK, bevel=2, line=1.5)


def expedition_gate(p):
    p.shape(rect(26, 24, 44, 64), "#6B8FA0", bevel=0)
    p.facet([(26, 88), (26, 66), (42, 54), (56, 64), (70, 56), (70, 88)], DARK_LEAF)
    p.facet([(40, 88), (47, 66), (50, 66), (58, 88)], STRAW)
    for x in (8, 66):
        p.shape(rect(x, 24, 22, 64), STONE, bevel=4)
        gable(p, x - 4, 26, 30, 20, CLAY)
    p.shape(rect(26, 22, 44, 14), PALE_STONE, bevel=3)
    p.shape([(40, 30), (56, 30), (56, 52), (48, 46), (40, 52)], RED, bevel=2, line=2.5)


def crucible(p):
    smoke(p, 27, 14, .9)
    p.shape([(14, 60), (18, 24), (36, 24), (40, 60)], BRICK, bevel=4)
    p.shape(rect(14, 20, 26, 8), DARK_STONE, bevel=2)
    p.shape([(36, 88), (40, 42), (84, 42), (90, 88)], BRICK, bevel=5)
    hip(p, 32, 46, 62, 22, SLATE)
    p.shape(rect(6, 58, 34, 30), STONE, bevel=4)
    door(p, 50, 88, 26, 34, LINE)
    p.shape([(52, 88), (54, 66), (72, 66), (74, 88)], FIRE, bevel=0, line=0)
    p.shape([(58, 88), (59, 72), (67, 72), (68, 88)], FLAME, bevel=0, line=0)
    p.path([(14, 72), (32, 72)], 7, FIRE, bevel=1.5, line=2)


def vat(p):
    """A big open tub over a fire, under a small roof."""
    for x in (14, 82):
        p.path([(x, 30), (x, 86)], 6, OAK)
    for x in (34, 60):
        p.path(smooth([(x, 44), (x - 4, 38), (x + 4, 34), (x, 28)], False), 5, WHITE, bevel=0, line=2)
    hip(p, 4, 28, 88, 20, GREEN)
    p.shape([(20, 46), (76, 46), (72, 76), (24, 76)], COPPER, bevel=4)
    p.shape(arc(48, 46, 28, 6), WATER, bevel=0)
    p.mark([(20, 46), (76, 46)], 2, light(WATER))
    for x in (32, 48, 64):
        flame(p, x, 83, 6, line=2)


def cooperage(p):
    walls(p, 10, 44, 58, 42, 2)
    gable(p, 2, 46, 74, 34, CLAY)
    p.path([(54, 40), (76, 40), (76, 50)], 6, COPPER, line=2.5)
    with p.at(56, 50, .4):
        barrel(p)
    with p.at(16, 56, .32):
        barrel(p)


def grand_workshop(p):
    walls(p, 4, 54, 88, 32, 6)
    for x in (2, 32, 62):
        gable(p, x, 56, 32, 24, CLAY)
    p.shape(rect(40, 16, 16, 24), PLASTER, bevel=0)
    gable(p, 34, 20, 28, 16, CLAY)
    p.disc(48, 28, 5, BRASS, bevel=0, line=2)
    door(p, 36, 87, 24, 26)
    for x in (10, 72):
        p.shape(rect(x, 66, 14, 10), FLAME, bevel=0, line=2)


def pasture(p):
    walls(p, 48, 36, 38, 30, 2)
    gable(p, 40, 38, 54, 28, STRAW)
    p.shape(arc(48, 82, 44, 10), LEAF, bevel=3)
    with p.at(10, 40):  # a cow
        for x in (9, 16, 34, 40):
            p.path([(x, 22), (x, 36)], 5, WHITE, line=2.5)
        p.shape(smooth([(4, 6), (24, 3), (42, 5), (46, 14), (42, 26), (8, 26), (3, 16)], steps=5), WHITE, bevel=2.5)
        p.facet(smooth([(12, 0), (26, 4), (24, 16), (14, 14)]), DARK_OAK)
        p.facet(smooth([(34, 12), (44, 14), (40, 28), (32, 24)]), DARK_OAK)
        p.shape(smooth([(42, 2), (54, 2), (57, 14), (50, 18), (43, 12)], steps=5), DARK_OAK, bevel=2)
        p.path([(42, 1), (39, -4)], 3, CREAM, line=2)
        p.path([(54, 1), (57, -4)], 3, CREAM, line=2)
    p.path([(4, 80), (92, 80)], 4, PALE_OAK, line=2)
    for x in (8, 30, 52, 74, 90):
        p.path([(x, 72), (x, 88)], 4, PALE_OAK, line=2)


def water_intake(p):
    p.shape(arc(34, 78, 32, 11), WATER, bevel=3)
    for x in (12, 54):
        p.path([(x, 40), (x, 78)], 6, OAK)
    hip(p, 2, 42, 64, 24, STRAW)
    p.path([(34, 42), (34, 74)], 9, COPPER)
    p.path([(34, 58), (76, 58), (76, 84)], 10, COPPER)
    p.shape(rect(68, 80, 16, 8), BRONZE, bevel=2)
    p.shape(rect(66, 50, 20, 16), BRONZE, bevel=3)
    drop(p, 80, 32, 9, WATER, line=2.5)


def windmill(p):
    p.shape([(28, 88), (36, 40), (60, 40), (68, 88)], PLASTER, bevel=4)
    door(p, 41, 88, 14, 20)
    p.shape([(24, 48), (32, 26), (48, 14), (64, 26), (72, 48)], STRAW, bevel=4)
    for a in (35, 125, 215, 305):
        with p.at(48, 38, 1, a):
            p.shape(rect(11, 1, 32, 12), LINEN, bevel=2, line=2.5)
            p.mark([(22, 0), (22, 14)], 1.6, DARK_OAK)
            p.mark([(33, 0), (33, 14)], 1.6, DARK_OAK)
            p.path([(0, 0), (44, 0)], 4, OAK, line=2)
    p.disc(48, 38, 6, IRON, bevel=2)


def coal_engine(p):
    smoke(p, 76, 14, .9)
    p.shape([(66, 60), (69, 20), (83, 20), (86, 60)], BRICK, bevel=4)
    walls(p, 48, 54, 40, 32, 0, STONE)
    hip(p, 42, 56, 50, 20, STRAW)
    door(p, 60, 86, 18, 20, LINE)
    flame(p, 69, 78, 6, line=0)
    p.path([(14, 36), (56, 24)], 7, OAK)
    p.path([(36, 32), (36, 64)], 7, OAK)
    p.path([(14, 36), (22, 62)], 4, IRON, line=2.5)
    spoked(p, 24, 66, 21, IRON, OAK, 6)


def cistern(p):
    p.shape(rect(18, 38, 60, 46), OAK, bevel=5)
    for x in (30, 42, 54, 66):
        p.mark([(x, 38), (x, 84)], 2, dark(OAK, .4))
    for y in (50, 74):
        p.shape(rect(16, y - 3, 64, 7), IRON, bevel=2, line=2)
    p.shape([(8, 40), (48, 8), (88, 40)], CLAY, bevel=0)
    p.facet([(48, 8), (88, 40), (58, 40)], dark(CLAY))
    p.facet([(8, 40), (48, 8), (34, 40)], light(CLAY))
    drop(p, 48, 64, 11, WATER, line=2.5)
    p.path([(78, 80), (92, 80)], 8, COPPER, line=2.5)


def cart_stop(p):
    p.path([(14, 40), (14, 84)], 6, OAK)
    p.path([(82, 40), (82, 84)], 6, OAK)
    gable(p, 2, 40, 92, 30, CLAY)
    p.shape(rect(4, 82, 88, 7), STRAW, bevel=2)
    with p.at(14, 18, .84):
        p.shape(rect(18, 34, 20, 14), PALE_OAK, bevel=3)
        p.shape(rect(42, 32, 22, 16), RED, bevel=3)
        cart_body(p, 0, 64, wheels=(18, 60))


# ---------------------------------------------------------------- shapes: transport and walls
def belt(p, band, kind):
    """A belt seen from the side: 'rope', 'roller' or 'steel'."""
    for x in (22, 74):
        p.path([(x, 60), (x, 86)], 7, OAK if kind != "steel" else IRON)
    rail = PALE_OAK if kind != "steel" else STEEL
    if kind == "rope":
        p.shape(rect(6, 50, 84, 16), rail, bevel=3)
        p.path([(8, 48), (88, 48)], 6, band)
        for x in range(12, 90, 8):
            p.path([(x, 50), (x + 3, 46)], 2, dark(band, .5), bevel=0, line=0)
    else:
        p.path([(14, 58), (82, 58)], 26, band, bevel=0)
        p.path([(14, 58), (82, 58)], 15, LINE, bevel=0, line=0)
        for x in (14, 31, 48, 65, 82):
            p.disc(x, 58, 7.5, OAK if kind == "roller" else BRONZE, bevel=2.5, line=1)
    if kind == "steel":
        for x in range(12, 90, 12):
            p.shape(rect(x - 5, 42, 9, 6), STEEL, bevel=1.5, line=1.5)
    goods = {"rope": [(38, RUST)], "roller": [(24, RUST), (54, COPPER)], "steel": [(12, RUST), (38, COPPER), (64, WATER)]}[kind]
    top = 43 if kind != "steel" else 39
    for x, colour in goods:
        p.shape(rect(x, top - 18, 20, 18), colour, bevel=4)


def lift(p, post, plate_colour, kind):
    """An upright hoist; the platforms tell the belts apart."""
    for x in (20, 60):
        p.shape(rect(x - 5, 8, 10, 80), post, bevel=3)
    if kind == "rope":
        for x in (34, 46):
            p.path([(x, 14), (x, 84)], 3.5, plate_colour, line=2)
    levels = {"rope": (52,), "roller": (42, 70), "steel": (36, 57, 78)}[kind]
    for i, y in enumerate(levels):
        p.shape(rect(16, y, 48, 7), plate_colour if kind != "rope" else OAK, bevel=2)
        size = 16 if kind != "steel" else 11
        p.shape(rect(40 - size / 2, y - size - 2, size, size), (RUST, COPPER, WATER)[i], bevel=3, line=2.5)
        if kind == "roller":
            for x in (24, 40, 56):
                p.disc(x, y + 6, 4, OAK, bevel=1, line=2)
    p.shape(rect(12, 6, 56, 9), post, bevel=2.5)
    p.shape([(82, 24), (93, 42), (86, 42), (86, 72), (78, 72), (78, 42), (71, 42)], BRASS, bevel=2.5)


def crossing(p, inward=False, sorting=False):
    """Belts from above: one to three (splitter, sorter) or three to one (merger)."""
    ends = ((82, 16), (86, 48), (82, 80))
    for i, (x, y) in enumerate(ends):
        p.path([(38, 48), (56, y), (x, y)] if y != 48 else [(38, 48), (x, y)], 15, PALE_OAK, bevel=3)
    p.path([(10, 48), (40, 48)], 15, PALE_OAK, bevel=3)
    if sorting:
        for (x, y), colour in zip(ends, (RUST, WATER, LEAF)):
            p.shape(rect(x - 12, y - 7, 14, 14), colour, bevel=3, line=2.5)
        p.shape(rect(24, 28, 26, 40), CLAY, bevel=4)
        p.disc(37, 38, 4.5, RUST, bevel=0, line=1.5)
        p.disc(37, 49, 4.5, WATER, bevel=0, line=1.5)
        p.disc(37, 60, 4.5, LEAF, bevel=0, line=1.5)
        return
    p.shape(rect(28, 34, 24, 28), CLAY if not inward else SLATE, bevel=4)
    tips = [(x - 6, y, 0) for x, y in ends] if not inward else [(12, 48, 180)]
    for x, y, turn in tips:
        with p.at(x, y, 1 if not inward else 1.4, turn):
            p.shape([(-7, -10), (9, 0), (-7, 10)], BRASS, bevel=2, line=2.5)
    if inward:
        for y in (16, 48, 80):
            p.path([(68, y), (84, y)], 4, RUST, bevel=0, line=0)


def driveshaft(p, colour, post, coupling):
    for x in (22, 74):
        p.shape([(x - 5, 88), (x - 5, 44), (x + 5, 44), (x + 5, 88)], post, bevel=3)
        p.shape(rect(x - 10, 82, 20, 7), STONE, bevel=2)
    p.path([(8, 38), (88, 38)], 15, colour)
    for x in (22, 74):
        p.shape(rect(x - 6, 26, 12, 24), coupling, bevel=3)
    gust(p, arc(48, 34, 13, 24, 130, 340, 8), FLAME)


def corner_gear(p, colour, case, metal):
    p.path([(8, 60), (50, 60)], 13, colour)
    p.path([(50, 60), (50, 8)], 13, colour)
    p.shape(rect(26, 36, 50, 50), case, bevel=5)
    gear(p, 51, 61, 19, 8, metal, OAK)
    p.shape(rect(8, 49, 10, 22), metal, bevel=2.5)
    p.shape(rect(39, 10, 22, 10), metal, bevel=2.5)


def barrow(p):
    p.path([(88, 40), (48, 58), (22, 72)], 6, OAK)
    p.path([(64, 62), (68, 86)], 6, OAK)
    for x, y, c in ((30, 32, RUST), (46, 30, COPPER), (40, 24, RUST)):
        lump(p, x, y + 4, .7, c)
    p.shape([(16, 38), (68, 34), (58, 64), (30, 66)], PALE_OAK, bevel=4)
    spoked(p, 20, 74, 15, IRON, OAK, 6)


def horse_cart(p):
    p.path([(36, 58), (60, 56)], 4, OAK, line=2.5)
    p.shape(rect(6, 38, 16, 16), RED, bevel=3)
    p.shape(rect(24, 42, 14, 12), PALE_OAK, bevel=3)
    p.shape([(2, 52), (44, 52), (41, 66), (6, 66)], OAK, bevel=3)
    spoked(p, 23, 72, 16, IRON, PALE_OAK, 6)
    with p.at(44, 34, .76):
        horse(p)


def pipe(p, colour=COPPER):
    p.path([(16, 30), (54, 30), (62, 38), (62, 76)], 20, colour, bevel=5)
    for points in (rect(6, 15, 11, 30), rect(36, 15, 11, 30), rect(47, 58, 30, 11), rect(47, 78, 30, 9)):
        p.shape(points, BRONZE, bevel=3)


def pump(p):
    p.path([(48, 82), (48, 14)], 13, COPPER)
    for side in (-1, 1):
        with p.at(48, 0):
            p.shape([(side * 8, 62), (side * 40, 82), (side * 40, 38)], LEATHER, bevel=0)
            for y in (50, 60, 70):
                p.mark([(side * 8, 62), (side * 42, y)], 2.5, dark(LEATHER, .5))
            p.path([(side * 8, 60), (side * 42, 36)], 7, OAK)
            p.path([(side * 8, 64), (side * 42, 84)], 7, OAK)
    p.shape(rect(36, 54, 24, 16), BRONZE, bevel=3)
    p.shape([(48, 6), (62, 26), (34, 26)], WATER, bevel=3)


def palisade(p):
    for i, x in enumerate((6, 23, 40, 57, 74)):
        top = 14 if i % 2 else 20
        p.shape([(x, 88), (x, top + 12), (x + 8, top), (x + 16, top + 12), (x + 16, 88)], OAK, bevel=3.5)
    for y in (44, 72):
        p.shape(rect(4, y, 88, 8), PALE_OAK, bevel=2.5, line=2.5)


def brick_wall(p):
    p.shape([(6, 88), (6, 16), (22, 16), (22, 26), (38, 26), (38, 16), (58, 16), (58, 26), (74, 26), (74, 16), (90, 16), (90, 88)], BRICK, bevel=0)
    for row, y in enumerate((38, 51, 64, 77)):
        p.mark([(4, y), (92, y)], 2.6, LINEN)
        for x in range(18 if row % 2 else 30, 96, 24):
            p.mark([(x, y), (x, y + 13)], 2.6, LINEN)
    p.facet(rect(78, 10, 14, 80), dark(BRICK))
    p.shape(rect(3, 80, 90, 9), STONE, bevel=2.5)


def floor_piece(p, colour, boards):
    """One floor tile seen from above: boards, or flagstones."""
    p.shape([(4, 50), (48, 24), (92, 50), (92, 60), (48, 86), (4, 60)], colour, bevel=0)
    p.facet([(4, 50), (48, 24), (92, 50), (48, 76)], light(colour))
    p.facet([(48, 76), (92, 50), (92, 60), (48, 86)], dark(colour))
    for t in (.2, .4, .6, .8) if boards else (.33, .67):
        p.mark([(4 + 44 * t, 50 - 26 * t), (48 + 44 * t, 76 - 26 * t)], 2.4, dark(colour, .5))
    for t in () if boards else (.33, .67):
        p.mark([(4 + 44 * t, 50 + 26 * t), (48 + 44 * t, 24 + 26 * t)], 2.4, dark(colour, .5))


def stairs(p, colour, solid):
    """Steps going up to the right; solid stone, or boards on a beam."""
    if solid:
        p.shape([(8, 86), (8, 70), (28, 70), (28, 52), (48, 52), (48, 34), (68, 34), (68, 16), (88, 16), (88, 86)], colour, bevel=4)
        for y, x in ((70, 28), (52, 48), (34, 68)):
            p.mark([(x, y), (90, y)], 2.2, dark(colour, .4))
        return
    p.path([(82, 24), (82, 86)], 7, OAK)
    p.path([(14, 84), (84, 22)], 9, OAK)
    for i in range(5):
        p.shape(rect(6 + i * 16, 68 - i * 14, 24, 8), light(colour, .1), bevel=2, line=2.5)


def ladder(p):
    """Two dark rails with iron shoes and bands, and rungs between them."""
    for i in range(9):
        p.shape(rect(33, 14 + i * 8, 30, 4), OAK, bevel=1, line=2)
    for x in (27, 61):
        p.shape(rect(x, 6, 8, 82), DARK_OAK, bevel=2.5)
        for y, h in ((24, 5), (62, 5), (82, 8)):
            p.shape(rect(x - 1, y, 10, h), IRON, bevel=1.5, line=2)


def post(p, colour, stone):
    if stone:
        for y in (62, 44, 26):
            p.shape(rect(34, y, 28, 18), colour, bevel=3.5)
        p.shape(rect(26, 12, 44, 14), light(colour, .2), bevel=3)
        p.shape(rect(24, 76, 48, 12), light(colour, .2), bevel=3)
    else:
        p.path([(48, 46), (22, 20)], 7, PALE_OAK)
        p.path([(48, 46), (74, 20)], 7, PALE_OAK)
        p.shape(rect(39, 16, 18, 70), colour, bevel=4)
        p.shape(rect(12, 8, 72, 13), PALE_OAK, bevel=3)
        p.shape(rect(32, 80, 32, 8), STONE, bevel=2)


def wall_piece(p, brick, doorway=False):
    """A house wall: upright boards or brick on a stone foot, plain or with a door."""
    if brick:
        p.shape(rect(8, 10, 80, 78), BRICK, bevel=4)
        for row in range(1, 6):
            y = 10 + row * 12
            p.mark([(8, y), (88, y)], 2.4, LINEN)
            for x in range(20 if row % 2 else 34, 88, 27):
                p.mark([(x, y), (x, y - 12)], 2.4, LINEN)
        p.shape(rect(5, 74, 86, 14), STONE, bevel=3)
        p.shape(rect(5, 8, 86, 9), STONE, bevel=2.5)
    else:
        for x in range(12, 84, 12):
            p.shape(rect(x, 12, 12, 74), PALE_OAK if x % 24 else light(PALE_OAK, .25), bevel=2, line=1.5)
        for x in (5, 81):
            p.shape(rect(x, 10, 10, 78), OAK, bevel=2.5)
        for y in (8, 78) if not doorway else (8,):
            p.shape(rect(5, y, 86, 10), OAK, bevel=2.5)
    if doorway:
        if brick:
            door(p, 23, 88, 50, 66, PALE_STONE)
        door(p, 30, 88, 36, 56 if brick else 60, DARK_OAK)
        for x in (42, 54):
            p.mark([(x, 20), (x, 90)], 2, LINE)
        for y in (52, 74):
            p.mark([(30, y), (58, y)], 4, IRON)
        p.disc(60, 64, 3, BRASS, bevel=0, line=1)


# ---------------------------------------------------------------- shapes: signs
def spark(p, x, y, r, colour, points=8, inner=.5):
    p.shape([(x + r * (1 if i % 2 == 0 else inner) * math.cos(math.pi * i / points - math.pi / 2),
              y + r * (1 if i % 2 == 0 else inner) * math.sin(math.pi * i / points - math.pi / 2)) for i in range(2 * points)], colour, bevel=3)


def ui_power(p):
    p.path([(6, 48), (90, 48)], 11, OAK)
    gear(p, 48, 48, 28, 8, BRASS, OAK)
    for turn in (0, 180):
        with p.at(48, 48, 1, turn):
            gust(p, arc(0, 0, 38, 38, 200, 315, 8), FLAME)


def ui_belt(p):
    p.path([(20, 58), (76, 58)], 34, LEATHER, bevel=3)
    p.path([(20, 58), (76, 58)], 21, LINE, bevel=0, line=0)
    for x in (20, 48, 76):
        p.disc(x, 58, 10.5, PALE_OAK, bevel=3, line=1)
    p.shape([(26, 20), (50, 20), (50, 10), (72, 26), (50, 42), (50, 32), (26, 32)], BRASS, bevel=3, line=2.5)


def ui_clock(p):
    p.disc(48, 48, 40, BRASS, bevel=4)
    p.disc(48, 48, 30, CREAM, bevel=0, line=2)
    for a in range(0, 360, 90):
        with p.at(48, 48, 1, a):
            p.path([(23, 0), (26, 0)], 4, LINE, bevel=0, line=0)
    p.path([(48, 48), (48, 28)], 5, LINE, bevel=0, line=0)
    p.path([(48, 48), (61, 56)], 5, RED, bevel=0, line=0)
    p.disc(48, 48, 4.5, LINE, bevel=0, line=0)


def ui_warning(p):
    p.path([(48, 18), (82, 78), (14, 78), (48, 18)], 12, BRASS, bevel=0)
    p.shape([(48, 18), (82, 78), (14, 78)], BRASS, bevel=0, line=0)
    p.shape([(42, 34), (54, 34), (51, 58), (45, 58)], LINE, bevel=0, line=0)
    p.disc(48, 69, 5.5, LINE, bevel=0, line=0)


def ui_lock(p):
    p.path([(28, 50), (28, 34)] + arc(48, 34, 20, 20, 180, 360) + [(68, 50)], 10, IRON)
    p.shape([(16, 44), (80, 44), (80, 70), (66, 88), (30, 88), (16, 70)], BRASS, bevel=5)
    p.disc(48, 60, 6, LINE, bevel=0, line=0)
    p.shape([(45, 60), (51, 60), (54, 77), (42, 77)], LINE, bevel=0, line=0)


def ui_search(p):
    p.path([(62, 62), (84, 84)], 13, OAK)
    p.disc(40, 40, 32, BRASS, bevel=4)
    p.disc(40, 40, 22, GLASS, bevel=0, line=2)
    p.facet([(26, 20), (40, 16), (20, 46), (16, 36)], WHITE)


def ui_bag(p):
    p.shape(smooth([(36, 34), (60, 34), (80, 54), (84, 76), (66, 88), (30, 88), (12, 76), (16, 54)], steps=6), LEATHER, bevel=5)
    p.shape(smooth([(36, 32), (26, 12), (40, 17), (48, 11), (56, 17), (70, 12), (60, 32)], steps=5), LEATHER, bevel=3)
    p.path([(34, 34), (62, 34)], 7, BRASS)
    p.shape(rect(38, 54, 20, 18), dark(LEATHER, .2), bevel=2, line=2)


def ui_planner(p):
    """A pair of dividers over a sheet."""
    p.shape([(10, 40), (74, 32), (88, 80), (18, 88)], CREAM, bevel=2)
    p.path(arc(48, 82, 26, 26, 200, 320), 3, RED, bevel=0, line=0)
    p.shape([(42, 20), (50, 22), (28, 78), (24, 80)], BRASS, bevel=2)
    p.shape([(46, 22), (54, 20), (76, 68), (73, 72)], BRASS, bevel=2)
    p.disc(48, 18, 10, BRASS, bevel=3)
    p.disc(48, 18, 3.5, LINE, bevel=0, line=0)


def cathedral(p):
    p.shape([(26, 88), (26, 46), (48, 24), (70, 46), (70, 88)], PALE_STONE, bevel=3)
    for x in (8, 68):
        p.shape(rect(x, 38, 20, 50), STONE, bevel=4)
        p.shape([(x - 3, 40), (x + 10, 6), (x + 23, 40)], SLATE, bevel=3)
        p.shape(rect(x + 7, 50, 6, 14), LINE, bevel=0, line=0)
    p.disc(48, 50, 9, WATER, bevel=0, line=2.5)
    p.path([(48, 42), (48, 58)], 2, LINE, bevel=0, line=0)
    p.path([(40, 50), (56, 50)], 2, LINE, bevel=0, line=0)
    door(p, 40, 88, 16, 24)


def ui_heart(p):
    p.shape(heart_shape(48, 46, 38), RED, bevel=6)


def arrow(p, turn):
    with p.at(48, 48, 1, turn):
        p.shape([(-38, -11), (4, -11), (4, -32), (40, 0), (4, 32), (4, 11), (-38, 11)], BRASS, bevel=4)


def cross_sign(p, colour, turn, both=True):
    with p.at(48, 48, 1, turn):
        a, b = 11, 37
        p.shape([(-a, -b), (a, -b), (a, -a), (b, -a), (b, a), (a, a), (a, b), (-a, b), (-a, a), (-b, a), (-b, -a), (-a, -a)]
                if both else rect(-b, -a, 2 * b, 2 * a), colour, bevel=4)


def ui_tick(p):
    p.shape([(8, 50), (24, 36), (40, 54), (74, 14), (90, 28), (41, 86)], "#6DB052", bevel=4)


def ui_bleed(p):
    """Falling drops of blood."""
    drop(p, 38, 50, 25, RED)
    drop(p, 74, 34, 12, RED)
    drop(p, 73, 76, 10, RED)


def ui_break(p):
    """A bone in two halves."""
    for turn, x, y in ((-40, 30, 64), (140, 66, 32)):
        with p.at(x, y, 1, turn):
            p.shape(smooth([(-26, -4), (-28, -14), (-18, -16), (-12, -8)], steps=4)[:-6] + [(18, -8), (12, -2), (20, 2), (14, 8), (-12, 8)]
                    + smooth([(-12, 8), (-18, 16), (-28, 14), (-26, 4), (-22, 0)], False, 5), CREAM, bevel=3)
    spark(p, 72, 74, 13, RED, 4, .35)
    spark(p, 24, 24, 13, RED, 4, .35)


def ui_pain(p):
    spark(p, 48, 48, 43, RED, 9, .58)
    spark(p, 48, 48, 24, FLAME, 9, .55)


def ui_coin(p):
    p.disc(52, 52, 37, dark(BRASS, .3), bevel=0)
    p.disc(45, 45, 37, BRASS, bevel=4)
    ring(p, 45, 45, 29, 26.5, dark(BRASS, .4), bevel=0, line=0)
    p.shape([(27, 58), (25, 34), (36, 43), (45, 29), (54, 43), (65, 34), (63, 58)], dark(BRASS, .4), bevel=0, line=0)


def ui_player(p):
    """A hooded head and shoulders."""
    p.shape(smooth([(10, 88), (14, 66), (32, 54), (64, 54), (82, 66), (86, 88)], False) + [(86, 90), (10, 90)], CLAY, bevel=4)
    p.shape(smooth([(48, 6), (68, 18), (72, 42), (62, 60), (48, 66), (34, 60), (24, 42), (28, 18)]), CLAY, bevel=4)
    p.shape(arc(48, 40, 14, 17), "#E6B48C", bevel=2, line=2.5)


def ui_hammer(p):
    with p.at(48, 48, 1, 40):
        p.shape(rect(-6, -22, 12, 66), OAK, bevel=3)
        p.shape([(-30, -40), (20, -40), (34, -28), (20, -16), (-30, -16)], IRON, bevel=4)


# ---------------------------------------------------------------- tables
ITEMS = {
    # stage 1: raw goods
    "iron_ore": (ore, RUST, "#D8B6A0"), "copper_ore": (ore, "#5E9C86", COPPER), "limestone": (limestone, PALE_STONE),
    "clay": (soft_clod, "#C0764C"), "sand": (heap, "#E6CC87", "#B8944E"), "oak_log": (oak_log,), "flax": (flax,), "barley": (barley,),
    # stage 1: metal, wood, stone
    "iron_bar": (bar_long, IRON, 2), "copper_bar": (bar_big, COPPER), "plank": (planks,), "timber_beam": (beam,), "peg": (pegs,),
    "charcoal": (charcoal,), "wet_brick": (clay_block,), "brick": (bricks, BRICK), "cut_stone": (cut_stone,),
    "quicklime": (ore, WHITE), "mortar": (lime_mortar,), "nail": (nails,), "iron_strap": (strap,), "iron_axle": (axle, IRON),
    # stage 1: thread, cloth, fodder
    "flax_fibre": (hank, FLAX), "chaff": (straw_heap,), "fodder": (bale,), "linen_thread": (spool, LINEN), "rope": (rope_coil, FLAX),
    "linen_cloth": (cloth, LINEN), "woven_belting": (belting, "#C7A56B", RED, True), "copper_foil": (foil, COPPER, 5),
    # stage 1: parts
    "cog_wheel": (one_gear, OAK, 10, PALE_OAK, 4), "pulley": (pulley,), "timber_frame": (timber_frame,), "iron_fitting": (fitting,),
    "braced_frame": (braced_frame,), "brick_panel": (brick_panel,), "belt_roller": (roller,), "gear_shaft": (gear_shaft,),
    "windlass": (windlass,), "foundation_course": (courses,), "builders_hoist": (hoist,),
    "broad_cutter": (on_plate, broad_cutter), "fine_cutter": (on_plate, fine_cutter),
    "linen_bandage": (bandage, CREAM), "splint": (splint,), "tourniquet": (tourniquet,),
    # stage 2: raw goods and what fire makes of them
    "wild_herb": (herb,), "poppy": (poppy,), "coal": (ore, COAL, "#8E8FA3"), "water": (liquid, WATER, "wave"),
    "tin_ore": (pebbles, "#6B6361", TIN), "lead_ore": (crystals, LEAD, "#8B7D70"), "hide": (hide,), "coke": (coke,),
    "coal_tar": (tar,), "pitch": (pitch,), "pig_iron": (pig_iron,), "slag": (slag,), "slag_block": (slag_block,),
    # stage 2: metal
    "steel_bar": (bar_long, STEEL, 3, DARK_OAK), "steel_plate": (plate, STEEL), "steel_shaft": (axle, STEEL, 9, 16, True),
    "cut_gear": (one_gear, STEEL, 14, BRONZE), "tin_bar": (bar_pile, TIN), "lead_bar": (lead_bar,), "bronze_bar": (bar_pair, BRONZE),
    "bronze_bearing": (bearing,), "gear_pair": (gear_pair,),
    # stage 2: barrels, leather, paper, glass
    "barrel_stave": (stave,), "barrel": (barrel,), "oak_bark": (bark,), "sawdust": (shavings,), "tannin": (liquid, TANNIN, "leaf"),
    "leather": (leather,), "dirty_water": (liquid, FOUL, "specks"), "sludge": (bowl, OAK, "#B9B49C", 8, "#8C8872"),
    "wood_ash": (heap, "#A7A3A0", "#5B5656", 38), "potash": (sack, WHITE), "glass_batch": (bowl, IRON, "#E6CC87", 16, WHITE),
    "glass_pane": (pane,), "paper_pulp": (liquid, CREAM, "fibres"), "paper": (paper,),
    # stage 2: bigger parts
    "cart_wheel": (one_wheel,), "goods_cart": (goods_cart,), "leather_belting": (belting, LEATHER, LINEN), "iron_chain": (chain,),
    "roof_tile": (roof_tiles,), "lead_sheet": (foil, LEAD, 9), "bellows": (bellows,), "gearbox": (gearbox,), "steel_frame": (steel_frame,),
    "vault_rib": (vault_rib,), "roof_truss": (truss,), "tower_crane": (tower_crane,), "workshop_heart": (geared_heart,),
    "axle_grease": (grease_pot,),
    # stage 2: machine parts
    "brisk_gears": (on_plate, brisk_gears), "patient_gears": (on_plate, patient_gears), "greased_drive": (on_plate, greased_drive),
    "strong_yoke": (on_plate, strong_yoke), "light_yoke": (on_plate, light_yoke), "thick_lining": (on_plate, thick_lining),
    "strong_draught": (on_plate, strong_draught), "fine_sieve": (on_plate, fine_sieve), "quick_paddle": (on_plate, quick_paddle),
    "choke_plate": (on_plate, choke_plate), "forced_draught": (on_plate, forced_draught),
    # stage 2: healing, full barrels
    "boiled_bandage": (bandage, "#DDEBEC", True), "herb_paste": (mortar_and_pestle,), "glass_jar": (jar,), "herbal_salve": (jar, LEAF),
    "barrel_of_water": (barrel, WATER, "wave"), "barrel_of_coal_tar": (barrel, PITCH), "barrel_of_tannin": (barrel, TANNIN, "leaf"),
}

MACHINES = {
    "hearth": (hearth,), "shaping_bench": (shaping_bench,), "mill": (trip_mill,), "kiln": (kiln,), "joiner_bench": (joiner,),
    "weaving_shed": (weaving_shed,), "mine_head_1": (mine_head_1,), "foresters_lodge": (lodge,), "farmstead": (farmstead,),
    "horse_mill": (horse_mill,), "water_wheel": (water_wheel,), "chest": (goods_chest,), "storehouse": (storehouse,),
    "market_hall": (market_hall,), "wall_store": (wall_store,), "expedition_gate": (expedition_gate,),
    "crucible": (crucible,), "boiling_vat": (vat,), "cooperage": (cooperage,), "grand_workshop": (grand_workshop,),
    "mine_head_2": (mine_head_2,), "pasture": (pasture,), "water_intake": (water_intake,), "windmill": (windmill,),
    "coal_engine": (coal_engine,), "cistern": (cistern,), "cart_stop": (cart_stop,),
}

TRANSPORTS = {
    "belt_1": (belt, FLAX, "rope"), "belt_2": (belt, "#C7A56B", "roller"), "belt_3": (belt, LEATHER, "steel"),
    "lift_1": (lift, OAK, FLAX, "rope"), "lift_2": (lift, OAK, "#C7A56B", "roller"), "lift_3": (lift, STEEL, IRON, "steel"),
    "splitter": (crossing,), "merger": (crossing, True), "sorter": (crossing, False, True),
    "shaft_1": (driveshaft, OAK, PALE_OAK, IRON), "shaft_2": (driveshaft, STEEL, STONE, BRONZE),
    "gearbox_1": (corner_gear, OAK, PALE_OAK, IRON), "gearbox_2": (corner_gear, STEEL, SLATE, BRONZE),
    "cargo_rope": (barrow,), "pipe_1": (pipe,), "pump_1": (pump,), "cart": (horse_cart,),
}

STRUCTURES = {
    "palisade": (palisade,), "brick_wall": (brick_wall,),
    "plank_floor": (floor_piece, PALE_OAK, True), "stone_floor": (floor_piece, STONE, False),
    "timber_stairs": (stairs, PALE_OAK, False), "timber_ladder": (ladder,), "stone_stairs": (stairs, STONE, True),
    "timber_post": (post, OAK, False), "stone_post": (post, STONE, True),
    "timber_wall": (wall_piece, False), "stone_wall": (wall_piece, True),
    "timber_door": (wall_piece, False, True), "stone_door": (wall_piece, True, True),
}


def planet(p):
    p.disc(48, 48, 27, "#7A68B8", bevel=5)
    p.path(arc(48, 48, 42, 13, 0, 180), 5, BRASS)
    spark(p, 78, 20, 12, FLAME, 4, .35)


def crown(p):
    p.shape([(14, 78), (8, 28), (30, 48), (48, 14), (66, 48), (88, 28), (82, 78)], BRASS, bevel=4)
    for x, colour in ((28, WATER), (48, RED), (68, WATER)):
        p.disc(x, 66, 5.5, colour, bevel=1.5, line=2)


# The fallback pictures lie on parchment, so nobody takes them for a certain item.
def on_card(p, draw, *args):
    p.path([(14, 14), (82, 14), (82, 82), (14, 82), (14, 14)], 10, "#CDB98F", bevel=0)
    p.shape(rect(14, 14, 68, 68), "#CDB98F", bevel=0, line=0)
    with p.at(14, 14, .71):
        draw(p, *args)


CATEGORIES = {
    "ore": (ore, IRON, BRASS), "wood": (oak_log,), "crop": (barley,), "metal": (bar_pair, IRON), "part": (one_gear, OAK, 10, PALE_OAK),
    "material": (bricks, BRICK), "by_product": (heap, FOUL, LINE), "textile": (cloth, RED, BRASS), "machine_part": (gear_pair,),
    "treatment": (bandage, CREAM), "liquid": (liquid, WATER), "assembly": (gearbox,), "barrel": (barrel,), "alchemy": (planet,),
    "masterwork": (crown,), "raid_tool": (chain, IRON),
}

UI = {
    "power": (ui_power,), "belt": (ui_belt,), "pipe": (pipe,), "clock": (ui_clock,), "warning": (ui_warning,), "tick": (ui_tick,),
    "cross": (cross_sign, RED, 45), "lock": (ui_lock,), "search": (ui_search,), "bag": (ui_bag,), "chest": (chest,),
    "planner": (ui_planner,), "stage": (cathedral,), "health": (ui_heart,), "arrow_right": (arrow, 0), "arrow_down": (arrow, 90),
    "plus": (cross_sign, "#6DB052", 0), "minus": (cross_sign, CLAY, 0, False), "bleed": (ui_bleed,), "break": (ui_break,),
    "pain": (ui_pain,), "coin": (ui_coin,), "player": (ui_player,), "hammer": (ui_hammer,),
}


# ---------------------------------------------------------------- the sheet
def read(content, kind, stages=STAGES):
    for stage in stages:
        file = content / "data" / kind / f"stage_{stage}.json"
        if file.exists():
            yield from json.loads(file.read_text(encoding="utf-8"))


def wanted(content):
    """Every key with its drawing, in sheet order."""
    out = {}
    for entry in read(content, "items"):
        drawing = ITEMS.get(entry["id"])
        if not drawing:
            print(f"no drawing for item.{entry['id']}: using its category", file=sys.stderr)
            drawing = (on_card, *CATEGORIES[entry["category"]])
        out["item." + entry["id"]] = drawing
    for kind, folder, table in (("machine", "machines", MACHINES), ("transport", "transports", TRANSPORTS), ("structure", "structures", STRUCTURES)):
        for entry in read(content, folder):
            if entry["id"] in table:
                out[f"{kind}.{entry['id']}"] = table[entry["id"]]
            else:
                print(f"no drawing for {kind}.{entry['id']}: left out", file=sys.stderr)
    for name in dict.fromkeys(entry["category"] for entry in read(content, "items", range(1, 6))):
        out["category." + name] = (on_card, *CATEGORIES[name])
    out["form.liquid"] = (on_card, *CATEGORIES["liquid"])
    out.update({"ui." + name: drawing for name, drawing in UI.items()})
    return out


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    here, icons = Path(__file__).resolve().parent, wanted(Path(sys.argv[1]))
    sheet = Image.new("RGBA", (COLUMNS * CELL, math.ceil(len(icons) / COLUMNS) * CELL))
    at = {}
    for i, (key, (draw, *args)) in enumerate(icons.items()):
        pen = Pen()
        draw(pen, *args)
        at[key] = [i % COLUMNS, i // COLUMNS]
        sheet.paste(pen.result(), (at[key][0] * CELL, at[key][1] * CELL))
    sheet.save(here / "icons.png", optimize=True)
    (here / "icons.json").write_text(json.dumps({"cell": CELL, "columns": COLUMNS, "at": at}, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(at)} icons, {(here / 'icons.png').stat().st_size // 1000} kB")


if __name__ == "__main__":
    main()
