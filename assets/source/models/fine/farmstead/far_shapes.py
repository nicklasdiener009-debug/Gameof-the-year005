"""The simple shapes of the farmstead for greater distances, see ../far.py and ../farmfar. The strips of the field stand as
low slabs; the reaping beam and its reel stay nodes of their own in level 1."""
from farmfar import band, gable, near, points, walls
from farmstead.field import FROM, HALF, STRIPS, TO
from farmstead.plan import CROP, EAST, EAVES, FACE, PITCHED, REAR, WEST

SIZE, GRID, MARKS, INSIDE = 2048, 2.0, {}, {}
OWN = {"beam": 1800, "reel": 700}
POINTS = points("farmstead")


def shapes(d):
    gable(d, ((WEST + EAST) / 2, (FACE + REAR) / 2), (REAR - FACE) / 2, EAST - WEST, EAVES, PITCHED, .45, "x", .36)
    band(d, [(WEST, FACE), (WEST, REAR), (EAST, REAR), (EAST, FACE)], 0, EAVES - .29)
    wide = 2 * HALF / STRIPS
    for i in range(STRIPS):
        x = -HALF + wide * (i + .5)
        walls(d, x - .5, FROM + .12, x + .5, TO - .1, .1, CROP - .06)


LEVELS = {1: (shapes, 7500, 2, .012), 2: (shapes, 1900, 3, .04), 3: (shapes, 0, 1, 0)}
