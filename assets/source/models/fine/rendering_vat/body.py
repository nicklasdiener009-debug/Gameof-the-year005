"""A riveted cauldron hangs in a round brick firebox. The drive shaft from the west goes up a standing shaft in an iron
frame and bevels over to stir the vat from above. Slag arrives by belt at the south hopper, water and tar by pipe; what is
rendered down runs out of the taps in the north.
"""
from parts.machine import *
from power.common import pipe, pipe_end

HIGH = 6.6


def make():
    firebox()
    vat()
    frame()
    drive_()
    feed()


def firebox():
    lathe("stone_cut", [(2.3, 0), (2.3, .3), (2.1, .4)], sides=48, edge=.03)

    def leave(a, z):
        return z < 1.5 and abs(math.atan2(math.sin(a + pi / 2 - .9), math.cos(a + pi / 2 - .9))) < .3
    round_wall("brick_laid", lambda t: (2.05 - .1 * t, .35 + 1.75 * t), 9, 36, deep=.35, edge=.01, leave=leave)
    a = -pi / 2 + .9
    pointed_frame("iron_forged", 1.0, .9, .18, .3, (1.98 * math.cos(a), 1.98 * math.sin(a), .35), turned(0, 0, a + pi / 2) @ X90)
    lathe("fire", [(1.0, .4), (.7, .9), (.3, 1.2), (0, 1.5)], sides=16)
    mark("fire_1", (0, 0, .9))
    tube("iron_forged", (0, 0, 2.05), (0, 0, 2.3), 2.15, 1.7, 48, .03)


def vat():
    lathe("iron_cast", [(0, 1.3), (1.0, 1.45), (1.55, 1.95), (1.8, 2.7), (1.75, 4.2), (1.9, 4.3), (1.9, 4.45), (1.4, 4.9), (.5, 5.25), (.25, 5.3), (.25, 5.45), (.14, 5.45)], sides=48)
    for z, r in ((2.75, 1.8), (3.5, 1.775)):
        lathe("bronze", [(r - .02, z - .12), (r + .07, z - .08), (r + .07, z + .08), (r - .02, z + .12)], sides=48)
    for k in range(24):
        a = 2 * pi * k / 24
        nut((1.83 * math.cos(a), 1.83 * math.sin(a), 4.47), None, .09)
    for x in (-.6, .6):
        pipe([(x, 1.6, 2.2), (x, 2.5, 2.2), (x, 2.5, 1.2)], radius=.12, bend=.3)
        rod("brass", (x - .2, 2.5, 2.4), (x + .2, 2.5, 2.4), .03, 8)
    box("stone_cut", (2.2, .8, .6), (0, 2.6, .3), edge=.08)
    pipe([(1.0, -1.1, 4.8), (1.6, -1.8, 5.4), (1.6, -1.8, 7.4)], radius=.22, bend=.5)
    lathe("iron_forged", [(.22, 0), (.45, .25), (.1, .6), (0, .65)], (1.6, -1.8, 7.4), sides=16)
    mark("smoke_1", (1.6, -1.8, 8.0))


def frame():
    for x in (-2.45, 2.45):
        for y in (-.9, .9):
            beam("iron_forged", (x, y, 0), (x * .9, y * .4, HIGH), .2, edge=.02)
        for z in (2.6, 4.8):
            w = .9 - .54 * z / HIGH
            beam("iron_forged", (x * (1 - .1 * z / HIGH), -w, z), (x * (1 - .1 * z / HIGH), w, z), .1, edge=.015)
    for y in (-.36, .36):
        beam("oak", (-2.5, y, HIGH), (2.5, y, HIGH), .26, edge=.03)
        sweep("iron_forged", [(x, y, z) for x, z in [(-2.2, 4.8)] + [(2.2 * math.cos(pi - pi * i / 16), HIGH - .15 - 1.65 * (1 - math.sin(pi * i / 16))) for i in range(1, 16)] + [(2.2, 4.8)]], rect(.1, .12), edge=.012)


def drive_():
    top = HIGH + .65
    with moving("main_shaft", (0, 0, SHAFT), spin="x", ratio=-1.0):
        lathe("iron_forged", [(0, -2.96), (.047, -2.96), (.047, -2.7), (.08, -2.65), (.08, -2.25), (0, -2.25)], turn=Y90, sides=8, edge=.002)
        coupling(-1, 3.0)
        gear("iron_forged", 16, .045, .12, (-2.38, 0, 0), Y90, spokes=0, bore=.08, hub=.15)
    x = -2.72
    with moving("standing_shaft", (-2.0, 0, 0), spin="z", ratio=1.0):
        rod("iron_forged", (0, 0, .9), (0, 0, top + .2), .08, 16)
        gear("iron_forged", 16, .045, .12, (0, 0, SHAFT - .38), spokes=0, bore=.08, hub=.15)
        gear("iron_cast", 16, .06, .14, (0, 0, top - .5), spokes=5, bore=.08, hub=.15)
    with moving("top_shaft", (0, 0, top), spin="x", ratio=1.0):
        rod("iron_forged", (-1.7, 0, 0), (.5, 0, 0), .08, 16)
        gear("iron_cast", 16, .06, .14, (-1.5, 0, 0), Y90, spokes=5, bore=.08, hub=.15)
        gear("iron_forged", 14, .08, .16, (-.55, 0, 0), Y90, spokes=0, bore=.08, hub=.2)
    with moving("stirrer", (0, 0, 0), spin="z", ratio=.35):
        rod("iron_forged", (0, 0, 2.0), (0, 0, HIGH + .15), .11, 16)
        gear("iron_cast", 40, .08, .18, (0, 0, HIGH + .28), spokes=8, bore=.11, hub=.3)
    small_bearing((0, 0, HIGH - .1), (0, 0, 1), bore=.12, size=2.2, h=.2)
    for z in (1.0, 4.6):
        small_bearing((-2.0, 0, z), (0, 0, 1), bore=.09, size=1.6, h=.25)
    for y in (-.36, .36):
        beam("oak", (.45, y, HIGH), (.45, y, top), .18, edge=.02)
    box("oak", (.16, .9, .16), (.45, 0, top - .16), edge=.02)


def feed():
    belt_in("belt_in_1", 0, -3.0, 1.0)
    beam("iron_cast", (0, -2.0, 1.15), (0, -2.0, 4.6), .25, .12, edge=.02)
    for i in range(9):
        box("iron_forged", (.6, .3, .3), (0, -2.15, 1.3 + .38 * i), edge=.04)
    beam("iron_cast", (0, -2.0, 4.6), (0, -1.0, 4.9), .7, .14, edge=.03)
    pipe_end((-3.0, 1.8, 2.5), (-1, 0, 0))
    pipe([(-2.86, 1.8, 2.5), (-2.2, 1.8, 2.5), (-1.5, .8, 2.5)], radius=.16, bend=.4)
