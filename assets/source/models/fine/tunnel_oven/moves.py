"""Movements: shaft, meshing wheels 24:36, rollers, heat needle; see ../moves.py."""
from workshops import moves as common

PERIOD = 3


def special(name, does, rest, film=True):
    return common.shared(name, does, rest, film)


def split(thing, film=True):
    return None
