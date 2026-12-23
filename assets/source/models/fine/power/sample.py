"""The shared parts side by side, to look at them."""
from power.common import *


def make():
    belt_in(2.5, .45)
    pipe_end((-1.2, -2.5, 2.5), (0, -1, 0))
    pipe([(-1.2, -2.35, 2.5), (-1.2, -1.2, 2.5), (-1.2, -1.2, .3)], rings=[((-1.2, -1.2, 1.6), (0, 0, 1))])
    with moving("shaft", (0, .6, 1.5), spin="x", ratio=1.0):
        rod("steel", (-2.96, 0, 0), (-.6, 0, 0), .05, 32)
        claws((-3, 0, 0), (-1, 0, 0))
    bearing((-2.0, .6, 1.5), "x", .05)
    slope = math.radians(50)
    n = (0, -math.sin(slope), math.cos(slope))
    outline = [(-1.5, 0), (1.5, 0), (.4, 1.8), (-.4, 1.8)]
    tiles("slate", outline, place=(1.6, -.6, 2.2), turn=turned(slope))
    tiles("oak_dark", outline, place=(1.6, 2.6, 2.2), turn=turned(slope), tail="round")
    ridge((0.1, -.6, 2.2), (1.2, -.6 + 1.8 * math.cos(slope), 2.2 + 1.8 * math.sin(slope)), n, (-math.sin(slope), 0, math.cos(slope)))
