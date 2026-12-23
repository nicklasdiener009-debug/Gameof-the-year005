"""How the windmill moves, see ../moves.py. T counts turns of the drive shaft.

All that the wind drives turns evenly and is a plain spin. The tail wheel stands in the lee of a steady wind: it rocks to
and fro by a few degrees and takes its two pairs of bevel wheels along. The worm brings that down to less than a millimetre
at the toothed ring, so the cap stands still."""
import math

from moves import Row, moved
from power import running

PERIOD = 6
ROCK = math.radians(7)


def special(name, does, rest, film=True):
    row = running.common(name, does, rest, film)
    if row or "rocks" not in does:
        return row

    def place(u):
        a = ROCK * (math.sin(2 * math.pi * u) + .35 * math.sin(6 * math.pi * u))
        return moved(rest, axis=does["rocks"], angle=does["share"] * a), 1.0
    return Row(name, PERIOD, place)


def split(thing, film=True):
    return None
