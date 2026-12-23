"""Level 3, drawn onto the grown machine (lifted by 2.4 m above 4.7 m). See parts/upgrade.py."""
from parts.upgrade import *


def make():
    posts((-1.69, 1.69), (-1.90, -.50), (1.5, 2.6, 4.0, 5.3, 6.9), .18, .15, "bronze")
    hung_heart(0, -2.45, 8.2, 1.6, .52, "bronze")
    for y in (-1.9, -.5):
        spire(0, y, 10.55, 1.2)
