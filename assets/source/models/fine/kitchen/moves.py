"""How the Copper Kitchen moves, see ../moves.py. Everything repeats with each turn of the shaft."""
from parts.cam import cam_rows
from parts.machine import belt_moves

PERIOD = 1


def special(name, does, rest, film=True):
    return cam_rows(name, does, rest) or belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
