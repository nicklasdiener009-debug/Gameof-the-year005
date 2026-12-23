"""A tall headframe of oak stands over a ringed pit. The drive shaft from the west turns a winding drum; its chains run
over two great sheaves and lift the ore cage out of the dark, to tip on to the belt in the north. A pump rod goes down
beside it and the water leaves by pipe.
"""
from parts.machine import *
from power.common import pipe, pipe_end, tiles

HEAD = 14.0
DRUM_Y, DRUM_Z, DRUM_R = -3.2, 2.6, .9


def make():
    collar()
    headframe()
    winding()
    cage()
    pump()
    belt_out("belt_out_1", 0, 4.5, 2.4)


def collar():
    round_wall("stone_cut", lambda t: (2.5 - .1 * t, 1.1 * t), 3, 22, deep=.6, edge=.04)
    tube("stone_cut", (0, 0, 1.1), (0, 0, 1.3), 2.6, 1.75, 40, .05)
    lathe("coals", [(1.9, .03), (0, .02)], sides=32)
    for k in range(10):
        a = 2 * pi * k / 10
        rod("iron_forged", (2.25 * math.cos(a), 2.25 * math.sin(a), 1.3), (2.25 * math.cos(a), 2.25 * math.sin(a), 2.2), .05, 8)
    tube("iron_forged", (0, 0, 2.18), (0, 0, 2.28), 2.3, 2.2, 40, .015)


def headframe():
    for x in (-2.8, 2.8):
        for y in (-2.2, 2.8):
            box("stone_cut", (1.1, 1.1, .8), (x * 1.18, y * 1.18, .4), edge=.1)
            beam("oak", (x * 1.18, y * 1.18, .8), (x * .45, y * .4, HEAD), .45, edge=.04)
    def leg(x, y, z):
        f = (z - .8) / (HEAD - .8)
        return (x * (1.18 - .73 * f), y * (1.18 - .78 * f), z)
    for z0, z1 in ((3.4, 7.0), (7.0, 10.6), (10.6, HEAD)):
        for x in (-2.8, 2.8):
            beam("oak", leg(x, -2.2, z0), leg(x, 2.8, z0), .24, edge=.02)
            rod("iron_forged", leg(x, -2.2, z0), leg(x, 2.8, z1), .045, 8)
            rod("iron_forged", leg(x, 2.8, z0), leg(x, -2.2, z1), .045, 8)
        for y in (-2.2, 2.8):
            beam("oak", leg(-2.8, y, z1), leg(2.8, y, z1), .24, edge=.02)
            pointed_stones("oak", abs(leg(2.8, y, z0)[0]) * 1.6, z1 - abs(leg(2.8, y, z0)[0]) * 1.5, .18, .18, (0, leg(2.8, y, z0)[1], 0), sharp=.9, stones=5) if y > 0 else None
    box("oak", (3.4, 3.4, .3), (0, 0, HEAD + .1), edge=.04)
    for x in (-1.4, 1.4):
        for y in (-1.4, 1.4):
            beam("oak", (x, y, HEAD), (x, y, HEAD + 2.4), .22, edge=.02)
    lathe("slate", [(2.4, HEAD + 2.35), (1.2, HEAD + 3.3), (0, HEAD + 4.0)], sides=8)


