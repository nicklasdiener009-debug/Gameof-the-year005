"""The ladder, 1 x 4 m, 20 cm deep: two oak rails and thirteen oak rungs, shod in iron at foot and head.

The game climbs it from a broad side and takes the rungs to lie .3 m apart, the first .3 m above the foot. Ladders stand one
on another, so nothing reaches above 4 m.
"""
from parts.shared import *

HIGH = 4.0
RAIL = .43                              # x of the middle of a rail
RUNGS = [round(.3 * i, 2) for i in range(1, 14)]


def make():
    for s in (-1, 1):
        timber("oak_dark", (s * RAIL, 0, .004), (s * RAIL, 0, HIGH - .006), .095, .12, .012, .05)
        shoe(s * RAIL, 0, .095, .12, .004, .10)
        box("iron_forged", (.107, .132, .085), (s * RAIL, 0, HIGH - .048), edge=.006)
    for i, z in enumerate(RUNGS):
        rod("oak", (-RAIL + .04, 0, z), (RAIL - .04, 0, z), .028, 16)
        for s in (-1, 1):
            rod("oak", (s * (RAIL + .046), 0, z), (s * (RAIL + .062), 0, z), .019, 10)    # its end comes through the rail
            for t in (-1, 1):
                peg((s * RAIL, t * .060, z), (0, t, 0), .010, .004)
        if i % 4 == 1:                  # an iron band keeps the rails from spreading
            for s in (-1, 1):
                box("iron_forged", (.103, .128, .040), (s * RAIL, 0, z + .085), edge=.004)
