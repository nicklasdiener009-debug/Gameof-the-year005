"""A stone pond on pointed arches fills from a pipe. A sluice in its south wall lets the water down a wooden chute on
to the top of a great wheel; the wheel drives the shaft to the west through a pair of gears. The depth of the pond and the
gate show the game's state.
"""
from parts.machine import *
from power.common import pipe, pipe_end

FLOOR = 6.2
WY, WZ, WR = -3.6, 3.1, 2.7


def make():
    pond()
    wheel()
    drive_()


def pond():
    for x in (-4.5, -1.5, 1.5, 4.5):
        for y in (.4, 3.6, 6.8):
            box("stone_cut", (.9, .9, FLOOR - 1.7), (x, y, (FLOOR - 1.7) / 2), edge=.08)
    for y in (.4, 6.8):
        for x in (-3.0, 0, 3.0):
            pointed_stones("stone_cut", 2.1, FLOOR - 1.7, .4, .8, (x, y, 0), sharp=.8, stones=7)
    box("stone_cut", (10.4, 7.8, .5), (0, 3.6, FLOOR - .1), edge=.08)
    for y, turn_ in ((-.1, 0), (7.3, pi)):
        flat_wall("stone_cut", 10.4, 2.0, .45, .4, 1.1, (0, y, FLOOR + .15), turned(0, 0, turn_),
                  keep=(lambda x, z: not (abs(x) < .8 and z > .3)) if turn_ == 0 else None)
    for x, turn_ in ((-5.0, -pi / 2), (5.0, pi / 2)):
        flat_wall("stone_cut", 7.0, 2.0, .45, .4, 1.1, (x, 3.6, FLOOR + .15), turned(0, 0, turn_))
    with moving("fill", (0, 3.6, FLOOR + .2), motion="level", axis=(0, 0, 1), rise=1.3):
        box("liquid", (9.6, 6.9, .08), (0, 0, .35), edge=0)
    with moving("gate", (0, -.15, FLOOR + .45), motion="level", axis=(0, 0, 1), rise=.9):
        for k in range(4):
            box("oak", (1.7, .16, .34), (0, 0, .2 + .35 * k), edge=.02)
        rod("iron_forged", (0, 0, 1.4), (0, 0, 3.0), .06, 10)
    for x in (-1.0, 1.0):
        beam("oak", (x, -.15, FLOOR + .2), (x, -.15, FLOOR + 3.0), .24, edge=.03)
    beam("oak", (-1.2, -.15, FLOOR + 3.0), (1.2, -.15, FLOOR + 3.0), .26, edge=.03)
    for x in (-.75, .75):
        beam("oak", (x, -.2, FLOOR + .55), (x, WY + .5, WZ + WR + .55), .1, .5, edge=.02)
    beam("oak", (0, -.2, FLOOR + .3), (0, WY + .5, WZ + WR + .3), 1.5, .08, edge=.015)
    pipe_end((-6.0, 5.0, 2.5), (-1, 0, 0))
    pipe([(-5.86, 5.0, 2.5), (-5.5, 5.0, 2.5), (-5.5, 5.0, 8.7), (-4.5, 5.0, 8.7), (-4.5, 5.0, 8.2)], radius=.2, bend=.35)


def wheel():
    with moving("wheel", (0, WY, WZ), spin="x", ratio=1 / 3):
        rod("iron_forged", (-2.2, 0, 0), (1.5, 0, 0), .18, 20)
        for x in (-.85, .85):
            tube("oak", (x - .08, 0, 0), (x + .08, 0, 0), WR, WR - .45, 64, .02)
            tube("iron_forged", (x - .1, 0, 0), (x + .1, 0, 0), WR + .03, WR - .05, 64, .01)
            for k in range(8):
                a = 2 * pi * k / 8
                beam("oak", (x, 0, 0), (x, (WR - .3) * math.cos(a), (WR - .3) * math.sin(a)), .18, edge=.02)
        for k in range(32):
            a = 2 * pi * k / 32
            p = lambda r, t: (r * math.cos(t), r * math.sin(t))
            (y0, z0), (y1, z1) = p(WR - .42, a), p(WR - .03, a + .14)
            beam("oak", (0, y0, z0), (0, y1, z1), .06, 1.62, edge=.008) if False else \
                plate("oak", [(y0, z0), (y1, z1), (y1 * .99, z1 * .99), (y0 * .97, z0 * .97)], 1.62, (0, 0, 0), SIDE, edge=.006)
        tube("oak", (-.8, 0, 0), (.8, 0, 0), WR - .42, WR - .48, 64, .01)
        gear("iron_cast", 40, .09, .24, (-1.8, 0, 0), Y90, spokes=8, bore=.18, hub=.4)
    for x in (-2.2, 1.35):
        small_bearing((x, WY, WZ), (1, 0, 0), bore=.19, size=4.0, h=.4)
        box("stone_cut", (.6, 1.3, WZ - .4), (x, WY, (WZ - .4) / 2), edge=.08)
    box("stone_cut", (3.0, 6.4, .3), (0, WY, .15), edge=.05)
    box("liquid", (2.0, 5.6, .05), (0, WY, .34), edge=0)


def drive_():
    c = .09 * (40 + 14) / 2
    dy = math.sqrt(c * c - (WZ - SHAFT) ** 2)
    with moving("main_shaft", (0, WY + dy, SHAFT), spin="x", ratio=-20 / 21):
        lathe("iron_forged", [(0, -5.96), (.047, -5.96), (.047, -5.2), (.1, -5.1), (.1, -1.6), (0, -1.6)], turn=Y90, sides=8, edge=.002)
        coupling(-1, 6.0)
        gear("iron_forged", 14, .09, .28, (-1.8, 0, 0), Y90, spokes=0, bore=.1, hub=.3)
    for x in (-5.3, -2.6):
        stand(x, WY + dy)
