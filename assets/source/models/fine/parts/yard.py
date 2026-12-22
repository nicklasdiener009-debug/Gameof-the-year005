"""The belts and the building parts once round the hearth's place (6 x 5 m, middle at 0, 0), for pictures."""
from parts import belts_yard, foundation, railing, roof_edge, walkway, wall
from parts.shared import *

EAST = turned(0, 0, -pi / 2)            # turns a part's outside, -y, to the west, towards the hearth
FACE = 4.0                              # middle of the wall


def make():
    for x in (-4, 0, 4):
        for y in (-4, 0, 4):
            with placed((x, y, 0)):
                foundation.make()
    for y, window in ((-4, False), (0, False), (4, True)):
        with placed((FACE, y, 0), EAST):
            wall.make(window)
    with placed((FACE, 4, 4.0), EAST):
        roof_edge.make()
    # The other half of the roof is missing here, so a beam on two posts carries the ridge.
    ridge, top = FACE + 1.95, 4 + 1.880 * roof_edge.T + roof_edge.C
    timber("oak", (ridge, 2, top - .08), (ridge, 6, top - .08), .14, .16, .014, .2)
    for y, s in ((2.3, 1), (5.7, -1)):
        box("stone_cut", (.26, .26, .12), (ridge - .08, y, .06), edge=.012)
        timber("oak", (ridge, y, .12), (ridge, y, top - .16), .14, .14, .014, .3)
        shoe(ridge, y, .14, .14, .12, .12)
        bracket("oak", .70, .90, .09, .09, (ridge, y + s * .07, top - .161), SIDE if s > 0 else turned(0, 0, pi) @ SIDE, bar=.05, edge=.004)
    for y in (-4, 0):
        with placed((FACE - wall.DEEP / 2 - walkway.WALL, y, 4.0), EAST):
            walkway.make()
            for x in (-1, 1):
                with placed((x, -walkway.HALF + .07, 0)):
                    railing.make()
    belts_yard.make()
