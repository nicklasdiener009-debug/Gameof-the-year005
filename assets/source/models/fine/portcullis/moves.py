"""Nothing in the portcullis turns with a shaft: the game moves its parts by `open`, 0 shut to 1 free, each by its own `rise` or
`amplitude`. For a film here T runs from 0 to 1 and back. The anchor has `clicks`: it swings to and fro so many times on
the way, angle = amplitude x sin(2 pi x clicks / 2 x open)."""
import math

from moves import Row, moved

PERIOD = 2


def special(name, does, rest, film=True):
    if does.get("motion") != "open" or not film:
        return None

    def place(u):
        t = 1 - abs(2 * u - 1)
        if "clicks" in does:
            return moved(rest, axis=does["axis"], angle=math.radians(does["amplitude"]) * math.sin(math.pi * does["clicks"] * t)), 1.0
        if "rise" in does:
            return moved(rest, **{does["axis"]: does["rise"] * t}), 1.0
        return moved(rest, axis=does["axis"], angle=math.radians(does["amplitude"]) * t), 1.0
    return Row(name, 2, place)


def split(thing, film=True):
    return None
