"""Level 2, drawn onto the grown machine (lifted by 0.8 m above 3 m). See parts/upgrade.py."""
from parts.upgrade import *


def make():
    for y, x in ((-1.95, 1.45), (1.05, 1.75)):
        posts((-x, x), (y,), (1.0, 2.9, 5.2), .30, .30, "iron_forged")
    drum(-.15, 3.0, 4.35, .82)
    hung_heart(0, -2.75, 4.2, 1.2, .45)
