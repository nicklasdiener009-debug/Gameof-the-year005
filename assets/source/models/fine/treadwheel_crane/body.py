"""Treadwheel crane, 6 x 7 x 6 m (the size is our proposal). x east, y north, z up. On a round stone base a turning
frame carries a wheel wide enough to walk in and a long jib; an ox yoke bar lies ready beside it. Under the hook a pallet
of goods, round it stone, timber and coils."""
import math
import random

from mathutils import Vector as V

from farmfar.yard import bucket, straw_litter
from parts.house import *


def base():
    paving(-2.9, 2.9, -2.9, 2.9, top=.10, size=.8, seed=4)
    for k in range(20):
        a0, a1 = 2 * pi * k / 20 + .008, 2 * pi * (k + 1) / 20 - .008
        plate("stone_cut", [(r * math.cos(a), r * math.sin(a)) for r, a in ((1.35, a0), (1.75, a0), (1.75, a1), (1.35, a1))], .34, (0, 0, .27), edge=.018, rounds=1)
    lathe("stone_cut", [(0, .10), (.70, .10), (.70, .36), (.55, .44), (0, .44)], sides=32, edge=.014)
    lathe("iron_forged", [(1.45, .44), (1.66, .44), (1.66, .50), (1.45, .50), (1.45, .44)], sides=64, edge=.004)


def turning():
    with moving("jib", (0, 0, .50), swing=60):
        for x in (-1.05, 1.05):
            beam("oak", (x, -1.75, .14), (x, 1.75, .14), .24, .26, edge=.018)
        for y in (-1.5, 0, 1.5):
            beam("oak", (-1.25, y, .30), (1.25, y, .30), .20, .14, edge=.012)
        for x in (-1.02, 1.02):                              # the wheel's bearings
            for y in (-1.3, 1.3):
                beam("oak", (x, y, .26), (x, 0, 2.28), .20, .22, edge=.016)
            box("iron_cast", (.26, .34, .26), (x, 0, 2.30), edge=.016, rounds=1)
        # the mast behind the wheel and the long jib over it
        for x in (-.30, .30):
            beam("oak", (x, 1.55, .30), (x * .5, .35, 5.35), .22, .24, edge=.018)
        beam("oak", (0, 2.30, 4.85), (0, -3.35, 5.75), .30, .36, edge=.022)
        beam("oak", (0, .85, 3.3), (0, -1.55, 5.40), .18, .20, edge=.014)
        post(0, .35, 5.30, 6.55, .20, stone=0, iron=False)
        for y, z in ((-3.2, 5.9), (2.2, 5.05)):
            rod("iron_forged", (0, .35, 6.50), (0, y, z), .022, 8)
        lathe("iron_cast", [(0, -.12), (.26, -.12), (.26, .12), (0, .12)], (0, -3.25, 5.55), Y90, sides=28, edge=.012)
        box("stone_cut", (.95, .75, .70), (0, 2.25, 4.35), edge=.034, rounds=1)          # counterweight
        for q in (-.3, .3):
            beam("iron_forged", (q, 2.25, 4.95), (q, 2.25, 4.05), .06, .03, edge=.003)
        rod("leather", (0, -3.25, 5.82), (0, .10, 2.65), .030, 8)                         # the rope from the axle
        rod("leather", (0, -3.50, 5.55), (0, -3.50, 2.55), .030, 8)
        lathe("iron_forged", [(0, -.14), (.15, -.08), (.15, .08), (0, .14)], (0, -3.50, 2.45), X90, sides=24)
        sweep("iron_forged", [(0, -3.50, 2.30), (0, -3.50, 2.12), (0, -3.40, 2.02), (0, -3.32, 2.12)], circle(.025, 8))
        for a in (-1, 1):
            for b in (-1, 1):
                rod("leather", (0, -3.45, 2.04), (a * .55, -3.50 + b * .45, 1.25), .016, 6)
        planks(-.62, .62, -4.02, -2.98, .62, .07, .2, "x")
        with placed((0, -3.5, .62)):
            barrel((-.30, -.15, 0), .24, .62)
            crate((.22, .10, 0), (.56, .50, .48), .2, seed=6)
            sack((-.20, .28, 0), .48, 1.0, "linen", seed=3)
    with moving("treadwheel", (0, 0, 2.80), walk=1.0 / 5):
        for x in (-.66, .66):
            lathe("oak", [(1.90, -.08), (2.16, -.08), (2.16, .08), (1.90, .08), (1.90, -.08)], (x, 0, 0), Y90, sides=72, edge=.008)
            lathe("iron_forged", [(2.16, -.05), (2.18, -.05), (2.18, .05), (2.16, .05), (2.16, -.05)], (x, 0, 0), Y90, sides=72)
            for i in range(8):
                a = 2 * pi * i / 8
                e = V((0, math.cos(a), math.sin(a)))
                beam("oak", V((x, 0, 0)) + e * .20, V((x, 0, 0)) + e * 1.93, .11, .13, edge=.010)
                pointed = None
        for i in range(60):                                  # treads inside, boards to walk on
            a = 2 * pi * i / 60
            box("oak", (1.40, .175, .04), (0, 1.99 * math.cos(a), 1.99 * math.sin(a)), turned(a + pi / 2), edge=.005, rounds=1)
        lathe("oak", [(0, -1.02), (.22, -1.02), (.22, 1.02), (0, 1.02)], turn=Y90, sides=24, edge=.012)
        for x in (-1.0, -.55, .55, 1.0):
            lathe("iron_forged", [(.22, -.03), (.235, -.03), (.235, .03), (.22, .03)], (x, 0, 0), Y90, sides=24)
        lathe("leather", [(.23, -.30), (.27, -.28), (.27, .28), (.23, .30)], turn=Y90, sides=24)


def yard():
    d = random.Random(12)
    for k in range(9):                                       # cut stone, stacked
        box("stone_cut", (.55, .36, .26), (2.35 - (k % 3) * .0, -1.6 + (k % 3) * .42, .24 + (k // 3) * .27), turned(0, 0, d.uniform(-.06, .06)), edge=.02, rounds=1)
    for k in range(6):                                       # timber on two bearers
        rod("oak", (-2.62 + (k % 3) * .26 + (k // 3) * .13, -2.2, .34 + (k // 3) * .23), (-2.62 + (k % 3) * .26 + (k // 3) * .13, 1.2, .34 + (k // 3) * .23), .12, 14)
    for y in (-1.7, .7):
        box("oak_dark", (1.0, .16, .14), (-2.30, y, .17), edge=.012, rounds=1)
    # the ox yoke, ready by the wheel
    beam("oak", (2.0, 1.7, .62), (2.75, 2.35, .62), .12, .14, edge=.014)
    for q in (-.25, .25):
        sweep("leather", [(2.37 + q * .75 + .20 * math.cos(t), 2.02 + q * .65, .56 - .30 * math.sin(t)) for t in (pi * i / 10 for i in range(11))], circle(.028, 8))
    for x, y in ((2.05, 1.75), (2.68, 2.30)):
        post(x, y, .10, .56, .10, stone=0, iron=False)
    straw_litter(1.4, 2.8, .9, 2.8, 350, z=.11, seed=5)
    bucket(2.6, 1.2, .10)
    for r in range(6):
        lathe("leather", [(.14 + .05 * r, 0), (.165 + .05 * r, .032), (.19 + .05 * r, 0)], (-2.2, 2.2, .11), sides=24)
    barrel((-2.45, 1.65, .10), .26, .70)
    lantern((1.02, -1.45, 2.0), hang=.2)


def make():
    base()
    turning()
    yard()
