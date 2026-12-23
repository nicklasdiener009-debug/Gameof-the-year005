"""How the Pattern Loom moves, see ../moves.py. Comb, heddles, shuttle and wheels are plain. The pendulum follows the
shuttle. The drum runs by its state: when the state begins it turns by a third from the last pattern to this one, in two
seconds, and stops; for it a turn is a second."""
import math

from moves import Row, moved
from pattern_loom import body

PERIOD = 6          # turns: the cloth wheel needs six, the shuttle two


def special(name, does, rest, film=True):
    if name == "pendulum":
        hang = body.PIVOT - body.SHUTTLE
        swing = lambda u: -math.atan(body.SWAY * math.sin(2 * math.pi * u) / hang)
        return Row(name, 2, lambda u: (moved(rest, axis="y", angle=swing(u)), 1.0))
    if name.startswith("drum_") and does.get("once"):
        def turn(u):
            v = min(1.0, u * 1.001)
            return math.radians(120) * (1 - v * v * (3 - 2 * v))
        # in the game once per change of state
        if film:        # the film turns on and back again, so that it loops
            turn = lambda u: math.radians(60) * (1 + math.cos(2 * math.pi * u))
        return Row("drum", 2, lambda u: (moved(rest, axis="x", angle=turn(u)), 1.0))
    from parts.machine import belt_moves
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
