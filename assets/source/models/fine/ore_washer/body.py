"""Ore rides a belt into the south end of a drum of oak slats that turns half under water in a stone tank, and leaves
washed at the north. The drive shaft comes in from the west, bevels to a line shaft along the tank and turns the drum by
a toothed hoop. Water comes by pipe; the mud settles in a pit beside the tank.
"""
from parts.machine import *
from power.common import pipe, pipe_end

R, AXIS = 1.5, 2.5


def make():
    tank()
    drum()
    drive_()
    water()
    gallows()
    belt_in("belt_in_1", 0, -6.0, 1.9)
    belt_out("belt_out_1", 0, 6.0, 1.9)


def tank():
    box("stone_cut", (4.4, 8.6, .4), (0, 0, .2), edge=.06)
    for x in (-2.0, 2.0):
        flat_wall("stone_cut", 8.6, 1.5, .4, .3, .8, (x, 0, .4), turned(0, 0, pi / 2 if x > 0 else -pi / 2))
        box("stone_cut", (.55, 8.8, .18), (x, 0, 1.98), edge=.04)
    for y in (-4.1, 4.1):
        flat_wall("stone_cut", 3.6, 1.2, .4, .3, .7, (0, y, .4), turned(0, 0, 0 if y < 0 else pi))
    box("liquid", (3.6, 7.8, .05), (0, 0, 1.45), edge=0)
    box("stone_cut", (2.0, 3.0, .3), (3.1, 2.0, .15), edge=.05)
    box("coals", (1.5, 2.5, .1), (3.1, 2.0, .34), edge=.02)
    beam("iron_cast", (2.0, 2.0, 1.3), (3.0, 2.0, .7), .5, .12, edge=.02)


def drum():
    with moving("drum", (0, 0, AXIS), spin="y", ratio=.25):
        for k in range(28):
            a = 2 * pi * k / 28
            beam("oak", (R * math.cos(a), -3.4, R * math.sin(a)), (R * math.cos(a), 3.4, R * math.sin(a)), .2, .07, edge=.012, turn=a) if False else \
                beam("oak", (R * math.cos(a), -3.4, R * math.sin(a)), (R * math.cos(a), 3.4, R * math.sin(a)), .12, edge=.012)
        for y in (-3.3, -1.65, 0, 1.65, 3.3):
            tube("iron_forged", (0, y - .1, 0), (0, y + .1, 0), R + .17, R + .03, 48, .015)
        for k in range(48):
            a = k * .42
            y = -3.0 + 6.0 * k / 47
            box("iron_cast", (.5, .09, .2), ((R - .18) * math.cos(a), y, (R - .18) * math.sin(a)), turned(0, -a, 0), edge=.012)
        gear("iron_cast", 48, .07, .22, (0, 2.55, 0), X90, spokes=0, bore=R + .1, hub=R + .2)
    for y in (-3.3, 3.3):
        for x in (-1.0, 1.0):
            z = AXIS - math.sqrt((R + .17 + .28) ** 2 - x * x)
            tube("iron_cast", (x, y - .16, z), (x, y + .16, z), .28, .07, 24, .015)
            rod("steel", (x, y - .35, z), (x, y + .35, z), .07, 12)
            for s in (-.3, .3):
                box("iron_forged", (.22, .08, max(.1, z - .4)), (x, y + s, (z + .4) / 2), edge=.015)


def drive_():
    # pinion under the hoop's west side, on a line shaft along y
    r_hoop, r_pin = .07 * 48 / 2, .07 * 14 / 2
    x = -(r_hoop + r_pin) * math.cos(.35)
    z = AXIS - (r_hoop + r_pin) * math.sin(.35)
    with moving("line_shaft", (x, 0, z), spin="y", ratio=-.25 * 48 / 14):
        rod("iron_forged", (0, -.6, 0), (0, 2.9, 0), .08, 16)
        gear("iron_forged", 14, .07, .26, (0, 2.55, 0), X90, spokes=0, bore=.08, hub=.2)
        gear("iron_cast", 20, .06, .14, (0, -.4, 0), X90, spokes=5, bore=.08, hub=.18)
    with moving("main_shaft", (0, -.4, SHAFT), spin="x", ratio=-1.0):
        lathe("iron_forged", [(0, -2.96), (.047, -2.96), (.047, -2.3), (.08, -2.2), (.08, x - .2), (0, x - .2)], turn=Y90, sides=8, edge=.002)
        coupling(-1, 3.0)
        gear("iron_cast", 20, .06, .14, (x - .14, 0, 0), Y90, spokes=5, bore=.08, hub=.18)
    stand(-2.6, -.4)
    for y in (.6, 1.8):
        small_bearing((x, y, z), (0, 1, 0), bore=.09, size=1.6, h=.3)
        beam("iron_forged", (x, y, z - .2), (-2.0, y, 1.9), .14, edge=.02)


def water():
    pipe_end((-3.0, 2.2, 2.5), (-1, 0, 0))
    pipe([(-2.86, 2.2, 2.5), (-2.2, 2.2, 2.5), (-2.2, 2.2, 4.6), (0, 2.2, 4.6), (0, 2.2, 4.2)], radius=.16, bend=.4)
    lathe("bronze", [(.16, .0), (.45, -.3), (.42, -.34), (0, -.34)], (0, 2.2, 4.2), sides=24)


def gallows():
    for y in (-4.45, 4.45):
        for x in (-1.9, 1.9):
            beam("oak", (x, y, 0), (x * .55, y, 5.2), .3, edge=.03)
        beam("oak", (-1.3, y, 5.2), (1.3, y, 5.2), .3, edge=.03)
        pointed_stones("oak", 1.9, 3.6, .2, .2, (0, y, 0), sharp=.9, stones=5)
    beam("oak", (0, -4.45, 5.35), (0, 4.45, 5.35), .24, edge=.03)
