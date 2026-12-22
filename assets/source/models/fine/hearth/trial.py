"""A few parts to try the kit: joint, gear, arch, bricks."""
from kit import *

SOOT = [((0, 0, 1.4), .5, .8)]


def make():
    box("oak", (.16, .16, 1.4), (-.7, 0, .75))
    box("iron_forged", (.18, .18, .12), (-.7, 0, .06), edge=.006)
    for x in (-1, 1):
        bolt((-.7 + .091 * x, 0, .06), towards((x, 0, 0)))
        bolt((-.7, .091 * x, .06), towards((0, x, 0)))
    beam("oak", (-.7, 0, 1.1), (-.25, 0, 1.45), .1)
    round_wall("brick_fire", lambda t: (.4 - .05 * t, .3 + .9 * t), 12, 16, place=(.4, 0, 0))
    pointed_frame("iron_cast", .5, .35, .05, .05, (.4, -.6, 0), X90)
    with moving("wheel", (1.2, -.2, .7), spin="y"):
        gear("bronze", 36, .02, .05, turn=X90)
        rod("steel", (0, -.2, 0), (0, .2, 0), .03)
    lathe("copper", [(.02, 0), (.12, .02), (.14, .1), (.1, .2), (.03, .24), (0, .24)], (1.2, -.6, 0), edge=.002)
    for i in range(6):
        rivet((.2 + i * .06, -.45, .03), towards((0, 0, 1)))
    chain("iron_forged", (1.7, 0, 0), (1.7, 0, .8))
    sweep("leather", [(1.7 + .1 * math.cos(t / 4), .4 + .1 * math.sin(t / 4), t * .02) for t in range(40)], .03)
    mark("fire_1", (.4, 0, 1.2))
