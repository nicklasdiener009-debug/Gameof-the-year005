"""The belt and building parts once round the hearth's place (6 x 5 m, middle at 0, 0), for pictures."""
from parts import belt, foundation, railing, roof_edge, walkway, wall
from parts.shared import *

EAST = turned(0, 0, -pi / 2)            # turns a part's outside, -y, to the west, towards the hearth
FACE = 4.0                              # middle of the wall


def make():
    for x, y in [(x, y) for x in (-2, 2) for y in (-8, -4, 0, 4)] + [(6, 0)]:
        with placed((x, y, 0)):
            foundation.make()
    with placed((FACE, 0, 0), EAST):
        wall.make()
    with placed((FACE, 0, 4.0), EAST):
        roof_edge.make()
    # The other half of the roof is missing here, so a beam on two posts carries the ridge.
    ridge = FACE + 2.015
    box("oak", (.14, 4.0, .16), (ridge, 0, 5.8845), edge=.006, grain=1)
    for y in (-1.7, 1.7):
        box("oak", (.14, .14, 5.8045 - .30), (ridge, y, .30 + (5.8045 - .30) / 2), edge=.006, grain=2)
        lathe("stone_cut", [(0, 0), (.17, 0), (.17, .10), (.155, .13), (.145, .15), (.13, .27), (.135, .30), (0, .30)], (ridge, y, 0), turned(0, 0, pi / 8), sides=8, edge=.006)
        s = -1 if y > 0 else 1
        bracket("oak", .70, .90, .09, .09, (ridge, y + s * .07, 5.8035), SIDE if s > 0 else turned(0, 0, pi) @ SIDE, bar=.05, edge=.004)
    deck = FACE - .08 - walkway.WALL
    with placed((deck, 0, 1.5), EAST):
        walkway.make()
        with placed((0, -.52, 0)):
            railing.make()
    for name, y, first, last in (("belt_in_2", -7.5, True, False), ("belt_in_1", -5.0, False, False), ("belt_out_1", 2.5, False, True)):
        with placed((0, y, 0)):
            belt.make(name, first, last)
