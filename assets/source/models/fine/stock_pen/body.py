"""Stock pen, 9 x 5 x 9 m. x east, y north, z up. A belt brings fodder from the south to the long trough. The drive shaft
runs through from west to east and turns the chaff wheels in the open shed in the middle, under a shingled roof; behind it
two belts take what the pen gives away to the north. A wattle fence goes round, with straw on the ground.
"""
import math

from farmfar.yard import bucket, straw_litter, wattle
from parts.house import gable_roof
from parts.machine import *

pi = math.pi
BEARINGS = (-4.265, -1.6, 1.6, 4.265)
EDGE = 4.38          # where the fence stands
EAVES = 3.0


def fence():
    e = EDGE
    # open where the belts go through and where the shaft comes in
    wattle([(-.75, -e), (-e, -e), (-e, -.55)], high=1.15, seed=2)
    wattle([(.75, -e), (e, -e), (e, -.55)], high=1.15, seed=3)
    wattle([(-e, .55), (-e, e), (-3.25, e)], high=1.15, seed=4)
    wattle([(e, .55), (e, e), (3.25, e)], high=1.15, seed=5)
    wattle([(-1.75, e), (1.75, e)], high=1.15, seed=6)
    for x, y in ((-e, -e), (e, -e), (-e, e), (e, e), (-.75, -e), (.75, -e), (-3.25, e), (-1.75, e), (1.75, e), (3.25, e),
                 (-e, -.55), (-e, .55), (e, -.55), (e, .55)):
        box("oak_dark", (.16, .16, 1.42), (x, y, .71), edge=.02)
        box("oak", (.2, .2, .07), (x, y, 1.45), edge=.02)


def shed():
    for x in (-2.3, 2.3):
        for y in (-1.25, 1.25):
            lathe("stone_cut", [(0, 0), (.24, 0), (.2, .2), (0, .2)], (x, y, 0), sides=12)
            box("oak_dark", (.2, .2, EAVES - .2), (x, y, (EAVES + .2) / 2), edge=.02)
        for s in (-1, 1):
            beam("oak", (x, s * 1.25, 2.35), (x, s * .6, EAVES - .08), .11)
        box("oak_dark", (.18, 2.8, .18), (x, 0, EAVES), edge=.02)
    for y in (-1.25, 1.25):
        box("oak_dark", (5.0, .18, .18), (0, y, EAVES + .02), edge=.02)
    gable_roof("shingle", 4.6, 2.5, EAVES + .1, 42, over=.45, ends=.35, most=6000, step=.9, wood="oak_dark", seed=4)


def trough():
    """Along the south, filled by the belt."""
    y = -2.35
    for s in (-1, 1):
        box("oak", (5.0, .08, .42), (0, y + s * .3, .56), turned(-s * .22, 0, 0), edge=.012)
    box("oak_dark", (5.0, .52, .07), (0, y, .34), edge=.012)
    for x in (-2.5, -.85, .85, 2.5):
        box("oak_dark", (.12, .76, .1), (x, y, .29), edge=.012)
        for s in (-1, 1):
            box("oak_dark", (.1, .1, .3), (x, y + s * .28, .15), edge=.012)
        box("iron_forged", (.05, .68, .04), (x, y, .79), edge=.006)
    straw_litter(-2.4, 2.4, y - .2, y + .2, 260, z=.42, seed=8)


def drive():
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        shaft(4.5, BEARINGS)
    for x in BEARINGS:
        stand(x, 0, braced=True)
    for i, x in enumerate((-.75, .75)):      # the chaff wheels
        with moving(f"wheel_{i + 1}", (x, 0, SHAFT), spin="x", ratio=-1.0):
            gear("iron_forged", 40, .032, .1, turn=Y90, spokes=6, bore=.05)
            for k in range(4):
                box("steel", (.06, .09, .5), (.09, -.3 * math.sin(k * pi / 2), .3 * math.cos(k * pi / 2)), turned(k * pi / 2, 0, 0), edge=.006)


def things():
    for x, y in ((-3.3, 2.4), (-2.6, 2.9)):
        bucket(x, y)
    for x, y, z in ((3.1, 2.2, .26), (3.6, 2.7, .26), (3.35, 2.45, .72)):      # bales of straw
        box("straw", (.8, .5, .46), (x, y, z), turned(0, 0, (x - 3) * .4), edge=.07)
    straw_litter(-4.1, 4.1, -4.1, 4.1, 900, seed=3)
    box("earth", (8.7, 8.7, .03), (0, 0, -.008), edge=0)


def make():
    fence()
    shed()
    trough()
    drive()
    things()
    belt_in("belt_in_1", 0, -4.5, 1.75)
    belt_out("belt_out_1", -2.5, 4.5, 1.75)
    belt_out("belt_out_2", 2.5, 4.5, 1.75)
    # the openings, as content/data has them, and where goods go out of and come into sight
    mark("port_belt_in_1", (0, -4.5, 1.0))
    mark("way_in_1_1", (0, -2.75, 1.0))
    mark("port_belt_out_1", (-2.5, 4.5, 1.0))
    mark("way_out_1_1", (-2.5, 2.75, 1.0))
    mark("port_belt_out_2", (2.5, 4.5, 1.0))
    mark("way_out_2_1", (2.5, 2.75, 1.0))
