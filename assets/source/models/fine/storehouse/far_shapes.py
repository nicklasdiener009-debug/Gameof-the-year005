"""The simple shapes of the storehouse for greater distances, see ../far.py and ../farmfar."""
from farmfar import gable, near, points, walls
from storehouse.sizes import EAVES, FLOOR, LONG, PITCH, SPAN

SIZE, GRID, MARKS, INSIDE, OWN = 2048, 2.0, {}, {}, {}
POINTS = points("storehouse")


def shapes(d):
    walls(d, -SPAN / 2, -LONG / 2, SPAN / 2, LONG / 2, FLOOR, EAVES, "du")
    gable(d, (0, 0), SPAN / 2, LONG, EAVES, PITCH, .55, "y", .45, lift=.09)


LEVELS = {1: (shapes, 7500, 2, .012), 2: (shapes, 1900, 3, .04), 3: (shapes, 0, 1, 0)}
