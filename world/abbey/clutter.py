"""Concept sets of waist-high and head-high cover for every extraction map. Each fills one box of a map plan, its foot in
the middle at 0, 0, 0; the box's size stands in its first line. Low sets (1.2 m) can be jumped on, tall ones block sight."""
import math
import random

from kit import box, beam, lathe, pi, placed, turned
from stage import piece
from village import barrel, blob, round_, sack, spar

DARK, PALE = "oak_dark", "oak"


def crate(at, size, turn, level):
    w, d, h = size
    with placed(at, turned(0, 0, turn)):
        box(PALE, (w - .06, d - .06, h - .06), (0, 0, h / 2), edge=0)
        if level > 1:
            return
        for x in (-w / 2 + .04, w / 2 - .04):
            for y in (-d / 2 + .04, d / 2 - .04):
                box(DARK, (.08, .08, h), (x, y, h / 2), edge=.006 if level == 0 else 0)
        for z in (.04, h - .04):
            for y in (-d / 2 + .025, d / 2 - .025):
                box(DARK, (w, .05, .08), (0, y, z), edge=0)
            for x in (-w / 2 + .025, w / 2 - .025):
                box(DARK, (.05, d, .08), (x, 0, z), edge=0)
        if level == 0:
            for y in (-d / 2, d / 2):
                beam(DARK, (-w / 2 + .1, y, .1), (w / 2 - .1, y, h - .1), .07, .03, edge=0)


@piece(tris=(1400, 700, 120, 12))
def crate_stack(level):
    """2.0 x 1.2 x 1.2: two crates side by side and a sack between."""
    crate((-.52, 0, 0), (.94, 1.14, 1.17), .03, level)
    crate((.50, .04, 0), (.94, 1.06, .72), -.05, level)
    sack((.8, .55, .40), (.50, 0, .92), turned(0, 0, .3), level)


@piece(tris=(3000, 1200, 160, 12))
def crate_tower(level):
    """1.6 x 1.6 x 2.2: crates stacked head high, a lamp hook on top."""
    crate((-.38, -.36, 0), (.80, .84, 1.0), .02, level), crate((.42, -.34, 0), (.74, .88, 1.0), -.04, level)
    crate((0, .42, 0), (1.54, .72, 1.0), 0, level)
    crate((-.12, -.02, 1.0), (1.16, 1.2, .72), .12, level), crate((.04, .06, 1.72), (.7, .68, .48), -.3, level)


@piece(tris=(5200, 1400, 160, 24))
def barrel_row(level):
    """3.0 x 1.0 x 1.2: two barrels upright, one on its side between chocks."""
    barrel((-.98, 0, 0), level, r=.49, turn=.2), barrel((.02, .0, 0), level, r=.49, turn=1.9)
    with placed((1.04, -.42, .42), turned(-pi / 2)):
        barrel((0, 0, 0), level, r=.42, high=.86)
    for y in (-.28, .28):
        spar(DARK, (.62, y, .05), (1.46, y, .05), .1, .1, level, .01)


@piece(tris=(3000, 900, 120, 24))
def broken_cart(level):
    """3.0 x 1.4 x 1.2: a cart that lost a wheel, tipped on its axle, its load spilled."""
    with placed((0, .1, .62), turned(.0, .16, 0)):
        for k in range(5):
            y = -.52 + .26 * k
            spar(PALE, (-1.25, y, 0), (1.05, y, 0), .25, .07, level, .008)
        for y in (-.62, .62):
            spar(DARK, (-1.3, y, .2), (1.1, y, .2), .08, .34, level, .01)
        spar(DARK, (1.0, -.62, .2), (1.0, .62, .2), .08, .34, level, .01)
    for x, y, lean in ((-.55, -.62, 0), (.55, .5, 1.45)):
        with placed((x, y, .09 if lean else .52), turned(lean)):
            n = (18, 10, 6)[level]
            for k in range(n):
                a, b = 2 * pi * k / n, 2 * pi * (k + 1) / n
                spar(DARK, (.48 * math.cos(a), 0, .48 * math.sin(a)), (.48 * math.cos(b), 0, .48 * math.sin(b)), .09, .08, max(level, 1), 0, out=(0, 1, 0))
            for k in range(8 if level < 2 else 0):
                a = k * pi / 4
                beam(PALE, (0, 0, 0), (.46 * math.cos(a), 0, .46 * math.sin(a)), .05, edge=0)
    for x, y, t in ((-1.2, -.35, .2), (-.9, .45, -.5), (1.3, -.45, .9)):
        sack((.55, .36, .26), (x, y, .13), turned(0, 0, t), level)


@piece(tris=(4200, 1200, 160, 24))
def rubble_heap(level):
    """4.0 x 2.0 x 1.2: a fallen piece of wall; dressed stones lie round a core of rubble."""
    d = random.Random(5)
    blob("rubble", (3.3, 1.7, 1.5), (0, 0, .30), None, level, square=.62, rough=.09, sides=((20, 12), (12, 7), (8, 4), (6, 3))[level])
    for k in range((26, 14, 6, 0)[level]):
        x, y = d.uniform(-1.7, 1.7), d.uniform(-.75, .75)
        z = max(.12, 1.0 * (1 - (x / 2) ** 2 - (y / 1.1) ** 2))
        box("ashlar" if k % 3 else "stone_cut", (d.uniform(.3, .55), d.uniform(.22, .34), d.uniform(.18, .26)), (x, y, z), turned(d.uniform(-.4, .4), d.uniform(-.4, .4), d.uniform(0, 6)), edge=.015 if level == 0 else 0)


@piece(tris=(2600, 800, 120, 24))
def fallen_column(level):
    """5.0 x 1.0 x 1.1: a column that fell and broke into drums, its carved head at one end."""
    n = (20, 12, 7, 5)[level]
    for x0, x1, roll, dy in ((-2.45, -1.15, .1, -.03), (-1.0, .35, -.12, .05), (.55, 1.55, .25, -.04)):
        lathe("ashlar", [(0, 0), (.47, 0), (.50, .06), (.50, x1 - x0 - .06), (.47, x1 - x0), (0, x1 - x0)], (x0, dy, .50), turned(0, pi / 2, roll * .3), sides=n)
    lathe("stone_cut", [(0, 0), (.46, 0), (.52, .2), (.52, .34), (.40, .5), (0, .5)], (1.85, .02, .52), turned(0, pi / 2 + .05), sides=n)
    for x, y, t in ((-.05, -.45, .4), (1.65, .42, 1.2), (-1.1, .38, 2.0)):
        blob("rubble", (.34, .26, .2), (x, y, .08), turned(0, 0, t), 1, square=.6, rough=.03, sides=(7, 4))
