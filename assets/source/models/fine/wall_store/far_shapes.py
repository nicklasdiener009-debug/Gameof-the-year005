"""The simple shapes of the wall store for greater distances, see ../far.py and ../farmfar."""
from farmfar import gable, hip, near, points, walls
from wall_store.body import EAVES, FRONT_Y, MID, PITCH, PORCH, PORCH_EAVES, PORCH_PITCH, SHIFT, SOUTH, T

SIZE, GRID, MARKS, INSIDE, OWN = 1024, 1.0, {}, {}, {}
POINTS = points("wall_store")


def shapes(d):
    walls(d, -T, MID - T, T, MID + T, .1, EAVES, "du")
    hip(d, (0, MID), T, EAVES, PITCH, .225, .08)
    for s in (-SHIFT, SHIFT):
        gable(d, (s, (FRONT_Y + SOUTH) / 2), PORCH, SOUTH - FRONT_Y, PORCH_EAVES, PORCH_PITCH, .105, "y", .1, False, .08)
        walls(d, s - PORCH, FRONT_Y, s + PORCH, SOUTH, .05, .75, "dun")


LEVELS = {1: (shapes, 6500, 2, .01), 2: (shapes, 1700, 3, .03), 3: (shapes, 0, 1, 0)}
