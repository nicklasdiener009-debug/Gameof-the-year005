"""Level 3 of this machine, on top of the levels before it. See parts/upgrade.py."""
from parts.upgrade import *


def make():
    ribs(1.5, -2.7, 1.2, 3.6, 1.1)
    for s in (-1, 1):
        pipe([(s * 2.2, -1.9, 1.7), (s * 1.5, -2.6, 1.7), (s * 1.5, -2.6, 4.2), (s * .60, -1.90, 4.6)])
        for y in (-2.7, 1.2):
            rod("iron_forged", (s * 1.5, y, 0), (s * 1.5, y, 3.6), .045, 12)
            kit.box("stone_cut", (.3, .3, .3), (s * 1.5, y, .15), edge=.02)
    heart((-2.2, -1.9, 2.0), 1.3)
    kit.box("stone_cut", (.45, .45, 1.45), (-2.2, -1.9, .72), edge=.02)
