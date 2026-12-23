"""Movements: windlass wound to and fro, sheave, chain and lid; see ../moves.py."""
from workshops import moves as common

PERIOD = 1


def special(name, does, rest, film=True):
    return common.shared(name, does, rest, film)


def split(thing, film=True):
    return None
