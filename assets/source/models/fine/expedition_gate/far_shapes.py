"""The simple shapes of the expedition gate for greater distances, see ../far.py and ../farmfar."""
from expedition_gate.body import BAND, ORDERS, SHARP, SPRING
from farmfar import near, walls
from kit import pointed

SIZE, GRID, MARKS, INSIDE, OWN, POINTS = 1024, 1.0, {}, {}, {}, {}


def shapes(d):
    for side in (-1, 1):
        x = side * 2.66
        walls(d, x - .30, -.65, x + .30, .65, .1, 2.0)
        walls(d, x - .24, -.48, x + .24, .48, 2.0, 4.4)
        walls(d, side * 1.80 - .20, -.45, side * 1.80 + .20, .45, .1, SPRING)
    wide = ORDERS[1][0]
    inner, outer = pointed(wide - .4, SPRING, 5, SHARP), pointed(wide + 2 * BAND, SPRING, 5, SHARP)
    for i in range(len(inner) - 1):
        for y, turn in ((-.42, 1), (.42, -1)):
            d.face(*[(inner[i][0], y, inner[i][1]), (inner[i + 1][0], y, inner[i + 1][1]), (outer[i + 1][0], y, outer[i + 1][1]), (outer[i][0], y, outer[i][1])][::-turn], reach=.1, deep=.3)
        d.face((outer[i][0], -.42, outer[i][1]), (outer[i + 1][0], -.42, outer[i + 1][1]), (outer[i + 1][0], .42, outer[i + 1][1]), (outer[i][0], .42, outer[i][1]), both=True, reach=.1, deep=.3)


LEVELS = {1: (shapes, 7500, 2, .012), 2: (shapes, 1900, 3, .04), 3: (shapes, 0, 1, 0)}
