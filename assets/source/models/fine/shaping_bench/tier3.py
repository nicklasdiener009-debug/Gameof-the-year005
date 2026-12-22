"""Level 3, drawn onto the grown machine (lifted by 1.6 m above 3.05 m). See parts/upgrade.py."""
from parts.upgrade import *
from shaping_bench import raised


def make():
    posts((-.572, .572), (-.36, .36), (1.35, 2.0, 2.65, 3.5, 4.4), .13, .12, "bronze")
    hung_heart(0, -.86, 4.85, 1.1, .48, "bronze")
    raised.make(1.6, "bronze")
    for y in (-.56, .56):
        spire(0, y, 6.0, .7)
