"""The simple shapes of the pasture for greater distances, see ../far.py and ../farmfar."""
from farmfar import band, gable, near, points
from pasture.shape import BYRE, BYRE_EAVES, BYRE_X, BYRE_Y, HALL, HALL_EAVES, HALL_Y, OVER, PITCH
from pasture.yard import RACK, SIDE_X, SIDE_Y

SIZE, GRID, MARKS, INSIDE, OWN = 2048, 2.0, {}, {}, {}
POINTS = points("pasture")


def shapes(d):
    gable(d, (0, sum(HALL_Y) / 2), HALL, HALL_Y[1] - HALL_Y[0], HALL_EAVES, PITCH, OVER, "y", .34)
    gable(d, (sum(BYRE_X) / 2, BYRE_Y), BYRE, BYRE_X[1] - BYRE_X[0], BYRE_EAVES, PITCH, OVER - .05, "x", .30)


def rack(d, sides):
    """The hay rack on its post, under its round thatched roof."""
    x, y = RACK
    d.lathe([(.40, .60), (.70, 1.34), (.34, 1.60)], (x, y, 0), sides=sides, reach=.1, deep=.2)
    d.lathe([(1.13, 1.88), (.60, 2.39), (.05, 2.86)], (x, y, 0), sides=sides, reach=.1, deep=.2)


def rails(d, sides):
    """The two rails of the fence, so that its line is whole from afar."""
    x, y = SIDE_X, SIDE_Y
    for z in (.5, 1.0):
        d.bar([(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], .06, .08, sides=sides, closed=True, reach=.05)


def one(d):
    shapes(d)
    rails(d, 3)
    rack(d, 14)


def two(d):
    shapes(d)
    rails(d, 2)
    rack(d, 8)


def far(d):
    shapes(d)
    rack(d, 5)
    x, y = SIDE_X, SIDE_Y
    band(d, [(-x, -y), (x, -y), (x, y), (-x, y), (-x, -y)], .3, 1.0)


LEVELS = {1: (one, 8500, 3, .015), 2: (two, 1900, 4, .05), 3: (far, 0, 1, 0)}
