"""The simple shapes of the cart stop for greater distances, see ../far.py and ../farmfar."""
from farmfar import gable, near, points
from cart_stop.roof import GATE_X, TOWER_D, TOWER_X, TOWER_Y

SIZE, GRID, MARKS, INSIDE, OWN = 2048, 2.0, {}, {}, {}
POINTS = points("cart_stop")


def shapes(d):
    for x in (-GATE_X, GATE_X):
        gable(d, (x, .03), .36, 7.55, 4.62, 50, .22, "y", .16, lift=.09)
    d.box((-TOWER_X, TOWER_Y - TOWER_D, 3.86), (TOWER_X, TOWER_Y + TOWER_D, 4.98), "d", reach=.10, deep=.3)
    gable(d, (0, TOWER_Y), .86, 1.9, 4.98, 47, .17, "y", .05, lift=.09)


LEVELS = {1: (shapes, 7500, 2, .012), 2: (shapes, 1900, 3, .04), 3: (shapes, 0, 1, 0)}
