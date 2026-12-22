"""The metre of belt that the game lays one after the other: the middle of the piece at y 0, oak slats for the first belts."""
from parts import belt_straight
from parts.shared import *


def make():
    with placed((0, -.5, 0)):
        belt_straight.make("belt", "oak")
