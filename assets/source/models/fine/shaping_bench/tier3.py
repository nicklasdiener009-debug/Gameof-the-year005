"""Level 3 of this machine, on top of the levels before it. See parts/upgrade.py."""
from parts.upgrade import *


def make():
    ribs(1.0, -1.38, 1.38, 4.3, .8)
    for s in (-1, 1):
        for y in (-1.38, 1.38):
            kit.box("stone_cut", (.3, .3, .25), (s * 1.0, y, .12), edge=.02)
            rod("iron_forged", (s * 1.0, y, 0), (s * 1.0, y, 4.3), .04, 12)
        pipe([(s * 1.9, -1.2, .2), (s * 1.9, -1.2, 2.6), (s * .9, -.5, 3.4), (s * .5, -.36, 3.4)])
    heart((-1.9, 1.2, 2.1), 1.1)
    kit.box("stone_cut", (.4, .4, 1.64), (-1.9, 1.2, .82), edge=.02)
