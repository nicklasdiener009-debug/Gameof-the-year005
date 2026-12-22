"""Goods come in from the south and leave to the west, the north and the east, see junction.py."""
from parts import junction


def make():
    junction.make("splitter", {"south": -1, "west": 1, "north": 1, "east": 1})
