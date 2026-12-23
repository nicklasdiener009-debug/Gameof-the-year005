"""Cooper's Filling House: cam shaft once a turn; the crown, the measure and the mallet follow their cams."""
import math

from moves import Row, moved
from workshops.moves import shared

PERIOD = 1


def special(name, does, rest, film=True):
    from cooperage.concept import ARM, drop
    if name in ("crown", "measure"):
        return Row(name, 1, lambda u: (moved(rest, z=-drop(name, u)), 1.0))
    if name == "mallet_stem":
        return Row(name, 1, lambda u: (moved(rest, z=-drop("mallet", u)), 1.0))
    if name == "mallet":
        return Row(name, 1, lambda u: (moved(rest, axis="y", angle=-math.asin(drop("mallet", u) / ARM)), 1.0))
    return shared(name, does, rest, film)


def split(thing, film=True):
    return None
