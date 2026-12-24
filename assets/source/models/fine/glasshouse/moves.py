"""Shaft, wheels and fan are plain spins. The pegs go round with their ropes and carry the booms to and fro, once in sixty
turns. The vents in the roof wait for the game."""
import math

from glasshouse import body
from moves import Row, moved
from parts.machine import belt_moves

PERIOD = body.TURNS
SIDE = {"north": 1, "south": -1}


def special(name, does, rest, film=True):
    if does.get("motion") == "open" and film:
        part = lambda u: .5 - .5 * math.cos(2 * math.pi * u)
        return Row(name, 6, lambda u: (moved(rest, axis=does["axis"], angle=math.radians(does["amplitude"]) * part(u)), 1.0))
    if half := does.get("boom") or does.get("peg"):
        y0, z0 = body.ring_way(SIDE[half], 0)

        def place(u):
            y, z = body.ring_way(SIDE[half], u)
            return moved(rest, y=y - y0, z=z - z0 if "peg" in does else 0), 1.0
        return Row(name, body.TURNS, place)
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
