"""How the Bedded Field moves, see ../moves.py. Everything repeats with each turn of the shaft."""
import math

from mathutils import Matrix

from moves import Row
from parts.cam import cam_rows
from parts.machine import belt_moves
from seed_field import plan as p

PERIOD = 1


def special(name, does, rest, film=True):
    moved_by = lambda u: p.pin_y(u) - p.pin_y(0)
    if "shake" in does:
        return Row(name, 1.0, lambda u: (Matrix.Translation((0, moved_by(u), 0)) @ rest, 1.0))
    if "swing" in does:
        return Row(name, 1.0, lambda u: (rest @ Matrix.Rotation(math.asin(moved_by(u) / does["swing"]), 4, "X"), 1.0))
    if "link" in does:
        def rod(u):
            y, z = p.crank(u)
            y0, z0 = p.crank(0)
            turn = math.atan2(p.SIEVE_Z - z, p.pin_y(u) - y) - math.atan2(p.SIEVE_Z - z0, p.pin_y(0) - y0)
            return Matrix.Translation((0, y, z)) @ Matrix.Rotation(turn, 4, "X"), 1.0
        return Row(name, 1.0, rod)
    return cam_rows(name, does, rest) or belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
