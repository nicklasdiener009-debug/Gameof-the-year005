"""Two rope wheels side by side on one tall braced tower, a double-geared winch drum behind it, a slate hood."""
from parts.headframe import *


def make():
    tower(4.4, 4.0, 2.6, 2.2, 0, 10.2, 4)
    for x, z, k in ((-.75, 3.6, "west"), (.75, 7.4, "east")):
        sheave(x, 0, 10.5, 1.05, f"sheave_{k}")
        bucket(x, 1.0, z, f"bucket_{k}", f"rope_{k}", 10.5)
    for x in (-.75, .75):
        rod("rope", (x, -3.0, 3.4), (x, -1.02, 10.7), .035, 8)
    slate_roof(10.9, 1.9, 1.1, 2.9)
    gallery(1.75, 4.9)
    drum(-3.0, 2.3, 1.1, 2.2)
    lay_shaft(-3.0, .55, 1.65)
    shaft_in(3.5)
    outlet(4.5)
    heart((2.7, 2.2, 2.0), 1.3)
    mark("dust_1", (0, 1.9, 3.0), size=1.5)
