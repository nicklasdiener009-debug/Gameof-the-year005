"""The simple shapes of the cart stop for greater distances, see ../far.py and ../farmfar."""
from farmfar import gable, near, points
from cart_stop.roof import DRIVE, EAVES, HALL, HIGH, LONG, MIDDLE, OUT_, OVER, PITCH

SIZE, GRID, MARKS, INSIDE, OWN = 2048, 2.0, {}, {}, {}
POINTS = points("cart_stop")


def shapes(d):
    gable(d, (0, MIDDLE), HALL, LONG, EAVES, PITCH, OVER, "y", .40, lift=.09)
    gable(d, (0, 0), DRIVE, 2 * OUT_, HIGH, PITCH, OVER, "x", .38, lift=.09)


LEVELS = {1: (shapes, 7500, 2, .012), 2: (shapes, 1900, 3, .04), 3: (shapes, 0, 1, 0)}
