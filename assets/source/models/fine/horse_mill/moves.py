"""How the horse mill moves, see ../moves.py. The post, all wheels and shafts turn plainly.

The flap over the manger is pushed open once a turn of the drive shaft, when goods fall off the belt (they come .8 m
apart, and the belt runs .8 m a turn), and swings out in three smaller nods.
"""
import math

from moves import Row, moved
from power.running import common


def nod(u):
    """Angle of the flap after the share u of a turn: a quick push, then it swings out."""
    push = 1 - math.exp(-9 * u)
    return .62 * push * math.exp(-4.2 * u) * (.55 + .45 * math.cos(6 * math.pi * u)) * (1 - u) ** .5


def special(name, does, rest, film=True):
    row = common(name, does, rest, film)
    if row:
        return row
    if does.get("swings") == "flap":
        return Row(name, 1, lambda u: (moved(rest, axis="x", angle=nod(u)), 1.0))
    if does.get("walks"):                                   # the horse: its place goes round the middle of the ring
        way = lambda u: rest.__class__.Rotation(does["ratio"] / abs(does["ratio"]) * 2 * math.pi * u, 4, "Z")
        return Row(name, 1 / abs(does["ratio"]), lambda u: (way(u) @ rest, 1.0))
    return None


def split(thing, film=True):
    return None
