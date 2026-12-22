"""Level 2 of this machine, on top of the levels before it. See parts/upgrade.py."""
from parts.upgrade import *


def make():
    for s in (-1, 1):
        for y in (-1.95, -.95, .95, 1.95):
            panel(s * 3.25, y, .84, .35, s * pi / 2)
    heart((-2.3, -2.2, 2.0), 1.1)
    kit.box("stone_cut", (.4, .4, 1.54), (-2.3, -2.2, .77), edge=.02)
