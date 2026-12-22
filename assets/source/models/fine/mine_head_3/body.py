"""A stone arcade carries a high braced tower with three rope wheels on two levels and two buckets in the deep shaft."""
from parts.headframe import *


def make():
    arcade(6.0, 6.0, 4.2)
    tower(6.0, 6.0, 2.8, 2.6, 4.2, 15.6, 5, .34)
    sheave(0, 0, 16.0, 1.45, "sheave_top")
    for x, z, k in ((-1.25, 5.6, "west"), (1.25, 9.8, "east")):
        sheave(x, 0, 12.6, .95, f"sheave_{k}")
        bucket(x, .9, z, f"bucket_{k}", f"rope_{k}", 12.6)
    for y in (-1.6, 1.6):
        kit.beam("oak", (-1.9, y, 14.4), (1.9, y, 14.4), .3, edge=.02)
    for x in (-1.25, 0, 1.25):
        kit.beam("oak", (x, -1.7, 12.25 if x else 15.6), (x, 1.7, 12.25 if x else 15.6), .2, edge=.015)
    slate_roof(16.6, 2.3, 1.5, 3.8)
    gallery(3.0, 4.5)
    gallery(1.95, 10.0)
    drum(-4.6, 2.6, 1.35, 2.8)
    lay_shaft(-4.6, .62, 2.05)
    rod("rope", (0, -4.6, 3.95), (0, -1.4, 16.4), .045, 8)
    shaft_in(4.5)
    outlet(6.0)
    for x in (-3.9, 3.9):
        heart((x, 2.8, 2.0), 1.5)
    mark("dust_1", (0, 3.4, 3.0), size=2.0)
