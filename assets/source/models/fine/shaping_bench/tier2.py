"""Level 2 of this machine, on top of the levels before it. See parts/upgrade.py."""
from parts.upgrade import *


def make():
    for s in (-1, 1):
        for y in (-2.45, -1.35, 1.35, 2.45):
            panel(s * 1.85, y, .94, .4, s * pi / 2)
        braces((s * .57, -.36, 1.2), (s * .57, .36, 1.2), (s * .57, .36, 3.0), (s * .57, -.36, 3.0))
    heart((1.9, 1.2, 2.1), 1.1)
    kit.box("stone_cut", (.4, .4, 1.64), (1.9, 1.2, .82), edge=.02)
