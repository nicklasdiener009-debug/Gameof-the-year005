"""Cooper's Filling House: the crown, the measure and the mallet follow their cams, the counterweight levers follow them;
the belt runs with the shaft."""
import math

from cooperage.const import ARM, BEAM_X, drop
from moves import Row, moved
from parts.machine import belt_moves
from workshops.moves import shared

PERIOD = 1


def special(name, does, rest, film=True):
    if name in ("crown", "measure"):
        return Row(name, 1, lambda u: (moved(rest, z=-drop(name, u)), 1.0))
    if name == "mallet_stem":
        return Row(name, 1, lambda u: (moved(rest, z=-drop("mallet", u)), 1.0))
    if name == "mallet":
        return Row(name, 1, lambda u: (moved(rest, axis="y", angle=-math.asin(drop("mallet", u) / ARM)), 1.0))
    if name in ("lever_crown", "lever_measure"):
        of = name.split("_")[1]
        return Row(name, 1, lambda u: (moved(rest, axis="y", angle=math.asin(drop(of, u) / BEAM_X)), 1.0))
    return belt_moves(name, does, rest, film) or shared(name, does, rest, film)


def split(thing, film=True):
    return None
