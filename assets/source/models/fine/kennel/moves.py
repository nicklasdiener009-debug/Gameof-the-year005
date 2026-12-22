"""The kennel has no shaft; its grilles and flap wait for the game. Its belt ends run as belts do. Only in our films
they open and close once in 6 turns."""
import math

from mathutils import Matrix

from moves import Row, moved
from parts.machine import belt_moves


def special(name, does, rest, film=True):
    if does.get("motion") == "open" and film:
        part = lambda u: .5 - .5 * math.cos(2 * math.pi * u)
        if "rise" in does:
            return Row(name, 6, lambda u: (Matrix.Translation((0, 0, does["rise"] * part(u))) @ rest, 1.0))
        return Row(name, 6, lambda u: (moved(rest, axis=does["axis"], angle=math.radians(does["amplitude"]) * part(u)), 1.0))
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
