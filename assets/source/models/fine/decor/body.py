"""Concept sheet of the decoration. x east, y north, z up. Back row: five signs. Middle row: five lamps. Front row: four
walkway pieces. Each piece stands alone and would be one buildable of its own."""
import math
import random

from mathutils import Vector as V

from hearth.drive import bent
from parts.house import *

XS = (-4.8, -2.4, 0.0, 2.4, 4.8)


def icon(kind, y):
    """A mark in bronze on a hanging board, in x, z round the origin, facing south."""
    if kind == "cog":
        pts = []
        for i in range(48):
            r = .17 if (i // 3) % 2 == 0 else .135
            a = 2 * pi * i / 48
            pts.append((r * math.cos(a), r * math.sin(a)))
        plate("bronze", pts, .02, (0, y, 0), X90, holes=[circle(.055, 16)[::-1]], edge=.003)
    elif kind == "barrel":
        plate("bronze", [(-.09, -.16), (.09, -.16), (.13, -.05), (.13, .05), (.09, .16), (-.09, .16), (-.13, .05), (-.13, -.05)], .02, (0, y, 0), X90, edge=.004)
        for z in (-.09, .09):
            box("iron_forged", (.25, .012, .022), (0, y - .016, z), edge=.002)
    else:                                                   # a sheaf
        for k in range(-4, 5):
            rod("bronze", (k * .012, y, -.16), (k * .035, y, .12 + .02 * (k % 2)), .008, 6)
            lathe("bronze", [(0, -.03), (.02, 0), (0, .045)], (k * .037, y, .15 + .02 * (k % 2)), sides=8)
        box("bronze", (.13, .03, .035), (0, y, -.05), edge=.004, rounds=1)


def hanging_sign(x, y, kind):
    with placed((x, y, 0)):
        post(-.45, 0, 0, 2.85, .13, stone=.18)
        beam("iron_forged", (-.40, 0, 2.62), (.55, 0, 2.62), .03, .045, edge=.004)
        sweep("iron_forged", bent([(-.40, 0, 2.05), (-.15, 0, 2.45), (.20, 0, 2.60)], .15, 6), circle(.013, 8))
        lathe("iron_forged", [(0, -.03), (.035, 0), (0, .06)], (.58, 0, 2.62), sides=8)
        for dx in (-.18, .42):
            rod("iron_forged", (dx, 0, 2.62), (dx, 0, 2.40), .007, 6)
        with placed((.12, 0, 2.04)):
            shield = [(-.34, .34), (.34, .34), (.34, .02)] + [(px, z) for px, z in ((.27, -.17), (.14, -.30), (0, -.38), (-.14, -.30), (-.27, -.17))] + [(-.34, .02)]
            plate("oak_dark", shield[::-1], .05, turn=X90, edge=.008)
            sweep("iron_forged", [(px, -.03, z) for px, z in shield], circle(.014, 8), closed=True)
            icon(kind, -.04)


def fingerpost(x, y):
    d = random.Random(4)
    with placed((x, y, 0)):
        post(0, 0, 0, 2.55, .15, stone=.20)
        lathe("oak", [(.11, 0), (.13, .05), (.05, .11), (.07, .18), (0, .26)], (0, 0, 2.55), sides=8, edge=.004)
        for z, a in ((2.30, .15), (2.02, 2.5), (1.74, -1.8)):
            with placed((0, 0, z), turned(0, 0, a)):
                plate("oak", [(.06, -.10), (.72, -.10), (.88, 0), (.72, .10), (.06, .10)], .045, turn=X90, edge=.006)
                px = .18
                while px < .66:
                    w = d.uniform(.02, .055)
                    box("linen", (w, .006, .014), (px + w / 2, -.026, d.uniform(-.008, .008)), edge=0)
                    px += w + .014


def name_board(x, y):
    with placed((x, y, 0)):
        for dx in (-.85, .85):
            post(dx, 0, 0, 1.75, .12, stone=.16)
        box("oak_dark", (1.55, .07, .62), (0, 0, 1.25), edge=.010, rounds=1)
        for z in (.92, 1.58):
            beam("oak", (-.86, -.02, z), (.86, -.02, z), .10, .07, edge=.006)
        for s in (-1, 1):
            beam("oak_dark", (s * 1.02, -.02, 1.70), (0, -.02, 2.12), .16, .06, edge=.008)
        lathe("bronze", [(0, 0), (.05, .03), (0, .12)], (0, -.02, 2.12), sides=10)
        for k in range(3):                                  # the lines painted on it
            box("linen", (1.15 - .22 * k, .008, .05), (0, -.04, 1.42 - .17 * k), edge=0)


def post_lamp(x, y):
    with placed((x, y, 0)):
        lathe("stone_cut", [(0, 0), (.24, 0), (.22, .10), (.14, .16), (.13, .30), (0, .30)], sides=8, edge=.012)
        lathe("iron_forged", [(.055, .30), (.06, .38), (.035, .45), (.03, 2.25), (.05, 2.30), (.03, 2.36), (0, 2.36)], sides=12)
        for s in (-1, 1):
            sweep("iron_forged", bent([(0, 0, 1.95), (s * .22, 0, 2.20), (s * .40, 0, 2.48), (s * .28, 0, 2.62)], .08, 5), circle(.012, 8))
            lantern((s * .40, 0, 1.98), hang=.14)
        lathe("bronze", [(0, 2.36), (.045, 2.42), (.012, 2.48), (.03, 2.54), (0, 2.66)], sides=10)


def wall_lamp(x, y):
    with placed((x, y, 0)):
        box("brick_laid", (.90, .24, 2.45), (0, .14, 1.225), edge=.004)
        box("stone_cut", (1.02, .34, .12), (0, .14, 2.51), edge=.016, rounds=1)
        box("iron_forged", (.09, .02, .55), (0, .01, 1.82), edge=.004)
        beam("iron_forged", (0, 0, 2.02), (0, -.55, 2.02), .025, .04, edge=.003)
        sweep("iron_forged", bent([(0, 0, 1.60), (0, -.14, 1.88), (0, -.42, 1.99)], .1, 6), circle(.012, 8))
        lantern((0, -.52, 1.45), hang=.14, big=1.3)


def chain_lamp(x, y):
    """A wheel of candles on chains from a frame, for halls."""
    with placed((x, y, 0)):
        for s in (-1, 1):
            post(s * .85, 0, 0, 2.85, .12, stone=.16)
        tie("oak", (-1.0, 0, 2.85), (1.0, 0, 2.85), .12, .14)
        lathe("iron_forged", [(.55, -.03), (.60, -.03), (.60, .03), (.55, .03), (.55, -.03)], (0, 0, 1.95), sides=48)
        for k in range(3):
            a = 2 * pi * k / 3 + .4
            chain("iron_forged", (.57 * math.cos(a), .57 * math.sin(a), 1.98), (0, 0, 2.55), .07, .008)
        chain("iron_forged", (0, 0, 2.55), (0, 0, 2.80), .07, .008)
        for k in range(8):
            a = 2 * pi * k / 8
            px, py = .575 * math.cos(a), .575 * math.sin(a)
            lathe("iron_forged", [(0, 0), (.055, .012), (.05, .022), (0, .014)], (px, py, 1.98), sides=12)
            lathe("lime", [(0, .0), (.018, .0), (.018, .11), (0, .115)], (px, py, 2.0), sides=8)
            lathe("fire", [(0, 0), (.014, .018), (0, .055)], (px, py, 2.118), sides=8)


def brazier(x, y):
    d = random.Random(6)
    with placed((x, y, 0)):
        for k in range(3):
            a = 2 * pi * k / 3 + .3
            sweep("iron_forged", bent([(.36 * math.cos(a), .36 * math.sin(a), 0), (.10 * math.cos(a), .10 * math.sin(a), .45), (.30 * math.cos(a), .30 * math.sin(a), .86)], .12, 6), rect(.035, .035))
        for r, z in ((.155, .45), (.31, .86), (.36, 1.04)):
            lathe("iron_forged", [(r - .015, z - .02), (r, z - .02), (r, z + .02), (r - .015, z + .02), (r - .015, z - .02)], sides=32)
        lathe("iron_cast", [(0, .80), (.20, .83), (.30, .90), (.30, .91), (0, .87)], sides=24)
        for k in range(20):
            a, r = 2 * pi * k / 20, .33
            rod("iron_forged", (.30 * math.cos(a), .30 * math.sin(a), .86), (r * 1.1 * math.cos(a), r * 1.1 * math.sin(a), 1.06), .008, 6)
        for k in range(26):
            a, r = d.uniform(0, 2 * pi), d.uniform(0, .24)
            lathe("fire" if k % 2 else "oak_dark", [(0, -.04), (.04, 0), (0, .05)], (r * math.cos(a), r * math.sin(a), .93 + d.uniform(0, .05)), turned(d.random() * 3, d.random() * 3), sides=6)


def boardwalk(x, y):
    with placed((x, y, 0)):
        for s in (-1, 1):
            beam("oak_dark", (s * .65, -1.5, .10), (s * .65, 1.5, .10), .14, .16, edge=.012)
        planks(-.85, .85, -1.5, 1.5, .24, .06, .19, "x")
        for s in (-1, 1):
            for py in (-1.4, 0, 1.4):
                post(s * .93, py, 0, 1.05, .09, stone=0, iron=False)
            for z in (.62, 1.0):
                beam("oak", (s * .93, -1.45, z), (s * .93, 1.45, z), .05, .07, edge=.005)


def stone_path(x, y):
    d = random.Random(9)
    with placed((x, y, 0)):
        for k in range(8):
            for s in (-1, 1):
                w = d.uniform(.36, .50)
                box("stone_cut", (w, d.uniform(.31, .36), .07), (s * (w / 2 + .012) + d.uniform(-.04, .04), -1.31 + .375 * k, .03), turned(0, 0, d.uniform(-.05, .05)), edge=.022, rounds=2)
        for s in (-1, 1):
            py = -1.5
            while py < 1.45:
                n = d.uniform(.18, .28)
                box("cobble", (.13, n - .015, .11), (s * .60, py + n / 2, .05), edge=.025, rounds=2)
                py += n


def stairs(x, y):
    with placed((x, y, 0)):
        rise, run = .20, .34
        for s in (-1, 1):
            beam("oak_dark", (s * .74, -1.40, .02), (s * .74, .65, 1.22), .08, .24, edge=.010)
        for k in range(6):
            box("oak", (1.40, .30, .055), (0, -1.28 + run * k, rise * (k + 1) - .03), edge=.008, rounds=1)
        planks(-.80, .80, .66, 1.55, 1.24, .06, .18, "x")
        for s in (-1, 1):
            for py, z in ((-1.40, .0), (.66, 1.18), (1.50, 1.18)):
                post(s * .84, py, 0, z + 1.0, .10, stone=0, iron=False)
            beam("oak", (s * .84, -1.40, .98), (s * .84, .66, 2.14), .06, .09, edge=.008)
            beam("oak", (s * .84, .66, 2.14), (s * .84, 1.50, 2.14), .06, .09, edge=.008)


def footbridge(x, y):
    with placed((x, y, 0)):
        rise = lambda py: .12 + .46 * (1 - (py / 1.55) ** 2)
        ys = [-1.55 + .19 * k for k in range(17)]
        for py in ys:
            box("oak", (1.45, .175, .055), (0, py, rise(py)), turned(math.atan(-.46 * 2 * py / 1.55 ** 2)), edge=.008, rounds=1)
        for s in (-1, 1):
            sweep("oak_dark", [(s * .70, py, rise(py) - .12) for py in ys], rect(.10, .16))
            sweep("oak", [(s * .70, py, rise(py) + .92) for py in ys], rect(.07, .09))
            for py in (ys[0], ys[4], ys[8], ys[12], ys[16]):
                beam("oak", (s * .70, py, rise(py) - .05), (s * .70, py, rise(py) + .92), .09, .09, edge=.006)
            for py in (-1.62, 1.62):
                box("stone_cut", (.34, .30, .22), (s * .70, py, .08), edge=.02, rounds=1)


def make():
    for i, kind in enumerate(("cog", "barrel", "sheaf")):
        hanging_sign(XS[i], 3.8, kind)
    fingerpost(XS[3], 3.8)
    name_board(XS[4], 3.8)
    for f, x in zip((post_lamp, wall_lamp, chain_lamp, brazier), (-4.6, -2.2, .6, 3.4)):
        f(x, .7)
    for f, x in zip((boardwalk, stone_path, stairs, footbridge), (-4.2, -1.4, 1.5, 4.4)):
        f(x, -2.9)
