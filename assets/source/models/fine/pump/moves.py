"""How the bellows pump moves, see ../moves.py. T counts turns of the drive shaft.

The crank pin runs in the slot of the arm below the beam and so swings the beam. Leather straps unroll from the two round
heads of the beam: a bellows rises by exactly the arc by which its head turns.
"""
import math

from moves import Row, moved
from pump import body as b


def swing(u):
    """Angle of the beam round x after the share u of a round of the crank, positive when its north end stands high."""
    a = 2 * math.pi * u
    return -math.atan2(b.THROW * math.sin(a), b.BEAM - b.CRANK - b.THROW * math.cos(a))


def special(name, does, rest, film=True):
    if "swings" not in does:
        return None
    turns, side = 1 / b.RATIO, does.get("side", 0)
    if does["swings"] == "beam":
        return Row(name, turns, lambda u: (moved(rest, axis="x", angle=swing(u)), 1.0))
    rise = lambda u: side * b.HEAD * swing(u)
    if does["swings"] == "plate":
        return Row(name, turns, lambda u: (moved(rest, z=rise(u)), 1.0))
    return Row(name, turns, lambda u: (rest, 1 + does["swings"] * rise(u) / does["length"]))       # leather and strap


def split(thing, film=True):
    return None
