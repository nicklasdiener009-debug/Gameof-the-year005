"""How the Mirror Watchtower moves, see ../moves.py. It has no drive shaft: all runs by the state, T counts seconds.

The wheel and the pointer turn once in 24 seconds (plain spin), the shutters go on their slide twice a second (plain).
In alarm the mirrors and the pointer swing once, in a second and a half, to the bearing and stay."""
import math

from moves import Row, moved

PERIOD = 24


def special(name, does, rest, film=True):
    if "swing_by" in does:
        most = math.radians(does["swing_by"])

        def swung(u):
            t = min(1, u / .8)
            return moved(rest, axis="z", angle=most * t * t * (3 - 2 * t)), 1.0
        if not film:
            return Row(name, 1.5, swung)

        def shown(u):                                       # a film loops: swing, stay, and back again before its end
            t = max(0, min(1, u * PERIOD / 1.2, (1 - u) * PERIOD / 1.2))
            return moved(rest, axis="z", angle=most * t * t * (3 - 2 * t)), 1.0
        return Row(name, PERIOD, shown)
    return None


def split(thing, film=True):
    return None
