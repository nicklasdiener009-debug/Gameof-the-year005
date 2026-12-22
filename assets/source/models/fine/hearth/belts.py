"""The ends of both belts that belong to the hearth itself: from the edges of its footprint at y -2.5 and 2.5 to the
chute of the lift and to the place under the dial where the bars fall. The game lays its own belts up to there.
"""
from parts import belt_end, belt_trestle
from parts.shared import *


def make():
    with placed((0, -2.5, 0)):
        belt_end.make("belt_in_end", "oak", .35)            # its nose ends just before the lip of the lift's chute
    with placed((0, 2.5, 0), turned(0, 0, pi)):
        belt_end.make("belt_out_start", "iron_forged", 1.05, start=True)
    for y in (-2.35, 1.75):
        with placed((0, y, 0)):
            belt_trestle.make()
