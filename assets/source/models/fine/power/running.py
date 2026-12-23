"""Movements that several of the power and liquid machines share, see ../moves.py. A machine's own moves.py calls
`common` first and adds what is left."""
import math

from moves import Row, moved

BELT = .8           # metres a belt runs in one turn of the drive shaft, as in the hearth


def belts(name, does, rest, film=True):
    """The slats, drum and lower run of belt_in and belt_out. In the game a slat's step lasts an eighth of a turn."""
    if not name.startswith("belt_") or "way" not in does:
        return None
    if "radius" in does and "pitch" not in does:        # the drum turns on and on
        turns = 2 * math.pi * does["radius"] / BELT
        return Row(name, turns, lambda u: (moved(rest, axis="x", angle=does["way"] * 2 * math.pi * u), 1.0))
    way = does["way"] * does["pitch"]
    if "radius" in does:
        return Row(name, does["pitch"] / BELT, lambda u: (moved(rest, axis="x", angle=way / does["radius"] * u), 1.0))
    return Row(name, does["pitch"] / BELT, lambda u: (moved(rest, y=way * u), 1.0))


def common(name, does, rest, film=True):
    return belts(name, does, rest, film)


def crank(t, throw, rod):
    """How far a slide stands from its middle when its crank has turned by t (radians), the rod's slant counted in."""
    return throw * math.cos(t) + math.sqrt(rod * rod - (throw * math.sin(t)) ** 2) - rod
