"""A stone arcade carries a high braced tower with three rope wheels on two levels; two winch drums, north and south."""
from parts.headframe import *


def make():
    arcade(6.0, 6.0, 4.2)
    tower(6.0, 6.0, 2.8, 2.6, 4.2, 15.6, 5, .34)
    sheave(0, 0, 16.0, 1.45)
    for x in (-1.25, 1.25):
        sheave(x, 0, 12.6, .95)
    for y in (-1.6, 1.6):
        kit.beam("oak", (-1.9, y, 14.4), (1.9, y, 14.4), .3, edge=.02)
    for s in (-1, 1):
        kit.plate("slate", [(0, 18.0), (s * 2.3, 16.6), (s * 2.3, 16.4), (0, 17.75)], 3.8, (0, 0, 0), X90, edge=.012)
    ribs(2.0, -1.9, 1.9, 15.9, 1.6, .06)
    drum(-4.6, 2.6, 1.35, 2.8)
    rod("rope", (0, -4.6, 3.95), (0, -1.4, 16.4), .045, 8)
    for i in range(7):
        lathe("iron_forged", [(0, 0), (.3, 0), (.42, .5), (.45, .55), (0, .5)], (.9, 0, 1.2 + i * 1.9), sides=20)
    rod("rope", (.9, 0, .2), (.9, 0, 15.5), .03, 8)
    shaft_in(4.5)
    outlet(6.0)
    for x in (-3.9, 3.9):
        heart((x, 2.8, 2.0), 1.5)
