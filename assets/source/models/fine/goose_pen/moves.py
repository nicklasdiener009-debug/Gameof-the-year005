"""How the goose pen moves: the end of its belt and the auger that hangs on it, and the alarm bell, which waits for the game."""
import math

from moves import Row, moved
from parts.machine import belt_moves


def special(name, does, rest, film=True):
    if "turns" in does:
        return Row(name, 1 / abs(does["turns"]), lambda u: (moved(rest, axis="x", angle=math.copysign(2 * math.pi * u, does["turns"])), 1.0))
    if does.get("motion") == "open" and film:
        swing = lambda u: math.sin(2 * math.pi * 3 * u)
        return Row(name, 3, lambda u: (moved(rest, axis=does["axis"], angle=math.radians(does["amplitude"]) * swing(u)), 1.0))
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
