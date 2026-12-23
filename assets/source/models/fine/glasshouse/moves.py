"""The glasshouse stands still but for the end of its belt; its roof vents wait for the game."""
import math

from moves import Row, moved
from parts.machine import belt_moves


def special(name, does, rest, film=True):
    if does.get("motion") == "open" and film:
        part = lambda u: .5 - .5 * math.cos(2 * math.pi * u)
        return Row(name, 6, lambda u: (moved(rest, axis=does["axis"], angle=math.radians(does["amplitude"]) * part(u)), 1.0))
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
