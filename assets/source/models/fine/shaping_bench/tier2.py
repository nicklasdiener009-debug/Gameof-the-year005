"""Level 2, drawn onto the grown machine (lifted by 0.8 m above 3.05 m). See parts/upgrade.py."""
from parts.upgrade import *
from shaping_bench import raised


def make():
    posts((-.572, .572), (-.36, .36), (1.35, 2.4, 3.55), .13, .12, "iron_forged")
    hung_heart(0, -.78, 4.05, .8, .40)
    raised.make(.8, "iron_forged")
