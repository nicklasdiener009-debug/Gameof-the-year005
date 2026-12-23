"""The winch turns one way and back: one bucket comes up as the other goes down. Rope paid out equals the turn of each wheel."""
import math

from moves import Row, moved

PERIOD = 12
WAY = 3.6 / 2            # metres a bucket goes up and down from the middle


def up(k, u):
    """How far the bucket k stands above where it was built, at share u of the period."""
    return (1 if k == "west" else -1) * WAY * (1 - math.cos(2 * math.pi * u))


def special(name, does, rest, film=True):
    k = name.split("_")[-1]
    if "hang" in does:
        return Row(name, PERIOD, lambda u: (rest, does["hang"] - up(k, u)))
    if "bucket" in does:
        return Row(name, PERIOD, lambda u: (moved(rest, z=up(k, u)), 1.0))
    if "sheave" in does:
        k = "west" if k == "top" else k
        return Row(name, PERIOD, lambda u: (moved(rest, axis="x", angle=up(k, u) / does["sheave"]), 1.0))
    if "drum" in does:
        return Row(name, PERIOD, lambda u: (moved(rest, axis="x", angle=up("west", u) / does["drum"]), 1.0))
    return None


def split(thing, film=True):
    return None
