"""How the Masters' Hall moves, see ../moves.py. T counts turns of the drive shaft, both shafts turn together.

Eight turns are one step of the hall: the pin discs turn once, in the first quarter of that they move the stars and with
them the floor by a twenty-fourth; each arm makes one trip, the six a sixth of it apart. The floor is round after 192."""
import math

from mathutils import Matrix

from masters_hall import arms
from moves import Row, moved
from parts.machine import belt_moves

pi = math.pi
PERIOD = 192
STEP, STEPS_ = 8, 24
CRANK, CENTRE = .9 * math.sin(pi / 4), .9


def turn_of_star(u):
    """Radians the star has turned (clockwise) after u of the whole round."""
    s = u * STEPS_
    n, v = math.floor(s + 1e-9), s - math.floor(s + 1e-9)
    if v >= .25:
        return (n + 1) * pi / 2
    a = -pi / 4 + 2 * pi * v
    return n * pi / 2 + math.atan2(CRANK * math.sin(a), CENTRE - CRANK * math.cos(a)) + pi / 4


def special(name, does, rest, film=True):
    if name == "turning_floor":
        return Row("floor", PERIOD, lambda u: (moved(rest, axis="z", angle=turn_of_star(u) / 6), 1.0))
    if name.startswith("pinion_"):
        return Row(name, PERIOD, lambda u: (moved(rest, axis="z", angle=-turn_of_star(u)), 1.0))
    if "arm" in does:
        number = int(does["arm"])
        kind = name.rsplit("_", 1)[0]
        phase = ((number - 1) / 6) % 1
        if kind == "load":
            def load(u):
                m = arms.pose("hand", number, u)
                here = Matrix.Translation(m.to_translation()) @ rest.to_3x3().to_4x4()
                return here, 1.0 if .05 < u < .54 else 0.0
            return Row(name, STEP, load, phase)
        return Row(name, STEP, lambda u: (arms.pose(kind, number, u), 1.0), phase)
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
