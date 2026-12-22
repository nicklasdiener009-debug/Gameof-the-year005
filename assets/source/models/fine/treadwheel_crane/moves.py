"""No shaft drives the crane: whoever walks in the wheel does, so it waits for the game. In our films the wheel turns
and the jib swings once in 8 turns."""
import math

from moves import Row, moved


def special(name, does, rest, film=True):
    if "walk" in does:
        return Row(name, 1, lambda u: (moved(rest, axis="x", angle=2 * math.pi * u * does["walk"]), 1.0))
    if "swing" in does:
        return Row(name, 8, lambda u: (moved(rest, axis="z", angle=math.radians(does["swing"]) * math.sin(2 * math.pi * u)), 1.0))
    return None


def split(thing, film=True):
    return None
