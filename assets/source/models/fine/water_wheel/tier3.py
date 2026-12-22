"""Level 3 of this machine, on top of the levels before it. See parts/upgrade.py."""
from parts.upgrade import *


def make():
    pipe([(-1.2, 1.3, 1.6), (-1.2, 3.3, 1.6), (-.8, 3.56, 4.0), (-.6, 3.56, 7.0)])
    pipe([(-.55, 3.56, 7.0), (-.55, 4.36, 7.0), (-.55, 4.36, .2)])
    for y in (3.56, 4.36):
        for x in (-.55, .55):
            lathe("bronze", [(0, 0), (.09, .02), (.05, .12), (.11, .22), (.04, .34), (0, .55)], (x, y, 7.07), sides=20)
    heart((-1.2, -3.0, 2.0), 1.1)
    kit.box("stone_cut", (.4, .4, 1.54), (-1.2, -3.0, .77), edge=.02)
