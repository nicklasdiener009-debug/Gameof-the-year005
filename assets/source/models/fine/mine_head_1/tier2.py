"""Level 2 of this machine, on top of the levels before it. See parts/upgrade.py."""
from parts.upgrade import *


def make():
    for s in (-1, 1):
        braces((s * .60, -1.90, .7), (s * .60, -.50, .7), (s * .60, -.50, 2.3), (s * .60, -1.90, 2.3))
        braces((s * .60, -1.90, 2.45), (s * .60, -.50, 2.45), (s * .60, -.50, 4.5), (s * .60, -1.90, 4.5))
        for y in (-2.25, -1.15, 1.05):
            panel(s * 3.3, y, .94, .45, s * pi / 2)
    heart((2.2, -1.9, 2.0), 1.3)
    kit.box("stone_cut", (.45, .45, 1.45), (2.2, -1.9, .72), edge=.02)
