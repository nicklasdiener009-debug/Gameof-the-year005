"""Level 3 of this machine, on top of the levels before it. See parts/upgrade.py."""
from parts.upgrade import *


def make():
    for x in (-2.3, 2.3):
        for y in (-2.2, 2.2):
            kit.box("stone_cut", (.34, .34, .3), (x, y, .15), edge=.02)
            rod("iron_forged", (x, y, 0), (x, y, 4.3), .05, 12)
    ribs(2.3, -2.2, 2.2, 4.3, 1.4, .045)
    pipe([(2.3, 2.2, 1.7), (2.3, -2.2, 1.7), (2.3, -2.2, 4.0)])
    heart((2.3, 2.2, 2.0), 1.1)
