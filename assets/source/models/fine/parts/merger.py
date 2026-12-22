"""Goods come in from the west, the south and the east and leave to the north, see junction.py."""
from parts import junction


def make():
    junction.make("merger", {"south": -1, "west": -1, "north": 1, "east": -1})
