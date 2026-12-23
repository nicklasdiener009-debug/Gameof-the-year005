"""The expedition gate has no shaft. Its twelve blades wait for the game, which opens them by `open`; in our films they
open and close once in 9 turns."""
import math

from moves import Row, moved


def special(name, does, rest, film=True):
    if does.get("motion") == "open" and film:
        part = lambda u: .5 - .5 * math.cos(2 * math.pi * u)
        return Row(name, 9, lambda u: (moved(rest, axis=does["axis"], angle=math.radians(does["amplitude"]) * part(u)), 1.0))
    return None


def split(thing, film=True):
    return None
