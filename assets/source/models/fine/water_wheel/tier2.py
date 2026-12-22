"""Level 2 of this machine, on top of the levels before it. See parts/upgrade.py."""
from parts.upgrade import *


def make():
    for y in (-3.3, -2.2, -1.1, 1.1, 2.2):
        panel(-1.38, y, .94, .4, -pi / 2)
    for x in (-.55, .55):
        braces((x, 3.56, .9), (x, 4.36, .9), (x, 4.36, 4.0), (x, 3.56, 4.0))
        braces((x, 3.56, 4.1), (x, 4.36, 4.1), (x, 4.36, 6.9), (x, 3.56, 6.9))
    heart((-1.2, 1.3, 2.0), 1.1)
    kit.box("stone_cut", (.4, .4, 1.54), (-1.2, 1.3, .77), edge=.02)
