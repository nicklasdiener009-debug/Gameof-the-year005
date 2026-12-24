"""Stub shafts, the lower shaft (24 to 36) and rollers are plain turns, belt ends as everywhere; the rest is shown by states."""
from parts.machine import belt_moves

PERIOD = 3


def special(name, does, rest, film=True):
    return belt_moves(name, does, rest, film)


def split(thing, film=True):
    return None