def winding():
    with moving("main_shaft", (0, DRUM_Y, SHAFT), spin="x", ratio=-1.0):
        lathe("iron_forged", [(0, -4.46), (.047, -4.46), (.047, -3.9), (.1, -3.8), (.1, -1.7), (0, -1.7)], turn=Y90, sides=8, edge=.002)
        coupling(-1, 4.5)
        gear("iron_forged", 12, .1, .3, (-1.95, 0, 0), Y90, spokes=0, bore=.1, hub=.3)
    for x in (-3.6, -2.7):
        stand(x, DRUM_Y)
    z = SHAFT + .1 * (12 + 36) / 2
    with moving("drum", (0, DRUM_Y, z), spin="x", ratio=1 / 3):
        rod("iron_forged", (-2.3, 0, 0), (1.8, 0, 0), .16, 20)
        gear("iron_cast", 36, .1, .3, (-1.95, 0, 0), Y90, spokes=8, bore=.16, hub=.4)
        rod("oak", (-1.3, 0, 0), (1.3, 0, 0), DRUM_R, 32)
        for x in (-1.35, -.02, 1.35):
            tube("iron_forged", (x - .07, 0, 0), (x + .07, 0, 0), DRUM_R + .16, DRUM_R - .05, 40, .015)
        for x in (-.65, .65):
            for k in range(7):
                tube("iron_cast", (x - .24 + .08 * k, 0, 0), (x - .17 + .08 * k, 0, 0), DRUM_R + .07, DRUM_R - .02, 32, .008)
    for x in (-2.35, 1.75):
        small_bearing((x, DRUM_Y, z), (1, 0, 0), bore=.17, size=3.4, h=.36)
        box("stone_cut", (.5, 1.2, z - .35), (x, DRUM_Y, (z - .35) / 2), edge=.08)
    r = 1.1
    for i, x in enumerate((-.65, .65)):
        with moving(f"sheave_{i + 1}", (x, -r, HEAD - 1.0), spin="x", ratio=DRUM_R / r / 3):
            tube("iron_cast", (-.11, 0, 0), (.11, 0, 0), r, r - .16, 48, .02)
            for k in range(6):
                a = 2 * pi * k / 6
                beam("iron_forged", (0, 0, 0), (0, (r - .1) * math.cos(a), (r - .1) * math.sin(a)), .09, edge=.012)
            rod("steel", (-.3, 0, 0), (.3, 0, 0), .11, 16)
        for s in (-.34, .34):
            beam("oak", (x + s, -1.9, HEAD - 1.0), (x + s, .2, HEAD - 1.0), .14, edge=.02)
        rod("iron_forged", (x, DRUM_Y - .5, z + DRUM_R * .9), (x, -r - .95, HEAD - .45), .04, 8)
        rod("iron_forged", (x, 0, HEAD - 1.0), (x, 0, 4.9), .04, 8)


def cage():
    with moving("cage", (0, 0, 1.6), motion="level", axis=(0, 0, 1), rise=5.0):
        for x in (-.95, .95):
            for y in (-.7, .7):
                beam("iron_forged", (x, y, 0), (x, y, 2.0), .1, edge=.012)
        for z in (0, 2.0):
            for y in (-.7, .7):
                beam("iron_forged", (-.95, y, z), (.95, y, z), .1, edge=.012)
            for x in (-.95, .95):
                beam("iron_forged", (x, -.7, z), (x, .7, z), .1, edge=.012)
        box("oak", (1.8, 1.3, .1), (0, 0, .06), edge=.015)
        box("iron_cast", (1.4, 1.0, .8), (0, 0, .55), edge=.06)
        for k in range(14):
            lathe("coals", [(0, -.14), (.18, 0), (0, .16)], (-.45 + .15 * (k % 7), -.22 + .42 * (k // 7), 1.02), sides=7)
        for x in (-.65, .65):
            rod("iron_forged", (x, 0, 2.0), (x, 0, 3.3), .04, 8)
        beam("iron_forged", (-.95, 0, 2.0), (.95, 0, 2.0), .1, edge=.012)
    for x in (-1.15, 1.15):
        beam("oak", (x, 0, 0), (x, 0, HEAD), .16, edge=.015)


def pump():
    rod("steel", (1.55, 1.1, 0), (1.55, 1.1, 2.9), .07, 12)
    lathe("bronze", [(.3, 1.3), (.3, 2.4), (.38, 2.45), (.38, 2.6), (.1, 2.7)], (1.55, 1.1, 0), sides=24)
    pipe_end((4.5, 1.1, 2.5), (1, 0, 0))
    pipe([(1.8, 1.1, 2.2), (2.6, 1.1, 2.2), (3.4, 1.1, 2.5), (4.36, 1.1, 2.5)], radius=.16, bend=.4)
