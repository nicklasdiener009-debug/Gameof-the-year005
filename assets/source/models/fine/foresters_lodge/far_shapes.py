"""The simple shapes of the forester's lodge for greater distances, see ../far.py and ../farmfar."""
from farmfar import band, gable, near, points
from foresters_lodge.body import EAST, EAVES, ENDS, NORTH, OVER, PITCH, SOUTH, WEST

SIZE, GRID, MARKS, INSIDE, OWN = 2048, 2.0, {}, {}, {}
POINTS = points("foresters_lodge")


def shapes(d):
    gable(d, ((WEST + EAST) / 2, (SOUTH + NORTH) / 2), (NORTH - SOUTH) / 2, EAST - WEST, EAVES, PITCH, OVER, "x", ENDS)
    band(d, [(WEST, SOUTH), (WEST, NORTH)], 0, 1.4)


LEVELS = {1: (shapes, 7500, 2, .012), 2: (shapes, 1900, 3, .04), 3: (shapes, 0, 1, 0)}
