"""Two rope wheels side by side on one tall braced tower, a double-geared winch drum behind it, a slate hood."""
from parts.headframe import *


def make():
    tower(4.4, 4.0, 2.6, 2.2, 0, 10.2, 4)
    for x in (-.75, .75):
        sheave(x, 0, 10.4, 1.05)
        lathe("oak_dark", [(0, 0), (.5, 0), (.44, .9), (.52, 1.0), (0, 1.0)], (x, 1.0, 3.6 if x < 0 else 6.2), sides=24)
    for s in (-1, 1):
        kit.plate("slate", [(0, 12.0), (s * 1.9, 10.9), (s * 1.9, 10.75), (0, 11.82)], 2.9, (0, 0, 0), X90, edge=.01)
    drum(-3.0, 2.3, 1.1, 2.2)
    for x in (-.75, .75):
        rod("rope", (x, -3.0, 3.4), (x, -1.0, 10.9), .035, 8)
    shaft_in(3.5)
    outlet(4.5)
    heart((2.7, 2.2, 2.0), 1.3)
