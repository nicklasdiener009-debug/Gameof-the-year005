"""How the river dock moves: the shafts and the great treadwheel by the drive shaft, the ends of the belts; the crane's
jib swings from the boat to the quay and back once in 16 turns."""
import math

from moves import Row, moved
from parts.machine import belt_moves


def special(name, does, rest, film=True):
    if "swing" in does:
        return Row(name, 16, lambda u: (moved(rest, axis="z", angle=math.radians(does["swing"]) * math.sin(2 * math.pi * u)), 1.0))
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
