"""The simple shapes of the goose pen for greater distances, see ../far.py and ../farmfar."""
from farmfar import band, gable, near, points, walls
from goose_pen.body import EAVES, FLOOR, PITCH, X0, X1, Y0, Y1

SIZE, GRID, MARKS, INSIDE, OWN = 1024, 1.0, {}, {}, {}
POINTS = points("goose_pen") | {f"place_goose_{i + 1}": (p, {}) for i, p in enumerate(((-.3, .4, 0), (.5, .7, 0), (1.5, -.2, 0), (-1.0, .2, 0), (.2, -.9, 0), (-1.9, -1.3, 0)))}
FENCE = [(-.34, -2.42), (-2.0, -2.42), (-2.42, -2.0), (-2.42, 2.0), (-2.0, 2.42), (2.0, 2.42), (2.42, 2.0), (2.42, -2.0), (2.0, -2.42), (.34, -2.42)]


def shapes(d):
    walls(d, X0, Y0, X1, Y1, FLOOR - .08, EAVES)
    gable(d, (0, (Y0 + Y1) / 2), (Y1 - Y0) / 2, X1 - X0, EAVES, PITCH, .22, "x", .14, False, .05)
    band(d, FENCE, .05, .90)


LEVELS = {1: (shapes, 5500, 2, .008), 2: (shapes, 1500, 3, .02), 3: (shapes, 0, 1, 0)}
