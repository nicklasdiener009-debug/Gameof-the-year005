"""Level 3, drawn onto the grown machine (lifted by 1.6 m above 3 m). See parts/upgrade.py."""
from parts.upgrade import *


def make():
    for y, x in ((-1.95, 1.45), (1.05, 1.75)):
        posts((-x, x), (y,), (1.0, 2.1, 3.1, 4.6, 6.0), .30, .30, "bronze")
    drum(-.15, 3.0, 5.15, .84, "bronze")
    hung_heart(0, -2.85, 5.0, 1.6, .55, "bronze")
    for y, x in ((-1.95, 1.45), (1.05, 1.75)):
        for s in (-1, 1):
            spire(s * x, y, 6.55, .9)
