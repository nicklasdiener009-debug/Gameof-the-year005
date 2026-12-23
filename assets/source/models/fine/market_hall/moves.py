"""How the market hall moves. A crank on the shaft works a lever on the arbor of the great scale, so that its beam rocks
and the pans rise and fall once a turn. The clock's hand waits for the game."""
import math

from mathutils import Matrix

from moves import Row, moved
from parts.machine import belt_moves

PIN, LEVER = .12, .50


def tilt(u):
    return math.asin(PIN / LEVER * math.sin(2 * math.pi * u))


def special(name, does, rest, film=True):
    if "rock" in does:
        return Row(name, 1, lambda u: (moved(rest, axis="y", angle=tilt(u)), 1.0))
    if "pan" in does:
        x = does["pan"]

        def place(u):
            a = tilt(u)
            return Matrix.Translation((x * (math.cos(a) - 1), 0, -x * math.sin(a))) @ rest, 1.0
        return Row(name, 1, place)
    if "rod" in does:
        def place(u):
            t = 2 * math.pi * u
            return Matrix.Translation((0, PIN * (math.cos(t) - 1), -PIN * math.sin(t))) @ rest, 1.0
        return Row(name, 1, place)
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
