"""How the Cart Yard moves, see ../moves.py. No shaft comes here: only the two belt ends run, .8 m in one turn as in every machine.
The boards before the bins wait for the game, which raises them by `level`. The loading arm stands still."""
from parts.machine import belt_moves


def special(name, does, rest, film=True):
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
