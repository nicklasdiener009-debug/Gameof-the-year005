"""What moves in the wall store, see ../moves.py: the ends of the two belts, by the shaft's turns as in every machine. The six fill boards
wait for the game, which lifts them by `level`."""
from parts.machine import belt_moves


def special(name, does, rest, film=True):
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
