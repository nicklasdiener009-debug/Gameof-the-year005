"""No shaft drives the crane: whoever walks in the wheel does, so it waits for the game. In our films the wheel turns
and the jib swings once in 8 turns."""
import math

from moves import Row, moved


def special(name, does, rest, film=True):
    swing = lambda u: math.radians(does["swing"]) * math.sin(2 * math.pi * u)
    if "walk" in does:                          # turns in itself and goes round with the frame it stands on
        walked = round(does["walk"] * 64) / 8            # whole spokes in 8 turns, so the film runs round
        return Row(name, 8, lambda u: (moved(moved(rest, axis="z", angle=swing(u)), axis="x", angle=2 * math.pi * u * walked), 1.0))
    if "swing" in does:
        return Row(name, 8, lambda u: (moved(rest, axis="z", angle=swing(u)), 1.0))
    return None


def split(thing, film=True):
    return None
